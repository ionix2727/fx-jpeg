'''Version lookup and installer download from GitHub Releases.

Standard library only: the app asks for a URL, an opener and a folder, so the
whole module is testable without a network or a Qt event loop.
'''
from dataclasses import dataclass
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from . import APP_VERSION, REPO

# macOS ships no CA file for OpenSSL: a python.org interpreter (and therefore a
# PyInstaller bundle) has empty default verify paths, so every HTTPS request
# fails with CERTIFICATE_VERIFY_FAILED. Point OpenSSL at the bundled store.
# Windows and Linux already have one, and there the environment is left alone.
if sys.platform == 'darwin':
    try:
        import certifi
    except ImportError:  # pragma: no cover - certifi is a dependency
        pass
    else:
        os.environ.setdefault('SSL_CERT_FILE', certifi.where())

API_URL = 'https://api.github.com/repos/{repo}/releases/latest'
TIMEOUT = 8
CHUNK = 256 * 1024
SUMS_NAME = 'SHA256SUMS'
# Per platform, in order of preference: the native installer first, then a
# portable archive the user can unpack by hand.
SUFFIXES = {'macos': ('.dmg', '.zip'),
            'windows': ('.exe', '.zip'),
            'linux': ('.deb', '.appimage', '.tar.gz')}
# A release can ship the same file type for several systems (a macOS .zip next
# to the Windows .zip), so the name decides which one belongs to this platform.
PLATFORM_TOKENS = {'macos': ('macos', 'darwin', 'osx'),
                   'windows': ('windows', 'win64', 'win32'),
                   'linux': ('linux',)}


class UpdateError(Exception):
    '''The release could not be read, or has nothing to install on this system.'''


@dataclass(frozen=True)
class InstallResult:
    '''What install_update did, so the dialog can show the right message.'''

    kind: str
    target: Path


@dataclass(frozen=True)
class Release:
    version: str
    tag: str
    notes: str
    page: str
    asset_url: str = ''
    asset_name: str = ''
    asset_size: int = 0
    sums_url: str = ''

    @property
    def has_asset(self):
        return bool(self.asset_url)


def parse_version(text):
    '''(1, 11, 0) from 'v1.11.0', '1.11' or 'FX-JPEG-1.11.0-macOS.dmg'.'''
    if not isinstance(text, str):
        return ()
    match = re.search(r'\d+(?:\.\d+)*', text)
    return tuple(int(part) for part in match.group().split('.')) if match else ()


def is_newer(latest, current=APP_VERSION):
    '''True when latest is a strictly newer version than current.'''
    newest, installed = parse_version(latest), parse_version(current)
    return bool(newest) and newest > installed


def platform_key(system=None):
    '''macos, windows or linux — the three systems with installers.'''
    system = (system or sys.platform).lower()
    if system.startswith('darwin'):
        return 'macos'
    if system.startswith('win'):
        return 'windows'
    return 'linux'


def asset_choice(assets, key=None):
    '''The best installer asset for a platform; None when the release has none.'''
    key = key or platform_key()
    tokens = PLATFORM_TOKENS[key]
    for suffix in SUFFIXES[key]:
        candidates = [asset for asset in assets
                      if (asset.get('name') or '').lower().endswith(suffix)]
        for asset in candidates:
            name = (asset.get('name') or '').lower()
            if any(token in name for token in tokens):
                return asset
        if candidates:  # nothing named for a platform: trust the file type
            return candidates[0]
    return None


def fetch_latest(repo=REPO, opener=urllib.request.urlopen, key=None):
    '''The newest published release, resolved for this system.'''
    request = urllib.request.Request(
        API_URL.format(repo=repo),
        headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'FX-JPEG'})
    try:
        with opener(request, timeout=TIMEOUT) as response:
            payload = json.loads(response.read().decode('utf-8'))
    except (urllib.error.URLError, OSError, ValueError) as error:
        raise UpdateError(str(error)) from error
    if not isinstance(payload, dict):
        raise UpdateError('unexpected release payload')
    tag = str(payload.get('tag_name') or '')
    version = parse_version(tag or payload.get('name') or '')
    if not version:
        raise UpdateError('the release has no version')
    assets = payload.get('assets') or []
    chosen = asset_choice(assets, key)
    sums = next((asset for asset in assets if (asset.get('name') or '') == SUMS_NAME), None)
    return Release(version='.'.join(str(part) for part in version), tag=tag,
                   notes=(payload.get('body') or '').strip(),
                   page=str(payload.get('html_url') or ''),
                   asset_url=str((chosen or {}).get('browser_download_url') or ''),
                   asset_name=str((chosen or {}).get('name') or ''),
                   asset_size=int((chosen or {}).get('size') or 0),
                   sums_url=str((sums or {}).get('browser_download_url') or ''))


def downloads_folder():
    '''The user's Downloads folder, or a temporary one when there is none.'''
    folder = Path.home() / 'Downloads'
    return folder if folder.is_dir() else Path(tempfile.mkdtemp(prefix='fxjpeg-update-'))


def target_path(release, folder):
    '''A free path for the installer, so an earlier download is never replaced.'''
    name = Path(release.asset_name or 'FX-JPEG-installer').name
    candidate = Path(folder) / name
    stems, index = candidate.stem, 1
    while candidate.exists():
        candidate = Path(folder) / f'{stems} ({index}){candidate.suffix}'
        index += 1
    return candidate


def parse_sums(text):
    '''{file name: sha256} from a SHA256SUMS file (binary or text mode).'''
    hashes = {}
    for line in (text or '').splitlines():
        parts = line.split()
        if len(parts) >= 2 and re.fullmatch(r'[0-9a-fA-F]{64}', parts[0]):
            hashes[Path(parts[-1].lstrip('*')).name] = parts[0].lower()
    return hashes


def _published_hash(release, opener):
    '''The hash the release publishes for this installer, or None without sums.'''
    if not release.sums_url:
        return None
    request = urllib.request.Request(release.sums_url, headers={'User-Agent': 'FX-JPEG'})
    try:
        with opener(request, timeout=TIMEOUT) as response:
            sums = parse_sums(response.read().decode('utf-8', 'replace'))
    except (urllib.error.URLError, OSError, ValueError) as error:
        raise UpdateError('cannot read ' + SUMS_NAME + ': ' + str(error)) from error
    name = Path(release.asset_name).name
    if name not in sums:
        # A release that publishes checksums must list every installer it offers.
        raise UpdateError(name + ' is missing from ' + SUMS_NAME)
    return sums[name]


def _sha256_file(path):
    '''Compute the SHA256 hex digest of a file.'''
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(CHUNK), b''):
            digest.update(block)
    return digest.hexdigest()


def download(release, folder, opener=urllib.request.urlopen, progress=None, cancelled=None):
    '''Save the release installer into folder, verify it against SHA256SUMS, return path.'''
    if not release.has_asset:
        raise UpdateError('no installer for this system')
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    path = target_path(release, folder)
    request = urllib.request.Request(release.asset_url, headers={'User-Agent': 'FX-JPEG'})
    try:
        with opener(request, timeout=TIMEOUT * 4) as response:
            total = int(response.headers.get('Content-Length') or release.asset_size or 0)
            written = 0
            start = time.monotonic()
            last_report = start
            with path.open('wb') as handle:
                while True:
                    if cancelled is not None and cancelled():
                        raise UpdateError('cancelled')
                    block = response.read(CHUNK)
                    if not block:
                        break
                    handle.write(block)
                    written += len(block)
                    now = time.monotonic()
                    if now - last_report >= 0.5 or written >= total:
                        elapsed = max(1e-3, now - start)
                        speed = int(written / elapsed / 1024)  # KB/s
                        eta = int((total - written) / max(speed * 1024, 1)) if speed > 0 else 0
                        if progress is not None:
                            progress(min(100, written * 100 // total) if total else 0, speed, eta)
                        last_report = now
    except (urllib.error.URLError, OSError) as error:
        path.unlink(missing_ok=True)
        raise UpdateError(str(error)) from error
    except BaseException:
        # Cancellation or an unexpected transport error: never leave a partial file.
        path.unlink(missing_ok=True)
        raise

    # Verification uses the SHA256SUMS asset, so every platform has its own hash.
    try:
        wanted = _published_hash(release, opener)
        if wanted is not None and _sha256_file(path) != wanted:
            raise UpdateError('SHA256 mismatch: the download may be corrupted')
    except BaseException:
        path.unlink(missing_ok=True)
        raise

    return path


def install_update(path):
    '''Install, launch or unpack a downloaded update.

    Returns an InstallResult whose kind tells the caller what happened:
    'installed' (the app was replaced), 'launched' (an installer is running and
    the app has to close), 'extracted' (a portable folder is ready) or 'opened'
    (the file was left for the system to handle). When an install cannot be
    completed the caller gets a usable fallback instead of an exception.
    '''
    path = Path(path)
    suffix = path.suffix.lower()
    name = path.name.lower()

    if suffix == '.dmg' and sys.platform == 'darwin':
        try:
            return _install_macos(path)
        except (OSError, subprocess.SubprocessError, UpdateError):
            return InstallResult('opened', path)

    if name.endswith('.tar.gz') or suffix == '.tgz':
        destination = path.parent / path.stem.replace('.tar', '')
        destination.mkdir(parents=True, exist_ok=True)
        with tarfile.open(path, 'r:gz') as archive:
            archive.extractall(destination, filter='data')
        return InstallResult('extracted', destination)

    if suffix == '.zip':
        destination = path.parent / path.stem
        destination.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(path) as archive:
            archive.extractall(destination)
        if sys.platform == 'win32':
            try:
                return _install_windows(destination)
            except (OSError, subprocess.SubprocessError, UpdateError):
                pass  # the folder still holds setup.bat, so hand it to the user
        return InstallResult('extracted', destination)

    # Native installers (.exe, .deb, .appimage): let the system run them.
    return InstallResult('opened', path)


def _ps_quote(value):
    '''A PowerShell single-quoted literal; the only escape inside is ''.'''
    return "'" + str(value).replace("'", "''") + "'"


def _install_macos(dmg, applications=None):
    '''Replace /Applications/FX JPEG.app with the copy inside the disk image.'''
    applications = Path(applications) if applications is not None else Path('/Applications')
    mount = Path(tempfile.mkdtemp(prefix='fxjpeg-dmg-'))
    attached = False
    try:
        subprocess.run(['hdiutil', 'attach', str(dmg), '-nobrowse', '-readonly',
                        '-mountpoint', str(mount)],
                       check=True, capture_output=True, timeout=120)
        attached = True
        source = mount / 'FX JPEG.app'
        if not source.is_dir():
            raise UpdateError('the disk image has no FX JPEG.app')
        destination = applications / 'FX JPEG.app'
        staging = applications / '.FX JPEG.app.new'
        previous = applications / '.FX JPEG.app.old'
        shutil.rmtree(staging, ignore_errors=True)
        shutil.rmtree(previous, ignore_errors=True)
        shutil.copytree(source, staging, symlinks=True)
        # Swapping whole bundles keeps a working app on disk if the copy fails.
        if destination.exists():
            destination.rename(previous)
        try:
            staging.rename(destination)
        except OSError:
            if previous.exists():
                previous.rename(destination)
            raise
        shutil.rmtree(previous, ignore_errors=True)
        # A disk image that came through a browser carries the quarantine flag;
        # the copy would be refused on launch even though the hash was verified.
        subprocess.run(['xattr', '-dr', 'com.apple.quarantine', str(destination)],
                       check=False, capture_output=True, timeout=60)
        return InstallResult('installed', destination)
    finally:
        if attached:
            subprocess.run(['hdiutil', 'detach', str(mount), '-force'],
                           check=False, capture_output=True, timeout=120)
        shutil.rmtree(mount, ignore_errors=True)


def _install_windows(folder):
    '''Run the bundled setup.bat elevated; it waits for this app to close.'''
    setup = next((item for item in sorted(folder.rglob('setup.bat')) if item.is_file()), None)
    if setup is None:
        raise UpdateError('the archive has no setup.bat')
    command = ('Start-Process -FilePath ' + _ps_quote(setup)
               + ' -ArgumentList ' + _ps_quote('/silent') + ' -Verb RunAs')
    subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', command],
                   check=True, capture_output=True, timeout=120)
    return InstallResult('launched', setup)

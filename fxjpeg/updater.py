'''Version lookup and installer download from GitHub Releases.

Standard library only: the app asks for a URL, an opener and a folder, so the
whole module is testable without a network or a Qt event loop.
'''
from dataclasses import dataclass
import json
import platform
import re
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

from . import APP_VERSION, REPO

API_URL = 'https://api.github.com/repos/{repo}/releases/latest'
TIMEOUT = 8
CHUNK = 256 * 1024
# Per platform, in order of preference: the native installer first, then a
# portable archive the user can unpack by hand.
SUFFIXES = {'macos': ('.dmg', '.zip'),
            'windows': ('.exe', '.zip'),
            'linux': ('.deb', '.appimage', '.tar.gz')}


class UpdateError(Exception):
    '''The release could not be read, or has nothing to install on this system.'''


@dataclass(frozen=True)
class Release:
    version: str
    tag: str
    notes: str
    page: str
    asset_url: str = ''
    asset_name: str = ''
    asset_size: int = 0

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
    for suffix in SUFFIXES[key or platform_key()]:
        for asset in assets:
            if (asset.get('name') or '').lower().endswith(suffix):
                return asset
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
    chosen = asset_choice(payload.get('assets') or [], key)
    return Release(version='.'.join(str(part) for part in version), tag=tag,
                   notes=(payload.get('body') or '').strip(),
                   page=str(payload.get('html_url') or ''),
                   asset_url=str((chosen or {}).get('browser_download_url') or ''),
                   asset_name=str((chosen or {}).get('name') or ''),
                   asset_size=int((chosen or {}).get('size') or 0))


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


def _download_track(release, folder, opener, progress=None, cancelled=None):
    '''Download with speed/ETA tracking. Calls progress with (percent, speed_kbps, eta_sec).'''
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
            start = None
            last_update = 0
            with path.open('wb') as handle:
                while True:
                    if cancelled is not None and cancelled():
                        raise UpdateError('cancelled')
                    block = response.read(CHUNK)
                    if not block:
                        break
                    written += len(block)
                    now = len(path.read_bytes()) if path.exists() else 0
                    # Rough speed tracking: sample every 0.5s
                    if start is None:
                        start = now
                    if now - last_update >= max(1, total // (1024 * 2)) or now >= total:
                        elapsed = max(1e-3, (now - start) / 1024)
                        speed = int((written - (now - start)) / max(elapsed, 1))
                        eta = int((total - now) / max(speed, 1)) if speed > 0 else 0
                        if progress is not None:
                            progress(min(100, written * 100 // total), speed, eta)
                        last_update = now
                    handle.write(block)
    except (urllib.error.URLError, OSError) as error:
        path.unlink(missing_ok=True)
        raise UpdateError(str(error)) from error
    return path


def download(release, folder, opener=urllib.request.urlopen, progress=None, cancelled=None):
    '''Save the release installer into folder and return its path.

    Compatibility wrapper: calls _download_track and forwards only percent.
    '''
    speed_hist = []
    def progress_wrapper(percent, speed=None, eta=None):
        if speed is not None:
            speed_hist.append(speed)
        avg_speed = int(sum(speed_hist) / max(len(speed_hist), 1)) if speed_hist else 0
        if progress is not None:
            # Backward compatibility: old code passes just percent
            # New code passes (percent, speed, eta)
            try:
                progress(percent, avg_speed, eta)
            except TypeError:
                progress(percent)
    return _download_track(release, folder, opener, progress_wrapper, cancelled)


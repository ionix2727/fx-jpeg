import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import pytest
from PySide6.QtWidgets import QApplication

from fxjpeg import updater


class Response(io.BytesIO):
    def __init__(self, payload, headers=None):
        super().__init__(payload)
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def opener_for(payload):
    body = json.dumps(payload).encode()

    def opener(request, timeout=None):
        assert 'releases/latest' in request.full_url
        return Response(body, {'Content-Length': str(len(body))})

    return opener


RELEASE = {
    'tag_name': 'v1.2.0',
    'name': 'FX JPEG 1.2.0',
    'body': 'Faster batches.',
    'html_url': 'https://github.com/ionix2727/fx-jpeg/releases/tag/v1.2.0',
    'assets': [
        {'name': 'FX-JPEG-1.2.0-macOS-arm64.dmg', 'size': 90,
         'browser_download_url': 'https://example.test/mac.dmg'},
        {'name': 'FX-JPEG-1.2.0-Windows-x64-Setup.exe', 'size': 80,
         'browser_download_url': 'https://example.test/win.exe'},
        {'name': 'FX-JPEG-1.2.0-Linux-x64.deb', 'size': 70,
         'browser_download_url': 'https://example.test/linux.deb'},
    ],
}


def test_parse_version_reads_tags_and_file_names():
    assert updater.parse_version('v1.11.0') == (1, 11, 0)
    assert updater.parse_version('FX-JPEG-1.2.0-macOS.dmg') == (1, 2, 0)
    assert updater.parse_version('1.2') == (1, 2)
    assert updater.parse_version('') == ()


def test_is_newer_compares_numerically():
    assert updater.is_newer('1.10.0', '1.9.9')
    assert updater.is_newer('1.1.0', '1.0.0')
    assert not updater.is_newer('1.0.0', '1.0.0')
    assert not updater.is_newer('1.0.0', '1.1.0')
    assert not updater.is_newer('', '1.0.0')


def test_platform_key_covers_the_three_installers():
    assert updater.platform_key('darwin') == 'macos'
    assert updater.platform_key('win32') == 'windows'
    assert updater.platform_key('linux') == 'linux'


def test_asset_choice_picks_the_native_installer():
    assets = RELEASE['assets']
    assert updater.asset_choice(assets, 'macos')['name'].endswith('.dmg')
    assert updater.asset_choice(assets, 'windows')['name'].endswith('.exe')
    assert updater.asset_choice(assets, 'linux')['name'].endswith('.deb')
    assert updater.asset_choice([], 'linux') is None


def test_fetch_latest_resolves_the_platform_asset():
    release = updater.fetch_latest(opener=opener_for(RELEASE), key='windows')
    assert release.version == '1.2.0'
    assert release.notes == 'Faster batches.'
    assert release.asset_name == 'FX-JPEG-1.2.0-Windows-x64-Setup.exe'
    assert release.page.endswith('v1.2.0')
    assert updater.is_newer(release.version, '1.0.0')


def test_fetch_latest_reports_network_failures():
    def broken(request, timeout=None):
        raise OSError('offline')

    with pytest.raises(updater.UpdateError):
        updater.fetch_latest(opener=broken)


def test_download_writes_the_installer_and_never_overwrites(tmp_path):
    body = b'x' * 500_000
    release = updater.Release(version='1.2.0', tag='v1.2.0', notes='', page='',
                              asset_url='https://example.test/mac.dmg',
                              asset_name='FX-JPEG-1.2.0-macOS-arm64.dmg',
                              asset_size=len(body))
    seen = []

    def opener(request, timeout=None):
        return Response(body, {'Content-Length': str(len(body))})

    first = updater.download(release, tmp_path, opener=opener, progress=lambda p, s, e: seen.append(p))
    second = updater.download(release, tmp_path, opener=opener)
    assert first.read_bytes() == body
    assert second != first and second.exists()
    assert seen and seen[-1] == 100


def test_download_without_an_installer_is_an_error(tmp_path):
    release = updater.Release(version='1.2.0', tag='v1.2.0', notes='', page='')
    with pytest.raises(updater.UpdateError):
        updater.download(release, tmp_path)


def test_cancelled_download_leaves_no_partial_file(tmp_path):
    body = b'x' * 500_000
    release = updater.Release(version='1.2.0', tag='v1.2.0', notes='', page='',
                              asset_url='https://example.test/FX.dmg',
                              asset_name='FX.dmg', asset_size=len(body))

    def opener(request, timeout=None):
        return Response(body, {'Content-Length': str(len(body))})

    with pytest.raises(updater.UpdateError):
        updater.download(release, tmp_path, opener=opener, cancelled=lambda: True)
    assert list(tmp_path.iterdir()) == []


def test_every_string_exists_in_all_six_languages():
    from fxjpeg.i18n import LANGUAGES, STRINGS
    codes = [code for code, _ in LANGUAGES]
    for key, entry in STRINGS.items():
        assert set(entry) == set(codes), f'{key} misses a language'
        assert all(value.strip() for value in entry.values()), f'{key} is empty'


def test_update_menu_action_sits_in_help():
    from fxjpeg.app import Window
    from PySide6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    window = Window()
    assert window.check_updates_action in window.help_menu.actions()
    window.close()


def test_window_construction_never_touches_the_network(monkeypatch):
    '''The launch check runs from main(), not while the window is built.'''
    import fxjpeg.app as app_module
    app = QApplication.instance() or QApplication([])

    def no_network(*args, **kwargs):
        raise AssertionError('Window() must not perform a network request')

    monkeypatch.setattr(app_module.updater, 'fetch_latest', no_network)
    window = app_module.Window()
    assert window.update_check is None
    window.close()


def test_launch_prompt_ignores_an_older_release(monkeypatch):
    import fxjpeg.app as app_module
    app = QApplication.instance() or QApplication([])
    window = app_module.Window()

    class NoDialog:
        def __init__(self, *args, **kwargs):
            raise AssertionError('an older release must not prompt')

    monkeypatch.setattr(app_module, 'QMessageBox', NoDialog)
    window.update_found_on_launch(
        app_module.updater.Release(version='0.0.1', tag='v0.0.1', notes='', page=''))
    window.close()


def test_update_dialog_downloads_only_when_asked():
    import fxjpeg.app as app_module
    app = QApplication.instance() or QApplication([])
    release = app_module.updater.Release(
        version='9.9.9', tag='v9.9.9', notes='', page='',
        asset_url='https://example.test/FX.dmg', asset_name='FX.dmg', asset_size=1)
    dialog = app_module.UpdateDialog(release)
    assert dialog.worker is None, 'opening the dialog must not start a download'
    dialog.close()



def test_parse_sums_accepts_both_sha256sum_formats():
    text = ('a' * 64 + '  FX-JPEG-1.2.0-macOS-arm64.dmg\n'
            + 'b' * 64 + ' *FX-JPEG-1.2.0-Linux-x64.deb\n'
            + 'not a checksum line\n')
    sums = updater.parse_sums(text)
    assert sums == {'FX-JPEG-1.2.0-macOS-arm64.dmg': 'a' * 64,
                    'FX-JPEG-1.2.0-Linux-x64.deb': 'b' * 64}


def test_fetch_latest_picks_the_published_checksums():
    payload = {'tag_name': 'v1.2.0', 'html_url': '', 'body': '', 'assets': [
        {'name': 'FX-JPEG-1.2.0-macOS-arm64.dmg', 'size': 90,
         'browser_download_url': 'https://example.test/mac.dmg'},
        {'name': 'SHA256SUMS', 'size': 120,
         'browser_download_url': 'https://example.test/SHA256SUMS'}]}
    release = updater.fetch_latest(
        opener=lambda request, timeout=None: Response(json.dumps(payload).encode(), {}), key='macos')
    assert release.asset_name == 'FX-JPEG-1.2.0-macOS-arm64.dmg'
    assert release.sums_url == 'https://example.test/SHA256SUMS'


def _sums_opener(body, sums):
    def opener(request, timeout=None):
        if request.full_url.endswith('SHA256SUMS'):
            return Response(sums.encode(), {})
        return Response(body, {'Content-Length': str(len(body))})
    return opener


def _sums_release(body, name='FX.dmg'):
    return updater.Release(version='1.2.0', tag='v1.2.0', notes='', page='',
                           asset_url='https://example.test/' + name, asset_name=name,
                           asset_size=len(body), sums_url='https://example.test/SHA256SUMS')


def test_download_accepts_the_published_hash(tmp_path):
    body = b'installer' * 1000
    sums = hashlib.sha256(body).hexdigest() + '  FX.dmg\n'
    path = updater.download(_sums_release(body), tmp_path, opener=_sums_opener(body, sums))
    assert path.read_bytes() == body


def test_download_rejects_a_wrong_hash_and_keeps_nothing(tmp_path):
    body = b'installer' * 1000
    sums = '0' * 64 + '  FX.dmg\n'
    with pytest.raises(updater.UpdateError):
        updater.download(_sums_release(body), tmp_path, opener=_sums_opener(body, sums))
    assert list(tmp_path.iterdir()) == []


def test_download_rejects_an_installer_missing_from_the_sums(tmp_path):
    body = b'installer' * 1000
    sums = hashlib.sha256(body).hexdigest() + '  other.dmg\n'
    with pytest.raises(updater.UpdateError):
        updater.download(_sums_release(body), tmp_path, opener=_sums_opener(body, sums))
    assert list(tmp_path.iterdir()) == []


def test_download_without_a_sums_asset_still_works(tmp_path):
    body = b'installer' * 100
    release = updater.Release(version='1.2.0', tag='v1.2.0', notes='', page='',
                              asset_url='https://example.test/FX.dmg', asset_name='FX.dmg',
                              asset_size=len(body))
    path = updater.download(release, tmp_path,
                            opener=lambda request, timeout=None: Response(body, {}))
    assert path.read_bytes() == body


def test_asset_choice_ignores_another_systems_archive():
    assets = [{'name': 'FX-JPEG-macOS.zip'}, {'name': 'FX-JPEG-Windows-x64.zip'}]
    assert updater.asset_choice(assets, 'windows')['name'] == 'FX-JPEG-Windows-x64.zip'
    assert updater.asset_choice(assets, 'macos')['name'] == 'FX-JPEG-macOS.zip'


def test_asset_choice_prefers_the_native_installer():
    assets = [{'name': 'FX-JPEG-macOS.zip'},
              {'name': 'FX-JPEG-1.2.0-macOS-arm64.dmg'},
              {'name': 'FX-JPEG-1.2.0-Linux-x64.deb'},
              {'name': 'FX-JPEG-1.2.0-Linux-x64.tar.gz'}]
    assert updater.asset_choice(assets, 'macos')['name'].endswith('.dmg')
    assert updater.asset_choice(assets, 'linux')['name'].endswith('.deb')


def test_windows_prefers_the_single_file_installer():
    assets = [{'name': 'FX-JPEG-Windows-x64.zip'}, {'name': 'FX-JPEG-1.3.0-Windows-x64-Setup.exe'},
              {'name': 'FX-JPEG-1.3.0-macOS-arm64.dmg'}]
    assert updater.asset_choice(assets, 'windows')['name'].endswith('-Setup.exe')
    assert updater.asset_choice(assets, 'macos')['name'].endswith('.dmg')


def test_asset_choice_falls_back_to_the_file_type():
    # Old releases used generic names; the suffix is all there is to go on.
    assets = [{'name': 'installer.zip'}]
    assert updater.asset_choice(assets, 'windows')['name'] == 'installer.zip'
    assert updater.asset_choice(assets, 'macos')['name'] == 'installer.zip'
    assert updater.asset_choice([{'name': 'notes.txt'}], 'linux') is None


@pytest.mark.skipif(sys.platform != 'darwin', reason='only macOS lacks a system CA file')
def test_macos_uses_the_bundled_ca_store():
    # A python.org interpreter, and therefore a PyInstaller bundle, has empty
    # default verify paths on macOS; without this every HTTPS request fails.
    ca_file = os.environ.get('SSL_CERT_FILE', '')
    assert ca_file and Path(ca_file).is_file()


def test_install_update_opens_a_native_installer(tmp_path):
    package = tmp_path / 'FX-JPEG-1.2.0-Linux-x64.deb'
    package.write_bytes(b'deb')
    result = updater.install_update(package)
    assert result.kind == 'opened'
    assert result.target == package


def test_install_update_unpacks_a_tarball(tmp_path):
    archive = tmp_path / 'FX-JPEG-1.2.0-Linux-x64.tar.gz'
    with tarfile.open(archive, 'w:gz') as bundle:
        payload = tmp_path / 'FX JPEG' / 'FX JPEG'
        payload.parent.mkdir()
        payload.write_text('binary')
        bundle.add(payload.parent, arcname='FX JPEG')
    result = updater.install_update(archive)
    assert result.kind == 'extracted'
    assert (result.target / 'FX JPEG' / 'FX JPEG').is_file()


def test_macos_install_replaces_the_installed_app(tmp_path, monkeypatch):
    image = tmp_path / 'FX-JPEG-1.2.0-macOS-arm64.dmg'
    image.write_bytes(b'dmg')
    source = tmp_path / 'image' / 'FX JPEG.app' / 'Contents'
    source.mkdir(parents=True)
    (source / 'version.txt').write_text('1.2.0')

    applications = tmp_path / 'Applications'
    installed = applications / 'FX JPEG.app' / 'Contents'
    installed.mkdir(parents=True)
    (installed / 'version.txt').write_text('1.1.0')

    def fake_run(command, **kwargs):
        if command[:2] == ['hdiutil', 'attach']:
            mount = Path(command[command.index('-mountpoint') + 1])
            shutil.copytree(source.parent, mount / 'FX JPEG.app')
        return subprocess.CompletedProcess(command, 0, b'', b'')

    monkeypatch.setattr(updater.subprocess, 'run', fake_run)
    result = updater._install_macos(image, applications)
    assert result.kind == 'installed'
    assert result.target == applications / 'FX JPEG.app'
    assert (installed / 'version.txt').read_text() == '1.2.0'
    assert not (applications / '.FX JPEG.app.old').exists()
    assert not (applications / '.FX JPEG.app.new').exists()


def test_macos_install_falls_back_to_opening_the_image(tmp_path, monkeypatch):
    image = tmp_path / 'FX-JPEG-1.2.0-macOS-arm64.dmg'
    image.write_bytes(b'dmg')

    def broken(*args, **kwargs):
        raise OSError('hdiutil is unavailable')

    monkeypatch.setattr(updater, '_install_macos', broken)
    monkeypatch.setattr(updater.sys, 'platform', 'darwin')
    result = updater.install_update(image)
    assert result.kind == 'opened'
    assert result.target == image


def test_windows_install_runs_the_bundled_setup(tmp_path, monkeypatch):
    archive = tmp_path / 'FX-JPEG-Windows-x64.zip'
    with zipfile.ZipFile(archive, 'w') as bundle:
        bundle.writestr('FX JPEG/setup.bat', '@echo off\n')

    calls = []

    def fake_run(command, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, b'', b'')

    monkeypatch.setattr(updater.sys, 'platform', 'win32')
    monkeypatch.setattr(updater.subprocess, 'run', fake_run)
    result = updater.install_update(archive)
    assert result.kind == 'launched'
    assert result.target.name == 'setup.bat'
    assert '/silent' in ' '.join(calls[0])
    assert 'RunAs' in ' '.join(calls[0])


def test_windows_install_falls_back_when_uac_is_refused(tmp_path, monkeypatch):
    archive = tmp_path / 'FX-JPEG-Windows-x64.zip'
    with zipfile.ZipFile(archive, 'w') as bundle:
        bundle.writestr('FX JPEG/setup.bat', '@echo off\n')

    def refused(command, **kwargs):
        raise subprocess.CalledProcessError(1, command)

    monkeypatch.setattr(updater.sys, 'platform', 'win32')
    monkeypatch.setattr(updater.subprocess, 'run', refused)
    result = updater.install_update(archive)
    assert result.kind == 'extracted'
    assert (result.target / 'FX JPEG' / 'setup.bat').is_file()

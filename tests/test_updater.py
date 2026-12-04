import io
import json
import pytest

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

"""Build on the target OS: python scripts/build.py [--jpegtran PATH] [--mozjpeg PATH] [--cjpegli PATH] [--ssimulacra2 PATH]."""
import argparse
import os
import plistlib
from pathlib import Path
import platform
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from fxjpeg import APP_NAME, APP_VERSION, COPYRIGHT
from fxjpeg.engine import cjpegli_path, jpegtran_path, mozjpeg_path, ssimulacra2_path

parser = argparse.ArgumentParser()
parser.add_argument('--jpegtran', default=jpegtran_path())
parser.add_argument('--mozjpeg', default=mozjpeg_path())
parser.add_argument('--cjpegli', default=cjpegli_path())
parser.add_argument('--ssimulacra2', default=ssimulacra2_path())
parser.add_argument('--strip-only', action='store_true',
                    help='Only remove AppleDouble ._* files from an existing dist/ and exit')
args = parser.parse_args()


def strip_appledouble(root):
    """Remove macOS AppleDouble twins (._photo.jpg) that exFAT copies leave behind."""
    removed = 0
    for path in Path(root).rglob('._*'):
        try:
            if path.is_file():
                path.unlink()
                removed += 1
        except OSError:
            pass
    return removed


if args.strip_only:
    dist = ROOT / 'dist'
    print(f'Removed {strip_appledouble(dist)} AppleDouble files from {dist}')
    sys.exit(0)
if not args.jpegtran or not Path(args.jpegtran).is_file():
    parser.error('Provide a native jpegtran binary with --jpegtran PATH')
if not args.mozjpeg or not Path(args.mozjpeg).is_file():
    parser.error('Provide a native mozjpegtran binary with --mozjpeg PATH')
if not args.cjpegli or not Path(args.cjpegli).is_file():
    parser.error('Provide cjpegli with --cjpegli PATH (see scripts/build_jpegli.sh)')
if not args.ssimulacra2 or not Path(args.ssimulacra2).is_file():
    parser.error('Provide ssimulacra2 with --ssimulacra2 PATH (see scripts/build_jpegli.sh)')
os.chdir(ROOT)
os.environ.setdefault('PYINSTALLER_CONFIG_DIR', str(ROOT / 'build' / 'pyinstaller-cache'))
separator = os.pathsep
command = [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--windowed',
           '--name', APP_NAME, '--add-binary', f'{Path(args.jpegtran).resolve()}{separator}bin',
           '--add-binary', f'{Path(args.mozjpeg).resolve()}{separator}bin',
           '--add-binary', f'{Path(args.cjpegli).resolve()}{separator}bin',
           '--add-binary', f'{Path(args.ssimulacra2).resolve()}{separator}bin',
           '--add-data', f'assets{separator}assets', '--add-data', f'NOTICE.md{separator}.',
           # macOS has no CA file for OpenSSL, so the app carries its own store.
           '--collect-data', 'certifi',
           '--exclude-module', 'PySide6.QtWebEngineCore', '--exclude-module', 'PySide6.QtQml',
           '--exclude-module', 'PySide6.QtQuick', '--exclude-module', 'PySide6.QtOpenGL',
           '--icon', 'assets/icon.icns' if sys.platform == 'darwin' else 'assets/icon.ico', 'main.py']
if sys.platform == 'darwin':
    command[3:3] = ['--osx-bundle-identifier', 'ro.fxstudio.fxjpeg']
subprocess.run(command, check=True)
dist = ROOT / 'dist'
if sys.platform == 'darwin':
    # AppleDouble files left by the exFAT volume make codesign treat them as
    # nested components, so the bundle ships with a broken seal. Strip first.
    strip_appledouble(dist)
    # PyInstaller leaves the version at 0.0.0; Finder and the About panel read these keys.
    info_path = dist / f'{APP_NAME}.app' / 'Contents' / 'Info.plist'
    info = plistlib.loads(info_path.read_bytes())
    info.update({'CFBundleShortVersionString': APP_VERSION, 'CFBundleVersion': APP_VERSION,
                 'NSHumanReadableCopyright': COPYRIGHT})
    info_path.write_bytes(plistlib.dumps(info))
    # Writing the plist on a non-HFS volume creates an AppleDouble twin again,
    # and codesign treats it as a nested component and refuses to sign.
    strip_appledouble(dist)
    # Editing Info.plist invalidates the signature PyInstaller wrote; sign again so
    # the app is not reported as damaged once it carries a quarantine flag.
    subprocess.run(['codesign', '--force', '--deep', '--sign', '-',
                    '--identifier', 'ro.fxstudio.fxjpeg', str(dist / f'{APP_NAME}.app')],
                   check=True)
    subprocess.run(['codesign', '--verify', '--deep', '--strict',
                    str(dist / f'{APP_NAME}.app')], check=True)
if sys.platform.startswith('win'):
    # Ship the installer inside the build so the portable archive is one click.
    setup = ROOT / 'installers' / 'windows' / 'setup.bat'
    if setup.is_file():
        text = re.sub(r'^set "DEFAULT_VERSION=.*"$',
                      f'set "DEFAULT_VERSION={APP_VERSION}"', setup.read_text(encoding='utf-8'),
                      count=1, flags=re.M)
        (dist / APP_NAME / 'setup.bat').write_text(text, encoding='utf-8')
removed = strip_appledouble(dist)
print(f'Built for {sys.platform}/{platform.machine()} in {dist}')
if removed:
    print(f'Removed {removed} AppleDouble files from {dist}')

"""Remove from a finished PyInstaller build what the application never loads."""
import re
import shutil
from pathlib import Path

# Qt plugins for things this app has not got: an on-screen keyboard and PDF images.
PLUGINS = ('qtvirtualkeyboardplugin', 'qpdf')
ASSETS = ('icon-source.png', 'interface.png', 'icon.icns', 'icon.ico')  # only the build needs these
# Libraries those plugins drag in; each goes only if nothing that stays refers to it.
LIBRARIES = ('Pdf', 'Quick', 'Qml', 'QmlMeta', 'QmlModels', 'QmlWorkerScript',
             'VirtualKeyboard', 'VirtualKeyboardQml')
_LIBRARY = re.compile(r'(?:lib)?Qt6?(' + '|'.join(LIBRARIES) + r')(?:\.framework|\.dll|\.so(?:\.\d+)*)?')
_BINARY = (b'\x7fELF', b'MZ', b'\xcf\xfa\xed\xfe', b'\xca\xfe\xba\xbe')


def _remove(path):
    if path.is_symlink() or path.is_file():
        path.unlink(missing_ok=True)
    elif path.is_dir():
        shutil.rmtree(path)


def _unwanted(path):
    if path.name == 'translations' and path.parent.name in ('Qt', 'PySide6'):
        return True  # the app has its own texts and installs no Qt translator
    if path.parent.parent.name == 'plugins':
        return path.name.removeprefix('lib').split('.')[0] in PLUGINS
    return path.parent.name == 'assets' and path.name in ASSETS


def _library(path):
    """The candidate libraries this path is, or is inside of."""
    return {match[1] for match in map(_LIBRARY.fullmatch, path.parts) if match}


def _references(data):
    """Candidate libraries a binary names among its dependencies."""
    return {name for name in LIBRARIES
            if any(needle in data for needle in (f'/Qt{name}\0'.encode(), f'Qt6{name}.dll'.encode(),
                                                 f'libQt6{name}.so'.encode()))}


def prune(root):
    root = Path(root)
    for path in sorted(root.rglob('*')):
        if _unwanted(path):
            _remove(path)
    uses = []  # (libraries the file belongs to, libraries it needs)
    for path in root.rglob('*'):
        if path.is_file() and not path.is_symlink():
            with path.open('rb') as handle:
                if handle.read(4).startswith(_BINARY):
                    uses.append((_library(path.relative_to(root)), _references(path.read_bytes())))
    doomed = set(LIBRARIES)
    while True:
        needed = {name for owner, names in uses if not owner & doomed for name in names} & doomed
        if not needed:
            break
        doomed -= needed
    for path in sorted(root.rglob('*'), key=lambda item: len(item.parts), reverse=True):
        if _library(path.relative_to(root)) & doomed:
            _remove(path)
    for path in root.rglob('*'):  # a link to something removed would break the macOS signature
        if path.is_symlink() and not path.exists():
            path.unlink()
    return sorted(doomed)

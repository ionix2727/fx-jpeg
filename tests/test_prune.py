"""The packaged app drops the parts of Qt it never loads, and only those."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
from prune import prune  # noqa: E402

ELF = b'\x7fELF'


def _file(path, content=ELF):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


def test_unused_parts_go_and_referenced_libraries_stay(tmp_path):
    qt = tmp_path / '_internal' / 'PySide6' / 'Qt'
    gone = [
        _file(qt / 'plugins' / 'platforminputcontexts' / 'libqtvirtualkeyboardplugin.so',
              ELF + b'libQt6Quick.so.6\0'),
        _file(qt / 'plugins' / 'imageformats' / 'libqpdf.so', ELF + b'libQt6Pdf.so.6\0'),
        _file(qt / 'lib' / 'libQt6Pdf.so.6'),
        _file(qt / 'lib' / 'libQt6Quick.so.6', ELF + b'libQt6Qml.so.6\0'),
        _file(qt / 'translations' / 'qtbase_de.qm', b'x'),
        _file(tmp_path / '_internal' / 'assets' / 'interface.png', b'x'),
    ]
    kept = [
        _file(qt / 'plugins' / 'platforms' / 'libqxcb.so', ELF + b'libQt6Gui.so.6\0'),
        _file(qt / 'plugins' / 'platforminputcontexts' / 'libcomposeplatforminputcontextplugin.so'),
        # Something that stays needs Qml, so Qml stays although its other user goes.
        _file(tmp_path / '_internal' / 'PySide6' / 'libpyside6.so', ELF + b'libQt6Qml.so.6\0'),
        _file(qt / 'lib' / 'libQt6Qml.so.6'),
        _file(tmp_path / '_internal' / 'assets' / 'icon.png', b'x'),
    ]
    prune(tmp_path)
    assert [path.name for path in gone if path.exists()] == []
    assert [path.name for path in kept if not path.exists()] == []

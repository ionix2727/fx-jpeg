"""Does this installation work? Run every level once on a tiny generated photo.

Python, Qt and the engines all ship inside the package, so checking that they
actually run says more than looking for named dependencies on the system.
Used by the installers (--self-test), by CI and once at every launch.
"""
import sys
import tempfile
from pathlib import Path


def problems():
    """One line per thing that does not work; an empty list means all is well."""
    found = []
    try:
        from PySide6 import QtWidgets  # noqa: F401 -- loading it proves the Qt libraries are present
        from PIL import Image
        from .engine import Options, process
        with tempfile.TemporaryDirectory() as folder:
            for mode in ('lossless', 'imperceptible', 'visual', 'compact'):
                photo = Path(folder) / f'{mode}.jpg'
                Image.effect_noise((64, 48), 40).convert('RGB').save(photo, quality=98)
                result = process(photo, Options(mode=mode))
                if result.error:
                    found.append(f'{mode}: {result.error}')
    except Exception as error:  # a missing library or an unwritable temp folder
        found.append(f'{type(error).__name__}: {error}')
    return found


def main(arguments):
    """Exit code for --self-test [LOG]: no window, details only when something is wrong."""
    found = problems()
    if not found:
        return 0
    report = '\n'.join(found)
    if arguments:
        Path(arguments[0]).write_text(report + '\n', encoding='utf-8')
    if sys.stderr:  # a windowed Windows build has no streams
        print(report, file=sys.stderr)
    return 1

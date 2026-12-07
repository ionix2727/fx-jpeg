"""Fail the build if a bundled engine needs more than a user's computer has.

python scripts/check_binaries.py BINARY...
A CI runner has every compiler runtime and the newest OS, so "it runs here"
proves nothing; this reads what each binary asks for.
"""
import subprocess
import sys

MACOS_MINIMUM = (13, 0)


def macos_minimum(path):
    lines = subprocess.run(['otool', '-l', path], capture_output=True, text=True, check=True).stdout.split('\n')
    versions = [line.split()[1] for line in lines if line.strip().startswith('minos ')]
    return tuple(int(part) for part in versions[0].split('.'))[:2]


def windows_runtimes(path):
    import pefile  # installed with PyInstaller on Windows
    imports = pefile.PE(path).DIRECTORY_ENTRY_IMPORT
    names = [entry.dll.decode() for entry in imports]
    return [name for name in names if name.lower().startswith(('msvcp', 'vcruntime', 'msvcr'))]


problems = []
for binary in sys.argv[1:]:
    if sys.platform == 'darwin':
        needed = macos_minimum(binary)
        print(f'{binary}: macOS {needed[0]}.{needed[1]}+')
        if needed > MACOS_MINIMUM:
            problems.append(f'{binary} needs macOS {needed[0]}.{needed[1]}')
    elif sys.platform == 'win32':
        runtimes = windows_runtimes(binary)
        print(f'{binary}: Visual C++ runtime imports: {runtimes or "none"}')
        if runtimes:
            problems.append(f'{binary} needs {", ".join(runtimes)}')
if problems:
    sys.exit('; '.join(problems))

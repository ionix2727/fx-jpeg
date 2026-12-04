# FX JPEG — Project Documentation

This project is a desktop application for JPEG optimization and resizing.

## Project Structure

- **fxjpeg/** - Main Python package (PySide6 GUI, JPEG engine, i18n, updater, macOS integration)
- **scripts/** - Build and packaging scripts
- **tests/** - Unit tests (pytest, 51 tests passing)
- **assets/** - Icons, licenses, and third-party components
- **packaging/** - Installer scripts for macOS (DMG), Windows (Inno Setup), Linux (.deb, .tar.gz)
- **.github/workflows/** - CI/CD: tests, lint, build matrix for macOS/Windows/Linux, releases

## Development

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python main.py
python -m pytest -q
python scripts/build.py
```

## Packaging

The `.github/workflows/build.yml` workflow compiles both static engines, runs tests and produces artifacts for macOS Apple Silicon and Windows x64.

## Licensing

See `NOTICE.md` for third-party component licenses (PySide6/LGPL, Pillow/HPND, MozJPEG/BSD, libjpeg-turbo/BSD).

## Contact

FxStudio.ro Team - https://www.fxstudio.ro
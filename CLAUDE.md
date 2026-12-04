# FX JPEG

A desktop application for JPEG optimization and resizing. Processing is local, no account and no upload required.

## Usage

1. Open **FX JPEG** and select a folder or photos. You can drag files/folders into the window.
2. Choose **Lossless** (default), **Visual quality**, or **Small file** mode.
3. Choose **Keep originals** (default) or **Replace originals**.
4. Optionally, enable resizing and indicate the maximum edge in pixels.
5. Press **Optimize photos**. Double-click a result to open it, and an error shows details.

## Development

Requires Python 3.13, macOS 13+ or Windows 10/11 x64, native jpegtran from libjpeg-turbo and native mozjpegtran from MozJPEG 4.1.5.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python main.py
python -m pytest -q
python scripts/build.py
```

## Build

`.github/workflows/build.yml` compiles both static engines, runs tests and produces artifacts for macOS and Windows.

## Verification

51 tests cover pixel/metadata identity, orientation/resize, keeping originals, name collisions, corrupt files, save errors, scanning and UI state.
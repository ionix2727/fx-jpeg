# FX JPEG

![Logo](assets/icon.png width=64)

## FX JPEG - JPEG Optimization & Resizing

A desktop application for JPEG optimization and resizing. Processing is local, no account and no upload required.

## Oneline installation

### macOS
\`\`\`sh
brew install --cask fxjpeg   # Or: python -m pip install -r requirements-dev.txt && python scripts/build.py
\`\`\`

### Windows
\`\`\`sh
# Install dependencies then build
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements-dev.txt
python scripts/build.py --jpegtran bin\jpegtran.exe --mozjpeg bin\mozjpegtran.exe
\`\`\`

### Linux (Ubuntu/Debian)
\`\`\`sh
sudo add-apt-repository ppa:libjpeg-turbo/ppa -y
sudo apt-get update
sudo apt-get install -y cmake build-essential python3-dev
python -m venv .venv && .venv\bin\activate
pip install -r requirements-dev.txt
# Build MozJPEG
cmake -S vendor/mozjpeg-4.1.5 -B vendor/mozjpeg-build -DCMAKE_BUILD_TYPE=Release
cmake --build vendor/mozjpeg-build --config Release --target jpegtran-static --parallel 3
mkdir -p bin && cp vendor/mozjpeg-build/Release/jpegtran-static bin/mozjpegtran
# Install FX JPEG
python -m pip install -e .
\`\`\`

## Usage

1. Open **FX JPEG** and select a folder or photos. You can drag files/folders into the window.
2. Choose **Lossless** (default), **Visual quality**, or **Small file** mode.
3. Choose **Keep originals** (default) or **Replace originals**.
4. Optionally, enable resizing and indicate the maximum edge in pixels.
5. Press **Optimize photos**. Double-click a result to open it, and an error shows details.

Copies are saved in an "FX JPEG — Optimized" subfolder next to each original photo. Existing results are not overwritten; a number is added. Result and backup subfolders are excluded from scanning. Stop after the current photo.

## Quality modes

- **Lossless:** compares original with JPEG standard optimized, JPEG progressive and MozJPEG progressive with scanning. Each variant is decoded and compared to the original via SHA-256 pixel values, color mode, dimensions and metadata. The smallest verified variant is kept. A failing engine does not prevent use of the other valid variants; if all fail, the original remains untouched and an error is reported. No intentional metadata is removed.

- **Visual quality:** progressive recoding that lowers quality as much as fidelity allows: qualities 70, 74, 78, 82, 86, 90 and 95 are tried in ascending order and the first variant whose difference from the decoded original is at least 40 dB PSNR is kept; if none qualify, the variant with the highest fidelity is kept. Subsampling is taken from the original (4:2:0 stays 4:2:0, 4:4:4 stays 4:4:4). Fine differences may exist; this is not guaranteed lossless compression. EXIF, ICC profile and XMP are preserved; other metadata may be omitted. Orientation EXIF is applied. Resizing changes pixels, preserves proportions and does not enlarge small images. Photos are processed sequentially to limit memory.

- **Small file:** same procedure, with the fidelity floor lowered to 33 dB and qualities 52, 58, 65, 72, 80, 88 and 95. Results are much smaller (typically 40–50% for ordinary photos), but differences may be visible at large sizes and on fine gradients. Lossy recoding is kept. Remains an EXIF and ICC profile preserving recoding. Neither mode is a perceptual-quality guarantee.

If you keep originals, the copies occupy additional space. The total shown represents the reduction of the results compared to the originals, not the actual disk space freed.

## Development

Requires Python 3.13, macOS 13+ or Windows 10/11 x64, native jpegtran from libjpeg-turbo and native mozjpegtran from MozJPEG 4.1.5. The bundled package includes both engines.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
# macOS, if jpegtran is not installed:
brew install jpeg-turbo
# Compile MozJPEG per instructions below.
python main.py
python -m pytest -q
python scripts/build.py
```

For MozJPEG, download the official source `https://github.com/mozilla/mozjpeg/archive/refs/tags/v4.1.5.tar.gz`, extract it into `vendor/mozjpeg-4.1.5`, then compile on the target system with CMake and a C compiler:

```sh
cmake -S vendor/mozjpeg-4.1.5 -B vendor/mozjpeg-build -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DENABLE_SHARED=OFF -DENABLE_STATIC=ON -DWITH_SIMD=OFF -DWITH_TURBOJPEG=OFF -DPNG_SUPPORTED=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build vendor/mozjpeg-build --config Release --target jpegtran-static --parallel 3
mkdir -p bin
cp vendor/mozjpeg-build/Release/jpegtran-static bin/mozjpegtran
```

On Windows, the resulting executable is `vendor/mozjpeg-build/Release/jpegtran-static.exe`; copy it as `bin/mozjpegtran.exe`.

On Windows, activate the environment with `.venv\Scripts\activate`, use `python` and put `jpegtran.exe` and `mozjpegtran.exe` in `bin/`, or point them with `python scripts/build.py --jpegtran C:\path\jpegtran.exe --mozjpeg C:\path\mozjpegtran.exe`. The engine can be compiled statically from libjpeg-turbo per the included workflow. It does not depend on Homebrew on the recipient computer if you use the compiled application.

## Packaging

The `.github/workflows/build.yml` workflow, triggered manually or by a `v*` tag, compiles both static engines, runs tests and produces artifacts for macOS Apple Silicon and Windows x64. The macOS local bundle is in `dist/FX JPEG.app`. Applications are not distributed signed or notarized. For public distribution the owner's certificates and target-device testing are required. Windows and Mac Intel are not validated by running on this Mac.

## Verification

Tests cover pixel and metadata identity in lossless mode, orientation/resize, keeping originals, name collisions, corrupt files, save errors, scanning and UI state. Test data is generated in temporary directories; user photos are not processed at test time.
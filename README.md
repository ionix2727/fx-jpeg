# FX JPEG

![Logo](assets/icon.png width=64)

![UI Screenshot](https://www.codebuff.com/api/v1/generate-image/41f9ca08-d7a5-465a-b9d2-ab194ea766c0.jpg width=600)

_Screen capture of the FX JPEG application interface, showing the dark-themed desktop UI with file drop zone, settings panel, and optimization controls._

## English

A desktop application for JPEG optimization and resizing. Processing is local, no account and no upload required.

### Oneline Installation

#### macOS
`brew install --cask fxjpeg`   # Or: `python -m pip install -r requirements-dev.txt && python scripts.build.py`

#### Windows
`python -m venv .venv && .venv\Scripts\activate && pip install -r requirements-dev.txt && python scripts.build.py --jpegtran bin\jpegtran.exe --mozjpeg bin\mozjpegtran.exe`

#### Linux (Ubuntu/Debian)
`sudo add-apt-repository ppa:libjpeg-turbo/ppa -y && sudo apt-get update && sudo apt-get install -y cmake build-essential python3-dev && python -m venv .venv && .venv\bin\activate && pip install -r requirements-dev.txt && cmake -S vendor/mozjpeg-4.1.5 -B vendor/mozjpeg-build -DCMAKE_BUILD_TYPE=Release && cmake --build vendor/mozjpeg-build --config Release --target jpegtran-static --parallel 3 && mkdir -p bin && cp vendor/mozjpeg-build/Release/jpegtran-static bin/mozjpegtran && python -m pip install -e .`

### Quality Modes

- **Lossless** (default): Compares original with JPEG Standard optimized, JPEG Progressive and MozJPEG Progressive. Each variant is decoded and compared via SHA-256 pixel values, color mode, dimensions and metadata. The smallest verified variant is kept. No intentional metadata is removed.

- **Visual quality**: Progressive recoding that lowers quality as much as fidelity allows: qualities 70, 74, 78, 82, 86, 90 and 95 are tried in ascending order and the first variant whose difference from the decoded original is at least 40 dB PSNR is kept; if none qualify, the variant with the highest fidelity is kept. Subsampling is taken from the original (4:2:0 stays 4:2:0, 4:4:4 stays 4:4:4). Fine differences may exist; this is not guaranteed lossless compression. EXIF, ICC profile and XMP are preserved; other metadata may be omitted. Orientation EXIF is applied. Resizing changes pixels, preserves proportions and does not enlarge small images. Photos are processed sequentially to limit memory.

- **Small file**: Same procedure, with the fidelity floor lowered to 33 dB and qualities 52, 58, 65, 72, 80, 88 and 95. Results are much smaller (typically 40–50% for ordinary photos), but differences may be visible at large sizes and on fine gradients. Lossy recoding is kept. Remains an EXIF and ICC profile preserving recoding. Neither mode is a perceptual-quality guarantee.

If you keep originals, the copies occupy additional space. The total shown represents the reduction of the results compared to the originals, not the actual disk space freed.

### Development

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

On Windows, activate the environment with `.venv\Scripts\activate`, use `python` and put `jpegtran.exe` and `mozjpegtran.exe` in `bin/`, or point them with `python scripts.build.py --jpegtran C:\path\jpegtran.exe --mozjpeg C:\path\mozjpegtran.exe`. The engine can be compiled statically from libjpeg-turbo per the included workflow. It does not depend on Homebrew on the recipient computer if you use the compiled application.

### Packaging

The `.github/workflows/build.yml` workflow, triggered manually or by a `v*` tag, compiles both static engines, runs tests and produces artifacts for macOS Apple Silicon and Windows x64. The macOS local bundle is in `dist/FX JPEG.app`. Applications are not distributed signed or notarized. For public distribution the owner's certificates and target-device testing are required.

### Verification

Tests cover pixel and metadata identity in lossless mode, orientation/resize, keeping originals, name collisions, corrupt files, save errors, scanning and UI state. Test data is generated in temporary directories; user photos are not processed at test time.

## Română

Aplicație desktop pentru optimizarea și redimensionarea fotografiilor JPEG. Procesarea este locală, fără cont și fără upload.

### Instalare pe linie de comandă

#### macOS
`brew install --cask fxjpeg`   # Or: `python -m pip install -r requirements-dev.txt && python scripts.build.py`

#### Windows
`python -m venv .venv && .venv\Scripts\activate && pip install -r requirements-dev.txt && python scripts.build.py --jpegtran bin\jpegtran.exe --mozjpeg bin\mozjpegtran.exe`

#### Linux (Ubuntu/Debian)
`sudo add-apt-repository ppa:libjpeg-turbo/ppa -y && sudo apt-get update && sudo apt-get install -y cmake build-essential python3-dev && python -m venv .venv && .venv\bin\activate && pip install -r requirements-dev.txt && cmake -S vendor/mozjpeg-4.1.5 -B vendor/mozjpeg-build -DCMAKE_BUILD_TYPE=Release && cmake --build vendor/mozjpeg-build --config Release --target jpegtran-static --parallel 3 && mkdir -p bin && cp vendor/mozjpeg-build/Release/jpegtran-static bin/mozjpegtran && python -m pip install -e .`

### Moduri de calitate

- **Fără pierderi** (implicit): Compară originalul cu JPEG Standard optimizat, JPEG Progressive și MozJPEG Progressive. Fiecare variantă este decodată și comparată prin amprenta SHA-256 a pixelilor, modul de culoare, dimensiunile și metadate. Se ține cea mică variantă verificată. Nicio metadată intencională nu este eliminate.

- **Calitate vizuală**: Recodare progresivă care coboară calitatea cât permite fidelitatea: se încearcă, în ordine crescătoare, calitățile 70, 74, 78, 82, 86, 90 și 95 și se păstrează prima variantă diferența față de originalul decodat este la PSNR de cel puțin 40 dB; dacă niciuna nu atinge pragul, se păstrează varianta cu fidelitate cea mare. Subsunarea culorii este preluată din original (4:2:0 rămâne 4:2:0, 4:4:4 rămâne 4:4:4). Poate exista diferențe fine; nu reprezintă compresie matematic fără pierderi. Păstrează EXIF, profilul ICC și XMP; alte metadate pot fi omise. Orientarea EXIF este aplicată. Redimensionarea schimbă pixelii, păstrează proporțiile și nu mărește imaginile mici. Fotografiile sunt procesate secvențial pentru a limita memoria.

- **Fișier mic**: Aceleași proceduri, cu pragul de fidelitate coborât la 33 dB și calitățile 52, 58, 65, 72, 80, 88 și 95. Rezultatele sunt mult mai mici (de obicei 40–50% la fotografii obișnuite), dar diferențele se pot observa la mărire și pe degradeuri fine. Rămâne o recodare cu pierderi. Păstrează EXIF și profilul ICC. Niciuna dintre moduri nu este o garanție de calitate percepțională.

Dacă păstrezi originalele, copiile ocupă spațiu suplimentar. Totalul afișat reprezintă reducerea dimensiunii rezultatelor față de originale, nu spațiul efectiv eliberat pe disc.

### Dezvoltare

Necesită Python 3.13, macOS 13+ sau Windows 10/11 x64, jpegtran nativ din libjpeg-turbo și mozjpegtran nativ din MozJPEG 4.1.5. Pachetul compilat include ambele motoare.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
# macOS, dacă jpegtran nu este instalat:
brew install jpeg-turbo
# Compilează și MozJPEG conform instrucțiunilor de mai jos.
python main.py
python -m pytest -q
python scripts/build.py
```

Pentru MozJPEG, descarcă sursa oficială `https://github.com/mozilla/mozjpeg/archive/refs/tags/v4.1.5.tar.gz`, extrage-o în `vendor/mozjpeg-4.1.5`, poi compilează pe sistemul țintă cu CMake și un compilator C:

```sh
cmake -S vendor/mozjpeg-4.1.5 -B vendor/mozjpeg-build -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DENABLE_SHARED=OFF -DENABLE_STATIC=ON -DWITH_SIMD=OFF -DWITH_TURBOJPEG=OFF -DPNG_SUPPORTED=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build vendor/mozjpeg-build --config Release --target jpegtran-static --parallel 3
mkdir -p bin
cp vendor/mozjpeg-build/Release/jpegtran-static bin/mozjpegtran
```

Pe Windows, executabilul rezultat este `vendor/mozjpeg-build/Release/jpegtran-static.exe`; copiază-l ca `bin/mozjpegtran.exe`.

Pe Windows, activează mediul cu `.venv\Scripts\activate`, folosește `python` și pune `jpegtran.exe` și `mozjpegtran.exe` în `bin/`, sau indică-le prin `python scripts.build.py --jpegtran C:\cale\jpegtran.exe --mozjpeg C:\cale\mozjpegtran.exe`. Motorul poate fi compilat static din libjpeg-turbo conform workflow-ului inclus. Nu depinde de Homebrew pe calculatorul destinatar dacă folosești aplicația compilată.

### Pachete

Workflow-ul `.github/workflows/build.yml`, pornit manual sau printr-un tag `v*`, compilează ambele motoare statice, rulează testele și produce artefacte pentru macOS Apple Silicon și Windows x64. Aplicația locală macOS este în `dist/FX JPEG.app`. Aplicațiile nu sunt distribuite semnate sau notarizate. Pentru distribuție publică sunt necesare certificatul proprietarului și testarea pe calculatoarele țintă. Windows și Mac Intel nu sunt validate prin rulare pe acest Mac.

### Verificări

Testele acoperă identitatea pixelilor și metadatelor în modul lossless, orientarea/resize, păstrarea originalelor, coliziuni de nume, fișiere corupte, eșec la salvare, scanare și starea interfeței. Datele de probă sunt generate în directeare temporare; fotografiile utilizatorului nu sunt procesate la testare.
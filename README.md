# FX JPEG

![Logo](assets/icon.png)

## Interface

![Screenshot](assets/interface.png)

## English

A desktop application for JPEG optimization and resizing. Processing is local, no account and no upload required.

### Installation

Download the installer for your system from the
[latest release](https://github.com/ionix2727/fx-jpeg/releases/latest):

| System | File | Install |
| --- | --- | --- |
| macOS (Apple Silicon) | `FX-JPEG-<version>-macOS-arm64.dmg` | Open the disk image, drag **FX JPEG** to Applications, then right-click → **Open** on first launch. |
| Windows 10/11 x64 | `FX-JPEG-Windows-x64.zip` | Extract it, right-click `setup.bat` → **Run as administrator**. |
| Linux x64, Debian/Ubuntu | `FX-JPEG-<version>-Linux-x64.deb` | `sudo apt install ./FX-JPEG-<version>-Linux-x64.deb` |
| Linux x64, no root | `FX-JPEG-<version>-Linux-x64.tar.gz` | Extract it and run `FX JPEG/FX JPEG`. |

The application can update itself: **Help → Check for updates** downloads the package for
your system, checks it against the `SHA256SUMS` file attached to the release (a truncated or
tampered download is deleted instead of opened) and installs it — it replaces
`/Applications/FX JPEG.app` on macOS, runs the bundled installer on Windows, and opens the
package on Linux. You can run the same check by hand with `sha256sum -c SHA256SUMS` (Linux)
or `shasum -a 256 -c SHA256SUMS` (macOS).
The packages are not notarised by Apple or signed with a Windows certificate, so the first
launch needs the right-click → Open step on macOS and a SmartScreen confirmation on Windows.

#### Build from source
```sh
python -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python scripts/build.py
```

### Quality Modes

- **Lossless** (default): Compares the original with JPEG Standard optimized, JPEG Progressive and MozJPEG Progressive. Each variant is decoded and compared by SHA-256 of the pixels, colour mode, dimensions and metadata. The smallest verified variant is kept. No intended metadata is removed.

- **Visual quality**: Progressive recoding that lowers quality as much as fidelity allows: qualities 70, 74, 78, 82, 86, 90 and 95 are tried in ascending order and the first variant whose difference from the decoded original is at least 40 dB PSNR is kept; if none qualify, the variant with the highest fidelity is kept. Subsampling is taken from the original (4:2:0 stays 4:2:0, 4:4:4 stays 4:4:4). Fine differences may exist; this is not guaranteed lossless compression. EXIF, ICC profile and XMP are preserved; other metadata may be omitted. Orientation EXIF is applied. Resizing changes pixels, preserves proportions and does not enlarge small images. Photos are processed sequentially to limit memory.

- **Small file**: Same procedure, with the fidelity floor lowered to 33 dB and qualities 52, 58, 65, 72, 80, 88 and 95. Results are much smaller (typically 40–50% for ordinary photos), but differences may be visible at large sizes and on fine gradients. Lossy recoding is kept. Remains an EXIF and ICC profile preserving recoding. Neither mode is a perceptual-quality guarantee.

If you keep originals, the copies occupy additional space. The total shown represents the reduction of the results compared to the originals, not the actual disk space freed.

### Development

Requires Python 3.13, macOS 13+, Windows 10/11 x64 or Linux x64, native jpegtran from libjpeg-turbo and native mozjpegtran from MozJPEG 4.1.5. The bundled package includes both engines.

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
cp vendor/mozjpeg-build/jpegtran-static bin/mozjpegtran
```

On Windows, the resulting executable is `vendor/mozjpeg-build/Release/jpegtran-static.exe`; copy it as `bin/mozjpegtran.exe`.

On Windows, activate the environment with `.venv\Scripts\activate`, use `python` and put `jpegtran.exe` and `mozjpegtran.exe` in `bin/`, or point them with `python scripts/build.py --jpegtran C:\path\jpegtran.exe --mozjpeg C:\path\mozjpegtran.exe`. The engine can be compiled statically from libjpeg-turbo per the included workflow. It does not depend on Homebrew on the recipient computer if you use the compiled application.

### Packaging

The `.github/workflows/build.yml` workflow, triggered manually or by a `v*` tag, compiles both static engines, runs the tests and produces the DMG, the Windows archive and the Linux `.deb`/`.tar.gz`. On a `v*` tag it also attaches those files to the GitHub release, which is what the in-app updater downloads. The macOS local bundle is in `dist/FX JPEG.app`. The macOS app is ad-hoc signed (not notarised) and the Windows installer is not code-signed, so both platforms show a first-launch warning.

### Verification

Tests cover pixel and metadata identity in lossless mode, orientation/resize, keeping originals, name collisions, corrupt files, save errors, scanning and UI state. Test data is generated in temporary directories; user photos are not processed at test time.

### License

MIT — see [LICENSE](LICENSE). The bundled third-party components keep their own
licenses (PySide6/Qt under LGPLv3, dynamically linked, Pillow under HPND,
libjpeg-turbo and MozJPEG under the IJG/BSD-3-Clause/zlib terms); see
[NOTICE.md](NOTICE.md).

## Română

Aplicație desktop pentru optimizarea și redimensionarea fotografiilor JPEG. Procesarea este locală, fără cont și fără upload.

### Instalare

Descarcă instalatorul potrivit sistemului tău din
[ultima versiune](https://github.com/ionix2727/fx-jpeg/releases/latest):

| Sistem | Fișier | Instalare |
| --- | --- | --- |
| macOS (Apple Silicon) | `FX-JPEG-<versiune>-macOS-arm64.dmg` | Deschide imaginea de disc, trage **FX JPEG** în Applications, apoi clic dreapta → **Open** la prima lansare. |
| Windows 10/11 x64 | `FX-JPEG-Windows-x64.zip` | Extrage arhiva, clic dreapta pe `setup.bat` → **Run as administrator**. |
| Linux x64, Debian/Ubuntu | `FX-JPEG-<versiune>-Linux-x64.deb` | `sudo apt install ./FX-JPEG-<versiune>-Linux-x64.deb` |
| Linux x64, fără root | `FX-JPEG-<versiune>-Linux-x64.tar.gz` | Extrage arhiva și rulează `FX JPEG/FX JPEG`. |

Aplicația se poate actualiza singură: **Help → Check for updates** descarcă pachetul pentru
sistemul tău, îl verifică față de fișierul `SHA256SUMS` atașat versiunii (o descărcare
trunchiată sau modificată este ștearsă în loc să fie deschisă) și îl instalează — înlocuiește
`/Applications/FX JPEG.app` pe macOS, rulează instalatorul inclus pe Windows și deschide
pachetul pe Linux. Poți face aceeași verificare manual cu `sha256sum -c SHA256SUMS` (Linux)
sau `shasum -a 256 -c SHA256SUMS` (macOS).
Pachetele nu sunt notarizate de Apple și nu au certificat Windows, așa că prima lansare cere
clic dreapta → Open pe macOS și confirmarea SmartScreen pe Windows.

#### Compilare din surse
```sh
python -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python scripts/build.py
```

### Moduri de calitate

- **Fără pierderi** (implicit): Compară originalul cu JPEG Standard optimizat, JPEG Progressive și MozJPEG Progressive. Fiecare variantă este decodată și comparată prin amprenta SHA-256 a pixelilor, modul de culoare, dimensiunile și metadate. Se păstrează cea mai mică variantă verificată. Nicio metadată intencională nu este eliminată.

- **Calitate vizuală**: Recodare progresivă care coboară calitatea cât permite fidelitatea: se încearcă, în ordine crescătoare, calitățile 70, 74, 78, 82, 86, 90 și 95 și se păstrează prima variantă a cărei diferență față de originalul decodat are un PSNR de cel puțin 40 dB; dacă niciuna nu atinge pragul, se păstrează varianta cu fidelitatea cea mai mare. Subeșantionarea culorii este preluată din original (4:2:0 rămâne 4:2:0, 4:4:4 rămâne 4:4:4). Pot exista diferențe fine; nu reprezintă compresie matematic fără pierderi. Păstrează EXIF, profilul ICC și XMP; alte metadate pot fi omise. Orientarea EXIF este aplicată. Redimensionarea schimbă pixelii, păstrează proporțiile și nu mărește imaginile mici. Fotografiile sunt procesate secvențial pentru a limita memoria.

- **Fișier mic**: Aceleași proceduri, cu pragul de fidelitate coborât la 33 dB și calitățile 52, 58, 65, 72, 80, 88 și 95. Rezultatele sunt mult mai mici (de obicei 40–50% la fotografii obișnuite), dar diferențele se pot observa la mărire și pe degradeuri fine. Rămâne o recodare cu pierderi. Păstrează EXIF și profilul ICC. Niciuna dintre moduri nu este o garanție de calitate percepțională.

Dacă păstrezi originalele, copiile ocupă spațiu suplimentar. Totalul afișat reprezintă reducerea dimensiunii rezultatelor față de originale, nu spațiul efectiv eliberat pe disc.

### Dezvoltare

Necesită Python 3.13, macOS 13+, Windows 10/11 x64 sau Linux x64, jpegtran nativ din libjpeg-turbo și mozjpegtran nativ din MozJPEG 4.1.5. Pachetul compilat include ambele motoare.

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

Pentru MozJPEG, descarcă sursa oficială `https://github.com/mozilla/mozjpeg/archive/refs/tags/v4.1.5.tar.gz`, extrage-o în `vendor/mozjpeg-4.1.5`, apoi compilează pe sistemul țintă cu CMake și un compilator C:

```sh
cmake -S vendor/mozjpeg-4.1.5 -B vendor/mozjpeg-build -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DENABLE_SHARED=OFF -DENABLE_STATIC=ON -DWITH_SIMD=OFF -DWITH_TURBOJPEG=OFF -DPNG_SUPPORTED=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build vendor/mozjpeg-build --config Release --target jpegtran-static --parallel 3
mkdir -p bin
cp vendor/mozjpeg-build/jpegtran-static bin/mozjpegtran
```

Pe Windows, executabilul rezultat este `vendor/mozjpeg-build/Release/jpegtran-static.exe`; copiază-l ca `bin/mozjpegtran.exe`.

Pe Windows, activează mediul cu `.venv\Scripts\activate`, folosește `python` și pune `jpegtran.exe` și `mozjpegtran.exe` în `bin/`, sau indică-le prin `python scripts/build.py --jpegtran C:\path\jpegtran.exe --mozjpeg C:\path\mozjpegtran.exe`. Motorul poate fi compilat static din libjpeg-turbo conform workflow-ului inclus. Nu depinde de Homebrew pe calculatorul destinatar dacă folosești aplicația compilată.

### Pachete

Workflow-ul `.github/workflows/build.yml`, pornit manual sau printr-un tag `v*`, compilează ambele motoare statice, rulează testele și produce DMG-ul, arhiva Windows și pachetele Linux `.deb`/`.tar.gz`. La un tag `v*` le atașează și versiunii GitHub, de unde le descarcă updater-ul din aplicație. Aplicația locală macOS este în `dist/FX JPEG.app`. Aplicația macOS este semnată ad-hoc (nu notarizată), iar instalatorul Windows nu are certificat de semnare, așa că ambele afișează un avertisment la prima lansare.

### Verificări

Testele acoperă identitatea pixelilor și metadatelor în modul lossless, orientarea/resize, păstrarea originalelor, coliziuni de nume, fișiere corupte, eșec la salvare, scanare și starea interfeței. Datele de probă sunt generate în directoare temporare; fotografiile utilizatorului nu sunt procesate la testare.

### Licență

MIT — vezi [LICENSE](LICENSE). Componentele terțe incluse păstrează propriile
licențe (PySide6/Qt sub LGPLv3, legat dinamic, Pillow sub HPND, libjpeg-turbo și
MozJPEG conform termenilor IJG/BSD-3-Clause/zlib); vezi [NOTICE.md](NOTICE.md).

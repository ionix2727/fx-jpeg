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
| macOS (Apple Silicon) | `FX-JPEG-<version>-macOS-arm64.dmg` | Open the disk image and drag **FX JPEG** to Applications. If macOS blocks the first launch: **System Settings → Privacy & Security → Open Anyway**. |
| Windows 10/11 x64 | `FX-JPEG-<version>-Windows-x64-Setup.exe` | Double-click it and allow the installation. |
| Linux x64, Debian/Ubuntu | `FX-JPEG-<version>-Linux-x64.deb` | `sudo apt install ./FX-JPEG-<version>-Linux-x64.deb` |
| Linux x64, no root | `FX-JPEG-<version>-Linux-x64.tar.gz` | Extract it and run `FX JPEG/FX JPEG`. |

The application can update itself: **Help → Check for updates** downloads the package for
your system, checks it against the `SHA256SUMS` file attached to the release (a truncated or
tampered download is deleted instead of opened) and installs it — it replaces
`/Applications/FX JPEG.app` on macOS, opens the installer on Windows, and opens the
package on Linux. You can run the same check by hand with `sha256sum -c SHA256SUMS` (Linux)
or `shasum -a 256 -c SHA256SUMS` (macOS).
The packages are not notarised by Apple or signed with a Windows certificate, so the first
launch needs **Open Anyway** on macOS and **More info → Run anyway** (SmartScreen) on Windows.

#### Build from source
```sh
python -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python scripts/build.py
```

### Quality Modes

Four levels, left to right on the slider. Every result is a `.jpg`, and it is never larger than the original unless you ask for resizing.

- **Lossless**: MozJPEG rewrites the file without touching the pixels; the result is verified by SHA-256 of the pixels, colour mode, dimensions and metadata. The gain is small (often a few percent, nothing for files already optimized). The output is progressive, and **some TVs cannot open large progressive files**.
- **Perfect**: each photo is encoded with jpegli and measured with SSIMULACRA2, and the smallest result that still scores 85 or more is kept. On the metric's own scale, 85 means indistinguishable from the original when flipping between them at 100%. It is the slowest level and needs up to a few gigabytes of memory; the number of photos measured at once follows the installed RAM. A photo too large to measure on the computer is encoded at a conservative fixed setting instead.
- **Balanced** (default): jpegli at distance 1.5, one pass.
- **Good**: jpegli at distance 2.5, one pass. Differences show when zoomed in.

The three lossy levels write baseline (sequential) 4:2:0 JPEG, which TVs and older viewers expect. They apply the EXIF orientation, convert CMYK to sRGB, and write back EXIF, the ICC profile, XMP and the IPTC block (credits, captions). Other metadata, including embedded thumbnails and comments, is dropped. Resizing preserves proportions and never enlarges. Several photos are processed at once.

Measured on two sets of 20 exported photos (11 and 17 megapixels): Perfect saved 56–61%, Balanced 69–85%, Good 76–89%. These are examples, not a promise for every photo, and no level has been verified on every television.

If you keep originals, the copies occupy additional space. The total shown represents the reduction of the results compared to the originals, not the actual disk space freed.

**Replace originals** deletes the originals for good once the batch finishes; if you stop a batch, they stay in `FX JPEG — Originale` and **Undo** brings them back. **Keep originals** never touches them. Photos replaced during the current session are not compressed a second time. If something fails, **Help → Open error log** shows a small local file with the details. It is never sent anywhere; it contains file and folder names, so check it before sharing.

### Development

Requires Python 3.13, macOS 13+, Windows 10/11 x64 or Linux x64, native mozjpegtran from MozJPEG 4.1.5, and cjpegli and ssimulacra2 from jpegli. The bundled package includes all of them.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
# Compile MozJPEG and jpegli per the instructions below.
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

For jpegli (`cjpegli` and `ssimulacra2`), run the script that fetches the pinned commit and builds both statically into `bin/` (needs git, CMake and a C++ compiler; on Windows run it from Git Bash):

```sh
bash scripts/build_jpegli.sh
```

On Windows, activate the environment with `.venv\Scripts\activate`, use `python` and put the engines in `bin/`, or point them with `python scripts/build.py --mozjpeg C:\path\mozjpegtran.exe --cjpegli C:\path\cjpegli.exe --ssimulacra2 C:\path\ssimulacra2.exe`. It does not depend on Homebrew on the recipient computer if you use the compiled application.

### Packaging

The `.github/workflows/build.yml` workflow, triggered manually or by a `v*` tag, compiles the static engines, runs the tests and produces the DMG, the Windows archive and the Linux `.deb`/`.tar.gz`. On a `v*` tag it also attaches those files to the GitHub release, which is what the in-app updater downloads. The macOS local bundle is in `dist/FX JPEG.app`. The macOS app is ad-hoc signed (not notarised) and the Windows installer is not code-signed, so both platforms show a first-launch warning.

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
| macOS (Apple Silicon) | `FX-JPEG-<versiune>-macOS-arm64.dmg` | Deschide imaginea de disc și trage **FX JPEG** în Applications. Dacă macOS blochează prima lansare: **System Settings → Privacy & Security → Open Anyway**. |
| Windows 10/11 x64 | `FX-JPEG-<versiune>-Windows-x64-Setup.exe` | Dublu clic și permite instalarea. |
| Linux x64, Debian/Ubuntu | `FX-JPEG-<versiune>-Linux-x64.deb` | `sudo apt install ./FX-JPEG-<versiune>-Linux-x64.deb` |
| Linux x64, fără root | `FX-JPEG-<versiune>-Linux-x64.tar.gz` | Extrage arhiva și rulează `FX JPEG/FX JPEG`. |

Aplicația se poate actualiza singură: **Help → Check for updates** descarcă pachetul pentru
sistemul tău, îl verifică față de fișierul `SHA256SUMS` atașat versiunii (o descărcare
trunchiată sau modificată este ștearsă în loc să fie deschisă) și îl instalează — înlocuiește
`/Applications/FX JPEG.app` pe macOS, deschide instalatorul pe Windows și deschide
pachetul pe Linux. Poți face aceeași verificare manual cu `sha256sum -c SHA256SUMS` (Linux)
sau `shasum -a 256 -c SHA256SUMS` (macOS).
Pachetele nu sunt notarizate de Apple și nu au certificat Windows, așa că prima lansare cere
**Open Anyway** pe macOS și **More info → Run anyway** (SmartScreen) pe Windows.

#### Compilare din surse
```sh
python -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python scripts/build.py
```

### Moduri de calitate

Patru trepte, de la stânga la dreapta pe cursor. Fiecare rezultat este un `.jpg` și nu e niciodată mai mare decât originalul, în afară de cazul în care ceri redimensionare.

- **Lossless**: MozJPEG rescrie fișierul fără să atingă pixelii; rezultatul e verificat prin SHA-256 al pixelilor, modul de culoare, dimensiuni și metadate. Câștigul e mic (de obicei câteva procente, nimic la fișierele deja optimizate). Ieșirea este progresivă, iar **unele televizoare nu deschid fișiere progresive mari**.
- **Perfect**: fiecare fotografie e codată cu jpegli și măsurată cu SSIMULACRA2, iar cel mai mic rezultat cu scor de cel puțin 85 e păstrat. Pe scara metricii, 85 înseamnă că nu deosebești rezultatul de original nici comutând între ele la 100%. E treapta cea mai lentă și cere până la câțiva gigaocteți de memorie; numărul fotografiilor măsurate simultan depinde de RAM. O fotografie prea mare pentru a fi măsurată pe calculator se codează la o setare fixă, prudentă.
- **Echilibrat** (implicit): jpegli la distanța 1.5, o singură codare.
- **Bun**: jpegli la distanța 2.5, o singură codare. Diferențele se văd la mărire.

Cele trei trepte cu pierderi scriu JPEG baseline (secvențial) 4:2:0, formatul așteptat de televizoare și vizualizatoare mai vechi. Aplică orientarea EXIF, convertesc CMYK în sRGB și rescriu EXIF, profilul ICC, XMP și blocul IPTC (autor, legendă). Alte metadate, inclusiv miniaturile încorporate și comentariile, se pierd. Redimensionarea păstrează proporțiile și nu mărește. Mai multe fotografii sunt procesate simultan.

Măsurat pe două seturi de câte 20 de fotografii exportate (11 și 17 megapixeli): Perfect a economisit 56–61%, Echilibrat 69–85%, Bun 76–89%. Sunt exemple, nu o promisiune pentru orice fotografie, și nicio treaptă n-a fost verificată pe orice televizor.

Dacă păstrezi originalele, copiile ocupă spațiu suplimentar. Totalul afișat reprezintă reducerea dimensiunii rezultatelor față de originale, nu spațiul efectiv eliberat pe disc.

**Înlocuiește originalele** le șterge definitiv după ce lotul se termină; dacă oprești lotul, ele rămân în `FX JPEG — Originale` și **Anulează** le readuce. **Păstrează originalele** nu le atinge. Pozele înlocuite în sesiunea curentă nu sunt comprimate a doua oară. Dacă ceva eșuează, **Ajutor → Deschide jurnalul de erori** arată un mic fișier local cu detaliile. Nu e trimis nicăieri; conține nume de fișiere și foldere, deci verifică-l înainte să-l dai cuiva.

### Dezvoltare

Necesită Python 3.13, macOS 13+, Windows 10/11 x64 sau Linux x64, mozjpegtran nativ din MozJPEG 4.1.5, plus cjpegli și ssimulacra2 din jpegli. Pachetul compilat le include pe toate.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
# Compilează MozJPEG și jpegli conform instrucțiunilor de mai jos.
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

Pentru jpegli (`cjpegli` și `ssimulacra2`), rulează scriptul care descarcă commit-ul fixat și le compilează static în `bin/` (cere git, CMake și un compilator C++; pe Windows rulează-l din Git Bash):

```sh
bash scripts/build_jpegli.sh
```

Pe Windows, activează mediul cu `.venv\Scripts\activate`, folosește `python` și pune motoarele în `bin/`, sau indică-le prin `python scripts/build.py --mozjpeg C:\path\mozjpegtran.exe --cjpegli C:\path\cjpegli.exe --ssimulacra2 C:\path\ssimulacra2.exe`. Nu depinde de Homebrew pe calculatorul destinatar dacă folosești aplicația compilată.

### Pachete

Workflow-ul `.github/workflows/build.yml`, pornit manual sau printr-un tag `v*`, compilează motoarele statice, rulează testele și produce DMG-ul, arhiva Windows și pachetele Linux `.deb`/`.tar.gz`. La un tag `v*` le atașează și versiunii GitHub, de unde le descarcă updater-ul din aplicație. Aplicația locală macOS este în `dist/FX JPEG.app`. Aplicația macOS este semnată ad-hoc (nu notarizată), iar instalatorul Windows nu are certificat de semnare, așa că ambele afișează un avertisment la prima lansare.

### Verificări

Testele acoperă identitatea pixelilor și metadatelor în modul lossless, orientarea/resize, păstrarea originalelor, coliziuni de nume, fișiere corupte, eșec la salvare, scanare și starea interfeței. Datele de probă sunt generate în directoare temporare; fotografiile utilizatorului nu sunt procesate la testare.

### Licență

MIT — vezi [LICENSE](LICENSE). Componentele terțe incluse păstrează propriile
licențe (PySide6/Qt sub LGPLv3, legat dinamic, Pillow sub HPND, libjpeg-turbo și
MozJPEG conform termenilor IJG/BSD-3-Clause/zlib); vezi [NOTICE.md](NOTICE.md).

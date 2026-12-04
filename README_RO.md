# FX JPEG

![Logo](assets/icon.png width=64)

## FX JPEG - Optimizare și Redimensionare JPEG

Aplicație desktop pentru optimizarea și redimensionarea fotografiilor JPEG. Procesarea este locală, fără cont și fără upload.

## Instalare pe linie de comandă

### macOS
`brew install --cask fxjpeg`   # Or: `python -m pip install -r requirements-dev.txt && python scripts.build.py`

### Windows
`python -m venv .venv && .venv\Scripts\activate && pip install -r requirements-dev.txt && python scripts.build.py --jpegtran bin\jpegtran.exe --mozjpeg bin\mozjpegtran.exe`

### Linux (Ubuntu/Debian)
`sudo add-apt-repository ppa:libjpeg-turbo/ppa -y && sudo apt-get update && sudo apt-get install -y cmake build-essential python3-dev && python -m venv .venv && .venv\bin\activate && pip install -r requirements-dev.txt && cmake -S vendor/mozjpeg-4.1.5 -B vendor/mozjpeg-build -DCMAKE_BUILD_TYPE=Release && cmake --build vendor/mozjpeg-build --config Release --target jpegtran-static --parallel 3 && mkdir -p bin && cp vendor/mozjpeg-build/Release/jpegtran-static bin/mozjpegtran && python -m pip install -e .`

## Utilizare

1. Deschide **FX JPEG** și alege un folder sau fotografii. Poți trage fișiere/foldere în fereastră.
2. Alege **Fără pierderi** (implicit), **Calitate vizuală** sau **Fișier mic**.
3. Alege **Păstrează originalele** (implicit) sau **Înlocuiește originalele**.
4. Opțional, activează redimensionarea și indică latura maximă în pixeli.
5. Apasă **Optimizează fotografiile**. Dublu clic pe un rezultat îl deschide, iar pe o eroare afișează detaliile.

Copiile se salvează într-un subfolder „FX JPEG — Optimizate” lângă fiecare fotografie. Rezultatele existente nu sunt suprascrise; se adaugă un număr. Subfolderele de rezultate și cele de siguranță sunt excluse din scanare. Oprirea se face după fotografia curentă.

## Moduri de calitate

- **Fără pierderi:** compară originalul cu JPEG standard optimizat, JPEG progresiv și MozJPEG progresiv cu optimizarea scanărilor. Fiecare variantă este decodată și comparată cu originalul prin amprenta SHA-256 a pixelilor, modul de culoare, dimensiuni și metadate. Se păstrează cea mică variantă verificată. Un motor care eșuează nu împiedică folosirea celorlalte variante valide; dacă toate eșuează, originalul rămâne neatins și este raportată eroarea. Câștigul poate fi mic sau zero pentru JPEG-uri deja optimizate.

- **Calitate vizuală:** recodare progresivă care coboară calitatea cât permite fidelitatea: se încearcă, în ordine crescătoare, calitățile 70, 74, 78, 82, 86, 90 și 95 și se păstrează prima variantă (cea mică) a căreia diferența față de originalul decodat rămâne la PSNR de cel puțin 40 dB; dacă niciuna nu atinge pragul, se păstrează varianta cu fidelitate cea mare. Subsunarea culorii este preluată din original (4:2:0 rămâne 4:2:0, 4:4:4 rămâne 4:4:4). Poate exista diferențe fine; nu reprezintă compresie matematic fără pierderi. Păstrează EXIF, profilul ICC și XMP; alte metadate pot fi omise. Orientarea EXIF este aplicată. Redimensionarea schimbă pixelii, păstrează proporțiile și nu mărește imaginile mici. Fotografiile sunt procesate secvențial pentru a limita memoria.

- **Fișier mic:** aceeași procedură, cu pragul de fidelitate coborât la 33 dB și calitățile 52, 58, 65, 72, 80, 88 și 95. Rezultatele sunt mult mai mici (de regulă 40–50% la fotografii obișnuite), dar diferențele se pot observa la mărire și pe degradeuri fine. Rămâne o recodare cu pierderi. Păstrează EXIF și profilul ICC. Niciuna dintre moduri nu este o garanție de calitate percepțională.

Dacă păstrezi originalele, copiile ocupă spațiu suplimentar. Totalul afișat reprezintă reducerea dimensiunii rezultatelor față de originale, nu spațiul efectiv eliberat pe disc.

## Dezvoltare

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

Pe Windows, activează mediul cu `.venv\Scripts\activate`, folosește `python` și pune `jpegtran.exe` și `mozjpegtran.exe` în `bin/`, sau indică-le prin `python scripts/build.py --jpegtran C:\cale\jpegtran.exe --mozjpeg C:\cale\mozjpegtran.exe`. Motorul poate fi compilat static din libjpeg-turbo conform workflow-ului inclus. Nu depinde de Homebrew pe calculatorul destinatar dacă folosești aplicația compilată.

## Pachete

Workflow-ul `.github/workflows/build.yml`, pornit manual sau printr-un tag `v*`, compilează ambele motoare statice, rulează testele și produce artefacte pentru macOS Apple Silicon și Windows x64. Aplicația locală macOS este în `dist/FX JPEG.app`. Aplicațiile nu sunt distribuite semnate sau notarizate. Pentru distribuție publică sunt necesare certificatul proprietarului și testarea pe calculatoarele țintă. Windows și Mac Intel nu sunt validate prin rulare pe acest Mac.

## Verificări

Testele acoperă identitatea pixelilor și metadatelor în modul lossless, orientarea/resize, păstrarea originalelor, coliziuni de nume, fișiere corupte, eșec la salvare, scanare și starea interfeței. Datele de probă sunt generate în directeare temporare; fotografiile utilizatorului nu sunt procesate la testare.
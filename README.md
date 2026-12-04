# FX JPEG

Aplicație desktop pentru optimizarea și redimensionarea fotografiilor JPEG. Procesarea este locală, fără cont și fără upload.

## Utilizare

1. Deschide **FX JPEG** și alege un folder sau fotografii. Poți trage fișiere/foldere în fereastră.
2. Alege **Fără pierderi** (implicit), **Calitate vizuală · automată** sau **Calitate vizuală · fișier mic**.
3. Alege **Păstrează originalele** (implicit) sau **Înlocuiește originalele**.
4. Opțional, în modul vizual, activează redimensionarea și indică latura lungă în pixeli.
5. Apasă **Optimizează fotografiile**. Dublu clic pe un rezultat îl deschide, iar pe o eroare afișează detaliile.

Copiile se salvează într-un subfolder „FX JPEG — Optimizate” lângă fiecare fotografie. Rezultatele existente nu sunt suprascrise; se adaugă un număr. Subfolderele de rezultate și cele de siguranță sunt excluse din scanare. Oprirea se face după fotografia curentă.

**Fără pierderi:** aplicația compară originalul cu JPEG standard optimizat, JPEG progresiv și MozJPEG progresiv cu optimizarea scanărilor. Fiecare variantă este decodată și comparată cu originalul prin amprenta SHA-256 a pixelilor, modul de culoare, dimensiuni și metadate. Se păstrează cea mai mică variantă verificată. Un motor care eșuează nu împiedică folosirea celorlalte variante valide; dacă toate eșuează, originalul rămâne neatins și este raportată eroarea. Nu se elimină intenționat metadate. Câștigul poate fi mic sau zero pentru JPEG-uri deja optimizate. Nu promitem un procent fix.

**Calitate vizuală:** recodare progresivă care coboară calitatea cât permite fidelitatea: se încearcă, în ordine crescătoare, calitățile 70, 74, 78, 82, 86, 90 și 95 și se păstrează prima variantă (deci cea mai mică) a cărei diferență față de originalul decodat rămâne la PSNR de cel puțin 40 dB; dacă niciuna nu atinge pragul, se păstrează varianta cu fidelitatea cea mai mare. Subeșantionarea culorii este preluată din original (4:2:0 rămâne 4:2:0, 4:4:4 rămâne 4:4:4). Pot exista diferențe fine; nu reprezintă compresie matematic fără pierderi. Păstrează EXIF, profilul ICC și XMP; alte metadate pot fi omise. Orientarea EXIF este aplicată. Redimensionarea schimbă pixelii, păstrează proporțiile și nu mărește imaginile mici. Fotografiile sunt procesate secvențial pentru a limita memoria.

**Calitate vizuală · fișier mic:** aceeași procedură, cu pragul de fidelitate coborât la 33 dB și cu calitățile 52, 58, 65, 72, 80, 88 și 95. Rezultatele sunt mult mai mici (de regulă 40–50% la fotografii obișnuite), dar diferențele se pot observa la mărire și pe degradeuri fine. Rămâne o recodare cu pierderi.

Înlocuirea se face doar după decodarea și verificarea rezultatului, prin înlocuire atomică pe același volum. Originalul nu este înlocuit dacă rezultatul fără resize este mai mare. Înainte de fiecare înlocuire, originalul este copiat în subfolderul „FX JPEG — Originale” și verificat prin hash; dacă copia nu poate fi scrisă, fotografia nu este înlocuită. Butonul **Anulează ultimul lot** readuce originalele ultimului lot înlocuit, dacă acestea nu au fost modificate între timp. Copiile rămân pe disc până la anulare, așa că spațiul ocupat crește până atunci. Dacă alegi copii și compresia nu ajută, se salvează o copie identică.

## Progres și total

Bara arată procentul lotului și numărul de fotografii procesate. Avansează și între variantele comparate/verificarea pixelilor din fotografia curentă. Procentele sunt calculate din etape, nu sunt o estimare a timpului rămas. Scanarea folderului este indicată separat prin mesajul de stare.

La final, un rezumat persistent arată totalul economisit în MB sau GB, procentul și numărul rezultatelor reușite. Sunt folosite unități zecimale: 1 MB = 1.000.000 bytes; 1 GB = 1.000.000.000 bytes. Erorile și fișierele neprocesate nu contribuie la total. Dacă un resize produce un rezultat mai mare, creșterea este scăzută din economie. După oprire se arată doar totalul fișierelor finalizate, iar bara nu este forțată la 100%.

**Dacă păstrezi originalele, copiile ocupă spațiu suplimentar. Totalul afișat reprezintă reducerea dimensiunii rezultatelor față de originale, nu spațiul efectiv eliberat pe disc.**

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

Pentru MozJPEG, descarcă sursa oficială `https://github.com/mozilla/mozjpeg/archive/refs/tags/v4.1.5.tar.gz`, extrage-o în `vendor/mozjpeg-4.1.5`, apoi compilează pe sistemul țintă cu CMake și un compilator C:

```sh
cmake -S vendor/mozjpeg-4.1.5 -B vendor/mozjpeg-build -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DENABLE_SHARED=OFF -DENABLE_STATIC=ON -DWITH_SIMD=OFF -DWITH_TURBOJPEG=OFF -DPNG_SUPPORTED=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build vendor/mozjpeg-build --config Release --target jpegtran-static --parallel 3
mkdir -p bin
cp vendor/mozjpeg-build/jpegtran-static bin/mozjpegtran
```

Pe Windows, executabilul rezultat este `vendor/mozjpeg-build/Release/jpegtran-static.exe`; copiază-l ca `bin/mozjpegtran.exe`.

Pe Windows, activează mediul cu `.venv\Scripts\activate`, folosește `python` și pune `jpegtran.exe` și `mozjpegtran.exe` în `bin/`, sau indică-le prin `python scripts/build.py --jpegtran C:\cale\jpegtran.exe --mozjpeg C:\cale\mozjpegtran.exe`. Motorul poate fi compilat static din libjpeg-turbo conform workflow-ului inclus. Nu depinde de Homebrew pe calculatorul destinatar dacă folosești aplicația compilată.

## Pachete

Compilarea se face pe fiecare sistem țintă. Workflow-ul `.github/workflows/build.yml`, pornit manual sau printr-un tag `v*`, compilează ambele motoare statice, rulează testele și produce artefacte pentru macOS Apple Silicon și Windows x64. Codul nu este publicat automat.

Versiunea macOS locală este în `dist/FX JPEG.app`. Aplicațiile nu sunt semnate cu un certificat de distribuție și nici notarizate. Pentru distribuție publică sunt necesare certificatele proprietarului și testarea pe calculatoarele țintă. Windows și Mac Intel nu sunt validate prin rulare pe acest Mac.

## Verificări

Testele acoperă identitatea pixelilor și metadatelor în modul lossless, orientarea/resize, păstrarea originalelor, coliziuni de nume, fișiere corupte, eșec la salvare, scanare și starea interfeței. Datele de probă sunt generate în directoare temporare; fotografiile utilizatorului nu sunt procesate la testare.

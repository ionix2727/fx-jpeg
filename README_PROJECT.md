## 📸 Despre Aplicație

FX JPEG este o aplicație desktop pentru optimizarea și redimensionarea fotografiilor JPEG. Toate procesările sunt locale — nu există încărcare, cont sau telemetrie. Fotografele rămân pe calculatorul tău.

### Modele de Calitate

- **Fără pierderi (implicit)**: Compară originalul cu JPEG Standard optimizat, JPEG Progressive și MozJPEG Progressive. Fiecare variantă este decodată și comparată prin amprenta SHA-256 a pixelilor, modul de culoare, dimensiunile și metadate. Se ține cea mică variantă verificată. Nicio metadată intencională nu este eliminate.

- **Calitate vizuală**: Recodare progresivă care coboară calitatea cât permite fidelitatea. Calitățile 70, 74, 78, 82, 86, 90 și 95 sunt încercați în ordinea crescătoare și se ține prima variantă diferența față de originalul decodat este cel puțin 40 dB PSNR; dacă niciuna nu atinge pragul, se ține varianta cu fidelitate cea mare. Subsunarea culorii este preluată din original.

- **Fișier mic**: Aceleași proceduri, cu pragul de fidelitate coborât la 33 dB și calitățile 52, 58, 65, 72, 80, 88 și 95. Rezultatele sunt mult mai mici (de obicei 40–50% la fotografii obișnuite), dar diferențele se pot observa la mărire și pe degradeuri fine.

## 📱 Interfață Utilizator

Aplicația are o interfeț temă întunecată cu accenturi verde, structurat astfel:

### Barele Superioare
- **Bară de titlu**: Textul bold "FX JPEG" în verde închis, subtitle "Imagini multe. Spațiu mai puțin!"
- **Butoane de acțiune** (stânga la dreapta): "+ Alege folderul" (buton verde închis), "Adaugă fotografii" (buton alb cu bordă verde), checkbox "Include subfoldere" (îngadrată verde), "Golește lista" (buton text)

### Zona Principală (împărțită pe două coloane)
- **Coloană stângă (aprox. 2/3 latime)**: Cardul mari cu bordură ghicelată albă.
  - Antet card: "FOTOGRAFII • 0"
  - Conținut central: Icon ↓stânga-sus>, textul "Adu fotografiile aici", secundarul "Trage un folder sau fișiere .jpg / .jpeg sau folosește butoanele de mai sus."
  
- **Coloană dreaptă (aprox. 1/3 latime)**: Cardul alb cu titlul "Setări de export".
  - **SECŢIUNE COMPRESIE**: Dropdown afișând "Fără pierderi" cu arrow dreapta, text sub: "Aceiași pixeli, fără recodare. Reducerea variază după original."
  - **SECŢIUNE SALVARE**: Dropdown afișând "Păstrează originalele" cu arrow dreapta, text sub: "Copii în 'FX JPEG – Optimizate', lângă fiecare original."
  - **Opțiune Redimensionează**: Quadrată deselectată cu label "Redimensionează".
  - **Input număr**: "2560 px" lângă label "latura lungă" cu arrow-uri.
  - Text sub: "Păstrează proporțiile. Nu mărește fotografiile mici."
  - Info format: "JPEG → JPEG" și "EXIF și profil de culoare păsărate¹".

### Barele de Susp sens
- **Coloane de statistici** (stânga la dreapta): "FOTOGRAFII → 0", "DIMENSIUNE INIȚIALĂ → –", "SPAȚIU ECONOMISIT → –"
- **Buton CTA mari**: "Optimizează fotografiile →" (buton verde închis pe fundal galben-verdiu)
- **Jec de progres**: Track gri-gofrat cu "0% • 0 / 0 fotografii" pe partea dreaptă
- **Mesaj de stare**: "Pregătit. Adaugă primele fotografii."

### Bare Inferioare
- **Bară de status** (stânga): "Pregătit. Adaugă primele fotografii."
- **Bară de credit** (stânga): "Credite: FxStudio.co Team fxstudio.ro"
- **Bară de link-uri** (dreapta): "Cumpără-mi o cafea" cu icone YouTube, Instagram, Facebook

### Meniu de bare
- **FX JPEG**: Despre, Ieșire
- **Ajutor**: Ghid de utilizare, Verifică actualizări, Pagina de versiuni
- **Theme**: Auto / Light / Dark toggle
- **Language**: RO / EN / DE / FR / ES / IT toggle

### Dock macOS
- Iconul verde (logo aplicație) în Dock cu butoanele traffic light (rosu/galben/verde) în baia titlului ferestrei

## 🛠️ Dezvoltare

Solicită Python 3.13, macOS 13+ sau Windows 10/11 x64, jpegtran nativ din libjpeg-turbo și mozjpegtran nativ din MozJPEG 4.1.5.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python main.py
python -m pytest -q
python scripts/build.py
```

### Compilarea MozJPEG

```sh
cmake -S vendor/mozjpeg-4.1.5 -B vendor/mozjpeg-build -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DENABLE_SHARED=OFF -DENABLE_STATIC=ON -DWITH_SIMD=OFF -DWITH_TURBOJPEG=OFF -DPNG_SUPPORTED=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build vendor/mozjpeg-build --config Release --target jpegtran-static --parallel 3
mkdir -p bin
cp vendor/mozjpeg-build/Release/jpegtran-static bin/mozjpegtran
```

Pe Windows, executabilul rezultat este `vendor/mozjpeg-build/Release/jpegtran-static.exe`; copiază-l ca `bin/mozjpegtran.exe`.

Pe Windows, activează mediul cu `.venv\Scripts\activate`, folosește `python` și pune `jpegtran.exe` și `mozjpegtran.exe` în `bin/`, sau indică-le prin `python scripts.build.py --jpegtran C:\path\jpegtran.exe --mozjpeg C:\path\mozjpegtran.exe`.

Motorul poate fi compilat static din libjpeg-turbo conform workflow-ului inclus. Nu depinde de Homebrew pe calculatorul destinatar dacă folosești aplicația compilată.

## 📦 Pachete pentru Platforme

Produce instalatori pentru toate trei S.O.-le principale:

| Platform | Tip installer | Comandă |
|----------|--------------|---------|
| macOS | DMG + Bundle App | `brew install --cask fxjpeg` sau build din sursă |
| Windows | Inno Setup .exe | Build via `python scripts.build.py` cu binarii jpegtran/mozjpeg |
| Linux | .deb + .tar.gz | `apt` dependențe de build + script-uri din `packaging/` |

### Resurse
- `assets/icon-source.png` (1024×1024, canal alfa) — sursă pentru toate generațiile de icon
- `assets/icon.icns` (10 variante, 1024×1024) — format .icns macOS
- `assets/icon.ico` (7 mărimi) — format .ico Windows
- `assets/icon.png` (512×512) — icon generic
- `assets/interface.png` — imagine promotională pentru README

## 📜 Licență

Vezi `NOTICE.md` pentru licențele componentelor terțieri (PySide6/LGPL, Pillow/HPND, MozJPEG/BSD-3-Clause, libjpeg-turbo/BSD-3-Clause).

## 📬 Contact

FxStudio.ro Team — https://www.fxstudio.ro
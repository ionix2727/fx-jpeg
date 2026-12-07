# Verificare locală — 8 noiembrie 2026

- macOS Apple Silicon, Python 3.13.2, Qt/PySide6 6.10.2, Pillow 12.1.1.
- 13 teste automate trecute: motor, păstrarea originalelor, EXIF/ICC, orientare, redimensionare, erori de disc, RGB/grayscale/CMYK, scanare și lot procesat prin interfață.
- Pachetul `.app` a fost deschis și folosit prin interfața macOS: selectare folder, încărcare lot, optimizare fără pierderi și progres până la 3/3, fără erori.
- Pe trei JPEG-uri de probă generate: 8.209.561 → 6.085.069 bytes, reducere 25,9%. Pixelii decodați sunt identici pentru toate trei. Acesta este un rezultat de test, nu o promisiune pentru orice fotografie.
- Semnătura locală ad-hoc a pachetului a trecut `codesign --verify --deep --strict`; nu este semnătură Developer ID și nu există notarizare Apple.
- Nu au fost prelucrate fotografii ale utilizatorului.
- Windows: cod și workflow de compilare pregătite; nu există încă un executabil Windows construit/verificat. Mac Intel nu a fost testat.

## Actualizare — MozJPEG, verificare individuală și progres

- 19 teste trecute, cu MozJPEG 4.1.5 compilat static local.
- Se verifică și selecția minimului dintre original și trei variante, refuzul pixelilor modificați, refuzul metadatelor lipsă și continuarea când un motor este indisponibil.
- Testele interfeței verifică progresul pe etape, totalul în GB, excluderea erorilor și rezumatul unui lot oprit înainte de terminare.
- Lotul de trei JPEG-uri generate anterior: 8.209.561 bytes original; 6.016.002 JPEG standard optimizat; 6.085.069 JPEG progresiv anterior; 6.002.415 MozJPEG/selectat. Economie totală 2.207.146 bytes (2,21 MB), aproximativ 26,9%. Câștig suplimentar față de metoda anterioară: 82.654 bytes.
- Verificarea fiecărei variante compară SHA-256 al tuturor pixelilor decodați, modul, dimensiunile, markerii APP/COM expuși de Pillow și densitatea JFIF. Antetul JFIF se poate regenera; metadatele aplicației nu se elimină intenționat.
- Procentul barei este progres pe etape, nu estimare a duratei. Un motor poate rula mai mult până la următoarea etapă.
- Pachetul macOS actualizat a fost deschis și testat prin interfață: bara a indicat progres intermediar 17% la verificarea pixelilor, apoi 100% · 3/3 fotografii; rezumatul a afișat 2,21 MB · 26,9%, cu zero erori. Ambele executabile sunt incluse în pachet.

## Versiunea 1.3.0 — 7 decembrie 2026

- macOS Apple Silicon (M3 Pro, 18 GB), Python 3.13.2, Pillow 12.1.1, jpegli la commit-ul c7d342c, MozJPEG 4.1.5.
- Compilarea și testele au trecut pe Ubuntu, Windows și macOS pentru pasul cu jpegli (workflow „Desktop builds”); codul final al versiunii a trecut compilarea și testele pe toate cele trei sisteme, cu autoverificarea din installere.
- Validare cu uneltele din pachetul compilat, pe copii a două seturi de 20 de fotografii exportate, 6 în paralel. Fără erori, fără rezultate mai mari, fără fișiere temporare rămase; la modurile cu pierderi toate ieșirile sunt baseline 4:2:0, cu ICC și IPTC identice cu sursa.

| Set | Treaptă | Reducere | Timp pe fotografie | Memorie maximă (aprox.) |
|---|---|---|---|---|
| 16,7 MP | Fără pierderi | 0,0% | 0,69 s | 2,3 GB |
| 16,7 MP | Imperceptibil (scor 85,2–85,9) | 60,5% | 1,94 s | 7,6 GB |
| 16,7 MP | Vizual | 84,7% | 0,17 s | 2,3 GB |
| 16,7 MP | Fișier mic | 89,4% | 0,16 s | 2,2 GB |
| 10,7 MP | Fără pierderi | 4,3% | 0,18 s | 2,1 GB |
| 10,7 MP | Imperceptibil (scor 85,1–86,1) | 55,9% | 0,73 s | 7,8 GB |
| 10,7 MP | Vizual | 69,2% | 0,05 s | 1,2 GB |
| 10,7 MP | Fișier mic | 75,7% | 0,05 s | 1,3 GB |

- Neverificat: afișarea pe un televizor real și aprecierea vizuală a tuturor rezultatelor la 100%. Versiunea a fost publicată la cererea proprietarului înaintea acestor probe.
- Instalarea pe Windows și deschiderea interfeței au fost confirmate de proprietar; procesarea unui lot prin interfața pachetelor nu a fost parcursă manual.


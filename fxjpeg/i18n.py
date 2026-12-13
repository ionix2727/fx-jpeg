"""Every line of interface copy, in the languages the app offers.

The Romanian text is the source of truth: a missing translation falls back to it,
so a new key never shows a blank label.  Placeholders use str.format names.
"""

LANGUAGES = (
    ('ro', 'Română'),
    ('en', 'English'),
    ('de', 'Deutsch'),
    ('fr', 'Français'),
    ('es', 'Español'),
    ('it', 'Italiano'),
)

STRINGS = {
    'window_title': {
        'ro': 'FX JPEG • Mai puțin spațiu. Aceleași amintiri.',
        'en': 'FX JPEG • Less space. Same memories.',
        'de': 'FX JPEG • Weniger Platz. Dieselben Erinnerungen.',
        'fr': 'FX JPEG • Moins d’espace. Les mêmes souvenirs.',
        'es': 'FX JPEG • Menos espacio. Los mismos recuerdos.',
        'it': 'FX JPEG • Meno spazio. Gli stessi ricordi.',
    },
    'tagline': {
        'ro': 'Imagini mai multe. Spațiu mai puțin!',
        'en': 'More images. Less space!',
        'de': 'Mehr Bilder. Weniger Platz!',
        'fr': 'Plus d’images. Moins d’espace !',
        'es': 'Más imágenes. Menos espacio.',
        'it': 'Più immagini. Meno spazio.',
    },
    'lang_tooltip': {
        'ro': 'Limba aplicației',
        'en': 'App language',
        'de': 'Sprache der App',
        'fr': 'Langue de l’application',
        'es': 'Idioma de la aplicación',
        'it': 'Lingua dell’app',
    },
    'add': {
        'ro': '+  Adaugă fotografii',
        'en': '+  Add photos',
        'de': '+  Fotos hinzufügen',
        'fr': '+  Ajouter des photos',
        'es': '+  Añadir fotos',
        'it': '+  Aggiungi foto',
    },
    'add_tip': {
        'ro': 'Adaugă fișiere JPEG din calculator',
        'en': 'Add JPEG files from your computer',
        'de': 'JPEG-Dateien vom Computer hinzufügen',
        'fr': 'Ajouter des fichiers JPEG depuis l’ordinateur',
        'es': 'Añade archivos JPEG del equipo',
        'it': 'Aggiungi file JPEG dal computer',
    },
    'folder': {
        'ro': 'Alege folder',
        'en': 'Choose folder',
        'de': 'Ordner wählen',
        'fr': 'Choisir un dossier',
        'es': 'Elegir carpeta',
        'it': 'Scegli cartella',
    },
    'folder_tip': {
        'ro': 'Adaugă toate JPEG-urile dintr-un folder',
        'en': 'Add every JPEG in a folder',
        'de': 'Alle JPEGs eines Ordners hinzufügen',
        'fr': 'Ajouter tous les JPEG d’un dossier',
        'es': 'Añade todos los JPEG de una carpeta',
        'it': 'Aggiungi tutti i JPEG di una cartella',
    },
    'recursive': {
        'ro': 'Include subfoldere',
        'en': 'Include subfolders',
        'de': 'Unterordner einbeziehen',
        'fr': 'Inclure les sous-dossiers',
        'es': 'Incluir subcarpetas',
        'it': 'Includi sottocartelle',
    },
    'recursive_tip': {
        'ro': 'Caută și în subfolderele folderului ales',
        'en': 'Also search inside the chosen folder’s subfolders',
        'de': 'Auch in Unterordnern des gewählten Ordners suchen',
        'fr': 'Chercher aussi dans les sous-dossiers du dossier choisi',
        'es': 'Busca también en las subcarpetas de la carpeta elegida',
        'it': 'Cerca anche nelle sottocartelle della cartella scelta',
    },
    'menu_file': {
        'ro': 'Fișier',
        'en': 'File',
        'de': 'Datei',
        'fr': 'Fichier',
        'es': 'Archivo',
        'it': 'File',
    },
    'remove': {
        'ro': 'Scoate din listă',
        'en': 'Remove from list',
        'de': 'Aus Liste entfernen',
        'fr': 'Retirer de la liste',
        'es': 'Quitar de la lista',
        'it': 'Togli dall’elenco',
    },
    'show_in_folder': {
        'ro': 'Arată în folder',
        'en': 'Show in folder',
        'de': 'Im Ordner zeigen',
        'fr': 'Afficher dans le dossier',
        'es': 'Mostrar en la carpeta',
        'it': 'Mostra nella cartella',
    },
    'clear': {
        'ro': 'Golește lista',
        'en': 'Clear list',
        'de': 'Liste leeren',
        'fr': 'Vider la liste',
        'es': 'Vaciar lista',
        'it': 'Svuota elenco',
    },
    'queue': {
        'ro': 'FOTOGRAFII · {n}',
        'en': 'PHOTOS · {n}',
        'de': 'FOTOS · {n}',
        'fr': 'PHOTOS · {n}',
        'es': 'FOTOS · {n}',
        'it': 'FOTO · {n}',
    },
    'open_hint': {
        'ro': 'Dublu clic pentru a deschide',
        'en': 'Double-click to open',
        'de': 'Doppelklick zum Öffnen',
        'fr': 'Double-clic pour ouvrir',
        'es': 'Doble clic para abrir',
        'it': 'Doppio clic per aprire',
    },
    'col_photo': {
        'ro': 'FOTOGRAFIE', 'en': 'PHOTO', 'de': 'FOTO',
        'fr': 'PHOTO', 'es': 'FOTO', 'it': 'FOTO',
    },
    'col_original': {
        'ro': 'ORIGINAL', 'en': 'ORIGINAL', 'de': 'ORIGINAL',
        'fr': 'ORIGINAL', 'es': 'ORIGINAL', 'it': 'ORIGINALE',
    },
    'col_result': {
        'ro': 'REZULTAT', 'en': 'RESULT', 'de': 'ERGEBNIS',
        'fr': 'RÉSULTAT', 'es': 'RESULTADO', 'it': 'RISULTATO',
    },
    'col_state': {
        'ro': 'STARE', 'en': 'STATUS', 'de': 'STATUS',
        'fr': 'ÉTAT', 'es': 'ESTADO', 'it': 'STATO',
    },
    'empty_title': {
        'ro': 'Nicio fotografie în listă',
        'en': 'No photos in the list',
        'de': 'Keine Fotos in der Liste',
        'fr': 'Aucune photo dans la liste',
        'es': 'Ninguna foto en la lista',
        'it': 'Nessuna foto nell’elenco',
    },
    'empty_hint': {
        'ro': 'Trage un folder sau fișiere JPEG în fereastră,\nsau începe cu „Adaugă fotografii”.',
        'en': 'Drop a folder or JPEG files into the window,\nor start with “Add photos”.',
        'de': 'Ziehe einen Ordner oder JPEG-Dateien ins Fenster,\noder starte mit „Fotos hinzufügen“.',
        'fr': 'Déposez un dossier ou des fichiers JPEG dans la fenêtre,\nou commencez par « Ajouter des photos ».',
        'es': 'Arrastra una carpeta o archivos JPEG a la ventana,\no empieza con «Añadir fotos».',
        'it': 'Trascina una cartella o file JPEG nella finestra,\no inizia con «Aggiungi foto».',
    },
    'develop': {
        'ro': 'Setări', 'en': 'Settings', 'de': 'Einstellungen',
        'fr': 'Réglages', 'es': 'Ajustes', 'it': 'Impostazioni',
    },
    'compression': {
        'ro': 'COMPRESIE', 'en': 'COMPRESSION', 'de': 'KOMPRESSION',
        'fr': 'COMPRESSION', 'es': 'COMPRESIÓN', 'it': 'COMPRESSIONE',
    },
    'savings_caption': {
        'ro': 'Spațiu economisit, aproximativ',
        'en': 'Approximate space saved',
        'de': 'Ungefähr gesparter Speicher',
        'fr': 'Espace économisé, environ',
        'es': 'Espacio ahorrado, aproximado',
        'it': 'Spazio risparmiato, circa',
    },
    'help_error_log': {
        'ro': 'Deschide jurnalul de erori',
        'en': 'Open error log',
        'de': 'Fehlerprotokoll öffnen',
        'fr': 'Ouvrir le journal d’erreurs',
        'es': 'Abrir el registro de errores',
        'it': 'Apri il registro errori',
    },
    'state_replaced_before': {
        'ro': 'Deja înlocuită',
        'en': 'Already replaced',
        'de': 'Bereits ersetzt',
        'fr': 'Déjà remplacée',
        'es': 'Ya reemplazada',
        'it': 'Già sostituita',
    },
    'mode_lossless': {
        'ro': 'Lossless',
        'en': 'Lossless',
        'de': 'Lossless',
        'fr': 'Lossless',
        'es': 'Lossless',
        'it': 'Lossless',
    },
    'mode_imperceptible': {
        'ro': 'Perfect',
        'en': 'Perfect',
        'de': 'Perfekt',
        'fr': 'Parfait',
        'es': 'Perfecto',
        'it': 'Perfetto',
    },
    'mode_visual': {
        'ro': 'Echilibrat',
        'en': 'Balanced',
        'de': 'Ausgewogen',
        'fr': 'Équilibré',
        'es': 'Equilibrado',
        'it': 'Bilanciato',
    },
    'mode_compact': {
        'ro': 'Bun',
        'en': 'Good',
        'de': 'Gut',
        'fr': 'Bon',
        'es': 'Bueno',
        'it': 'Buono',
    },
    'why_lossless': {
        'ro': 'Calitate de original.\nUnele televizoare nu deschid pozele mari.',
        'en': 'Original quality.\nSome TVs cannot open large results.',
        'de': 'Originalqualität.\nManche Fernseher öffnen große Bilder nicht.',
        'fr': 'Qualité d’origine.\nCertains téléviseurs n’ouvrent pas les grandes.',
        'es': 'Calidad original.\nAlgunos televisores no abren las grandes.',
        'it': 'Qualità originale.\nAlcuni televisori non aprono le grandi.',
    },
    'why_imperceptible': {
        'ro': 'Arată ca originalul.\nMai lent: măsoară fiecare fotografie.',
        'en': 'Looks like the original.\nSlower: measures every photo.',
        'de': 'Sieht aus wie das Original.\nLangsamer: misst jedes Foto.',
        'fr': 'Identique à l’œil.\nPlus lent : mesure chaque photo.',
        'es': 'Se ve como el original.\nMás lento: mide cada foto.',
        'it': 'Sembra l’originale.\nPiù lento: misura ogni foto.',
    },
    'why_visual': {
        'ro': 'Fișiere mult mai mici, rapid.\nPot apărea diferențe fine.',
        'en': 'Much smaller files, fast.\nSubtle differences may appear.',
        'de': 'Viel kleinere Dateien, schnell.\nFeine Unterschiede sind möglich.',
        'fr': 'Fichiers bien plus légers, rapide.\nDe fines différences sont possibles.',
        'es': 'Archivos mucho menores, rápido.\nPueden aparecer diferencias finas.',
        'it': 'File molto più piccoli, veloce.\nPossono comparire differenze fini.',
    },
    'why_compact': {
        'ro': 'Compresie maximă.\nDiferențe vizibile la mărire.',
        'en': 'Maximum compression.\nDifferences show when zoomed in.',
        'de': 'Maximale Kompression.\nBeim Zoomen sichtbare Unterschiede.',
        'fr': 'Compression maximale.\nDifférences visibles au zoom.',
        'es': 'Compresión máxima.\nDiferencias visibles al ampliar.',
        'it': 'Compressione massima.\nDifferenze visibili ingrandendo.',
    },
    'save': {
        'ro': 'SALVARE', 'en': 'SAVE', 'de': 'SPEICHERN',
        'fr': 'ENREGISTRER', 'es': 'GUARDAR', 'it': 'SALVATAGGIO',
    },
    'dest_keep': {
        'ro': 'Păstrează originalele', 'en': 'Keep originals',
        'de': 'Originale behalten', 'fr': 'Garder les originaux',
        'es': 'Conservar originales', 'it': 'Mantieni gli originali',
    },
    'dest_replace': {
        'ro': 'Înlocuiește originalele', 'en': 'Replace originals',
        'de': 'Originale ersetzen', 'fr': 'Remplacer les originaux',
        'es': 'Reemplazar originales', 'it': 'Sostituisci gli originali',
    },
    'dest_copy': {
        'ro': 'Copia în folder...', 'en': 'Copy to folder…',
        'de': 'In Ordner kopieren…', 'fr': 'Copier dans un dossier…',
        'es': 'Copiar en carpeta…', 'it': 'Copia nella cartella…',
    },
    'dest_keep_note': {
        'ro': 'Copii în „FX JPEG — Optimizate”, lângă fiecare original.',
        'en': 'Copies go to “FX JPEG — Optimized”, next to each original.',
        'de': 'Kopien nach „FX JPEG — Optimiert“, neben jedem Original.',
        'fr': 'Copies dans « FX JPEG — Optimisées », à côté de chaque original.',
        'es': 'Copias en «FX JPEG — Optimizadas», junto a cada original.',
        'it': 'Copie in «FX JPEG — Ottimizzate», accanto a ogni originale.',
    },
    'dest_replace_note': {
        'ro': 'Originalele se șterg definitiv la finalul lotului. Dacă oprești lotul, rămân și poți anula.',
        'en': 'Originals are permanently deleted when the batch finishes. If you stop it, they stay and can be restored.',
        'de': 'Originale werden nach dem Stapel endgültig gelöscht. Bei Abbruch bleiben sie und lassen sich zurückholen.',
        'fr': 'Les originaux sont supprimés définitivement à la fin du lot. Si vous l’arrêtez, ils restent récupérables.',
        'es': 'Los originales se borran definitivamente al terminar el lote. Si lo detienes, se pueden restaurar.',
        'it': 'Gli originali vengono eliminati definitivamente a fine lotto. Se lo interrompi, si possono ripristinare.',
    },
    'dest_copy_note': {
        'ro': 'Copii în „{name}”. Îl poți schimba alegând din nou opțiunea.',
        'en': 'Copies go to “{name}”. Pick the option again to change it.',
        'de': 'Kopien nach „{name}“. Erneutes Auswählen ändert den Ordner.',
        'fr': 'Copies dans « {name} ». Choisissez à nouveau l’option pour changer.',
        'es': 'Copias en «{name}». Elige de nuevo la opción para cambiarla.',
        'it': 'Copie in «{name}». Scegli di nuovo l’opzione per cambiarla.',
    },
    'dimensions': {
        'ro': 'DIMENSIUNE', 'en': 'SIZE', 'de': 'GRÖSSE',
        'fr': 'DIMENSION', 'es': 'TAMAÑO', 'it': 'DIMENSIONE',
    },
    'resize': {
        'ro': 'Redimensionează', 'en': 'Resize', 'de': 'Skalieren',
        'fr': 'Redimensionner', 'es': 'Redimensionar', 'it': 'Ridimensiona',
    },
    'resize_tip': {
        'ro': 'Micșorează fotografiile păstrând proporțiile; imaginile mici nu sunt mărite',
        'en': 'Shrinks photos keeping proportions; small images are never enlarged',
        'de': 'Verkleinert Fotos mit gleichen Proportionen; kleine Bilder werden nicht vergrößert',
        'fr': 'Réduit les photos en gardant les proportions ; les petites images ne sont pas agrandies',
        'es': 'Reduce las fotos manteniendo proporciones; las imágenes pequeñas no se amplían',
        'it': 'Riduce le foto mantenendo le proporzioni; le immagini piccole non vengono ingrandite',
    },
    'edge_name': {
        'ro': 'Latura lungă în pixeli', 'en': 'Long edge in pixels',
        'de': 'Lange Kante in Pixeln', 'fr': 'Grand côté en pixels',
        'es': 'Lado largo en píxeles', 'it': 'Lato lungo in pixel',
    },
    'edge_tip': {
        'ro': 'Latura lungă a rezultatului', 'en': 'Long edge of the result',
        'de': 'Lange Kante des Ergebnisses', 'fr': 'Grand côté du résultat',
        'es': 'Lado largo del resultado', 'it': 'Lato lungo del risultato',
    },
    'traces': {
        'ro': 'EXIF, ICC și datele de autor sunt păstrate.',
        'en': 'EXIF, ICC and author credits are kept.',
        'de': 'EXIF, ICC und Urheberangaben bleiben erhalten.',
        'fr': 'EXIF, ICC et crédits d’auteur sont conservés.',
        'es': 'Se conservan EXIF, ICC y los créditos de autor.',
        'it': 'EXIF, ICC e crediti dell’autore sono conservati.',
    },
    'metric_count': {
        'ro': 'FOTOGRAFII', 'en': 'PHOTOS', 'de': 'FOTOS',
        'fr': 'PHOTOS', 'es': 'FOTOS', 'it': 'FOTO',
    },
    'metric_total': {
        'ro': 'DIMENSIUNE INIȚIALĂ', 'en': 'ORIGINAL SIZE', 'de': 'AUSGANGSGRÖSSE',
        'fr': 'TAILLE INITIALE', 'es': 'TAMAÑO INICIAL', 'it': 'DIMENSIONE INIZIALE',
    },
    'metric_saved': {
        'ro': 'SPAȚIU ECONOMISIT', 'en': 'SPACE SAVED', 'de': 'GESPARTER PLATZ',
        'fr': 'ESPACE GAGNÉ', 'es': 'ESPACIO AHORRADO', 'it': 'SPAZIO RISPARMIATO',
    },
    'stop': {
        'ro': 'Oprește', 'en': 'Stop', 'de': 'Stopp',
        'fr': 'Arrêter', 'es': 'Detener', 'it': 'Ferma',
    },
    'stop_tip': {
        'ro': 'Oprește lotul după fotografia curentă',
        'en': 'Stops the batch after the current photo',
        'de': 'Stoppt den Stapel nach dem aktuellen Foto',
        'fr': 'Arrête le lot après la photo en cours',
        'es': 'Detiene el lote tras la foto actual',
        'it': 'Ferma il lotto dopo la foto corrente',
    },
    'start': {
        'ro': 'Optimizează  →', 'en': 'Optimize  →', 'de': 'Optimieren  →',
        'fr': 'Optimiser  →', 'es': 'Optimizar  →', 'it': 'Ottimizza  →',
    },
    'start_tip': {
        'ro': 'Pornește optimizarea lotului', 'en': 'Starts optimizing the batch',
        'de': 'Startet die Optimierung des Stapels', 'fr': 'Lance l’optimisation du lot',
        'es': 'Inicia la optimización del lote', 'it': 'Avvia l’ottimizzazione del lotto',
    },
    'progress': {
        'ro': '{pct}% · {done} / {total} fotografii',
        'en': '{pct}% · {done} / {total} photos',
        'de': '{pct}% · {done} / {total} Fotos',
        'fr': '{pct}% · {done} / {total} photos',
        'es': '{pct}% · {done} / {total} fotos',
        'it': '{pct}% · {done} / {total} foto',
    },
    'undo': {
        'ro': 'Anulează ultimul lot', 'en': 'Undo last batch',
        'de': 'Letzten Stapel rückgängig', 'fr': 'Annuler le dernier lot',
        'es': 'Deshacer el último lote', 'it': 'Annulla l’ultimo lotto',
    },
    'reveal': {
        'ro': 'Deschide rezultatele ↗', 'en': 'Open results ↗',
        'de': 'Ergebnisse öffnen ↗', 'fr': 'Ouvrir les résultats ↗',
        'es': 'Abrir resultados ↗', 'it': 'Apri i risultati ↗',
    },
    'credits_label': {
        'ro': 'Credite: FxStudio.ro Team', 'en': 'Credits: FxStudio.ro Team',
        'de': 'Credits: FxStudio.ro Team', 'fr': 'Crédits : FxStudio.ro Team',
        'es': 'Créditos: FxStudio.ro Team', 'it': 'Crediti: FxStudio.ro Team',
    },
    'coffee': {
        'ro': '☕  Cumpără-mi o cafea', 'en': '☕  Buy me a coffee',
        'de': '☕  Spendier mir einen Kaffee', 'fr': '☕  Offre-moi un café',
        'es': '☕  Invítame a un café', 'it': '☕  Offrimi un caffè',
    },
    'theme_name': {
        'ro': 'Aspectul ferestrei', 'en': 'Window appearance',
        'de': 'Fensterdarstellung', 'fr': 'Apparence de la fenêtre',
        'es': 'Aspecto de la ventana', 'it': 'Aspetto della finestra',
    },
    'theme_tip': {
        'ro': 'Aspect: automat urmărește sistemul; luminos și întunecat îl înlocuiesc.',
        'en': 'Appearance: automatic follows the system; light and dark override it.',
        'de': 'Darstellung: Automatisch folgt dem System; Hell und Dunkel überschreiben es.',
        'fr': 'Apparence : automatique suit le système ; clair et sombre la remplacent.',
        'es': 'Aspecto: automático sigue al sistema; claro y oscuro lo sustituyen.',
        'it': 'Aspetto: automatico segue il sistema; chiaro e scuro lo sostituiscono.',
    },
    'theme_auto': {
        'ro': 'Automat', 'en': 'Automatic', 'de': 'Automatisch',
        'fr': 'Automatique', 'es': 'Automático', 'it': 'Automatico',
    },
    'theme_light': {
        'ro': 'Luminos', 'en': 'Light', 'de': 'Hell',
        'fr': 'Clair', 'es': 'Claro', 'it': 'Chiaro',
    },
    'theme_dark': {
        'ro': 'Întunecat', 'en': 'Dark', 'de': 'Dunkel',
        'fr': 'Sombre', 'es': 'Oscuro', 'it': 'Scuro',
    },
    'pending': {
        'ro': 'În așteptare', 'en': 'Waiting', 'de': 'Wartet',
        'fr': 'En attente', 'es': 'En espera', 'it': 'In attesa',
    },
    'status_ready': {
        'ro': 'Pregătit. Adaugă primele fotografii.',
        'en': 'Ready. Add your first photos.',
        'de': 'Bereit. Füge die ersten Fotos hinzu.',
        'fr': 'Prêt. Ajoutez vos premières photos.',
        'es': 'Listo. Añade las primeras fotos.',
        'it': 'Pronto. Aggiungi le prime foto.',
    },
    'status_scanning': {
        'ro': 'Caut fotografii JPEG…', 'en': 'Looking for JPEG photos…',
        'de': 'Suche JPEG-Fotos…', 'fr': 'Recherche des photos JPEG…',
        'es': 'Buscando fotos JPEG…', 'it': 'Cerco foto JPEG…',
    },
    'status_found': {
        'ro': 'JPEG-uri găsite: {found} · în listă: {listed}.',
        'en': 'JPEG files found: {found} · in the list: {listed}.',
        'de': 'Gefundene JPEG-Dateien: {found} · in der Liste: {listed}.',
        'fr': 'Fichiers JPEG trouvés : {found} · dans la liste : {listed}.',
        'es': 'Archivos JPEG encontrados: {found} · en la lista: {listed}.',
        'it': 'File JPEG trovati: {found} · nell’elenco: {listed}.',
    },
    'status_none': {
        'ro': 'Nu am găsit fișiere JPEG în selecție.',
        'en': 'No JPEG files found in the selection.',
        'de': 'Keine JPEG-Dateien in der Auswahl gefunden.',
        'fr': 'Aucun fichier JPEG trouvé dans la sélection.',
        'es': 'No se encontraron archivos JPEG en la selección.',
        'it': 'Nessun file JPEG trovato nella selezione.',
    },
    'status_folder_error': {
        'ro': 'Folderul nu a putut fi citit: {error}',
        'en': 'The folder could not be read: {error}',
        'de': 'Der Ordner konnte nicht gelesen werden: {error}',
        'fr': 'Le dossier n’a pas pu être lu : {error}',
        'es': 'No se pudo leer la carpeta: {error}',
        'it': 'Impossibile leggere la cartella: {error}',
    },
    'status_starting': {
        'ro': 'Optimizez prima fotografie…', 'en': 'Optimizing the first photo…',
        'de': 'Optimiere das erste Foto…', 'fr': 'Optimisation de la première photo…',
        'es': 'Optimizando la primera foto…', 'it': 'Ottimizzo la prima foto…',
    },
    'status_stopping': {
        'ro': 'Opresc procesarea curentă…', 'en': 'Stopping the current run…',
        'de': 'Breche den laufenden Vorgang ab…', 'fr': 'Arrêt du traitement en cours…',
        'es': 'Deteniendo el procesamiento…', 'it': 'Interrompo l’elaborazione…',
    },
    'status_done': {
        'ro': 'Gata · procesate: {done} · erori: {errors}. Dublu clic pentru detalii.',
        'en': 'Done · processed: {done} · errors: {errors}. Double-click for details.',
        'de': 'Fertig · verarbeitet: {done} · Fehler: {errors}. Doppelklick für Details.',
        'fr': 'Terminé · traitées : {done} · erreurs : {errors}. Double-clic pour les détails.',
        'es': 'Listo · procesadas: {done} · errores: {errors}. Doble clic para detalles.',
        'it': 'Fatto · elaborate: {done} · errori: {errors}. Doppio clic per i dettagli.',
    },
    'status_stopped': {
        'ro': 'Oprit · procesate: {done} · erori: {errors}. Dublu clic pentru detalii.',
        'en': 'Stopped · processed: {done} · errors: {errors}. Double-click for details.',
        'de': 'Gestoppt · verarbeitet: {done} · Fehler: {errors}. Doppelklick für Details.',
        'fr': 'Arrêté · traitées : {done} · erreurs : {errors}. Double-clic pour les détails.',
        'es': 'Detenido · procesadas: {done} · errores: {errors}. Doble clic para detalles.',
        'it': 'Fermato · elaborate: {done} · errori: {errors}. Doppio clic per i dettagli.',
    },
    'status_restored': {
        'ro': '{restored} originale readuse', 'en': '{restored} originals restored',
        'de': '{restored} Originale wiederhergestellt', 'fr': '{restored} originaux restaurés',
        'es': '{restored} originales restaurados', 'it': '{restored} originali ripristinati',
    },
    'completion_saved': {
        'ro': 'Cu {percent}% mai mici · fotografii reușite: {count}',
        'en': '{percent}% smaller · photos done: {count}',
        'de': '{percent}% kleiner · erfolgreiche Fotos: {count}',
        'fr': '{percent}% plus légères · photos réussies : {count}',
        'es': '{percent}% más pequeñas · fotos correctas: {count}',
        'it': '{percent}% più piccole · foto riuscite: {count}',
    },
    'completion_growth': {
        'ro': 'Cu {percent}% mai mari · fotografii reușite: {count}',
        'en': '{percent}% larger · photos done: {count}',
        'de': '{percent}% größer · erfolgreiche Fotos: {count}',
        'fr': '{percent}% plus lourdes · photos réussies : {count}',
        'es': '{percent}% más grandes · fotos correctas: {count}',
        'it': '{percent}% più grandi · foto riuscite: {count}',
    },
    'dlg_copy_folder': {
        'ro': 'Alege folderul pentru copii', 'en': 'Choose the folder for copies',
        'de': 'Zielordner für Kopien wählen', 'fr': 'Choisir le dossier des copies',
        'es': 'Elegir la carpeta de copias', 'it': 'Scegli la cartella per le copie',
    },
    'dlg_photos_folder': {
        'ro': 'Alege folderul cu fotografii', 'en': 'Choose the folder with photos',
        'de': 'Ordner mit Fotos wählen', 'fr': 'Choisir le dossier des photos',
        'es': 'Elegir la carpeta con fotos', 'it': 'Scegli la cartella con le foto',
    },
    'dlg_add_files': {
        'ro': 'Adaugă fotografii JPEG', 'en': 'Add JPEG photos',
        'de': 'JPEG-Fotos hinzufügen', 'fr': 'Ajouter des photos JPEG',
        'es': 'Añadir fotos JPEG', 'it': 'Aggiungi foto JPEG',
    },
    'filter_jpeg': {
        'ro': 'JPEG (*.jpg *.jpeg *.JPG *.JPEG)', 'en': 'JPEG (*.jpg *.jpeg *.JPG *.JPEG)',
        'de': 'JPEG (*.jpg *.jpeg *.JPG *.JPEG)', 'fr': 'JPEG (*.jpg *.jpeg *.JPG *.JPEG)',
        'es': 'JPEG (*.jpg *.jpeg *.JPG *.JPEG)', 'it': 'JPEG (*.jpg *.jpeg *.JPG *.JPEG)',
    },
    'msg_engine_title': {
        'ro': 'Motor indisponibil', 'en': 'Engine unavailable',
        'de': 'Engine nicht verfügbar', 'fr': 'Moteur indisponible',
        'es': 'Motor no disponible', 'it': 'Motore non disponibile',
    },
    'msg_engine_body': {
        'ro': 'Nu am găsit un motor de optimizare. Consultă instrucțiunile de instalare sau reinstalează aplicația.',
        'en': 'No optimization engine was found. Check the installation notes or reinstall the app.',
        'de': 'Es wurde kein Optimierungs-Engine gefunden. Prüfe die Installationshinweise oder installiere die App neu.',
        'fr': 'Aucun moteur d’optimisation trouvé. Consultez les notes d’installation ou réinstallez l’application.',
        'es': 'No se encontró un motor de optimización. Consulta las notas de instalación o reinstala la aplicación.',
        'it': 'Nessun motore di ottimizzazione trovato. Controlla le note di installazione o reinstalla l’app.',
    },
    'msg_broken_title': {
        'ro': 'Instalare incompletă',
        'en': 'Incomplete installation',
        'de': 'Unvollständige Installation',
        'fr': 'Installation incomplète',
        'es': 'Instalación incompleta',
        'it': 'Installazione incompleta',
    },
    'msg_broken_body': {
        'ro': 'O parte din FX JPEG nu funcționează pe acest calculator. Reinstalează aplicația.\n\n{details}',
        'en': 'Part of FX JPEG does not work on this computer. Reinstall the app.\n\n{details}',
        'de': 'Ein Teil von FX JPEG funktioniert auf diesem Computer nicht. Installiere die App neu.\n\n{details}',
        'fr': 'Une partie de FX JPEG ne fonctionne pas sur cet ordinateur. Réinstallez l’application.\n\n{details}',
        'es': 'Una parte de FX JPEG no funciona en este equipo. Reinstala la aplicación.\n\n{details}',
        'it': 'Una parte di FX JPEG non funziona su questo computer. Reinstalla l’app.\n\n{details}',
    },
    'msg_replace_title': {
        'ro': 'Înlocuiești originalele?', 'en': 'Replace the originals?',
        'de': 'Originale ersetzen?', 'fr': 'Remplacer les originaux ?',
        'es': '¿Reemplazar los originales?', 'it': 'Sostituire gli originali?',
    },
    'msg_replace_body': {
        'ro': 'Vor fi procesate {count} fotografii. Originalele vor fi înlocuite cu rezultatele verificate și șterse definitiv la finalul lotului. Nu se poate anula.\n\nDacă oprești lotul înainte de final, originalele se păstrează în „FX JPEG — Originale” și le poți readuce din aplicație.',
        'en': '{count} photos will be processed. Each original is replaced by its verified result and permanently deleted when the batch finishes. This cannot be undone.\n\nIf you stop the batch before the end, the originals stay in “FX JPEG — Originale” and can be restored from the app.',
        'de': '{count} Fotos werden verarbeitet. Jedes Original wird durch sein geprüftes Ergebnis ersetzt und nach Abschluss des Stapels endgültig gelöscht. Das lässt sich nicht rückgängig machen.\n\nWird der Stapel vorher angehalten, bleiben die Originale in „FX JPEG — Originale“ und lassen sich in der App wiederherstellen.',
        'fr': '{count} photos seront traitées. Chaque original est remplacé par son résultat vérifié, puis supprimé définitivement à la fin du lot. Cette action est irréversible.\n\nSi vous arrêtez le lot avant la fin, les originaux restent dans « FX JPEG — Originale » et peuvent être restaurés depuis l’application.',
        'es': 'Se procesarán {count} fotos. Cada original se reemplaza por su resultado verificado y se borra definitivamente al terminar el lote. No se puede deshacer.\n\nSi detienes el lote antes del final, los originales quedan en «FX JPEG — Originale» y se pueden restaurar desde la aplicación.',
        'it': 'Verranno elaborate {count} foto. Ogni originale viene sostituito dal risultato verificato ed eliminato definitivamente a fine lotto. Non si può annullare.\n\nSe interrompi il lotto prima della fine, gli originali restano in «FX JPEG — Originale» e si possono ripristinare dall’app.',
    },
    'msg_undo_title': {
        'ro': 'Readuci originalele?', 'en': 'Restore the originals?',
        'de': 'Originale wiederherstellen?', 'fr': 'Restaurer les originaux ?',
        'es': '¿Restaurar los originales?', 'it': 'Ripristinare gli originali?',
    },
    'msg_undo_body': {
        'ro': 'Se readuc originalele a {count} fotografii din ultimul lot, în locul rezultatelor. Copiile de siguranță se mută înapoi.',
        'en': 'The originals of {count} photos from the last batch replace their results. The backups are moved back.',
        'de': 'Die Originale von {count} Fotos aus dem letzten Stapel ersetzen die Ergebnisse. Die Sicherungen werden zurückverschoben.',
        'fr': 'Les originaux de {count} photos du dernier lot remplacent les résultats. Les copies de sécurité sont replacées.',
        'es': 'Los originales de {count} fotos del último lote sustituyen a los resultados. Las copias de seguridad vuelven a su sitio.',
        'it': 'Gli originali di {count} foto dell’ultimo lotto sostituiscono i risultati. Le copie di sicurezza tornano al loro posto.',
    },
    'msg_stopping_title': {
        'ro': 'Se oprește', 'en': 'Stopping', 'de': 'Wird beendet',
        'fr': 'Arrêt en cours', 'es': 'Deteniendo', 'it': 'Interruzione',
    },
    'msg_stopping_body': {
        'ro': 'Procesarea nu s-a oprit încă. Încearcă din nou într-o clipă.',
        'en': 'Processing has not stopped yet. Try again in a moment.',
        'de': 'Die Verarbeitung ist noch nicht beendet. Versuche es gleich noch einmal.',
        'fr': 'Le traitement n’est pas encore arrêté. Réessayez dans un instant.',
        'es': 'El procesamiento aún no se ha detenido. Inténtalo de nuevo en un momento.',
        'it': 'L’elaborazione non è ancora terminata. Riprova tra un istante.',
    },
    'about_title': {
        'ro': 'Despre FX JPEG', 'en': 'About FX JPEG', 'de': 'Über FX JPEG',
        'fr': 'À propos de FX JPEG', 'es': 'Acerca de FX JPEG', 'it': 'Informazioni su FX JPEG',
    },
    'about_version': {
        'ro': 'Versiunea {version}', 'en': 'Version {version}', 'de': 'Version {version}',
        'fr': 'Version {version}', 'es': 'Versión {version}', 'it': 'Versione {version}',
    },
    'about_description': {
        'ro': 'Micșorează fișiere JPEG pe calculatorul tău, în patru trepte: de la Lossless la Bun. Fără cont, fără upload.',
        'en': 'Shrinks JPEG files on your computer in four levels, from Lossless to Good. No account, no upload.',
        'de': 'Verkleinert JPEG-Dateien auf deinem Computer in vier Stufen, von Lossless bis Gut. Kein Konto, kein Upload.',
        'fr': 'Réduit les fichiers JPEG sur votre ordinateur en quatre niveaux, de Lossless à Bon. Sans compte, sans envoi.',
        'es': 'Reduce archivos JPEG en tu equipo en cuatro niveles, de Lossless a Bueno. Sin cuenta, sin subidas.',
        'it': 'Riduce i file JPEG sul tuo computer in quattro livelli, da Lossless a Buono. Nessun account, nessun upload.',
    },
    'about_close': {
        'ro': 'Închide', 'en': 'Close', 'de': 'Schließen',
        'fr': 'Fermer', 'es': 'Cerrar', 'it': 'Chiudi',
    },
    'quit': {
        'ro': 'Ieși din FX JPEG', 'en': 'Quit FX JPEG', 'de': 'FX JPEG beenden',
        'fr': 'Quitter FX JPEG', 'es': 'Salir de FX JPEG', 'it': 'Esci da FX JPEG',
    },
    'eta_seconds': {
        'ro': 'încă ~{n} s',
        'en': '~{n} s left',
        'de': 'noch ~{n} s',
        'fr': 'encore ~{n} s',
        'es': 'quedan ~{n} s',
        'it': 'ancora ~{n} s',
    },
    'eta_minutes': {
        'ro': 'încă ~{n} min',
        'en': '~{n} min left',
        'de': 'noch ~{n} min',
        'fr': 'encore ~{n} min',
        'es': 'quedan ~{n} min',
        'it': 'ancora ~{n} min',
    },
    'work_reading': {
        'ro': 'Citesc fotografia', 'en': 'Reading the photo', 'de': 'Lese das Foto',
        'fr': 'Lecture de la photo', 'es': 'Leyendo la foto', 'it': 'Leggo la foto',
    },
    'work_compare': {
        'ro': 'Compar {label} · {counts}', 'en': 'Comparing {label} · {counts}',
        'de': 'Vergleiche {label} · {counts}', 'fr': 'Comparaison {label} · {counts}',
        'es': 'Comparando {label} · {counts}', 'it': 'Confronto {label} · {counts}',
    },
    'work_pixels': {
        'ro': 'Verific pixelii · {label}', 'en': 'Checking pixels · {label}',
        'de': 'Prüfe Pixel · {label}', 'fr': 'Vérification des pixels · {label}',
        'es': 'Verificando píxeles · {label}', 'it': 'Verifico i pixel · {label}',
    },
    'work_resizing': {
        'ro': 'Redimensionez și recodez', 'en': 'Resizing and re-encoding',
        'de': 'Skaliere und kodiere neu', 'fr': 'Redimensionnement et réencodage',
        'es': 'Redimensionando y recodificando', 'it': 'Ridimensiono e ricodifico',
    },
    'work_searching': {
        'ro': 'Caut calitatea',
        'en': 'Searching for quality',
        'de': 'Suche die Qualität',
        'fr': 'Recherche de la qualité',
        'es': 'Buscando la calidad',
        'it': 'Cerco la qualità',
    },
    'work_verifying': {
        'ro': 'Verific rezultatul final', 'en': 'Checking the final result',
        'de': 'Prüfe das Endergebnis', 'fr': 'Vérification du résultat final',
        'es': 'Verificando el resultado final', 'it': 'Verifico il risultato finale',
    },
    'work_saving': {
        'ro': 'Salvez rezultatul verificat', 'en': 'Saving the verified result',
        'de': 'Speichere das geprüfte Ergebnis', 'fr': 'Enregistrement du résultat vérifié',
        'es': 'Guardando el resultado verificado', 'it': 'Salvo il risultato verificato',
    },
    'state_optimized': {
        'ro': 'Optimizat', 'en': 'Optimized', 'de': 'Optimiert',
        'fr': 'Optimisé', 'es': 'Optimizado', 'it': 'Ottimizzato',
    },
    'state_resized': {
        'ro': 'Redimensionat', 'en': 'Resized', 'de': 'Skaliert',
        'fr': 'Redimensionné', 'es': 'Redimensionado', 'it': 'Ridimensionato',
    },
    'state_same': {
        'ro': 'Copie identică', 'en': 'Identical copy', 'de': 'Identische Kopie',
        'fr': 'Copie identique', 'es': 'Copia idéntica', 'it': 'Copia identica',
    },
    'state_already': {
        'ro': 'Deja optimizat', 'en': 'Already optimized', 'de': 'Bereits optimiert',
        'fr': 'Déjà optimisé', 'es': 'Ya optimizado', 'it': 'Già ottimizzato',
    },
    'state_try_visual': {
        'ro': 'Deja optimizat — încearcă Echilibrat',
        'en': 'Already optimized — try Balanced',
        'de': 'Bereits optimiert — probiere Ausgewogen',
        'fr': 'Déjà optimisé — essayez Équilibré',
        'es': 'Ya optimizado — prueba Equilibrado',
        'it': 'Già ottimizzato — prova Bilanciato',
    },
    'err_not_jpeg': {
        'ro': 'Nu este un JPEG valid',
        'en': 'Not a valid JPEG',
        'de': 'Kein gültiges JPEG',
        'fr': 'JPEG non valide',
        'es': 'No es un JPEG válido',
        'it': 'JPEG non valido',
    },
    'err_verify': {
        'ro': 'Rezultatul n-a trecut verificarea',
        'en': 'The result failed verification',
        'de': 'Prüfung nicht bestanden',
        'fr': 'Échec de la vérification',
        'es': 'No superó la verificación',
        'it': 'Verifica non superata',
    },
    'err_changed': {
        'ro': 'Fișierul s-a modificat',
        'en': 'The file changed',
        'de': 'Datei wurde geändert',
        'fr': 'Le fichier a changé',
        'es': 'El archivo cambió',
        'it': 'Il file è cambiato',
    },
    'err_backup': {
        'ro': 'Problemă la copia de siguranță',
        'en': 'Backup problem',
        'de': 'Problem mit der Sicherung',
        'fr': 'Problème de sauvegarde',
        'es': 'Problema con la copia',
        'it': 'Problema con il backup',
    },
    'err_engine': {
        'ro': 'Motor lipsă: reinstalează',
        'en': 'Engine missing: reinstall',
        'de': 'Engine fehlt: neu installieren',
        'fr': 'Moteur absent : réinstallez',
        'es': 'Falta el motor: reinstala',
        'it': 'Motore mancante: reinstalla',
    },
    'err_edge': {
        'ro': 'Dimensiune nepotrivită',
        'en': 'Unsuitable size',
        'de': 'Ungültige Größe',
        'fr': 'Dimension non valide',
        'es': 'Tamaño no válido',
        'it': 'Dimensione non valida',
    },
    'err_metadata': {
        'ro': 'Metadate prea mari',
        'en': 'Metadata too large',
        'de': 'Metadaten zu groß',
        'fr': 'Métadonnées trop grandes',
        'es': 'Metadatos demasiado grandes',
        'it': 'Metadati troppo grandi',
    },
    'err_name': {
        'ro': 'Nume ocupat',
        'en': 'No free file name',
        'de': 'Kein freier Dateiname',
        'fr': 'Aucun nom libre',
        'es': 'Sin nombre libre',
        'it': 'Nessun nome libero',
    },
    'err_symlink': {
        'ro': 'Legătură simbolică',
        'en': 'Symbolic link',
        'de': 'Symbolischer Link',
        'fr': 'Lien symbolique',
        'es': 'Enlace simbólico',
        'it': 'Collegamento simbolico',
    },
    'err_disk_full': {
        'ro': 'Disc plin',
        'en': 'The disk is full',
        'de': 'Datenträger voll',
        'fr': 'Disque plein',
        'es': 'Disco lleno',
        'it': 'Disco pieno',
    },
    'err_permission': {
        'ro': 'Fără permisiune',
        'en': 'Permission denied',
        'de': 'Keine Berechtigung',
        'fr': 'Accès refusé',
        'es': 'Sin permiso',
        'it': 'Accesso negato',
    },
    'err_missing': {
        'ro': 'Fișierul lipsește',
        'en': 'File not found',
        'de': 'Datei fehlt',
        'fr': 'Fichier introuvable',
        'es': 'Falta el archivo',
        'it': 'File non trovato',
    },
    'state_error': {
        'ro': 'Eroare', 'en': 'Error', 'de': 'Fehler',
        'fr': 'Erreur', 'es': 'Error', 'it': 'Errore',
    },
    'help': {
        'ro': 'Ajutor', 'en': 'Help', 'de': 'Hilfe',
        'fr': 'Aide', 'es': 'Ayuda', 'it': 'Aiuto',
    },
    'help_guide': {
        'ro': 'Ghid de utilizare', 'en': 'User guide', 'de': 'Anleitung',
        'fr': 'Guide d’utilisation', 'es': 'Guía de uso', 'it': 'Guida all’uso',
    },
    'help_intro': {
        'ro': 'FX JPEG optimizează fotografiile direct pe calculator. Fără cont, fără încărcare.',
        'en': 'FX JPEG optimises your photos on your computer. No account, no upload.',
        'de': 'FX JPEG optimiert deine Fotos direkt auf deinem Computer. Kein Konto, kein Upload.',
        'fr': 'FX JPEG optimise vos photos sur votre ordinateur. Sans compte, sans envoi.',
        'es': 'FX JPEG optimiza tus fotos en tu equipo. Sin cuenta, sin subir nada.',
        'it': 'FX JPEG ottimizza le foto sul tuo computer. Nessun account, nessun caricamento.',
    },
    'help_steps': {
        'ro': ('1. Adaugă fotografii sau un folder întreg.\n'
               '2. Alege compresia: Lossless, Perfect, Echilibrat sau Bun.\n'
               '3. Spune unde se salvează rezultatele.\n'
               '4. Opțional, redimensionează la o latură maximă.\n'
               '5. Apasă Optimizează. Poți opri oricând. „Înlocuiește originalele” le șterge definitiv la finalul lotului.'),
        'en': ('1. Add photos or a whole folder.\n'
               '2. Pick the compression: Lossless, Perfect, Balanced or Good.\n'
               '3. Choose where the results are saved.\n'
               '4. Optionally resize to a maximum edge.\n'
               '5. Press Optimize. You can stop at any time. “Replace originals” deletes them when the batch finishes.'),
        'de': ('1. Fotos oder einen ganzen Ordner hinzufügen.\n'
               '2. Kompression wählen: Lossless, Perfekt, Ausgewogen oder Gut.\n'
               '3. Festlegen, wo die Ergebnisse gespeichert werden.\n'
               '4. Optional auf eine maximale Kantenlänge skalieren.\n'
               '5. Auf Optimieren klicken. Abbrechen geht jederzeit. „Originale ersetzen“ löscht sie nach dem Stapel.'),
        'fr': ('1. Ajoutez des photos ou un dossier entier.\n'
               '2. Choisissez la compression : Lossless, Parfait, Équilibré ou Bon.\n'
               '3. Indiquez où enregistrer les résultats.\n'
               '4. Facultatif : redimensionnez à un bord maximal.\n'
               '5. Cliquez sur Optimiser. Arrêt possible à tout moment. « Remplacer les originaux » les supprime à la fin.'),
        'es': ('1. Añade fotos o una carpeta completa.\n'
               '2. Elige la compresión: Lossless, Perfecto, Equilibrado o Bueno.\n'
               '3. Indica dónde se guardan los resultados.\n'
               '4. Opcional: redimensiona a un lado máximo.\n'
               '5. Pulsa Optimizar. Puedes detener cuando quieras. «Reemplazar originales» los borra al terminar.'),
        'it': ('1. Aggiungi foto o un’intera cartella.\n'
               '2. Scegli la compressione: Lossless, Perfetto, Bilanciato o Buono.\n'
               '3. Indica dove salvare i risultati.\n'
               '4. Facoltativo: ridimensiona a un lato massimo.\n'
               '5. Premi Ottimizza. Puoi interrompere quando vuoi. «Sostituisci gli originali» li elimina alla fine.'),
    },
    'help_version_title': {
        'ro': 'Versiune', 'en': 'Version', 'de': 'Version',
        'fr': 'Version', 'es': 'Versión', 'it': 'Versione',
    },
    'help_updates_body': {
        'ro': 'Actualizările apar pe pagina de versiuni GitHub, cu instalere pentru macOS, Windows și Linux.',
        'en': 'Updates appear on the GitHub releases page, with installers for macOS, Windows and Linux.',
        'de': 'Updates erscheinen auf der GitHub-Release-Seite, mit Installern für macOS, Windows und Linux.',
        'fr': 'Les mises à jour apparaissent sur la page des versions GitHub, avec des installateurs pour macOS, Windows et Linux.',
        'es': 'Las actualizaciones aparecen en la página de versiones de GitHub, con instaladores para macOS, Windows y Linux.',
        'it': 'Gli aggiornamenti compaiono nella pagina delle versioni su GitHub, con installer per macOS, Windows e Linux.',
    },
    'help_updates': {
        'ro': 'Pagina de versiuni', 'en': 'Releases page', 'de': 'Release-Seite',
        'fr': 'Page des versions', 'es': 'Página de versiones', 'it': 'Pagina delle versioni',
    },
    'help_check_updates': {
        'ro': 'Verifică actualizările', 'en': 'Check for updates',
        'de': 'Nach Updates suchen', 'fr': 'Rechercher des mises à jour',
        'es': 'Buscar actualizaciones', 'it': 'Cerca aggiornamenti',
    },
    'help_report_bug': {
        'ro': 'Raportă un bug', 'en': 'Report a bug',
        'de': 'Fehler melden', 'fr': 'Signaler un bug',
        'es': 'Reportar un error', 'it': 'Segnala un bug',
    },
    'update_title': {
        'ro': 'Actualizări', 'en': 'Updates', 'de': 'Updates',
        'fr': 'Mises à jour', 'es': 'Actualizaciones', 'it': 'Aggiornamenti',
    },
    'update_current': {
        'ro': 'Versiunea instalată: {current}', 'en': 'Installed version: {current}',
        'de': 'Installierte Version: {current}', 'fr': 'Version installée : {current}',
        'es': 'Versión instalada: {current}', 'it': 'Versione installata: {current}',
    },
    'update_available': {
        'ro': 'Este disponibilă versiunea {version}.', 'en': 'Version {version} is available.',
        'de': 'Version {version} ist verfügbar.', 'fr': 'La version {version} est disponible.',
        'es': 'La versión {version} está disponible.', 'it': 'La versione {version} è disponibile.',
    },
    'update_none': {
        'ro': 'Ai cea mai nouă versiune ({current}).', 'en': 'You have the newest version ({current}).',
        'de': 'Du hast die neueste Version ({current}).',
        'fr': 'Vous avez la version la plus récente ({current}).',
        'es': 'Tienes la versión más reciente ({current}).',
        'it': 'Hai la versione più recente ({current}).',
    },
    'update_unreachable': {
        'ro': 'Verificarea a eșuat: {error}', 'en': 'The check failed: {error}',
        'de': 'Die Prüfung ist fehlgeschlagen: {error}',
        'fr': 'La vérification a échoué : {error}',
        'es': 'La comprobación falló: {error}',
        'it': 'La verifica non è riuscita: {error}',
    },
    'update_notes': {
        'ro': 'Ce este nou', 'en': 'What is new', 'de': 'Was ist neu',
        'fr': 'Nouveautés', 'es': 'Novedades', 'it': 'Novità',
    },
    'update_downloading': {
        'ro': 'Se descarcă… {percent}%', 'en': 'Downloading… {percent}%',
        'de': 'Wird heruntergeladen… {percent} %', 'fr': 'Téléchargement… {percent} %',
        'es': 'Descargando… {percent} %', 'it': 'Download… {percent} %',
    },
    'update_speed': {
        'ro': 'Viteza: {speed} KB/s', 'en': 'Speed: {speed} KB/s',
        'de': 'Geschwindigkeit: {speed} KB/s', 'fr': 'Vitesse : {speed} Ko/s',
        'es': 'Velocidad: {speed} KB/s', 'it': 'Velocità: {speed} KB/s',
    },
    'update_eta': {
        'ro': 'ETA: {eta} sec', 'en': 'ETA: {eta} sec',
        'de': 'ETA: {eta} sec', 'fr': 'EPT : {eta} s',
        'es': 'ETA: {eta} sec', 'it': 'ETA: {eta} sec',
    },
    'update_cancel': {
        'ro': 'Anulează', 'en': 'Cancel',
        'de': 'Abbrechen', 'fr': 'Annuler',
        'es': 'Cancelar', 'it': 'Annulla',
    },
    'update_cancelling': {
        'ro': 'Se anulează…', 'en': 'Cancelling…',
        'de': 'Wird abgebrochen…', 'fr': 'Annulation…',
        'es': 'Cancelando…', 'it': 'Annullamento…',
    },
    'update_download': {
        'ro': 'Descarcă și deschide', 'en': 'Download and open',
        'de': 'Herunterladen und öffnen', 'fr': 'Télécharger et ouvrir',
        'es': 'Descargar y abrir', 'it': 'Scarica e apri',
    },
    'update_page': {
        'ro': 'Pagina versiunii', 'en': 'Release page', 'de': 'Release-Seite',
        'fr': 'Page de la version', 'es': 'Página de la versión',
        'it': 'Pagina della versione',
    },
    'update_ready': {
        'ro': 'Salvat în {folder}. Instalatorul s-a deschis.',
        'en': 'Saved to {folder}. The installer was opened.',
        'de': 'Gespeichert in {folder}. Der Installer wurde geöffnet.',
        'fr': 'Enregistré dans {folder}. L’installateur a été ouvert.',
        'es': 'Guardado en {folder}. Se abrió el instalador.',
        'it': 'Salvato in {folder}. L’installer è stato aperto.',
    },
    'update_extracted': {
        'ro': 'Despachetat în {folder}. Rulează instalatorul din acel folder.',
        'en': 'Extracted to {folder}. Run the installer inside that folder.',
        'de': 'Entpackt nach {folder}. Starte den Installer in diesem Ordner.',
        'fr': 'Extrait dans {folder}. Lancez l’installateur de ce dossier.',
        'es': 'Extraído en {folder}. Ejecuta el instalador de esa carpeta.',
        'it': 'Estratto in {folder}. Avvia l’installer in quella cartella.',
    },
    'update_failed': {
        'ro': 'Descărcarea a eșuat: {error}', 'en': 'The download failed: {error}',
        'de': 'Der Download ist fehlgeschlagen: {error}',
        'fr': 'Le téléchargement a échoué : {error}',
        'es': 'La descarga falló: {error}',
        'it': 'Il download non è riuscito: {error}',
    },
    'update_launch': {
        'ro': 'Este disponibilă versiunea {version}. O actualizezi acum?',
        'en': 'Version {version} is available. Update now?',
        'de': 'Version {version} ist verfügbar. Jetzt aktualisieren?',
        'fr': 'La version {version} est disponible. Mettre à jour maintenant ?',
        'es': 'La versión {version} está disponible. ¿Actualizar ahora?',
        'it': 'La versione {version} è disponibile. Aggiornare ora?',
    },
    'update_now': {
        'ro': 'Actualizează acum', 'en': 'Update now', 'de': 'Jetzt aktualisieren',
        'fr': 'Mettre à jour', 'es': 'Actualizar ahora', 'it': 'Aggiorna ora',
    },
    'update_later': {
        'ro': 'Mai târziu', 'en': 'Later', 'de': 'Später', 'fr': 'Plus tard',
        'es': 'Más tarde', 'it': 'Più tardi',
    },
    'update_no_asset': {
        'ro': 'Versiunea {version} nu are un instalator pentru acest sistem.',
        'en': 'Version {version} has no installer for this system.',
        'de': 'Version {version} hat keinen Installer für dieses System.',
        'fr': 'La version {version} n’a pas d’installateur pour ce système.',
        'es': 'La versión {version} no tiene instalador para este sistema.',
        'it': 'La versione {version} non ha un installer per questo sistema.',
    },
    'update_installed': {
        'ro': 'Versiunea {version} a fost instalată. Închide și redeschide FX JPEG.',
        'en': 'Version {version} was installed. Close and reopen FX JPEG.',
        'de': 'Version {version} wurde installiert. FX JPEG schließen und neu öffnen.',
        'fr': 'La version {version} a été installée. Fermez puis rouvrez FX JPEG.',
        'es': 'La versión {version} se instaló. Cierra y vuelve a abrir FX JPEG.',
        'it': 'La versione {version} è stata installata. Chiudi e riapri FX JPEG.',
    },
    'update_launching': {
        'ro': 'Instalatorul pornește. FX JPEG se închide pentru a putea înlocui fișierele.',
        'en': 'The installer is starting. FX JPEG will close so it can replace the files.',
        'de': 'Der Installer startet. FX JPEG wird geschlossen, damit die Dateien ersetzt werden können.',
        'fr': 'L’installateur démarre. FX JPEG va se fermer pour remplacer les fichiers.',
        'es': 'El instalador se está iniciando. FX JPEG se cerrará para reemplazar los archivos.',
        'it': 'L’installer sta partendo. FX JPEG si chiuderà per sostituire i file.',
    },
    'update_close_manual': {
        'ro': 'Închide FX JPEG pentru ca instalatorul să poată continua.',
        'en': 'Close FX JPEG so the installer can continue.',
        'de': 'FX JPEG schließen, damit der Installer fortfahren kann.',
        'fr': 'Fermez FX JPEG pour que l’installateur puisse continuer.',
        'es': 'Cierra FX JPEG para que el instalador pueda continuar.',
        'it': 'Chiudi FX JPEG per consentire all’installer di continuare.',
    },
}

_codes = {code for code, _ in LANGUAGES}
_language = LANGUAGES[0][0]


def set_language(code):
    '''Pick the interface language; unknown codes keep the current one.'''
    global _language
    if code in _codes:
        _language = code
    return _language


def language():
    return _language


def t(key, **values):
    '''The copy for one key in the current language, with placeholders filled.'''
    entry = STRINGS.get(key)
    if entry is None:
        return key
    text = entry.get(_language) or entry['ro']
    return text.format(**values) if values else text

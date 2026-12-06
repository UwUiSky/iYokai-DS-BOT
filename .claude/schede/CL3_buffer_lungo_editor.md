# Scheda CL3 — Buffer lungo, due tasti, editor dei momenti salienti (iYokai Desktop, #108)

Ramo `feat/clip-editor`, copia `/home/user/wt-clip-editor`. Solo programma Desktop (nessuna rotta nuova del bot:
la condivisione resta quella di CL2, D159). Parte da CL1 (`desktop/iyokai_desktop/clip*.py`, `gui/pagine/clip.py`).

Richiesta dell'owner (06/12/2026): buffer di 10–15 minuti; un tasto per la clip rapida (es. F10) e un tasto per
i momenti salienti (es. F11) che apre l'editor di iYokai Desktop, dove si scelgono una o più parti, una parte più
grande, o si salva tutto il buffer.

## Voci

1. **Buffer lungo su disco.** `DURATE` diventa (30, 60, 120, 300, 600, 900) secondi; il buffer resta a segmenti da
   2 s su disco (mai in RAM). Prima di accendere: spazio libero ≥ 2× la stima (bitrate × durata, tutte le tracce),
   altrimenti errore `spazio_insufficiente` con i GB che servono. Cartella del buffer sceglibile (altro disco),
   di base quella dei dati. Nelle Impostazioni: la stima in GB accanto alla durata e una nota sulla scrittura
   continua sull'SSD (MB/s e GB all'ora). Bitrate del buffer per qualità (es. 1080p60 ~25 Mbit/s): mettilo in una
   tabella in `clip.py` con test.

2. **Due tasti.**
   - «Clip rapida» (di base `F10`): come oggi `clip_salva` con la durata breve scelta (30/60/120 s, impostazione a
     parte da quella del buffer).
   - «Momenti salienti» (di base `F11`): congela il buffer (sposta o collega con hard link i segmenti in una sessione
     `clip_sessioni/<data>/`, così il buffer nuovo riparte e niente si sovrascrive), segna l'istante premuto come
     segnalibro e apre l'editor in primo piano. Premuto più volte durante il gioco senza aprire l'editor? Scegli:
     un'opzione «apri subito l'editor / segna soltanto» (segna soltanto = segnalibri nella sessione, l'editor si
     apre dopo dalla pagina Clip). Di base: segna soltanto mentre un gioco è in primo piano a schermo intero,
     apri l'editor altrimenti. Scrivilo in DECISIONI.
   - `gui/windows.py` oggi vuole Ctrl/Alt/Win: ammetti anche F1–F24 da soli. Questi due tasti si registrano SOLO
     mentre il buffer è acceso (rubano il tasto a tutto il sistema: F11 serve ai browser). Nota chiara nelle
     Impostazioni e tasti cambiabili. Sempre RegisterHotKey, mai un hook della tastiera.

3. **Editor** (`gui/pagine/editor_clip.py` o finestra a parte): anteprima video (QtMultimedia, se c'è nel pacchetto;
   altrimenti miniature ogni N secondi da ffmpeg), linea del tempo con i segnalibri, più selezioni (aggiungi, sposta
   inizio/fine, elimina), «Salva le selezioni come clip separate», «Unisci le selezioni in una clip», «Salva tutto».
   Taglio senza ricodifica dove i segmenti lo permettono (al segmento di 2 s più vicino), con ricodifica precisa a
   scelta. Ogni clip salvata entra nella galleria e si condivide come in CL1/CL2 (compressione sotto 100 MB).
   Sessioni congelate: elenco nella pagina Clip, «Elimina sessione», cancellazione automatica dopo N giorni
   (impostazione, di base 3) e tetto di spazio.

4. Lingue: tutte le chiavi nuove nelle 10 lingue; ogni codice di errore con il suo `err_*` (c'è il cricchetto).

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la memoria `dev-web.md`.
- Non toccare `desktop/costruzione/` né `.github/workflows/` (ci lavora il ramo `feat/auto-installazione`).
- Comandi ffmpeg sempre come liste, mai shell. Test con ffmpeg vero dove c'è (`apt-get install -y ffmpeg` se manca).
- Qt: `QT_QPA_PLATFORM=offscreen`; usa `/home/user/wt-clip-desktop/.venv/bin/python` (ha PySide6).
- Autore commit `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #108`, nessuna riga di attribuzione.
- Solo i test delle voci e i cricchetti Desktop. Pubblica il ramo.
- Documenti: DECISIONI (prossimo numero libero dopo D160; il ramo auto-installazione potrebbe prendere D161: usa
  D162), SPEC D.14 (aggiorna), README del Desktop, VERIFICA_LIVE `DSK-CLIP` (aggiungi i passi), memoria.
- Rapporto finale breve: SHA, voci, test, rischi, passi da provare su Windows.

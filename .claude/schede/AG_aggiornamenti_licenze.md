# Scheda AG — Rilasci ospitati, aggiornamento automatico, licenza e integrità di iYokai Desktop (#108)

Ramo `feat/desktop-aggiornamenti`, copia `/home/user/wt-aggiorna`, database `iyokai_waggiorna`
(`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_waggiorna`). Decisione: **D163** (D161 = AU, D162 = CL3).

Richiesta dell'owner (06/12/2026): ospitare sul nostro server la build di ffmpeg; un aggiornamento automatico del
Desktop; controllo della licenza del programma e degli account, perché non venga clonato, duplicato, rubato o
manomesso.

Da dire chiaro (in DECISIONI e nel rapporto): nessun programma che gira sul PC di un altro è impossibile da
craccare. La protezione vera è che tutto ciò che vale passa dal servizio iYokai con il codice del dispositivo
legato all'account: una copia senza account non fa niente, una copia manomessa viene rifiutata dal servizio.
Il resto (firma, controllo dei file, Nuitka) alza molto il costo, non lo azzera.

## Voci

1. **Rilasci ospitati dal pannello** (`core/pannello/web_panel_rilasci.py` o simile, aiohttp già esistente).
   - Cartella `data/rilasci/` (creata da `core/utilita/cartelle.py`): `desktop/<versione>/iyokai-desktop-setup.exe`,
     `ffmpeg/<nome-zip>` e **il sorgente di ffmpeg** della stessa versione (GPL: chi distribuisce il binario deve
     offrire il sorgente corrispondente; mettilo accanto e citalo nella licenza).
   - `GET /scarica/<area>/<file>`: solo nomi in una lista ammessa letta dal manifesto (mai percorsi dal client,
     niente `..`), `Content-Length`, `ETag`, supporto `Range` (ripresa del download), limite per IP. File serviti
     a pezzi (`web.FileResponse`).
   - `costruisci.ps1`: prima prova il nostro indirizzo (variabile `IYOKAI_RILASCI_URL`, di base quello del pannello),
     poi BtbN come riserva; lo SHA-256 resta fisso nello script e vale per tutte e due.
   - `scripts/ospita_ffmpeg.sh` (o .py): scarica una volta la build fissata e il sorgente, controlla lo SHA, li mette
     in `data/rilasci/ffmpeg/`. Lo chiama anche `scripts/installa.sh` (passo facoltativo).

2. **Manifesto firmato** (Ed25519, `cryptography`).
   - `GET /api/desktop/versione?canale=stabile` (pubblico, limite per IP): `{"manifesto": <json>, "firma": <base64>}`.
     Manifesto: versione, data, canale, `minima` (sotto: obbligatorio aggiornare), file con nome, SHA-256, dimensione,
     URL relativo, note brevi per lingua, e l'elenco degli SHA dei file installati (per la voce 4).
   - Chiave privata MAI nel repository né sul server: la tiene l'owner. `scripts/firma_rilascio.py` (sul PC
     dell'owner o della costruzione): legge la chiave da un file indicato o da una variabile, firma il manifesto,
     scrive `manifesto.json` + `manifesto.sig`; `genera-chiavi` crea la coppia la prima volta e stampa solo la
     chiave pubblica. La chiave pubblica sta nel codice del Desktop (costante) e nel `.env` del bot per i controlli.
   - Il bot serve il manifesto così com'è (non lo firma lui).

3. **Aggiornamento automatico** (`desktop/iyokai_desktop/aggiornamenti.py` + pagina/avviso nella GUI).
   - Controllo all'avvio e ogni 6 ore; verifica la firma con la chiave pubblica incorporata (firma sbagliata = si
     ignora e si avvisa). Più nuovo: avviso con le note, «Aggiorna ora / Più tardi»; sotto `minima`: solo «Aggiorna».
   - Scarica l'installatore in una cartella temporanea con ripresa (`Range`), controlla SHA-256 e dimensione, poi
     lancia Inno Setup in silenzioso (`/VERYSILENT /SUPPRESSMSGBOXES /CLOSEAPPLICATIONS /RESTARTAPPLICATIONS` o
     equivalente) e chiude il programma. Se la costruzione è firmata (FIRMA.md) controlla anche Authenticode prima
     di lanciare. Mai eseguire un file che non ha passato i controlli. Niente aggiornamento a una versione più vecchia.
   - `iyokai-desktop.iss`: chiusura del programma in esecuzione e riapertura dopo l'aggiornamento.
   - Impostazione: canale `stabile`/`prova`, aggiornamento automatico sì/no (la `minima` vale sempre).

4. **Licenza, account e integrità** (bot + Desktop).
   - Ogni chiamata del Desktop manda `X-Iyokai-Versione` e `X-Iyokai-Build` (SHA del manifesto della sua versione,
     scritto nel programma in costruzione). Il servizio rifiuta con 426 `aggiornamento_richiesto` le versioni sotto la
     `minima` e con 403 `build_sconosciuta` le build che non sono in nessun manifesto firmato pubblicato.
   - Integrità sul PC: all'avvio il programma confronta lo SHA dei suoi file con quelli del manifesto firmato
     (copia salvata all'installazione, ricontrollata con la firma). File cambiati = «Installazione danneggiata o
     modificata: reinstalla» e le funzioni del servizio si fermano finché non è riparata (il pulsante scarica
     l'installatore come sopra).
   - Licenza legata all'account Discord (già c'è l'accoppiamento): tabella `desktop_licenze` (piano `gratis` per ora,
     `premium` dopo, stato, limite dispositivi: di base 3), revoca dall'owner (sottogruppo di `/owner`, passa dal
     guardiano dei limiti: un solo punto del codice, D16) e dal pannello. Un dispositivo in più oltre il limite: si
     deve togliere uno vecchio. Account in blacklist: tutti i dispositivi spenti.
   - Niente impronte invasive dell'hardware (privacy/GDPR): il dispositivo è il codice casuale già esistente nel
     keyring; al massimo l'impronta (hash con sale) del MachineGuid di Windows per riconoscere lo stesso PC, scritta
     nella privacy. Mai anti-cheat, driver o processi nascosti.
   - Costruzione: Nuitka già compila in C (scrivilo); aggiungi la licenza del programma (proprietaria, «tutti i
     diritti riservati», testo breve in it/en) nell'installatore come pagina da accettare, accanto alle licenze di
     terzi (ffmpeg GPL con il link al sorgente ospitato, PySide6 LGPL).

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md` e la memoria `dev-web.md`.
- Un altro agente lavora su `feat/clip-editor` (file delle clip del Desktop, `gui/windows.py`, impostazioni delle
  clip): non toccare i file `clip*`, `gui/pagine/clip.py`, `gui/windows.py`. Le lingue le tocchi pure (si uniscono).
- Nessun segreto nel repository; la chiave privata mai. Autore commit `Yokai Bot Dev <dev@yokai-bot.local>`,
  italiano, `Refs #108`, nessuna riga di attribuzione. Una voce per commit. Pubblica il ramo.
- Solo i test delle voci + cricchetti (Desktop, rotte del pannello, migrazioni, data_registry, i18n). Niente suite.
- Test: firma vera Ed25519 (manifesto buono, alterato, firma di un'altra chiave), download con Range e SHA sbagliato,
  rifiuto di percorsi strani, 426/403 delle versioni, integrità dei file, limite dei dispositivi, revoca.
- Documenti: DECISIONI D163, SPEC (nuova voce D.16), README del Desktop e del deploy, FIRMA.md, VERIFICA_LIVE
  (`DSK-AGGIORNA`: aggiornamento vero da una versione all'altra su Windows), privacy se tocchi il MachineGuid.
- Rapporto finale breve: SHA, voci, test, cosa deve fare l'owner (generare le chiavi, dove tenere la privata,
  come pubblicare un rilascio passo per passo), rischi.

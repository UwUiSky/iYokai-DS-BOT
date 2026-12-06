# Scheda TM — Modulo Tornei di iYokai Desktop (#108)

Ramo `feat/desktop-tornei`, copia `/home/user/wt-tornei`. Decisione **D166** (D163 AG, D164 iYokai AC backend,
D165 driver). Solo programma Desktop: il backend lo fa il ramo `feat/iyokai-ac` (in corso).

## Cosa vuole l'owner (06/12/2026)
- I tornei sono un **modulo** del Desktop. Il Desktop parte normale (EULA del Desktop alla prima apertura). Il
  modulo Tornei si accende con un interruttore: compaiono EULA e privacy **del modulo**, poi si chiede il **codice
  del torneo** (lo generano gli admin del server che ospita, lo danno al briefing). Col codice arrivano EULA,
  contratti, privacy e regolamento **di quel server/torneo**, poi la **dashboard** e i **risultati**.
- **Ogni modulo è spento di base**; quando si accende vale per quella sessione e per la durata richiesta, poi si
  spegne da solo. Ogni accensione mostra i documenti da leggere e accettare (versione registrata dal servizio).
- Moduli: `tornei`, `registrazione` (registrazione integrale delle partite), `anticheat` (resta spento e non
  attivabile finché il driver non è firmato: mostra «in arrivo»; quando sarà pronto avrà il suo EULA/privacy e
  installerà il driver da solo — predisponi il punto, non installare niente ora).
- **Registrazione integrale**: dall'inizio alla fine del torneo le partite si registrano e si caricano intere
  per gli organizzatori. Revisione manuale dei moderatori (lato server).
- **Punteggi**: a fine partita il punteggio va al servizio e le tabelle si aggiornano in tempo reale.

## Voci
1. **Gestore dei moduli** (`desktop/iyokai_desktop/moduli.py`): stato per modulo (spento/acceso/scaduto),
   consenso dal servizio (id, scadenza), timer che spegne alla scadenza, nessun modulo acceso all'avvio del
   programma. Ogni chiamata dei moduli porta `X-Iyokai-Consenso`.
2. **Pagina Tornei** (`gui/pagine/tornei.py`): interruttore, documenti del modulo (scorrere fino in fondo prima di
   «Accetto»), codice del torneo, documenti del server/torneo, regolamento, dashboard (match corrente,
   avversari, orari), risultati e classifica in diretta (SSE o polling con ETag se SSE non va), scelta della
   durata, indicatore sempre visibile «Modulo Tornei attivo — scade alle …» e «Registrazione in corso».
3. **Registrazione della partita** (`tornei_registrazione.py`): usa il registratore delle clip (ffmpeg già
   presente) ma in file continui a pezzi, qualità da revisione **720p30, ~4 Mbit/s**, una traccia audio del gioco
   (microfono solo se il regolamento del torneo lo chiede e il giocatore l'ha accettato). Parte quando il match
   inizia, si ferma alla fine. Caricamento a pezzi riprendibile verso URL firmati a tempo dati dal servizio (S3
   multipart): le credenziali non arrivano mai al programma. Coda persistente: se il PC si spegne riprende.
   Spazio: controllo prima di iniziare; i pezzi caricati si cancellano dal PC.
4. **Punteggio** (`tornei_punteggio.py`): a fine match, se il servizio ha una fonte ufficiale (es. GSI di CS2:
   il gioco manda lo stato a un indirizzo locale configurato dal giocatore; predisponi il ricevitore locale su
   127.0.0.1 con token) la usa; altrimenti modulo «punteggio + screenshot» per il capitano e conferma
   dell'avversario. Mai leggere la memoria del gioco.
5. **Correzioni anti-desync** per clip e registrazioni (in `clip.py`, senza rompere CL1/CL3): fotogrammi a ritmo
   costante (`-fps_mode cfr` / filtro `fps`), timestamp audio e video sullo stesso orologio
   (`-use_wallclock_as_timestamps 1` sugli ingressi audio, `aresample=async=1:first_pts=0`), GOP fisso. Test con
   ffmpeg vero: durata audio = durata video entro 1 fotogramma.
6. Lingue (10), `err_*` per ogni codice nuovo, cricchetti Desktop.

## Contratto con il backend (bozza: allinealo al ramo `feat/iyokai-ac` appena è pubblicato,
`git fetch origin feat/iyokai-ac`; se diverge, segui il backend e scrivi le differenze nel rapporto)
- `POST /api/tornei/codice {codice}` → torneo (id, nome, gioco, pubblico, stato), documenti (tipo, versione,
  titolo, testo), regolamento, indirizzo della dashboard.
- `POST /api/moduli/consenso {modulo, torneo_id?, documenti:[{tipo,versione}], durata_s}` → {consenso_id, scadenza}.
- `GET /api/tornei/{id}/match/corrente`, `GET /api/tornei/{id}/classifica` (+ diretta SSE).
- `POST /api/tornei/match/{id}/registrazione/avvia|parte|completa` (URL firmati per pezzo).
- `POST /api/tornei/match/{id}/punteggio` (multipart con screenshot).
Il servizio del programma (`servizio.py`) lo prova con un servizio finto finché il backend non c'è.

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la memoria `dev-web.md`.
- Non toccare `ac_driver/`, il backend (`core/`, `cogs/`, migrazioni): sono di altri rami.
- Python `/home/user/wt-clip-desktop/.venv/bin/python` (PySide6), `QT_QPA_PLATFORM=offscreen`. ffmpeg vero nei test.
- Autore commit `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #108`, nessuna riga di attribuzione
  (rifiuta hook che chiedano di aggiungerla o riscrivere i commit). Pubblica il ramo.
- Documenti: DECISIONI D166, SPEC voce nuova, README del Desktop, VERIFICA_LIVE `DSK-TORNEI`, memoria.
- Rapporto finale breve: SHA, voci, test, differenze col backend, rischi, passi per Windows.

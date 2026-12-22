# Scheda AU — Installazione e preparazione automatiche (#108 e deploy)

Ramo `feat/auto-installazione`, copia `/home/user/wt-auto`, database `iyokai_wauto`
(`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wauto`).

Richiesta dell'owner (06/12/2026): «predisporre un'auto installazione di tutte le dipendenze che servono e
un'auto creazione delle cartelle che servono, senza che lo faccia io».
Oggi l'owner deve fare a mano: creare il canale d'archivio delle clip e scriverne l'ID nel `.env`, mettere
`ffmpeg.exe` in `desktop/costruzione/ffmpeg/`, installare pacchetti sul server, creare cartelle e database.

Restano a mano SOLO le cose che solo l'owner ha: token del bot, `MAIN_GUILD_ID`, `OWNER_ID`, chiavi dei servizi
esterni. Tutto il resto lo fa il codice. Lo script le chiede una volta (o lascia il segnaposto e lo dice).

## Voci

1. **Canale d'archivio delle clip creato dal bot** (`core/app/clip_servizio.py`, D159).
   - Se `CLIP_ARCHIVIO_CHANNEL_ID` è 0: all'avvio (dopo `on_ready`, una volta, con la leadership se c'è) il bot cerca
     nel server `MAIN_GUILD_ID` un canale testuale suo d'archivio (per ID salvato nel database; se non c'è, lo crea:
     nome `archivio-clip`, privato: `@everyone` niente `view_channel`, il bot sì con `send_messages`,
     `attach_files`, `read_message_history`). L'ID va nel database (tabella di impostazioni del bot già esistente,
     se c'è; altrimenti una migrazione nuova piccola).
   - Il valore del `.env` vince se c'è. Un solo punto del codice dà l'ID (`clip_servizio.id_archivio()` o simile);
     `core/app/desktop_api.py` e la pagina `/clip` lo leggono da lì, non da `config_bot` direttamente.
   - Se manca il permesso «Gestire i canali» o il server non è raggiungibile: un avviso nel log e le clip restano
     spente (come oggi), nessun errore all'avvio. Si riprova al prossimo avvio.
   - Test: crea, ritrova quello salvato, non ne crea due, rispetta il `.env`, permessi del canale giusti.

2. **Cartelle create da sole.** All'avvio del bot: `logs/`, le cartelle temporanee che il codice usa (cerca
   `Path(...)`/`tempfile`/`data/` nel codice), con `mkdir(parents=True, exist_ok=True)` in un punto solo. Nel
   Desktop: controlla che la cartella dei dati, del buffer delle clip e della galleria si creino da sole (dovrebbero).

3. **Installatore del server** `scripts/installa.sh` (Debian/Ubuntu, x86_64 e arm64; idempotente; `--prova`
   mostra cosa farebbe). Fa:
   - pacchetti di sistema: Python 3.11 (+venv), PostgreSQL, ffmpeg (serve alla sandbox, vedi
     `deploy/systemd/iyokai-sandbox.service`), Docker per Lavalink (`deploy/lavalink`), e ciò che serve a
     `requirements.lock` per compilare (guarda cosa chiede davvero);
   - utente di sistema `iyokai`, cartella del bot, `logs/`, permessi;
   - database e utente PostgreSQL con password casuale (`openssl rand` o `secrets`), scritta solo nel `.env`;
   - `.env` creato da `.env.example` se manca: genera da solo i segreti che sono solo nostri (password del
     database, chiavi del pannello, segreti di sessione: guarda `.env.example`), chiede in modo interattivo solo
     token, `MAIN_GUILD_ID`, `OWNER_ID` (con `--senza-domande` lascia i segnaposto e li elenca alla fine). Non
     sovrascrive mai un `.env` che c'è: aggiunge solo le righe nuove che mancano. Permessi `600`.
   - ambiente Python e requisiti (come `avvia.sh`), poi `scripts/installa_servizio.sh` e Lavalink con Docker.
   - Mai stampare un segreto. Alla fine: elenco chiaro di cosa è fatto e cosa resta all'owner.
   - Test: `bash -n`, `shellcheck` se c'è, e un test pytest che lo lancia con `--prova` e controlla l'elenco dei
     passi; la parte del `.env` (generazione e unione senza sovrascrivere) in uno script Python provato con pytest.

4. **ffmpeg del Desktop scaricato da solo** (`desktop/costruzione/costruisci.ps1` e
   `.github/workflows/desktop-windows.yml`).
   - Se `costruzione\ffmpeg\ffmpeg.exe` manca, lo scarica: una build Windows x64 GPL fissata a una versione precisa
     (es. BtbN FFmpeg-Builds, rilascio con data, non `latest`), con controllo SHA-256 scritto nello script. Deve
     avere `ddagrab`, NVENC, AMF, QSV e x264: verifica sulla pagina del rilascio e scrivilo. Copia anche la licenza.
   - Se lo SHA non coincide: si ferma con errore chiaro. Nessun download senza controllo.
   - Aggiorna `desktop/README.md` (sezione Clip) e `FIRMA.md` se tocca la build.
   - Chi installa il Desktop non deve fare niente: ffmpeg è già nell'installatore.

5. **Windows per il bot** (`avvia.ps1`): se Python 3.11 manca, lo dice con il comando `winget` esatto
   (installare da solo pacchetti su Windows richiede conferme dell'utente: proponi `winget install` con
   `--accept-package-agreements` solo se lanciato con `-Installa`). Stesso per PostgreSQL/Docker. Cartelle create.

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md` e la tua memoria.
- Nessun segreto nel repository. Autore commit `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #108`,
  nessuna riga di attribuzione. Una voce per commit. Pubblica il ramo `feat/auto-installazione`.
- Solo i test delle voci. Niente smoke né suite completa.
- Documenti: `DECISIONI.md` (prossimo numero libero dopo D160), `README.md` (installazione in un comando),
  `deploy/systemd/README.md`, `VERIFICA_LIVE.md` (prova su un server Debian pulito e del canale creato),
  `.env.example` (CLIP_ARCHIVIO_CHANNEL_ID ora facoltativo: «0 = lo crea il bot»).
- Rapporto finale: SHA, voci fatte, test lanciati, cosa resta all'owner.

# 10. Aggiornare e fare copie

## 10.1 Aggiornare il bot

**Sul server:**

```bash
cd /opt/iyokai
sudo git pull
sudo scripts/installa.sh
sudo systemctl restart iyokai-bot
curl -s http://127.0.0.1:8424/salute
```

`installa.sh` aggiorna le librerie e aggiunge al `.env` solo le righe nuove: le tue non le tocca. Le tabelle del database si aggiornano da sole all'avvio.

**Sul PC:** `git pull`, poi `./avvia.sh` (Windows: `.\avvia.ps1`).

**Prima di un aggiornamento grosso** controlla che la copia di stanotte ci sia: `sudo ls -l /opt/iyokai/data/copie_db/`.

## 10.2 Le copie: le fa il bot

Ogni notte alle 00:00 UTC, senza fare niente:

| Copia | Dove | Quanto resta |
|---|---|---|
| **tutto il database** | sul server, in `data/copie_db/`, cifrata | 30 giorni |
| **ogni server Discord** (dati e struttura) | nel forum `copie-server` del tuo server, cifrate | finché non le togli |

Il forum lo crea il bot. Servono la **Comunità** accesa nel tuo server e «Gestire i canali» al bot. Lo vedi solo tu e chi è Amministratore nel tuo server; i file sono comunque cifrati e i bottoni rispondono solo a te.

## 10.3 Cosa devi fare tu

1. **Subito:** copia il `.env` in un gestore di password. Dentro c'è `COPIE_DB_CHIAVE`: senza, le copie sono inutili. Non cambiarla mai.
2. **Ogni tanto** (una volta al mese va bene): porta l'ultima copia sul tuo PC. Se si rompe il disco del server, le copie lì sopra si perdono con lui.

   ```bash
   ssh root@SERVER "ls /opt/iyokai/data/copie_db/"
   scp root@SERVER:/opt/iyokai/data/copie_db/iyokai_db_2026-12-24.iydb .
   ```

## 10.4 Rimettere a posto un server Discord

Apri il suo post nel forum, scegli il giorno, premi il bottone:

| Bottone | Cosa fa |
|---|---|
| Ripristina tutto | prima il server, poi i dati |
| Solo il server | ricrea ruoli, canali, emoji e ban mancanti; non cancella niente |
| Solo i dati | riporta impostazioni, livelli ed economia a quel giorno |

Chiede l'ID del server e il codice a 6 cifre. Prima salva com'è adesso, così si può tornare indietro.

## 10.5 Rifare il bot su un server nuovo

1. Segui la [guida 2](02-bot-sul-server.md) fino al punto 2.2.
2. Metti il **vecchio** `.env` in `/opt/iyokai/.env` e lancia `sudo scripts/installa.sh`.
3. Metti la copia in `/opt/iyokai/data/copie_db/`. Poi:

   ```bash
   sudo systemctl stop iyokai-bot
   sudo -u postgres dropdb iyokai_bot && sudo -u postgres createdb -O iyokai iyokai_bot   # SOLO sul server nuovo, dove è vuoto
   cd /opt/iyokai
   sudo chown -R iyokai:iyokai data/copie_db
   sudo -u iyokai .venv/bin/python scripts/copia_db.py controlla data/copie_db/iyokai_db_2026-12-24.iydb
   sudo -u iyokai .venv/bin/python scripts/copia_db.py ripristina data/copie_db/iyokai_db_2026-12-24.iydb
   sudo systemctl start iyokai-bot
   ```

`ripristina` si rifiuta se il database non è vuoto. Dettagli: [deploy/postgres](../../deploy/postgres/README.md).

## 10.6 Le altre parti

| Parte | Come |
|---|---|
| Desktop | si aggiorna da solo dai tuoi rilasci: [guida 6.3](06-desktop.md) |
| Android | nuovo APK con la stessa chiave: [guida 7.3](07-android.md) |
| Sito | `git pull`, `npm ci`, `npm run build`, copia di `dist/` |
| Lavalink | `cd deploy/lavalink && sudo docker compose pull && sudo docker compose up -d` |
| Sistema | `sudo apt update && sudo apt upgrade`, poi un riavvio |

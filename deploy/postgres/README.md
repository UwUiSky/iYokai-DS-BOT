# PostgreSQL locale per iYokai

Il database gira sulla stessa macchina del bot. Versione supportata: **PostgreSQL 16**, quella di
**Ubuntu 24.04** (D171), provata con `scripts/installa.sh`. Con il repository ufficiale si può usare anche la **19**
(uscita il 19/11/2026). La 14 non è più supportata (esce dal supporto il 12/11/2026).

La porta resta **solo su localhost**: il database non va mai esposto su Internet.

## Linux (consigliato: installazione normale, senza Docker)

```bash
# repository ufficiale di PostgreSQL (Debian / Ubuntu)
sudo apt install -y postgresql-common
sudo /usr/share/postgresql-common/pgdg/apt.postgresql.org.sh -y
sudo apt install -y postgresql-19

# utente e database del bot (la password è quella che metti nel .env)
sudo -u postgres psql -c "CREATE USER iyokai WITH PASSWORD 'una-password-lunga';"
sudo -u postgres psql -c "CREATE DATABASE iyokai_bot OWNER iyokai;"
```

Nel `.env` del bot:

```
DATABASE_URL=postgresql://iyokai:una-password-lunga@127.0.0.1:5432/iyokai_bot
```

Le tabelle si creano da sole al primo avvio del bot (`core/migrations/`).
PostgreSQL parte da solo all'accensione della macchina (servizio `postgresql`).

## Con Docker (alternativa)

```bash
cd deploy/postgres
export POSTGRES_PASSWORD='una-password-lunga'   # la stessa del DATABASE_URL
docker compose up -d
```

Utente `iyokai`, database `iyokai_bot`, dati nella cartella `deploy/postgres/dati` (fuori da git).
Con `DB_DOCKER=1` nel `.env`, lo script di avvio accende da solo questo container se il database non risponde.

## Windows

Installer ufficiale: https://www.postgresql.org/download/windows/ (versione 19).
Poi crea utente e database con pgAdmin o con `psql` come sopra.

## Copie di sicurezza

Le fa il bot da solo, ogni notte alle 00:00 UTC (l'una in Italia, le due con l'ora legale). Sono di due tipi (D234).

**La copia intera**, con tutti i server e i dati del bot. Resta solo sul tuo server:

- cifrata (AES-256-GCM) in `data/copie_db/`, un file per notte; dopo **30 giorni** si cancella;
- riletta per intero appena fatta; la domenica anche **ripristinata davvero** nel database `iyokai_bot_prova_copia`, che poi si svuota;
- se non riesce, ricevi un messaggio privato e il bot riprova ogni ora. Le vecchie si tolgono solo quando quella nuova è riuscita.

**La copia di ogni server Discord**, nel forum `copie-server` del tuo server (`MAIN_GUILD_ID`):

- il forum lo crea il bot da solo, privato: nessun ID da scrivere. Il tuo server deve avere la **Comunità attiva** (senza, Discord non
  permette i forum) e il bot il permesso «Gestire i canali». Lo vedi tu; lo vede anche chi ha il permesso Amministratore nel tuo server;
- un post per ogni server, con nome e ID. Ogni notte un messaggio con due copie cifrate: `server_…` (ruoli, canali, permessi, emoji,
  ban, membri con i loro ruoli) e `dati_…` (impostazioni, livelli, economia, casi, contenuti);
- non contengono indirizzi IP, chiavi, dati dell'anticheat, premium e log che scadono;
- le copie nel forum non scadono. Il post si cancella da solo quando si cancellano i dati di quel server (90 giorni dopo l'uscita del bot,
  o l'azzeramento chiesto dal proprietario);
- se un server non riesce, gli altri vanno avanti: ricevi un avviso e il bot riprova ogni ora.

**Ripristinare un server** lo puoi fare solo tu. Apri il suo post, scegli il giorno e premi il bottone sotto la copia:

| Bottone | Cosa fa |
|---|---|
| Ripristina tutto | Prima il server, poi i dati |
| Solo il server | Ricrea ruoli, canali, emoji e ban che mancano e rimette a posto quelli che ci sono. Non cancella niente |
| Solo i dati | Riporta i dati di iYokai a quel giorno. Casi e ticket più nuovi restano |

Chiede l'ID del server e il codice dell'app di autenticazione (`OWNER_TOTP_SECRET`). Prima di toccare qualcosa salva com'è adesso, così
puoi tornare indietro; se non riesce a salvare, si ferma. Alla fine scrive l'esito nel post.

- **Server distrutto e rifatto da zero:** invita il bot nel server nuovo e scrivi il suo ID. I dati si spostano lì e le impostazioni
  ritrovano ruoli e canali per nome. Vale solo se il bot non è più nel server vecchio.
- **Non torna:** i messaggi delle chat. I pannelli con i bottoni (ticket, ruoli, verifica) vanno pubblicati di nuovo.

Da preparare una volta:

1. `COPIE_DB_CHIAVE` nel `.env` (la crea `scripts/installa.sh`). **Non cambiarla mai**: le copie fatte prima non si aprirebbero più.
2. Il database di prova, se non c'è: `sudo -u postgres createdb -O iyokai iyokai_bot_prova_copia`.
3. **Una copia del file `.env` fuori dal server** (gestore di password): senza la chiave le copie non si aprono, e senza le altre
   chiavi i dati cifrati dentro il database restano illeggibili.
4. Ogni tanto porta l'ultima copia intera sul tuo PC: se si rompe il disco del server, quelle in `data/copie_db` si perdono con lui.
   Dal PC: `scp utente@server:/opt/iyokai/data/copie_db/iyokai_db_2026-12-24.iydb .`

`pg_dump` deve essere almeno della versione del server: con PostgreSQL in Docker installa anche `postgresql-client-19`.

### Riportare su il bot

Su un server nuovo, con il codice, `scripts/installa.sh` eseguito e il **vecchio** `.env` al suo posto (cambia solo la password in
`DATABASE_URL`, se è diversa). Metti la copia in `/opt/iyokai/data/copie_db/`, poi:

```bash
sudo systemctl stop iyokai-bot
sudo -u postgres dropdb iyokai_bot && sudo -u postgres createdb -O iyokai iyokai_bot   # SOLO sul server nuovo: qui è vuoto
cd /opt/iyokai
sudo -u iyokai .venv/bin/python scripts/copia_db.py controlla data/copie_db/iyokai_db_2026-12-24.iydb
sudo -u iyokai .venv/bin/python scripts/copia_db.py ripristina data/copie_db/iyokai_db_2026-12-24.iydb
sudo systemctl start iyokai-bot
```

`ripristina` si rifiuta se il database non è vuoto: non può cancellare niente. Dopo un ripristino intero vanno rifatte le
cancellazioni di dati chieste dagli utenti dopo la data della copia (nel ripristino di un singolo server ci pensa il bot).

### Passare a una versione nuova di PostgreSQL

Per passare da una versione all'altra (es. 16 → 19): `pg_dump` con il programma della versione **nuova**,
poi `pg_restore` sul server nuovo. Con la 19, i dump fatti con `standard_conforming_strings = off`
non si caricano: il valore di base è `on`, non cambiarlo.

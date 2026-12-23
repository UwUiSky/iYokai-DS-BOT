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

Le fa il bot da solo, ogni notte (tra le 3 e le 4 in Italia), e le tiene **30 giorni** (D234):

- cifrate (AES-256-GCM) in `data/copie_db/`, e a pezzi nel canale Discord scritto in `COPIE_DB_CANALE_ID`;
- rilette per intero appena fatte; la domenica anche **ripristinate davvero** nel database `iyokai_bot_prova_copia`, che poi si svuota;
- se una copia non riesce, l'owner riceve un messaggio privato e si riprova ogni ora. Le copie vecchie si tolgono solo quando
  quella nuova è riuscita.

Da preparare una volta:

1. Un canale di testo privato: `@everyone` senza «Vedere il canale»; il bot con «Vedere il canale», «Inviare messaggi»,
   «Allegare file» e «Leggere la cronologia». Il suo ID va in `COPIE_DB_CANALE_ID`. Gli amministratori del server lo vedono
   comunque: il file è cifrato, ma lo potrebbero cancellare. Il bot ti avvisa se lo vede qualcun altro.
2. `COPIE_DB_CHIAVE` nel `.env` (la crea `scripts/installa.sh`).
3. Il database di prova, se non c'è: `sudo -u postgres createdb -O iyokai iyokai_bot_prova_copia`.
4. **Una copia del file `.env` fuori dal server** (gestore di password): senza la chiave le copie non si aprono, e senza le altre
   chiavi i dati cifrati dentro il database restano illeggibili. Il bot non la manda su Discord apposta.

`pg_dump` deve essere almeno della versione del server: con PostgreSQL in Docker installa anche `postgresql-client-19`.

### Riportare su il bot

Su un server nuovo, con il codice, `scripts/installa.sh` eseguito e il **vecchio** `.env` al suo posto (cambia solo la password in
`DATABASE_URL`, se è diversa):

```bash
sudo systemctl stop iyokai-bot
sudo -u postgres dropdb iyokai_bot && sudo -u postgres createdb -O iyokai iyokai_bot   # SOLO sul server nuovo: qui è vuoto
cd /opt/iyokai
sudo -u iyokai .venv/bin/python scripts/copia_db.py scarica                 # l'ultima dal canale (o: scarica 2026-12-24)
sudo -u iyokai .venv/bin/python scripts/copia_db.py ripristina data/copie_db/iyokai_db_2026-12-24.iydb
sudo systemctl start iyokai-bot
```

`ripristina` si rifiuta se il database non è vuoto: non può cancellare niente. Dopo un ripristino vanno rifatte le cancellazioni
di dati chieste dagli utenti dopo la data della copia.

### Passare a una versione nuova di PostgreSQL

Per passare da una versione all'altra (es. 16 → 19): `pg_dump` con il programma della versione **nuova**,
poi `pg_restore` sul server nuovo. Con la 19, i dump fatti con `standard_conforming_strings = off`
non si caricano: il valore di base è `on`, non cambiarlo.

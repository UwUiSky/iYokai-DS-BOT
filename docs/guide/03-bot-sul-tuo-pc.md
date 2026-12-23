# 3. Il bot sul tuo PC

Per provare. Si spegne quando chiudi il programma. Usa bot e server **di prova**, non quelli veri: due copie accese con gli stessi token si disturbano.

Prima serve la [guida 1](01-account-e-chiavi.md).

## 3.1 Windows

1. Installa Git: <https://git-scm.com/download/win>, sempre «Next».
2. Apri **PowerShell** e scrivi:

   ```powershell
   git clone https://github.com/UwUiSky/iYokai-DS-BOT.git
   cd iYokai-DS-BOT
   powershell -ExecutionPolicy Bypass -File .\avvia.ps1 -Installa
   ```

   `-Installa` mette da solo Python 3.13, PostgreSQL e Docker, se mancano: **uno per volta**. Dopo ognuno dice di riaprire PowerShell: fallo, torna nella cartella e rilancia lo stesso comando.
3. Quando Python c'è, crea il file `.env` e si ferma dicendo cosa manca. Aprilo con `notepad .env` e vai ai punti 3.4 e 3.5.

Python a mano? <https://www.python.org/downloads/>: su Windows lo script vuole la **3.13**. Durante l'installazione spunta **Add python.exe to PATH**.

## 3.2 Linux

**Debian e Ubuntu**

```bash
sudo apt update
sudo apt install -y git curl python3 python3-venv python3-dev build-essential libffi-dev ffmpeg postgresql
python3 --version        # dalla 3.12 alla 3.14
```

**Arch**

```bash
sudo pacman -S --needed git curl python base-devel libffi ffmpeg postgresql
sudo -iu postgres initdb -D /var/lib/postgres/data     # solo la prima volta
sudo systemctl enable --now postgresql
```

## 3.3 macOS

Con [Homebrew](https://brew.sh):

```bash
brew install git python@3.13 ffmpeg postgresql@17
export PATH="$(brew --prefix postgresql@17)/bin:$PATH"
brew services start postgresql@17
```

Dove sotto trovi `sudo -u postgres psql`, su macOS scrivi `psql postgres`.

## 3.4 Il database

Scegli una password e usala due volte, qui e nel `.env`:

```bash
sudo -u postgres psql <<'SQL'
CREATE USER iyokai WITH PASSWORD 'scegli-una-password-lunga';
CREATE DATABASE iyokai_bot OWNER iyokai;
CREATE DATABASE iyokai_test OWNER iyokai;
SQL
```

Su Windows gli stessi comandi, dalla riga `CREATE USER` in giù, si scrivono nel programma **SQL Shell (psql)**. Le tabelle si creano da sole.

## 3.5 Il file `.env`

Linux e macOS:

```bash
git clone https://github.com/UwUiSky/iYokai-DS-BOT.git
cd iYokai-DS-BOT
python3 scripts/prepara_env.py prepara      # crea .env con le chiavi già generate
nano .env
```

Compila solo queste righe:

```ini
YOKAI_BOT_TOKEN=...
YOKAI_CREATOR_TOKEN=...
MUSIC_TOKEN_1=...
MUSIC_TOKEN_2=...
MUSIC_TOKEN_3=...
MUSIC_TOKEN_4=...
MUSIC_TOKEN_5=...
OWNER_ID=...
MAIN_GUILD_ID=...
DATABASE_URL=postgresql://iyokai:scegli-una-password-lunga@127.0.0.1:5432/iyokai_bot
ENVIRONMENT=development
OWNER_TOTP_SECRET=...
```

- Niente spazi intorno a `=`.
- Una password con simboli strani in `DATABASE_URL` crea problemi: usa lettere e numeri.
- `ENVIRONMENT=development` sblocca le funzioni premium per provarle. **Mai** sul bot vero: lì resta `production`.

`python3 scripts/prepara_env.py mancanti` dice cosa hai dimenticato. Se non stampa niente, è tutto a posto.

## 3.6 Accendere

| Sistema | Senza musica | Con la musica (serve Docker) |
|---|---|---|
| Linux, macOS | `./avvia.sh --senza-lavalink` | `./avvia.sh` |
| Windows | `.\avvia.ps1 -SenzaLavalink` | `.\avvia.ps1` |

La prima volta scarica le librerie: qualche minuto. Quando dice che è collegato, prova `/utility ping` su Discord. Per spegnere: `Ctrl+C`.

## 3.7 La musica

Serve **Lavalink**, un programma a parte. Con Docker acceso `avvia.sh` lo prepara da solo, con la password già scritta nel `.env`. Senza Docker, o per Spotify: [deploy/lavalink](../../deploy/lavalink/README.md).

Prossimo passo: [il pannello web](04-pannello-web.md).

# Guida all'avvio in locale (Arch Linux)

Questa guida ti porta, passo per passo, dal repository appena clonato a
**tutto iYokai acceso sul tuo PC Arch**: il bot, il database, il pannello
web, l'accoppiamento del Desktop e i test. Non è un deploy pubblico: è una
**simulazione completa della produzione sulla tua macchina**, con tutto in
locale e nessuna porta aperta su Internet.

> Per il deploy vero su un server Debian/Ubuntu c'è `scripts/installa.sh` (un
> comando solo). Qui invece si fa a mano, su Arch, per sviluppare e provare.

## Cosa gira su Arch e cosa no

| Parte | Su Arch? | Nota |
|---|---|---|
| Bot Discord (Python) | ✅ | il cuore: Parti 2–3 |
| PostgreSQL | ✅ | Parte 1 |
| Pannello web + API Desktop | ✅ | Parte 4 (serve per accoppiare il Desktop) |
| iYokai Desktop (finestra) | ✅ da sorgente | Parte 5 |
| Test (pytest) | ✅ | Parte 6 |
| Lavalink (musica) | ✅ con Docker | Parte 3, **facoltativo** |
| App Android (APK) | ✅ con JDK + SDK | Parte 7 |
| **iYokai AC (driver)** | ❌ | **solo Windows** (WDK + MSVC): Parte 8 |
| **Build .exe del Desktop** | ❌ | **solo Windows** (Nuitka + Inno Setup) |

---

## Parte 0 — Python 3.11

Il bot è provato e rilasciato su **Python 3.11** (lo usa anche la CI). Arch
di base ha Python 3.13: va bene per molte cose, ma per **simulare la
produzione** conviene usare proprio la 3.11. Il modo pulito, senza toccare il
Python di sistema e senza `root`, è **pyenv**.

```bash
# strumenti di compilazione per costruire Python
sudo pacman -S --needed base-devel openssl zlib xz tk libffi pyenv

# aggiungi pyenv alla shell (bash); per zsh usa ~/.zshrc
cat >> ~/.bashrc <<'EOF'
export PYENV_ROOT="$HOME/.pyenv"
command -v pyenv >/dev/null || export PATH="$PYENV_ROOT/bin:$PATH"
eval "$(pyenv init -)"
EOF
exec "$SHELL"

# installa la 3.11 e rendila attiva in questa cartella
pyenv install 3.11
cd ~/iYokai-DS-BOT        # la cartella del repository
pyenv local 3.11         # crea un file .python-version (non committarlo)
python --version         # deve dire 3.11.x
```

> **Scorciatoia (sconsigliata per la simulazione):** puoi usare il `python`
> di sistema di Arch (3.13). Il codice non usa sintassi legata a una versione
> e le dipendenze hanno le ruote per la 3.13, quindi *parte*. Ma non è ciò che
> gira in produzione: per le prove serie resta sulla 3.11.

---

## Parte 1 — PostgreSQL

```bash
sudo pacman -S --needed postgresql

# prima volta: inizializza il cluster
sudo -iu postgres initdb -D /var/lib/postgres/data

# accendi il servizio (e all'avvio della macchina)
sudo systemctl enable --now postgresql
```

Crea l'utente e i due database (uno per il bot, uno per i test):

```bash
sudo -u postgres psql <<'SQL'
CREATE USER iyokai WITH PASSWORD 'cambiami-password-lunga';
CREATE DATABASE iyokai_bot  OWNER iyokai;
CREATE DATABASE iyokai_test OWNER iyokai;
SQL
```

Le tabelle **si creano da sole** al primo avvio del bot e all'inizio dei test
(`core/migrations/`). Non devi caricare nessuno schema a mano.

> Se dopo un riavvio `psql` dà «connection refused»: `sudo systemctl start postgresql`.

---

## Parte 2 — Il bot

### 2.1 I bot su Discord (Developer Portal)

Il bot è una **flotta**: per partire servono **7 applicazioni Discord** (è un
requisito del codice, `core/base/config.py` si ferma se ne manca una):

| Token nel `.env` | Applicazione da creare | Obbligatorio |
|---|---|---|
| `YOKAI_BOT_TOKEN` | iYokai (principale) | sì |
| `YOKAI_CREATOR_TOKEN` | iYokai Creator | sì |
| `MUSIC_TOKEN_1`…`5` | iYokai Music 1…5 | sì (tutti e 5) |
| `YOKAI_MOD_TOKEN`, `NSFW_TOKEN`, `YOKAI_APP_TOKEN` | Mod / NSFW / App | no (lascia vuoti) |

Per ognuna: <https://discord.com/developers/applications> → **New
Application** → scheda **Bot** → **Reset Token** e copia il token.

Solo sul **principale**, scheda **Bot**, accendi i due interruttori:
**SERVER MEMBERS INTENT** e **MESSAGE CONTENT INTENT** (senza, non si
collega).

Invita i bot nel tuo server di prova (un server Discord tutto tuo). Per il
principale basta un link OAuth2 con lo scope `bot applications.commands` e i
permessi di amministratore per le prove. Prendi nota di:
- il **tuo** ID utente Discord → `OWNER_ID`
- l'**ID del server** di prova → `MAIN_GUILD_ID`
(attiva la Modalità sviluppatore su Discord per copiare gli ID col tasto destro).

### 2.2 Il file `.env`

```bash
cp .env.example .env
```

Apri `.env` e compila **solo** il minimo per partire (tutto il resto è
facoltativo e si accende da sé solo quando metti le chiavi):

```ini
# Ambiente: 'development' per un bot di PROVA (log più parlanti, /owner eval
# e premium sbloccato accesi da soli). Per SIMULARE la produzione: 'production'.
ENVIRONMENT=development

# Token (dal Developer Portal)
YOKAI_BOT_TOKEN=...
YOKAI_CREATOR_TOKEN=...
MUSIC_TOKEN_1=...
MUSIC_TOKEN_2=...
MUSIC_TOKEN_3=...
MUSIC_TOKEN_4=...
MUSIC_TOKEN_5=...

# Identità
OWNER_ID=il-tuo-id
MAIN_GUILD_ID=id-del-server-di-prova

# Database (la stessa password della Parte 1)
DATABASE_URL=postgresql://iyokai:cambiami-password-lunga@127.0.0.1:5432/iyokai_bot
```

> **Simulare la produzione:** metti `ENVIRONMENT=production`. Così `/owner
> eval`, `/owner shell` e il premium-per-tutti restano **spenti**, esattamente
> come sul server vero. Usa questo valore quando vuoi la prova fedele; usa
> `development` quando ti serve lo sblocco per provare le funzioni premium.

### 2.3 Avvio

Lo script fa tutto nell'ordine giusto (venv, requisiti, attesa del database,
Lavalink se c'è, poi il bot):

```bash
./avvia.sh --senza-lavalink      # musica spenta: il bot parte lo stesso
```

Oppure a mano, dentro il venv della Parte 0:

```bash
pip install -r requirements.lock
python main.py
```

Se manca una variabile obbligatoria il bot **si ferma subito** e dice quale.
Quando vedi che si collega e sincronizza i comandi, apri Discord e prova
`/utility info` nel tuo server.

---

## Parte 3 — Lavalink (musica, facoltativo)

La musica ha bisogno di un nodo **Lavalink 4.2.0+**. È facoltativo: senza, il
bot parte comunque e la musica si riattiva da sola quando Lavalink torna.

Il modo più semplice è Docker, con i file già pronti in `deploy/lavalink/`:

```bash
sudo pacman -S --needed docker docker-compose
sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"   # poi disconnettiti e riconnettiti

cd deploy/lavalink
docker compose up -d              # al primo giro scarica i plugin (qualche minuto)
cd ../..
```

Nel `.env` basta la password uguale a quella di `deploy/lavalink/application.yml`:

```ini
LAVALINK_HOST=127.0.0.1
LAVALINK_PORT=2333
LAVALINK_PASSWORD=la-stessa-di-application.yml
```

Poi avvia senza `--senza-lavalink`: `./avvia.sh` (con `DB_DOCKER=` vuoto, dato
che Postgres è un servizio di sistema). Lo script aspetta che Lavalink
risponda prima di partire.

---

## Parte 4 — Pannello web e accoppiamento del Desktop

Il pannello web (e con lui **l'API che accoppia il Desktop**,
`/api/desktop/accoppia`) parte **solo** se nel `.env` ci sono queste quattro
variabili. Senza, il log dice «Pannello web spento» e il Desktop non ha a chi
agganciarsi (è esattamente il messaggio *«Il servizio iYokai non risponde»*
che vedi nel programma).

```bash
# 1) una chiave segreta casuale (32+ caratteri)
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

Nel Developer Portal del bot **principale**, scheda **OAuth2**, copia
`CLIENT ID` e `CLIENT SECRET`, e aggiungi il redirect
`http://localhost:8422/callback`. Poi nel `.env`:

```ini
OAUTH2_CLIENT_ID=...
OAUTH2_CLIENT_SECRET=...
WEB_PANEL_SECRET_KEY=la-chiave-generata-sopra
WEB_PANEL_PUBLIC_URL=http://localhost:8422
WEB_PANEL_PORT=8422
WEB_PANEL_TRUSTED_PROXY=127.0.0.1,::1
```

Riavvia il bot: ora nel log leggi che il pannello è acceso su
`127.0.0.1:8422`. L'endpoint di accoppiamento è pubblico (senza login) e
risponde anche in `http` su localhost, quindi va bene per le prove.

> In **produzione** `WEB_PANEL_PUBLIC_URL` deve essere `https://…` dietro un
> reverse proxy (nginx) — qui in locale l'`http` su localhost basta.
> Il proxy deve riscrivere `X-Forwarded-For` e avere i tempi massimi: esempio nel README.

---

## Parte 5 — iYokai Desktop (la finestra)

Il Desktop è un programma a parte: **non importa il bot**, parla solo con la
sua API. Dalla cartella del repository:

```bash
pip install -r desktop/requisiti-gui.txt        # PySide6
python -m iyokai_desktop gui                      # apre la finestra
```

> Hai lanciato `python avvio_exe.py`: è l'entrypoint dell'exe Windows, ma
> funziona anche così. Il modo "da sviluppo" è `python -m iyokai_desktop gui`.

Alla prima apertura chiede **l'indirizzo del servizio**. Con il bot e il
pannello accesi (Parti 2 e 4), scrivi:

```
http://127.0.0.1:8422
```

Clicca **Collega**: compare un **codice breve** (`ABC-DEF`, vale 5 minuti).
Su Discord, nel tuo server, dai `/desktop collega` con quel codice e conferma.
Il Desktop salva il suo codice (che **non lascia il PC**) e sei dentro.

Se lasci il campo vuoto e clicchi Collega, dice «Manca l'indirizzo del
servizio»; se metti un indirizzo dove non risponde nessuno, dice «Il servizio
iYokai non risponde» — vuol dire che il bot/pannello a quell'indirizzo non è
acceso.

**Nota:** la cattura delle clip dallo schermo e le notifiche native sono solo
Windows. Su Arch la finestra, gli avvisi, i server, la traduzione e
l'accoppiamento funzionano; la registrazione dello schermo lo dice e resta
spenta.

---

## Parte 6 — I test

I test usano un PostgreSQL vero (il database `iyokai_test` della Parte 1) e
oggetti Discord finti ma fedeli: **non si collegano a Discord**.

```bash
pip install -r requirements-dev.txt
export DATABASE_URL="postgresql://iyokai:cambiami-password-lunga@127.0.0.1:5432/iyokai_test"

python3 scripts/smoke.py     # smoke mirato: solo i test legati ai file cambiati
python3 -m pytest -q          # suite completa (lunga: falla solo a lavoro finito)
```

Durante lo sviluppo usa lo **smoke** o i test del solo file su cui lavori
(es. `python3 -m pytest -q tests/test_ac_rischio.py`). La suite completa va
riservata alla fine, prima di un rilascio.

Test della finestra del Desktop (serve uno schermo finto):

```bash
pip install -r desktop/requisiti-prove-gui.txt
QT_QPA_PLATFORM=offscreen python3 -m pytest -q tests/test_desktop_gui_*.py
```

---

## Parte 7 — App Android (facoltativo)

```bash
sudo pacman -S --needed jdk17-openjdk
# SDK Android fuori dal repository (serve sdkmanager una volta)
export ANDROID_HOME=/home/$USER/android-sdk     # platforms;android-35, build-tools;35.0.0

cd android
./gradlew :app:testDebugUnitTest                 # test unitari (senza telefono)
./gradlew :app:assembleDebug                      # APK in app/build/outputs/apk/debug/
```

Per puntare l'app al tuo servizio di prova serve **https** (il telefono non
parla in chiaro): `./gradlew :app:assembleDebug -PiyokaiBase=https://indirizzo`.
Dettagli in `android/README.md`.

---

## Parte 8 — iYokai AC (driver) — solo Windows

Il driver anti-cheat (`ac_driver/`) è un driver in modalità kernel (KMDF) in
C, e si costruisce **solo su Windows** con WDK + Visual Studio (MSVC). Su Arch
**non si compila**. La verifica automatica gira nella CI
(`.github/workflows/ac-driver-windows.yml`, `windows-latest`). Le prove dal
vivo si fanno su una macchina Windows di laboratorio
(`revisione/03-verifica/VERIFICA_LIVE.md`, sezione AC).

---

## Problemi comuni

| Sintomo | Causa / rimedio |
|---|---|
| «Il servizio iYokai non risponde» nel Desktop | il bot/pannello non è acceso a quell'indirizzo. Accendi bot + pannello (Parti 2 e 4) e usa `http://127.0.0.1:8422`. |
| Il bot si ferma: `[CONFIG] ERRORE: manca …` | manca una variabile obbligatoria nel `.env` (token, OWNER_ID, MAIN_GUILD_ID, DATABASE_URL). |
| `connection refused` sul database | `sudo systemctl start postgresql`. |
| Il bot non si collega a Discord | mancano i due intent sul bot principale (Developer Portal → Bot). |
| «Pannello web spento» nel log | mancano le 4 variabili della Parte 4. |
| Lavalink non risponde | è facoltativo: avvia con `--senza-lavalink`, o controlla `docker compose ps` in `deploy/lavalink/`. |

---

## In breve (riepilogo comandi)

```bash
# una volta sola
sudo pacman -S --needed base-devel postgresql docker docker-compose jdk17-openjdk pyenv
sudo -iu postgres initdb -D /var/lib/postgres/data
sudo systemctl enable --now postgresql
pyenv install 3.11

# nel repository
cd ~/iYokai-DS-BOT
pyenv local 3.11
cp .env.example .env            # compila il minimo (Parte 2.2)
# + pannello web (Parte 4) se vuoi accoppiare il Desktop

# avvio
./avvia.sh --senza-lavalink     # bot + pannello
python -m iyokai_desktop gui    # Desktop (altro terminale)

# test
export DATABASE_URL="postgresql://iyokai:PWD@127.0.0.1:5432/iyokai_test"
python3 scripts/smoke.py
```

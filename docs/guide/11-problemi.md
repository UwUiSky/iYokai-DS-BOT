# 11. Se qualcosa non va

Il primo posto dove guardare sono i log: `journalctl -u iyokai-bot -e` sul server, la finestra del terminale sul PC. I problemi **dentro Discord** sono nella [wiki](../wiki/Problemi.md).

## All'avvio

| Messaggio o sintomo | Causa e rimedio |
|---|---|
| `[CONFIG] ERRORE: la variabile d'ambiente '…' è obbligatoria` | manca quella riga nel `.env`. `python3 scripts/prepara_env.py mancanti` le elenca tutte |
| `Improper token has been passed` | token sbagliato o cambiato: **Reset Token** e incolla quello nuovo |
| `PrivilegedIntentsRequired` | i due intent non sono accesi sul bot principale: [guida 1.3](01-account-e-chiavi.md) |
| `ripete un altro token` | hai incollato lo stesso token due volte |
| `connection refused` sul database | PostgreSQL è spento: `sudo systemctl start postgresql` |
| `password authentication failed` | la password in `DATABASE_URL` è diversa da quella dell'utente `iyokai` |
| `serve Python dalla 3.12 alla 3.14` | installa una versione adatta; se la cartella `.venv` è vecchia, cancellala |
| il servizio si riavvia di continuo | leggi il primo errore: `journalctl -u iyokai-bot -b` |

## Su Discord

| Sintomo | Rimedio |
|---|---|
| i comandi non compaiono | aspetta qualche minuto, poi `Ctrl+R`. L'invito deve avere `applications.commands` |
| i comandi `/owner` non ci sono | si vedono solo nel server scritto in `MAIN_GUILD_ID` |
| `/owner` chiede il codice e si rifiuta sempre | `OWNER_TOTP_SECRET` vuoto, oppure l'orologio del telefono o del server è sbagliato |
| il forum delle copie non nasce | accendi la **Comunità** nel tuo server e dai «Gestire i canali» al bot |

## Musica

| Sintomo | Rimedio |
|---|---|
| nessun brano parte | `cd deploy/lavalink && sudo docker compose ps`: deve essere «Up». Altrimenti `sudo docker compose logs lavalink` |
| hai acceso Lavalink dopo il bot | riavvia il bot |
| password diversa | `LAVALINK_PASSWORD` è una sola, nel `.env` |

## Pannello e programmi

| Sintomo | Rimedio |
|---|---|
| «Pannello web spento» nel log | manca una riga della [guida 4.2](04-pannello-web.md) |
| `Invalid OAuth2 redirect_uri` | il redirect nel portale Discord deve essere **identico** a `WEB_PANEL_PUBLIC_URL` + `/callback` |
| `502 Bad Gateway` | il bot è spento, o nginx punta alla porta sbagliata (8422) |
| Desktop: «Il servizio iYokai non risponde» | bot o pannello spenti a quell'indirizzo |
| il codice `ABC-DEF` non va | è scaduto (5 minuti): creane un altro |
| Android non si collega | serve https con un certificato valido |

## Compilazione

| Sintomo | Rimedio |
|---|---|
| `non e' la VERSIONE del programma` | cambia prima `VERSIONE` in `desktop/iyokai_desktop/__init__.py` |
| `Inno Setup (iscc) non trovato` | aggiungilo al PATH: [guida 6.2](06-desktop.md) |
| `SDK location not found` | `ANDROID_HOME` non è impostata |
| `msbuild` non riconosciuto | usa **Developer PowerShell for VS** |

## Chiedere aiuto

Apri un'[issue](https://github.com/UwUiSky/iYokai-DS-BOT/issues) con: cosa volevi fare, il comando, le ultime 20 righe del log. **Prima togli** token, password e indirizzi.

# 2. Il bot su un server

Alla fine il bot sarà acceso giorno e notte e si rialzerà da solo.

## Cosa serve

- Un server (VPS) con **Debian 13** o **Ubuntu 24.04** o più nuovi, x86_64 o ARM.
- Consigliati 4 GB di memoria e 40 GB di disco.
- I codici della [guida 1](01-account-e-chiavi.md).

Python, il database e tutto il resto li installa lo script.

## 2.1 Entrare nel server

Dal tuo computer, nel terminale (su Windows: PowerShell):

```bash
ssh root@INDIRIZZO_DEL_SERVER
```

Se il tuo utente non è `root`, metti `sudo` davanti ai comandi qui sotto.

## 2.2 Scaricare il bot

```bash
apt update && apt install -y git
git clone https://github.com/UwUiSky/iYokai-DS-BOT.git /opt/iyokai
cd /opt/iyokai
```

## 2.3 Guardare cosa farebbe (facoltativo)

```bash
sudo scripts/installa.sh --prova
```

Stampa i passi e non cambia niente.

## 2.4 Installare

```bash
sudo scripts/installa.sh
```

Ti chiede i 7 token, `OWNER_ID` e `MAIN_GUILD_ID`. I token non si vedono mentre li incolli: è normale. Poi, da solo:

1. installa Python, PostgreSQL, ffmpeg e Docker;
2. crea un utente apposta, senza password e senza poteri;
3. crea il file `.env` con i tuoi codici e **genera le chiavi di cifratura e le password**;
4. crea il database;
5. installa il motore della musica (Lavalink);
6. accende il servizio.

Alla fine c'è un riepilogo: **Fatto** e **Resta a te**.

Non hai tutti i token? Premi invio e continua: il servizio non parte finché mancano. Li aggiungi così:

```bash
sudo nano /opt/iyokai/.env        # salva con Ctrl+O, Invio; esci con Ctrl+X
sudo scripts/installa_servizio.sh
```

## 2.5 Completare il `.env`

```bash
sudo nano /opt/iyokai/.env
```

Aggiungi `OWNER_TOTP_SECRET` ([guida 1.5](01-account-e-chiavi.md)). Poi copia **tutto** il file nel gestore di password.

```bash
sudo systemctl restart iyokai-bot
```

## 2.6 Controllare

```bash
systemctl status iyokai-bot                  # deve dire: active (running)
curl -s http://127.0.0.1:8424/salute         # deve dire: "stato": "ok"
journalctl -u iyokai-bot -e                  # gli ultimi messaggi
```

Su Discord scrivi `/utility ping`, poi `/admin-bot setup guidato`. I comandi, la prima volta, possono metterci qualche minuto a comparire: riavvia Discord con `Ctrl+R`.

## 2.7 Mettere al sicuro il server

```bash
sudo apt install -y ufw
sudo ufw allow OpenSSH
sudo ufw enable
```

Se userai il pannello, aggiungi `sudo ufw allow 443/tcp` e `sudo ufw allow 80/tcp`. **Non aprire** 5432 (database), 2333 (musica) o 8420-8425: restano dentro il server.

## Ogni giorno

| Vuoi | Comando |
|---|---|
| riavviare | `sudo systemctl restart iyokai-bot` |
| spegnere | `sudo systemctl stop iyokai-bot` |
| leggere i log dal vivo | `journalctl -u iyokai-bot -f` |
| aggiornare | [guida 10](10-aggiornare-e-copie.md) |

Prossimo passo: [il pannello web](04-pannello-web.md).

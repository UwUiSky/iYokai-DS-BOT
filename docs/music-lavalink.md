# Musica: Lavalink, nodi pubblici e documentazione

I nodi pubblici scelti dal bot **non sono una fonte di verita'**: sono una
scelta operativa che cambia nel tempo. Nel codice non ce n'e' nessuno: si
mettono nel `.env` (`LAVALINK_NODES`). Per produzione, file locali e radio
propria serve un Lavalink tuo (`deploy/lavalink/`).

## Documentazione ufficiale

| Cosa | Dove |
|---|---|
| Lavalink v4 e sistema dei plugin | https://lavalink.dev/ |
| Plugin YouTube | https://github.com/lavalink-devs/youtube-source |
| LavaSrc (Spotify, Apple Music, Deezer) | https://github.com/topi314/LavaSrc |
| Elenchi di nodi della comunita' | https://lavalink.darrennathanael.com/ |
| Client Python usato dal bot | documentazione del pacchetto `wavelink` |

## Leggere cosa sa fare un nodo (`/v4/info`)

```bash
curl -s -H "Authorization: <password>" https://<nodo>/v4/info
```

- `version.semver`: deve essere **4.2.0 o successiva**. Il bot controlla
  da solo all'avvio e scarta i nodi piu' vecchi con un avviso nei log.
- `sourceManagers`: le sorgenti attive (`youtube`, `spotify`, `local`...).
  Un nodo pubblico che dichiara una sorgente non e' detto che la regga:
  provala con un `/music play`.
- `plugins`: nomi e versioni dei plugin installati.

## Controllo periodico dei nodi

```bash
python3 scripts/check_lavalink_nodes.py          # legge LAVALINK_NODES dal .env
python3 scripts/check_lavalink_nodes.py --strict # esce con errore se un nodo e' morto o vecchio
```

Scrive un WARNING per ogni nodo che non risponde, con password sbagliata o
sotto la 4.2.0. Utile in una CI o in un cron settimanale.

## Self-host

Guida, `docker-compose.yml` e `application.yml` (solo segnaposto) in
`deploy/lavalink/`. NodeLink (PerformanC) e' compatibile con l'API di
Lavalink: si aggiunge in `LAVALINK_NODES` come qualunque altro nodo.

## Rete isolata di Lavalink (D168)

`/music mondo radio` manda a Lavalink l'indirizzo di una stazione del catalogo radio. Il bot controlla il nome
(`url_e_sicuro`), ma Lavalink segue i redirect da solo: la difesa vera è la rete. Passi per chi gestisce il server:

1. Metti Lavalink in una rete docker dedicata (`docker network create --driver bridge lavalink_net`) e collega solo
   Lavalink e il bot a quella rete. Il bot raggiunge Lavalink per nome del servizio; nessun altro servizio sta lì.
2. Blocca da quella rete l'accesso agli indirizzi interni e ai metadati cloud, nella catena `DOCKER-USER`
   (sostituisci `<subnet>` con quella di `lavalink_net`):
   `iptables -I DOCKER-USER -s <subnet> -d 169.254.169.254 -j DROP`, e lo stesso per `10.0.0.0/8`, `172.16.0.0/12`,
   `192.168.0.0/16`, `127.0.0.0/8` e `100.64.0.0/10`. Poi una regola che accetta solo le risposte alla rete del bot.
3. Prova: da dentro il contenitore di Lavalink `curl -m 3 http://169.254.169.254/` deve fallire, mentre
   `curl -I https://example.org` deve riuscire.

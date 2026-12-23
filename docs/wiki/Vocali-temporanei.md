🇬🇧 [Read this page in English](Temporary-voice-channels.md)

# Vocali temporanei

Stanze vocali personali che nascono quando servono e spariscono quando sono vuote.

Tutti i comandi: [Comandi dei vocali](Comandi-Vocali.md).

## Come si configura

1. Accendi **Vocali temporanei** con `/admin-bot setup attiva`.
2. `/admin-vocali crea`: crea la categoria e il canale **generatore**. Se li hai già, usa `/admin-vocali setup`.
3. Prova: entra nel generatore. Nasce una stanza tua e ci vieni spostato.

Facoltativo:

- `/admin-vocali panel`: un bottone che crea la stanza senza spostare nessuno. Utile per PlayStation e telefono, dove lo spostamento a volte scollega.
- `/admin-vocali generatore`: altri generatori, ognuno con categoria, nome e limite suoi.
- `/admin-vocali opzioni`: modello del nome (`{utente}`, `{numero}`), stanze che nascono chiuse, registro delle azioni, una stanza vuota sempre pronta.
- `/admin-vocali piattaforme`: ruoli PC, Console e Mobile da mostrare agli altri.
- `/admin-vocali cap`: quante stanze al massimo.

**Il bot deve poter:** gestire i canali, spostare i membri e gestire i ruoli nella categoria.

## Per chi ha la stanza

Dai comandi o dai bottoni nella chat della stanza:

| Vuoi | Comando |
|---|---|
| cambiare nome o posti | `/vocali rename`, `/vocali limit` |
| chiuderla e riaprirla | `/vocali lock`, `/vocali unlock` |
| nasconderla | `/vocali nascondi` |
| far entrare o vietare qualcuno | `/vocali permit`, `/vocali deny` |
| mandare fuori qualcuno | `/vocali kick` |
| invitare | `/vocali invita` |
| scrivere cosa fate | `/vocali stato` |
| cederla | `/vocali transfer` |
| prenderla se il proprietario è uscito | `/vocali claim` |

## Cosa non fa

- Discord permette di cambiare il nome di un canale solo 2 volte ogni 10 minuti: la terza aspetta.
- 50 canali per categoria è il massimo di Discord: per di più servono altri generatori con altre categorie.
- Il proprietario della stanza non può chiudere fuori lo staff del server.

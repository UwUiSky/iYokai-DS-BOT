# Quaderno dei limiti e delle API

Il riferimento completo dei limiti è
`revisione/01-analisi/LIMITI.md`. Qui stanno i rilievi nuovi.

## Parte A — Limiti superati o ignorati

| Data | Dove | Limite | Numero | Cosa cambiare | Stato |
|---|---|---|---|---|---|
| 05/10 | `core/backup/restore_orchestrator.py` (`/restore-users`) | Chiamate dirette con `aiohttp`: saltano la gestione dei limiti di frequenza di discord.py | 50 richieste al secondo; blocco dell'IP a 10.000 errori in 10 minuti | Passare da `bot.http.request(Route(...))` | aperto (in #68) |
| 05/10 | `cogs/automod/automod.py` | Liste dei link senza tetto | embed 4096, menu 25 | Tetto alle voci e pagine | issue #133 |
| 05/10 | albero F7 (D24, `NUOVE_FUNZIONI.md` righe 36-55) | 8000 caratteri per comando | `/admin` 9241 con i dati di oggi (22 figli), `/security` 6973 | Dividere in 16 gruppi (`/gestione`, `/moduli`, `/automod`); test sui caratteri | proposto, vedi `revisione/02-piano/MAPPA_COMANDI_F7.md` |
| 05/10 | `main.py:300-306` | sync a ogni avvio; 200 creazioni/giorno/server | F7 crea al più 16 comandi nuovi | Sincronizzare solo se l'impronta dell'albero cambia; `/owner` solo nel server dell'owner (niente copia globale in sviluppo) | aperto |
| 11/10 | ramo `feat/f7-decoratore` (`main.py:304-319`) | sync a ogni avvio, senza impronta | albero globale 16 comandi + `/owner` nel server; 200 creazioni/giorno/server | Salvare l'hash dell'albero (`to_dict` ordinato) per globale e per server dell'owner; `tree.sync` solo se cambia. Albero misurato OK: 252 foglie, nessun limite superato | aperto |
| 30/11 | `cogs/user_app/messaggi.py:204-213` (Traduci, `_con_successivi`) | `history` dal client dell'app solo-utente: mai membro dei server, ogni uso fuori dal DM con l'app = 403 | 10.000 risposte 401/403/429 in 10 min bloccano l'IP di tutti i bot | Leggere la storia solo se `interaction.context.dm_channel`; test che lo fissa | aperto (rapporto `consiglio/rapporto_app_limiti.md`) |

## Parte B — Cosa l'API di Discord permette e discord.py no

Regola: la chiamata diretta sta in `core/base/discord_raw.py`, passa da
`bot.http.request(Route(...))`, ha un test e la nota "togliere quando
discord.py lo offre".

| Funzione | Cosa serve dall'API | discord.py 2.7.1 | Come farla oggi | Controllato il | Stato |
|---|---|---|---|---|---|
| Inviare un messaggio vocale | Messaggio con il segno "vocale" (8192), un solo allegato audio con `duration_secs` e `waveform` (base64, fino a 256 punti); niente testo, embed o bottoni; OGG Opus 48 kHz mono | Li legge (`Message.is_voice_message`), non li invia | Chiamata diretta. Catena provata il 05/10: sintesi → OGG Opus → forma d'onda (9 s = 36 KB) | 05/10/2026, sul codice installato. **Da confermare sulla pagina ufficiale prima del codice**: regole esatte e se vale anche nelle risposte alle interazioni | issue #142, disegno pronto (D22) |
| Comando `PRIMARY_ENTRY_POINT` (tipo 4) per le Activities | comando globale tipo 4 con `handler` | `launch_activity()` sì, il tipo 4 no; `tree.sync` sovrascrive in blocco | Prima di accendere le Activities provare che la sync non lo tolga | 30/11/2026, docs Application Commands | da provare |
| Opzione stringa su più righe | campo nuovo (changelog 11/09/2026), nome non scritto in pagina | no | Modale con `TextStyle.paragraph` | 30/11/2026 | aperto |

Da controllare al prossimo giro: cos'altro è nel registro delle
modifiche dell'API e manca in discord.py 2.7.1.

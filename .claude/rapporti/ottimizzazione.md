# Quaderno dell'ottimizzazione

Ogni rilievo ha una misura. "Da misurare" vuol dire: visto leggendo,
non ancora provato con i numeri.

| Data | Dove | Problema | Misura | Rimedio proposto | Stato |
|---|---|---|---|---|---|
| 04/10 | PERF-1 (`REVIEW.md`) | Una o più query al database per ogni messaggio | da misurare | Cache con tetto delle impostazioni lette a ogni messaggio | aperto |
| 04/10 | PERF-2 | `get_guild_setting` senza cache | da misurare | `BoundedCache` con scadenza, svuotata alla scrittura | aperto |
| 04/10 | PERF-3 | Tabelle che crescono senza limite | da misurare | Scadenza in `core/backup/retention_worker.py` | aperto |
| 04/10 | PERF-4 | Cicli vocali: 4–6 query al minuto per canale | da misurare | Una query sola per giro | aperto |
| 04/10 | PERF-5 | Chiamate al registro di controllo evitabili | da misurare | Usare l'evento che porta già il dato | aperto |
| 04/10 | PERF-6 | Calo settimanale e mensile fatto utente per utente | da misurare | Un solo `UPDATE` | aperto |
| 04/10 | PERF-7 | Feed scaricati uno alla volta | da misurare | Scaricamento in parallelo con tetto | aperto |
| 05/10 | `cogs/security/verify.py` | Configurazione letta dal database a ogni ingresso | da misurare | Cache con tetto | issue #133 |
| 20/12 | `core/app/clip_servizio.py:302` | Video della clip (fino a centinaia di MB) scritto sul disco nel ciclo degli eventi, 64 KB alla volta | disco lento = bot fermo per tutta la scrittura | open/write/close in `to_thread` | risolto R10a |
| 20/12 | `core/anticheat/ac_spazio_servizio.py:146`, `core/tornei/tornei_sessione_servizio.py:191` | open, close (flush), `os.replace`, `mkdir`, `unlink` nel ciclo; la write era già in thread | 5 chiamate al disco per pezzo | tutte in `to_thread` | risolto R10a |
| 20/12 | `core/tornei/tornei_sessione_servizio.py:278` | `pulisci_orfani` scorre tutte le cartelle dei tornei nel ciclo | cresce con tornei x giocatori | lettura e cancellazione in thread | risolto R10a |
| 20/12 | `core/app/clip_esterna.py:73` | `open` del video nel ciclo (aiohttp 3.14 lo legge già in un thread) | 1 open + 1 close per caricamento | open/close in `to_thread` | risolto R10a |
| 20/12 | `core/immagini/immagini_sandbox.py:264` | `os.path.exists` sul socket prima di connettersi | 0,7 µs (to_thread costa 89 µs) | tolto: la connessione dà già FileNotFoundError | risolto R10a |
| 20/12 | `cogs/music/player.py:2070` | `Path.resolve` della cartella inediti nel ciclo (comando dell'owner) | 26 µs su disco locale; senza tetto se la cartella è montata in rete | in `to_thread` | risolto R10a |
| 20/12 | `core/tornei/tornei_sessione_servizio.py:264` | `unlink` dei pezzi scaduti nel ciclo (ruff non lo vede) | 1 unlink per pezzo, a giro di pulizia | in `to_thread`, fuori scheda R10a | aperto |
| 20/12 | `core/backup/backup_mirror_dispatch.py:148` | Coda del mirror piena: controllo ogni 0,25 s finché la finestra 5/5 s si libera | fino a 20 risvegli per finestra e canale; il messaggio partiva fino a 0,25 s tardi | si dorme il tempo calcolato (`MirrorRateLimiter.attesa`): 1 risveglio | risolto R10a |
| 20/12 | `core/base/bot_ready.py:22` | 85 attese "bot pronto" che controllano ogni secondo fino a READY (minuti con molti server) | 85 risvegli/s all'avvio, fino a 1 s di ritardo | dopo il login si aspetta l'evento di discord.py; prima del login resta il controllo (l'evento non esiste) | risolto R10a |
| 20/12 | `cogs/moderation/actions.py:1650` | `timeout_massa` costruiva un embed per membro mai usato (il riepilogo lo fa `_chiudi_massa`) | 1 `lingua_risposta` + 1 embed in più per membro (fino a `MAX_UTENTI_MASSA`) | tolto | risolto R10a |
| 20/12 | `core/tornei/tornei_punteggi_servizio.py:184` | Bug: `salva_risultato` vuoto (risultato chiuso tra lettura e scrittura) ignorato, la dichiarazione sembrava riuscita | gara tra due richieste | `ac_risultato_gia_chiuso` | risolto R10a |
| 20/12 | `cogs/music/playlist.py:218` | Bug piccolo: «era nuova?» perso, sovrascrivere una playlist da link diceva «salvata» | - | messaggio «aggiornata» come `/music-playlist salva` | risolto R10a |
| 20/12 | `core/voce/voice_audio.py:47` | Dopo `proc.kill()` per tempo scaduto manca `await proc.wait()`: il processo resta da raccogliere e il trasporto aperto | 1 per sintesi scaduta | `await proc.wait()` dopo il kill | aperto |

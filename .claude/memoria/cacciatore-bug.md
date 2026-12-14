# Memoria di cacciatore-bug

## Aggiornata
14/12/2026 · caccia blocco e0075d60..ff20b6c5 (tornei D201/D202, Drive, immagini, voce), ramo caccia/giro6: 5 confermati (test in tests/test_caccia6_prove.py), 5 plausibili; righe in `rapporti/bug.md`.
14/12/2026 · caccia AC/tornei lato server (#179), ramo caccia/ac-server b0036ee3: 4 confermati (test che falliscono), 3 plausibili; righe in `rapporti/bug.md`.
14/12/2026 · caccia AC lato PC (main 4b5019f1): 5 confermati con test che falliscono in `caccia/ac-pc` 96df15a4, 4 plausibili; righe in `rapporti/bug.md`.
Cacce 06/12 e 07/12 (pannello, utilità, economia, backup, musica, moderazione, ticket/log, Desktop): `rapporti/caccia_*.md`.
Giri 16/10–01/11 (r7*, r8*, r9*, r10*, r12*): righe in `rapporti/bug.md`.

## In corso
- Niente a metà.

## Fatto
- Giri 28/09–16/10 (BUG-19…34, SEC-18…22, F1, giro-core, r3, r4-*, r6*, r7*): dettagli in `rapporti/bug.md`.
- 21–22/10: r8tkt, r8web, r8uti, r9nsfw, r9mod (fix elencati in `rapporti/bug.md`).
- 16/11 r3mus-coda: descrizioni en-US mancanti, mescola fisso acceso di nascosto, cerca solo ASCII, loop_all che rimette i brani tolti, in cima sparso dalla coda equa, stop che non spegne il mescola.
- 28/10 r10logt: aggiunti che leggono il ticket chiuso, Elimina su riaperto, eliminazione vecchia dopo riapertura, log ignora che nasconde ruoli/timeout/permessi, generatore privato copiato reso pubblico.

## Cose imparate
- AC (D197): ogni controllo «una volta sola» (giro T-10) lascia scoperto chi entra dopo; ogni check legato alla build va provato attraverso il ricambio (D187) e dopo la chiusura del torneo.
- AC PC: sigle SDDL dei file usano i valori DS (CC=1,DC=2,LC=4,SW=8,RP=0x10,WP=0x20). Comandi che CHIUDONO il servizio (PULIZIA): niente comando dopo. Programma elevato: ogni percorso dell'utente (clip, %TEMP%, %LOCALAPPDATA%) è EoP.
- Comandi che TOLGONO una sanzione (untimeout, unmute, unlock, warn togli): controllare gerarchia e permessi come quelli che la danno.
- Raccolte/code con tetto: cosa succede all'elemento che non entra (r12ai: messaggio perso). Cache con tetto: chi chiama la pulizia.
- Due client (Mod/principale): ogni oggetto in cache porta il SUO client; `http.*` via Mod salta i casi speciali di discord.py.
- Stato solo in memoria: chi lo svuota (evento spento, NF-04, riavvio). Cache «leggi, poi set» con await in mezzo: serve una versione.
- Difetti frequenti: leggi-poi-scrivi su saldi/contatori/tetti; risposte oltre i limiti; azioni fallite riportate come riuscite.
- Azioni fatte DAL bot non le vede l'anti-nuke: tetto proprio. Lavori nello scheduler legati a uno stato (ingresso, ticket chiuso): cancellarli quando lo stato torna indietro (`scheduler.cancel_for_channel`).
- Test di corsa: `tests/support/concorrenza.apri_connessioni`, provati togliendo il fix. `AsyncMock(side_effect=lambda: asyncio.sleep())` NON aspetta. `monkeypatch.setattr(asyncio, "sleep")` è globale.
- `Thread.permissions_for` = permessi del padre; thread archiviati non in `get_thread`. Contenuto citato/copiato: chi lo RICEVE.
- «Nascondi il canale a X»: guardare TUTTE le sovrascritture (utenti e ruoli aggiunti), non solo X. Bottoni persistenti rimasti dopo un cambio di stato: ricontrollare lo stato nel callback.
- Filtri «ignora» estesi: non devono mai nascondere eventi di sicurezza (ruoli, timeout, permessi, cancellazioni) — D34.
- Copia di permessi da un canale modello: unire, non sostituire, la sovrascrittura di @everyone.
- Regole con condizioni: valutarle in ordine; «ridai se tolto» senza tetto = ping-pong. Self-service: ricontrollare i permessi alla presa.
- Ordine blocchi: due cicli in parallelo, righe in ordine inverso. Migrazioni: confrontare i numeri con main e gli altri rami.
- Ogni tabella nuova: `tests/test_data_registry.py`; nell'export guardare le colonne di TERZI. Query nuove su event_log: serve l'indice (0001 ne aveva tolti).
- Regex degli admin con timeout; modelli str.format senza spec/conversioni. Ogni `on_message` con `guild is None` vede lo STESSO DM.
- OAuth nuovo nel pannello: controllare che l'host sia in HOST_MODULI_ESTERNI (web_panel_logic). Ogni nuova regola d'iscrizione: provarla su TUTTE le vie (comando, pannello, codice del Desktop `entra_con_codice`). Tabelle «esenzione» (ammissioni): chi le toglie al ritiro.
- Web: CSP `form-action` vale anche sul 302 dopo un POST (OAuth verso Twitch/Patreon). `request.content.read(n)` dà solo ciò che è arrivato: serve `read()`. Il pannello parte PRIMA di `bot.start`: niente decisioni distruttive su `bot.guilds`/`get_member`. `no-referrer` → `Origin: null`; `del_cookie` senza `secure=` non cancella `__Host-`; aiohttp ≥3.12 multipart limita ogni parte; `isdigit()` accetta «²»; dietro proxy tutti hanno lo stesso IP.
- Filtri di parole: NFKD non basta; App utente fuori server = DM. Ambiente: DB condiviso tra worktree; permessi veri con `discord.Guild/Member(data=..., state=ConnectionState(...))`.

- Musica: comandi «gemelli» (bottoni del canale richieste, nonstop) saltano il gate DJ: confrontare con D102. Indice letto prima di `defer()` = brano sbagliato. Lavalink riavviato: wavelink svuota `node._players` e nessuno scollega. Script di prova fuori da tests: copiare le variabili d'ambiente di `tests/conftest.py` righe 20-36.
- Musica: wavelink `loop_all` ricarica la coda dallo STORICO (lo riempie `Player.play`, non `queue.get`): chi toglie brani deve guardare anche lì. Stato sul player: cambiarlo DOPO i controlli. `normalizza_per_filtro` è solo ASCII: non usarlo per cercare.
- Esiti confrontati con un testo (`== "Ticket riaperto."`): rotti nelle altre lingue. Azioni su un ruolo intero: rifare per ogni membro i controlli dell'azione singola.
- Backup/ripristino: un «blocco» (ban, blacklist) tenuto solo su righe facoltative (token) non copre chi non ce l'ha. Riepiloghi con `testo(lingua)`: controllare TUTTE le classi passate a `_esegui`.
- Economia: ogni «azzera» deve coprire TUTTI i posti del denaro (banca, deposito, partite aperte, custodia mercato). Prezzi scontati vs rivendita a prezzo pieno = arbitraggio. Scadenze fisse (900 s) contro giochi che durano di più.
- Ruoli premio/self-service (giveaway, conteggio): passare da `check_role_assignable` con l'attore vero. Handler dello scheduler che riprogrammano prima di consegnare: CancelledError = serie doppia. Dati condivisi degli script: chi possiede la chiave.
- Comandi nuovi: lanciare `tests/test_command_translator.py` (descrizioni en-US). Prove fuori da `tests/`: `PYTHONPATH=. pytest -p tests.conftest -c pytest.ini <file>`.
- Desktop: Python `/home/user/wt-clip-desktop/.venv/bin/python`, `QT_QPA_PLATFORM=offscreen`; finti in `tests/support/tornei_finto.py`, `tests/test_desktop_gui_aggiornamento.py`. Guardare: osservatori dei moduli chiamati nel filo grafico, consenso legato al torneo (cambio torneo), `_salva` da più fili, stato unico tra canali, `http.client.HTTPException` non è OSError.

## Aperto
- caccia 14/12 giro6: CSP senza Google, codice Desktop iscrive «pc», read(n) Drive, ammissione su conflitto, ritiro che tiene l'esenzione: aspettano fix.
- caccia 14/12 AC server: domanda dopo ricambio, iscrizione dopo T-10, consenso scaduto col rinvio, pulizia >5 h: aspettano fix.
- caccia 14/12 AC PC: SDDL _DIRITTI, Exec unins000 da setup admin, riavvio dopo PULIZIA, rapporto pulizia perso, IOMMU AMD 0x2010/0x2018; plausibili: rmtree elevato nelle clip, giunzione ProgramData, installatore da %TEMP%.
- caccia 07/12 Desktop: registrazione al cambio torneo, consenso vecchio mai revocato, spegnimento nel filo grafico, impostazioni azzerate, canale prova→stabile: aspettano issue e fix.
- caccia 06/12 pannello: revoca Desktop al riavvio, corpo troncato, CSP form-action, id enormi, archivio in italiano, blacklist nel pannello: aspettano issue e fix.
- caccia 06/12 utilità: ruolo premio giveaway, compleanno ripetuto, promemoria in canale vietato, serie doppia, dati script senza proprietario, menzioni dei tag: aspettano issue e fix.
- caccia 06/12 economia: offerta+rivendita, azzera senza banca, evento bloccato, partite >15 min rimborsate, frasi fisse: aspettano issue e fix.
- caccia 06/12 backup: ban aggirato col ripristino, utenti/modo senza BKP-018, riepilogo chat, job running dopo riavvio, invito da thread, rotazione chiave: aspettano issue e fix.
- caccia 06/12 musica: bottoni richieste/nonstop senza DJ, radio mondo mai suonata, identifier http, testo durante indovina, move_session, sorveglianza mai fermata: aspettano issue e fix.
- caccia 06/12 ticket/log/vocali: bottone vocali senza tetto, vocale orfano dopo move fallito, /ticket remove sul bot, deny ruolo, Elimina senza admin: aspettano issue e fix.
- caccia 06/12: untimeout/unmute senza gerarchia, unlock/lock/slowmode senza permessi nel canale, verify in inglese: aspettano issue e fix.
- r3mus-coda: i 6 rilievi del 16/11 aspettano il fix di dev-musica.
- r10logt: `/log cerca ruolo` non trova ruoli dati/tolti (solo nei details); riapertura con tetto letto-poi-scritto (bassa).
- r4-tkt: rilievi senza fix in `rapporti/bug.md` (13/10). Giro mod: stato salvato PRIMA dell'azione irreversibile.
- r8tkt plausibile: prompt injection su `_ruolo_secondo_ai`. r8web plausibili: limite_accesso condiviso, CGNAT, `token_di_sistema` senza Mod, revoca OAuth solo locale.

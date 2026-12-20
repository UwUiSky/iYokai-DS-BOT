# Memoria di cacciatore-bug

## Aggiornata
20/12/2026 · SC5 (main a07fbd74): 5 conf. + 1 plaus. (sincronia ban, clan, tempban dopo sban manuale), prove scratchpad sicurezza/sc5/prove. Prima: campagna sicurezza 10 (#150, main 93f6f1f4): SC1 iniezioni (3 conf., 2 plaus.), SC2 AI/contenuti/permessi (7, 2), SC3 pannello/API/client (5, 3), SC4 driver/servizio AC (main 1bb29e24: 6 falle, 6 debolezze); prove in scratchpad sicurezza/sc1..sc4, righe in `rapporti/bug.md` sezioni SC1-SC4.
19/12 AC7 (TPM quote, sezione AC7), 14/12 giro6/AC server/AC PC, 06-07/12 `rapporti/caccia_*.md`, giri 16/10–01/11: righe in `rapporti/bug.md`.

## In corso
- Niente a metà.

## Fatto
- Giri 28/09–16/10 (BUG-19…34, SEC-18…22, F1, giro-core, r3, r4-*, r6*, r7*): dettagli in `rapporti/bug.md`.
- 21–22/10: r8tkt, r8web, r8uti, r9nsfw, r9mod (fix elencati in `rapporti/bug.md`).
- 16/11 r3mus-coda e 28/10 r10logt: rilievi in `rapporti/bug.md`.

## Cose imparate
- AI: cache con chiave «normalizzata» (solo \w) + libreria comune = avvelenamento tra server con caratteri invisibili (tag U+E0000). Filtri «richiesta vietata» non devono valere sui lavori del server (moderazione). guild_id None nelle richieste dell'app = niente regole del server (D55). Testi da libreria comune: niente lore del server che li genera.
- AC TPM: un'attestazione vale solo con l'AIK legata all'EK (credential activation). Parser DER: `str(int)` oltre 4300 cifre = ValueError generico. SetupDi senza DIGCF_PRESENT = anche i fantasmi.
- AC (D197): ogni controllo «una volta sola» (giro T-10) lascia scoperto chi entra dopo; ogni check legato alla build va provato attraverso il ricambio (D187) e dopo la chiusura del torneo.
- AC driver/servizio: la pipe è dell'UTENTE (cheater): ogni stato che il client può cambiare (torneo aperto, sonde, gioco) non deve spegnere segnali; segreti nel .exe si trovano alla cieca (XOR + d·G). Driver: work di IyacAllocWork è PAGINATO, mai sotto spinlock.
- AC PC: sigle SDDL dei file usano i valori DS (CC=1,DC=2,LC=4,SW=8,RP=0x10,WP=0x20). Comandi che CHIUDONO il servizio (PULIZIA): niente comando dopo. Programma elevato: ogni percorso dell'utente (clip, %TEMP%, %LOCALAPPDATA%) è EoP.
- Sincronie tra server: ogni azione copiata va ricontrollata con autore e gerarchia del server di ARRIVO. Scadenze dello scheduler: chi le cancella quando l'azione è annullata FUORI dal bot (Discord a mano).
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
- Iniezioni: regex `re` costruite dal catalogo (`(.+?)` per segnaposto) su testo d'utente = ReDoS O(n^k) (Traduci). Bandit B608 qui sono tutti liste bianche: guardare invece chi chiama `re`, i CSV (formule) e i passi dell'import che saltano il tetto (ban). re2 senza max_mem = 8 MiB per regex in cache.
- Sicurezza web: `json.loads` profondo = RecursionError (non ValueError); `hmac.compare_digest(str,str)` non ASCII = TypeError; `.encode()` di intestazioni aiohttp (surrogateescape) = UnicodeEncodeError. Azioni «gemelle» Desktop/pannello: confrontare con il Livello del GRUPPO del comando, non solo col permesso del canale.
- Filtri di parole: NFKD non basta; App utente fuori server = DM. Ambiente: DB condiviso tra worktree; permessi veri con `discord.Guild/Member(data=..., state=ConnectionState(...))`.
- Musica: wavelink `loop_all` ricarica dallo STORICO; `normalizza_per_filtro` solo ASCII. Comandi «gemelli» (bottoni del canale richieste, nonstop) saltano il gate DJ: confrontare con D102. Indice letto prima di `defer()` = brano sbagliato. Lavalink riavviato: wavelink svuota `node._players` e nessuno scollega. Script di prova fuori da tests: copiare le variabili d'ambiente di `tests/conftest.py` righe 20-36.
- Esiti confrontati con un testo (`== "Ticket riaperto."`): rotti nelle altre lingue. Azioni su un ruolo intero: rifare per ogni membro i controlli dell'azione singola.
- Backup/ripristino: un «blocco» (ban, blacklist) tenuto solo su righe facoltative (token) non copre chi non ce l'ha. Riepiloghi con `testo(lingua)`: controllare TUTTE le classi passate a `_esegui`.
- Economia: ogni «azzera» deve coprire TUTTI i posti del denaro (banca, deposito, partite aperte, custodia mercato). Prezzi scontati vs rivendita a prezzo pieno = arbitraggio. Scadenze fisse (900 s) contro giochi che durano di più.
- Ruoli premio/self-service (giveaway, conteggio): passare da `check_role_assignable` con l'attore vero. Handler dello scheduler che riprogrammano prima di consegnare: CancelledError = serie doppia. Dati condivisi degli script: chi possiede la chiave.
- Comandi nuovi: lanciare `tests/test_command_translator.py` (descrizioni en-US). Prove fuori da `tests/`: `PYTHONPATH=. pytest -p tests.conftest -c pytest.ini <file>`.
- Desktop: Python `/home/user/wt-clip-desktop/.venv/bin/python`, `QT_QPA_PLATFORM=offscreen`; finti in `tests/support/tornei_finto.py`, `tests/test_desktop_gui_aggiornamento.py`. Guardare: osservatori dei moduli chiamati nel filo grafico, consenso legato al torneo (cambio torneo), `_salva` da più fili, stato unico tra canali, `http.client.HTTPException` non è OSError.

## Aperto
- SC5 20/12: sincronia ban senza gerarchia di B (alta), clan crea/sciogli senza pausa, manage_channels sulla categoria clan, nome gilda grezzo, scadenza tempban dopo sban manuale: aspettano issue e fix.
- SC1 20/12: ReDoS Traduci (alta), ban dell'import senza gerarchia, CSV backup senza neutralizzare; plaus. re2 senza max_mem, duello doppio: aspettano fix.
- SC4 20/12 (AC driver/servizio): log in pool paginato sotto spinlock, RIAVVIO forzato da ogni utente (AVVIO apri dalla pipe), BAR scelto dalla FPGA, HasDriver fail-open, squatting della pipe, DesktopExe=python.exe; logica: segreto build estraibile + quote senza corpo, «AVVIO chiudi» spegne i segnali di copertura, IsWindowsPath senza volume, elenco vecchio, relay: aspettano issue e fix.
- SC3 20/12: staff Desktop senza Livello.MOD, sessione-reg/stato 500, JSON annidato 500, compare_digest/encode non ASCII 500, Kick «mio» senza prova: aspettano fix.
- SC2 20/12: 7 confermati (cache AI tra server, link mascherati AI, moderazione AI saltata, DM senza tetto, app senza privacy, bottone embed tag, lore in libreria comune) aspettano issue e fix.
- caccia 19/12 AC7: OID enorme fa cadere il punteggio, AIK non legata all'EK, falsi positivi D205-bis (dischi esterni/fantasma, Discord prima di InstallDate, chiave Cryptography, driver senza file): aspettano fix.
- caccia 14/12 giro6: CSP senza Google, codice Desktop iscrive «pc», read(n) Drive, ammissione su conflitto, ritiro che tiene l'esenzione: aspettano fix.
- caccia 14/12 AC server (domanda dopo ricambio, iscrizione dopo T-10, consenso col rinvio, pulizia >5 h) e AC PC: SDDL _DIRITTI, Exec unins000 da setup admin, riavvio dopo PULIZIA, rapporto pulizia perso, IOMMU AMD 0x2010/0x2018; plausibili: rmtree elevato nelle clip, giunzione ProgramData, installatore da %TEMP%.
- cacce 06/12 (pannello, utilità, economia, backup, musica, ticket/log/vocali, moderazione): rilievi in `rapporti/caccia_*.md`, aspettano issue e fix. Caccia 07/12 Desktop: registrazione al cambio torneo, consenso vecchio mai revocato, spegnimento nel filo grafico, impostazioni azzerate, canale prova→stabile: aspettano issue e fix.
- r10logt (`/log cerca ruolo`, riapertura letta-poi-scritta), r4-tkt (13/10), giro mod (stato salvato prima dell'azione): senza fix, in `rapporti/bug.md`. r8tkt plausibile: prompt injection su `_ruolo_secondo_ai`. r8web plausibili: limite_accesso condiviso, CGNAT, `token_di_sistema` senza Mod, revoca OAuth solo locale.

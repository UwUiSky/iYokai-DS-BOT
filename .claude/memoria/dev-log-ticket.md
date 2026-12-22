# Memoria di dev-log-ticket

## Aggiornata
14/12/2026 · ramo `feat/ticket-drive` (wt-tk2) · TK2: Google Drive per l'archivio dei transcript, fatto. Prima: LOG-029 e FUN-017 (r2log029).

## In corso
- FX6-D (fix/caccia6-drive, wt-fx6d, #157 e #142): 5 difetti della caccia 6 (CSP Google, lettura a pezzi, defer scollega, revoca del vecchio token, mtime clip radio) FATTI con test; resta smoke dall'orchestratore.
- TK2 (ramo feat/ticket-drive, wt-tk2, DB iyokai_wtk2, migrazione 1084; #157 parte Drive): FATTO. Resta: smoke dall'orchestratore, prova live (VERIFICA_LIVE `TKT-073-DRIVE`), `GOOGLE_CLIENT_ID`/`GOOGLE_CLIENT_SECRET` nel .env dell'owner.
- TK1 (ramo feat/ticket-tk1, wt-tk1, DB iyokai_wtk1, migrazioni 1055-1059, usata 1055; issue #157, #180): voci 1 (Bloxlink, 0e58698) e 2 (archivio TKT-073) FATTE; voce 3 «Traduci» (D176) FATTA. TK1 chiuso: resta smoke dall'orchestratore e prova live (VERIFICA_LIVE TKT-088, TKT-073, D176 ticket).
- P3_175 (fix/ticket-plausibili): voci 1-3 fatte; resta la 4 (#10 defer in esegui_close, #12 on_member_remove). r2log (#119): fatto, resta smoke e prova live.

## Fatto
- Giri F1-r8: vedi git log (router, snipe, M 5-7, NF-01/02/03/13/33, #119/#120/#127/#139 in parte).
- r10: c210f52 /log cerca ruolo+giorni · f364d84 diff permessi canale · poi ignora esteso, VOC-010/013/016, TKT-051/063/027/026.

## Cose imparate
- TK2/Drive: un solo punto `core/ticket/ticket_archivio_drive.py` (stato, crea_stato, completa_collegamento con `ammesso` che ricontrolla l'admin, scollega, invia); rete in `ClienteGoogle` (nei test si sostituisce `drive.ClienteGoogle`/`cliente=`); token di rinnovo cifrato con AAD `ticket-drive:<server>`; rifiuto di Google -> `DriveRifiutato` una volta (avviso in `_avvisa_drive_rifiutato`); mai exc_info nei log. Rotte: POST collega/scollega ADMIN, GET `/ticket/drive/callback` SESSIONE (tabella in web_panel_accesso). Opzione nuova di un comando: nome in `opzioni` di ogni comandi.json (non in `it`), descrizione in `parametri`.
- TK1/Traduci: `bottone_traduci` nel benvenuto (`_vista_benvenuto`), `traducibile(guild, **kw)` nei log con dettaglio e nell'esito di chiusura con motivo.
- TK1/archivio: canale in `ticket_trascrizioni_opzioni.canale_archivio_id` (mig. 1056; `imposta_canale_archivio` non tocca giorni/interruttore); invio in `core/ticket/ticket_archivio_canale.py` (un file per messaggio, mai solleva); scarico web `?scarica=1`; Drive solo disegno in revisione/02-piano/TKT-073_google_drive.md. `test_owner_resta_sotto_la_soglia_di_6800` e' rosso su main (non mio).
- TK1/Bloxlink: la chiave Bloxlink e' PER SERVER (tabella `ticket_integrazioni`, cifrata con la stessa chiave delle trascrizioni, AAD server+servizio), un solo punto `core/ticket/ticket_integrazioni_servizio.py`; `BLOXLINK_API_KEY` del .env non esiste piu'. La cache di `ticket_roblox` ha l'impronta della chiave nella voce (chiave nuova = niente risposte vecchie). 401/403 = `ChiaveRifiutata` una volta sola (UPDATE ... RETURNING); `safe_http.safe_richiesta_con_stato` da' lo stato. Mai `exc_info` nei log delle chiamate con chiave.
- LOG-029: testo cifrato solo in `log_messaggi_testi` (coda a lotti in `core/log/log_testi_servizio.py`, chiave `LOG_TESTI_KEY`>trascrizioni>OAuth, senza chiave niente); copia nel caso in `moderation_archivio_utente.testi_cifrato`; pagina `core/pannello/web_panel_archivio_casi.py` (stesso schema di TKT-072). FUN-017: `ServizioAI.modera_immagine` (tipo `moderazione_immagine`); `auto_repo.foto` ora ritorna 3 valori (png, sha, controllata).
- Trascrizioni (TKT-072): contenuto cifrato in `ticket_trascrizioni.cifrato` (AAD = server + ticket, `core/ticket/ticket_trascrizioni_logic.py`); scadenza e pulizia dal registro dati (`Scadenza("scade_il", 0)`); la pagina servita ha CSP sua passando da `CHIAVE_DOWNLOAD` (il middleware sovrascrive le intestazioni). `_file_transcript(..., parti_out=[])` raccoglie le pagine HTML per la conservazione. Formato di base ora «entrambi»: i test di testo puro usano `Opzioni(transcript_formato="testo")`.
- `discord.AllowedMentions(users=[...])` lascia everyone e roles accesi: sempre `everyone=False, roles=False` espliciti. Un log di azione non deve mai far fallire una chiusura (try/except dentro l'hook).
- Menu nelle finestre: `discord.ui.Label(text, component=Select/UserSelect/...)`; i valori si leggono da `label.component.values`; nei test `component._values = [...]`.
- Log azioni ticket: `tickets.registra_azione(guild, azione, ticket, ...)` (interruttori in `ticket_log_azioni`, tutti spenti di base, tipo router `ticket`). Benvenuto e risposte pronte: `form.testo_benvenuto` (elenco chiuso) e `form.nome_sicuro`.
- Rotte e formati dei log: un solo punto `core/log_personalizza.personalizza(guild, tipo, evento, dest, embed)`, chiamato da `_send_log` (basic), `send_event_embed` (advanced), `_scrivi` (messaggi). Un log nuovo che non passa da li' non ha ne' rotta ne' formato. Rotta = solo TextChannel (un forum riscriverebbe `output_channels` del tipo); il tipo `rotta_<interruttore>` serve solo per l'avviso al proprietario.
- Istantanee (LOG-028): segreto mai salvato (impronta SHA-256), stessa risposta per link sbagliato/scaduto/negato; tetto 5 per server con `pg_advisory_xact_lock`. Un test che usa `test_web_panel_server`-style costruisce una mini `web.Application` e passa `pagina`/`errore` finti.
- Test dei log con `clean_db`: se un comando legge `log_personalizza_repo`, il test deve sostituire il repo con uno sul pool del test (`monkeypatch.setattr(modulo, 'log_personalizza_repo', ...)`).
- Comandi.json en-US: sezioni a 1 spazio (`"nomi": {`), voci a 2; il test `test_nessuna_voce_inglese_resta_senza_comando` boccia un nome tradotto senza comando: aggiungerlo insieme al comando.
- Menu del tasto destro: Discord ne ammette 15 per tipo, discord.py 5: il tetto 15 sta in BlacklistAwareCommandTree (anche i test full_tree). Conteggio con tests.support.full_tree (`bot.tree._context_menus`, tipo 3 = messaggio).
- D74 parte 2b: le conversioni passano SOLO dal servizio (`sb.converti`, nessun modo B); nei test si avvia `immagini_servizio.serve(socket)` nello stesso processo (fixture `attivo` in test_allegati_copia). ffmpeg: `-safe 1` non esiste fuori da concat (errore), si usa formato esplicito + `-protocol_whitelist file,pipe`. pypdf 7: niente `add_js`; si ripulisce la pagina del lettore prima di `add_page`. Un test di testo con NUL/ESC deve avere un primo blocco di testo vero (il rilevatore e' sui primi 4096 byte).
- D74 parte 2a: ogni allegato utente mostrato dal bot passa da `allegati_mostra.prepara` (copia PNG o riga di scheda, mai l'URL). Formati nuovi: lettori dei byte in `immagini_byte_logic`, apertura in sandbox con `safe_image.FORMATI_SANDBOX` (FORMATI_AMMESSI resta per avatar e benvenuti). La cache dei verdetti non tiene il PNG: la stessa immagine entro la durata della cache da' solo scheda (da sistemare, i fake di `analizza_immagine` nei test hanno firma fissa).
- D74: decisione unica = `allegati_tipo_logic.decidi` (immagine/scheda/rifiuta); `immagini_pipeline.esamina_allegato` la applica e da' la copia PNG solo alle immagini vere; mai piu' file non immagine rimandati. Nomi: `nome_pulito` (toglie U+202E ecc.), mai `nome_file_sicuro` nuovo.
- D61: tipo sempre da `immagini_byte_logic.riconosci_tipo`; `immagini_pipeline.copia_ricaricabile` e' l'unico punto per ricaricare un allegato (backup, ticket). Il bot non decodifica mai byte utente: miniature solo dalla PNG della sandbox.
- Download allegati: `/allegato/<token firmato>` solo su `WEB_ALLEGATI_PUBLIC_URL`; il middleware `sicurezza` sovrascrive le intestazioni: le proprie passano da `CHIAVE_DOWNLOAD`. `config` e' frozen: nei test si sostituisce `modulo.config`.
- Thread ticket: `guild.get_channel` NON vede i thread (usa `get_channel_or_thread`); in un DynamicItem l'etichetta sta in `.item`; con il thread niente overwrites/categorie (guardie `isinstance(..., discord.Thread)` in tickets.py).
- T4: logica pura in core/ticket/ticket_autoclose_worker.py, giro ogni 2 min in cogs/tickets/inattivita.py (stato nel DB); la riserva si usa in `_canale_dalla_riserva` (tickets.py). `create_ticket` restituisce il NUMERO, non l'id: nei test `get_ticket_by_channel(...).id`.
- Ogni chiamata Bash e nuova: `. scratchpad/env18.sh` (DATABASE_URL w18tk) in OGNI comando pytest, se no conftest usa iyokai_test.
- Menu Gestisci = `MenuGestisci` (DynamicItem Select, tkt:gst:<id>) aggiunto al benvenuto da `_vista_benvenuto`; le azioni staff nuove vanno li, mai in /ticket.
- Rinomine sempre da `core/utilita/channel_rename.py`; cancellazione dei ticket dallo scheduler, non da un task.
- `channel.set_permissions(x, connect=False)` SOSTITUISCE l'overwrite di x: `overwrites_for` + `update` + `overwrite=`.
- Listener premium: `core.security_access.premium_sbloccato(guild_id, modulo, bot)`; nei test bot finto con `get_guild` -> None.
- Nei test dei vocali `Scena` (tests/test_voice_temp_correzioni.py); `overwrites_for.return_value` dal test.
- `can_moderate` nega i ruoli pari: proprietario e bot con `top_role` (helper `_con_ruolo`).
- F7: `@comando_di_gruppo` + `CogConGruppi`; i test con `bot.add_cog` fanno `remove_cog` (GRUPPI globali).
- Router: destinazione = riga `output_channels`, altrimenti `log_channel_id`; test senza DB con `router_fakes`.
- Proprietario: `guild.get_member(guild.owner_id)`, non `guild.owner`.
- Un nome `test*` importato in un file di test viene raccolto: importare il modulo.
- Ogni log passa da un interruttore (core/log/log_eventi_logic.py, INTERRUTTORI); D15: chi scrive lo decide core/base/bot_roles.py.
- DynamicItem: `interaction_check` con `super()` + blacklist (test_ui_base_wiring).
- Metodo di repository nuovo = chiamante in produzione; tabella nuova = core/base/data_registry.py (figlie prima).
- Niente chiavi nuove in guild_config.settings: tabella propria.
- Misura dei gruppi: scratchpad/tkt_peso.py (stdout solo, 2>/dev/null). Traduzioni: aggiungere senza riordinare il JSON.
- Migrazione cambiata dopo l'applicazione: DROP tabelle + `DELETE FROM schema_migrations WHERE version=N`.
- Test ticket: svuotare `ticket_opzioni_repo._cache` e `rename_tracker._renames` nella fixture; `DELETE FROM scheduled_actions`.
- Mai `git stash` con un test in background.

## Aperto
- Trappola: `r.content.read(n)` di aiohttp dà solo i byte già arrivati (ciclo fino a EOF); un redirect verso un host nuovo va anche in `HOST_MODULI_ESTERNI` (form-action).
- Router: il benvenuto non passa dal router (§18.1 `[~]`, file di utilità).
- Restano: #127 VOC-014, 017, 021; #120 TKT-006, 029, 031, 032, 035, 045, 046, 064, 067, 068, 070, 071, 073, 074, 079, 088; #139 parole chiave AI e archivio file; 18.7 (area moderazione).
- 13.10 transcript: serve la prova live con l'intent acceso.

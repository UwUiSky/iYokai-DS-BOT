# Memoria di dev-log-ticket

## Aggiornata
23/11/2026 · ramo `feat/r2log029` (wt-log, DB iyokai_wlog) · LOG-029 testo cifrato (D122/D123, 0900-0901) e FUN-017 controllo foto (0902): FATTI. Resta: smoke dall'orchestratore, prova live (VERIFICA_LIVE «giro r2log029»), chiave `LOG_TESTI_KEY` e fornitore di moderazione immagini nel .env.
10-23/11/2026 · giri r3tkt (#120 TKT-072, 0774), r152img, r160, r18ticket, r10logt: vedi git log e VERIFICA_LIVE.

## In corso
- TK1 (ramo feat/ticket-tk1, wt-tk1, DB iyokai_wtk1, migrazioni 1055-1059, usata 1055; issue #157, #180): voci 1 (Bloxlink, 0e58698) e 2 (archivio TKT-073) FATTE; voce 3 «Traduci» (D176) FATTA. TK1 chiuso: resta smoke dall'orchestratore e prova live (VERIFICA_LIVE TKT-088, TKT-073, D176 ticket).
- P3_175 (ramo fix/ticket-plausibili, wt-ticket-plausibili, DB iyokai_wtkt): voci 1 (vocali), 2 (esporta), 3 (chiudi-tutti, canale dopo 14 min) FATTE; prossima: 4 (#10 defer in esegui_close, #12 on_member_remove try/except per ticket). Previsione: 5 voci.
- r2log (ramo feat/r2log, wt-119, DB iyokai_w119, migrazioni 0710-0719, usate 0710 e 0711) #119: FATTO (4 blocchi, vedi git log): LOG-001..004, 010, 011, 014, 015, 016, 018..020, 025, 026, 028. Resta solo: smoke dall'orchestratore, prova live (VERIFICA_LIVE «giro r2log»), COMMAND_LIST rigenerata. Aperto: timeout di Discord che scade da solo non lascia riga (serve un timer nella moderazione); il benvenuto non passa dal router.

## Fatto
- Giri F1-r8: vedi git log (router, snipe, M 5-7, NF-01/02/03/13/33, #119/#120/#127/#139 in parte).
- r10: c210f52 /log cerca ruolo+giorni · f364d84 diff permessi canale · poi ignora esteso, VOC-010/013/016, TKT-051/063/027/026.

## Cose imparate
- TK1/Traduci: `bottone_traduci` nel benvenuto (`_vista_benvenuto`), `traducibile(guild, **kw)` nei log con dettaglio e nell'esito di chiusura con motivo.
- TK1/archivio: canale in `ticket_trascrizioni_opzioni.canale_archivio_id` (mig. 1056; `imposta_canale_archivio` non tocca giorni/interruttore); invio in `core/ticket_archivio_canale.py` (un file per messaggio, mai solleva); scarico web `?scarica=1`; Drive solo disegno in revisione/02-piano/TKT-073_google_drive.md. `test_owner_resta_sotto_la_soglia_di_6800` e' rosso su main (non mio).
- TK1/Bloxlink: la chiave Bloxlink e' PER SERVER (tabella `ticket_integrazioni`, cifrata con la stessa chiave delle trascrizioni, AAD server+servizio), un solo punto `core/ticket_integrazioni_servizio.py`; `BLOXLINK_API_KEY` del .env non esiste piu'. La cache di `ticket_roblox` ha l'impronta della chiave nella voce (chiave nuova = niente risposte vecchie). 401/403 = `ChiaveRifiutata` una volta sola (UPDATE ... RETURNING); `safe_http.safe_richiesta_con_stato` da' lo stato. Mai `exc_info` nei log delle chiamate con chiave.
- LOG-029: testo cifrato solo in `log_messaggi_testi` (coda a lotti in `core/log_testi_servizio.py`, chiave `LOG_TESTI_KEY`>trascrizioni>OAuth, senza chiave niente); copia nel caso in `moderation_archivio_utente.testi_cifrato`; pagina `core/web_panel_archivio_casi.py` (stesso schema di TKT-072). FUN-017: `ServizioAI.modera_immagine` (tipo `moderazione_immagine`); `auto_repo.foto` ora ritorna 3 valori (png, sha, controllata).
- Trascrizioni (TKT-072): contenuto cifrato in `ticket_trascrizioni.cifrato` (AAD = server + ticket, `core/ticket_trascrizioni_logic.py`); scadenza e pulizia dal registro dati (`Scadenza("scade_il", 0)`); la pagina servita ha CSP sua passando da `CHIAVE_DOWNLOAD` (il middleware sovrascrive le intestazioni). `_file_transcript(..., parti_out=[])` raccoglie le pagine HTML per la conservazione. Formato di base ora «entrambi»: i test di testo puro usano `Opzioni(transcript_formato="testo")`.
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
- T4: logica pura in core/ticket_autoclose_worker.py, giro ogni 2 min in cogs/tickets/inattivita.py (stato nel DB); la riserva si usa in `_canale_dalla_riserva` (tickets.py). `create_ticket` restituisce il NUMERO, non l'id: nei test `get_ticket_by_channel(...).id`.
- Ogni chiamata Bash e nuova: `. scratchpad/env18.sh` (DATABASE_URL w18tk) in OGNI comando pytest, se no conftest usa iyokai_test.
- Menu Gestisci = `MenuGestisci` (DynamicItem Select, tkt:gst:<id>) aggiunto al benvenuto da `_vista_benvenuto`; le azioni staff nuove vanno li, mai in /ticket.
- Rinomine sempre da `core/channel_rename.py`; cancellazione dei ticket dallo scheduler, non da un task.
- `channel.set_permissions(x, connect=False)` SOSTITUISCE l'overwrite di x: `overwrites_for` + `update` + `overwrite=`.
- Listener premium: `core.security_access.premium_sbloccato(guild_id, modulo, bot)`; nei test bot finto con `get_guild` -> None.
- Nei test dei vocali `Scena` (tests/test_voice_temp_correzioni.py); `overwrites_for.return_value` dal test.
- `can_moderate` nega i ruoli pari: proprietario e bot con `top_role` (helper `_con_ruolo`).
- F7: `@comando_di_gruppo` + `CogConGruppi`; i test con `bot.add_cog` fanno `remove_cog` (GRUPPI globali).
- Router: destinazione = riga `output_channels`, altrimenti `log_channel_id`; test senza DB con `router_fakes`.
- Proprietario: `guild.get_member(guild.owner_id)`, non `guild.owner`.
- Un nome `test*` importato in un file di test viene raccolto: importare il modulo.
- Ogni log passa da un interruttore (core/log_eventi_logic.py, INTERRUTTORI); D15: chi scrive lo decide core/bot_roles.py.
- DynamicItem: `interaction_check` con `super()` + blacklist (test_ui_base_wiring).
- Metodo di repository nuovo = chiamante in produzione; tabella nuova = core/data_registry.py (figlie prima).
- Niente chiavi nuove in guild_config.settings: tabella propria.
- Misura dei gruppi: scratchpad/tkt_peso.py (stdout solo, 2>/dev/null). Traduzioni: aggiungere senza riordinare il JSON.
- Migrazione cambiata dopo l'applicazione: DROP tabelle + `DELETE FROM schema_migrations WHERE version=N`.
- Test ticket: svuotare `ticket_opzioni_repo._cache` e `rename_tracker._renames` nella fixture; `DELETE FROM scheduled_actions`.
- Mai `git stash` con un test in background.

## Aperto
- Router: il benvenuto non passa dal router (§18.1 `[~]`, file di utilità).
- Restano: #127 VOC-014, 017, 021; #120 TKT-006, 029, 031, 032, 035, 045, 046, 064, 067, 068, 070, 071, 073, 074, 079, 088; #139 parole chiave AI e archivio file; 18.7 (area moderazione).
- 13.10 transcript: serve la prova live con l'intent acceso.

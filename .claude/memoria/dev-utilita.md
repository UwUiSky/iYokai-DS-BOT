# Memoria di dev-utilita

Le trappole dell'area che valgono anche domani. Il lavoro fatto sta nella storia di git.

- Verifica età: dopo la scelta di un fornitore, un test che sostituisce `eta.nsfw_eta_repo` deve sostituire anche `eta.nsfw_eta_verifica_repo` (stato_di legge entrambi). Il modulo del pannello verso un sito esterno vuole l'host in HOST_MODULI_ESTERNI (form-action vale anche sui redirect).
- NSFW età (D195): Cog.interaction_check vale per tutti i comandi del cog (test con comando._check_can_run e interaction.command); rifiuto = raise AccessoNegato(messaggio=testo già tradotto). Un comando di tutela (segnala-minorenne) è esente per nome. Un'azione che toglie dati ma deve lasciare il blocco: conserva_utente_se + anonimizza_json (UPDATE con $1). Pagina con ritorno dopo l'accesso: PERCORSO_RITORNO in web_panel_join + imposta_ritorno; GET in PUBBLICA se la pagina stessa manda a /accedi.
- Rotte /api/desktop con segnaposto: usare `{id}` (i test a matrice lo sostituiscono con 999999: niente regex nel percorso, controlla nel gestore). Un multipart grande si legge con MultipartReader(client_max_size=…) e read_chunk, mai request.post(). Il cancello (48 MiB in volo) rifiuta un file da 100 MB: per i video su disco si dichiara 1 MiB.
- Messaggi inoltrati (Message.forward) non portano componenti: il bottone sta in un messaggio sotto, in risposta all'inoltro. Il link CDN scade: si rilegge il messaggio (fetch_message) a ogni apertura.
- Venv del progetto: `.venv/bin/python -m pytest` nella copia (python di sistema senza aiohttp). Il test «limite di tutte le rotte» di test_desktop_dispositivi_api esclude /streamer (limiti propri). Un modulo importato dal watcher (hub_streamer_rete) non può importare i watcher: l'istanza `hub()` li importa in modo pigro.
- Pannello: una pagina con riquadri vuole la sua CSP solo su quel percorso (middleware `sicurezza`); il cricchetto dei template vieta stringhe nelle espressioni (`{{ 'a' if x else 'b' }}`): usare filtri o chiavi.
- Procedura guidata nuova: Passo(chiave, richiesti, titolo); testi `<chiave>_titolo`/`_testo`; il costruttore dei passi legge `vista.contesto`. Una finestra (Modal) deve chiamare `vista.autorizza` in on_submit. I finti di `servizio_gif.prendi` nei test devono accettare `preferenze=None`.
- DATABASE_URL va messo davanti a OGNI comando pytest (anche i test non-DB aprono iyokai_test altrimenti).
- Cancellazione per server senza presenza: `azzeramento_dati_logic._cancella_dati` ripete il ciclo di `retention_worker.purga_server` (REGISTRO) senza controllare guild_presence. Tabella nuova con colonna utente: dichiararla in data_registry (colonne_attore + azzera_attore=False se è solo staff).
- Gli handler dello scheduler hanno firma (guild_id, user_id, payload): la verità sta nel database, non nel payload; handler idempotente. Frozen config: nei test sostituire il nome del modulo (`monkeypatch.setattr(modulo, "config_bot", SimpleNamespace(...))`).
- Un suono di soundboard non si interrompe con l'API: FUN-078 fa uscire il bot entrato solo per il suono. /music ha 24 figli (limite 25).
- Test su DB: `DATABASE_URL=...iyokai_w128` va messo davanti a ogni comando (l'export non resta tra le chiamate).
- Un valore di innesco «ruolo/canale» passa da regex di 15-20 cifre: nei test usare id lunghi.
- Un cog nuovo che avvia un loop (watcher) lo fa in cog_load (super().cog_load() prima): così main.py non cambia. Picarto e eventi Twitch partono da cogs/utility/alert_piattaforme.py.
- Funzioni importate il cui nome inizia per «test» (testo_*) le raccoglie pytest: importarle con alias o nominarle altrimenti.
- discord.Streaming: .name = dettagli (titolo), .game = stato (gioco), .platform = nome del sito.
- Aggiungere una chiamata al DB (tetto totale degli avvisi) in un comando già testato con repo finti rompe quei test: patchare `cogs.utility.feed_alerts.tetto_e_pieno` nelle loro fixture.
- Tabelle nuove: dichiararle in core/base/data_registry.py (test_ogni_tabella_dello_schema_e_dichiarata); voice_roles (0647) mancava: aggiunta.
- Un autocomplete in un cog con comando_di_gruppo: funzione con @autocomplete_protetto(Livello.ADMIN) sopra il comando e @app_commands.autocomplete(param=funzione).
- Peso dei gruppi: /admin-ruoli era a 8.162: le funzioni nuove dei menu stanno in /admin-menu-ruoli (gruppo nuovo = command_groups + command_policy + elenco_comandi_per_lingua + comandi.json nomi e descrizioni). test_command_groups.py ha 2 test già rotti su main (elenco gruppi vecchio).
- comandi.json: sezioni `nomi` (nome comando -> inglese, un nome per tutti) e `descrizioni`; mai riscrivere un nome già presente (es. «svuota» = clear). Script: scratchpad/en_agg.py.
- Tag: opzioni in colonne di custom_commands (0557), risposte con peso in custom_command_risposte; chi usa un tag passa da _rifiuto (sync) e _rifiuto_gruppo (async). Cancellazioni future via scheduler (AZIONE_CANCELLA_RISPOSTA).
- Un gruppo nuovo: _DEFINIZIONI in core/comandi/command_groups.py + AUDIENCE in tests/support/command_policy.py + nome in scripts/elenco_comandi_per_lingua.py + descrizione in locales/en-US/comandi.json.
- Testi: locales/{it,en-US}/testi.json (indent 2, ordine libero) e comandi.json (indent 1; i nomi di parametri NON vanno in «nomi»). Aggiunta senza riscrivere: scratchpad/uti19_agg.py. 
- Scheduler: i messaggi programmati e i promemoria stanno nel payload di scheduled_actions (nessuna tabella). Handler che non rilancia = niente doppioni; per le serie metti in coda il prossimo giro PRIMA di inviare. get_pending_action non dà execute_at (usa payload["quando"]).
- Impostazioni di moduli senza passare da config_history/config_impostazioni (non miei): tabella propria + repo con copia in memoria che si riempie solo dopo lettura riuscita (messaggi_auto, suggestions_config).
- LayoutView: BaseLayoutView in core/base/ui_base.py (e nella lista del test ui_base_wiring). V2: 40 componenti, 4.000 caratteri, niente content/embed.
- DynamicItem per bottoni persistenti (cronometro, tag degli embed, ricordalo anche a me, chi l'ha scritto): template + add_dynamic_items in setup/cog_load.
- clean_db + Repo(pool_provider=lambda: clean_db) per i test su DB; i test di cog che toccano un repo nuovo devono patcharlo (suggestions_limiti, embed_builder).

- Migrazione già applicata in un DB di test: mai riscriverla, usare il numero dopo.
- Script dei tag: core/tag_script_logic (async). {nome} sconosciuto resta testo (poi render_template). args/username sono dati: escape_mentions. Output tag 4000, ogni valore 2000. Mai eval/exec: c'è un test che lo vieta nel sorgente.
- Gruppo /admin-automazioni: sottogruppi script/inneschi/slash in SOTTOGRUPPI. Nuovo repo con metodo mai chiamato = fallisce test_repository_callers: non aggiungere metodi non usati.
- Comandi del server (B28): l'albero mirror del DB (_monta, solo i nostri nomi), sync = tree.sync(guild) con impronta delle definizioni, non dell'albero. Rows asyncpg jsonb tornano come stringa.

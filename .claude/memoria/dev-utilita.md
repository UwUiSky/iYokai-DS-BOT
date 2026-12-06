# Memoria di dev-utilita

## Aggiornata
06/12/2026 · clip-bot (feat/clip-bot, DB iyokai_wclipbot) · D159 blocco CL2 (#108): clip nel canale archivio, rotte /api/desktop/clip, pagina /clip, bottone qualità, connettori social spenti (migrazione 0989). Pubblicato, non unito. Smoke da fare.
01/12/2026 · hub-streamer (feat/hub-streamer, DB iyokai_whubstreamer) · D158 blocco H (#108): hub degli streamer, parte bot e pannello (migrazione 0988). Pubblicato, non unito. Smoke da fare.
23/11/2026 · r1guidata (feat/r1guidata, DB iyokai_wcerca) · D124: UTL-121 (schema + giveaway + setup guidati), UTL-216 (/web cerca), FUN-138 (/gif preferenze, 0920). Non unito, niente push. Smoke da fare.
23/11/2026 · r3utl (feat/r3utl, DB iyokai_w128) · D111/D116: UTL-226 (0830), UTL-228 (0831), CFG-032, FUN-078, segni FUN-068/070. Non unito, niente push. Smoke da fare.
21/11/2026 · r2utl (feat/r2utl, DB iyokai_w128) · #128 controllo UTL: 85 voci segnate o realizzate, 7 senza codice (UTL-110, 121, 216 in D100; 204, 205, 226, 228 non miei). Migrazioni 0760-0764.

## In corso
- UT1 caccia (#176, fix/utilita-caccia, DB iyokai_wutil): chiuse voci 1 (ruolo premio) e 2 (compleanni; togli+rimetti non coperto: la riga si cancella per privacy). Prossimo: voce 3 (promemoria DM chiusi, cogs/utility/reminders.py:122-147,205). Test in tests/test_utilita_caccia.py. Smoke da fare.
- Giro clip-bot chiuso. Smoke da fare: test_clip_*, test_desktop_clip_api, test_web_panel_clip + test_desktop_dispositivi_api, test_web_panel_tabella_rotte, test_cricchetto_pannello_lingue, test_data_registry, test_repository_callers, test_migrations. Prova live: CLIP-BOT in VERIFICA_LIVE. Prossimo: collegamento OAuth dei social (rotte nel pannello) solo dopo approvazione app; cancellazione dei messaggi d'archivio quando la persona azzera i dati.
- Giro hub-streamer chiuso. Smoke da fare: test_hub_streamer_*, test_desktop_streamer_api, test_web_panel_hub. Prova live: HUB-STREAMER. Pagina Desktop già unita.
- Giri r1guidata, r3utl, r2utl chiusi (non uniti, smoke da fare): prove live in VERIFICA_LIVE (UTL-121, UTL-216, FUN-138, UTL-226, UTL-228, CFG-032, FUN-078); righe in CONTROLLO_AREE_CHIUSE.md (14-utility).

## Fatto
- clip-bot D159: core/clip_logic (tipo dai byte, tetti), clip_servizio (archivia, destinazioni, condividi con inoltro o ripubblica, link_fresco, rimuovi), clip_bottone (DynamicItem qualità), desktop_clip (multipart a pezzi + cancello), clip_connettori (6 adattatori spenti, token cifrati), web_panel_clip + clip.html + CSP_CLIP, repositories/clip_repo (0989), cogs/utility/clip.py, chiavi clip_* e pw_clip_* in 10 lingue, .claude/rapporti/clip_social.md. Commit 149b67df e seguenti.
- hub-streamer D158: core/hub_streamer_logic (parser, CacheHub 24h, attesa 429, sezione_iyokai), hub_streamer_rete (HubStreamer, token e pausa dei watcher, Kick 1/s), hub_streamer_servizio (un punto per Desktop e pannello), hub_streamer_avvisi (tipo `streamer`, i giri di Twitch/Kick controllano anche i preferiti), repositories/hub_streamer_repo (0988: hub_canali, hub_preferiti), web_panel_hub + 3 template + CSP_HUB, rotte /api/desktop/streamer…, chiavi pw_hub_* in 10 lingue. Commit cd4f3b6 e seguenti.
- r1guidata D124: core/procedura_guidata (StatoProcedura pura + VistaGuidata legata all'autore, permesso riletto, scade, niente scritto se annulli); cogs/utility/giveaway_guidato.py (/admin-giveaway guidato), cogs/utility/setup_guidato.py (/admin-bot setup guidato, diff su snapshot, ruolo admin controllato prima di scrivere); core/cerca_ai_logic + cogs/utility/cerca_ai.py (/web cerca, tipo «ricerca» aggiunto a TIPI in ai_providers, `citations` come fonti); core/gif_preferenze_logic + repo + data/gif_personaggi.json + /gif preferenze, ServizioGif.prendi(voce, preferenze).
- r3utl D111/D116: pulizia a 7 giorni (core/config_orfani_logic, repositories/config_orfani_repo, /admin-bot config pulisci al posto di pulizia, giro 6 ore in config_strumenti); azzeramento dati a 30 giorni (core/azzeramento_dati_logic, azzeramento_repo, cogs/utility/azzeramento_dati.py, reset anche_i_dati/annulla_dati in config_history); strumenti marchio (core/marchio_errori, GestoreMarchio.risincronizza, azioni risincronizza/errori in marchio.py); /music suono-ferma (core/music_sound_logic SuoniInCorso, soundboard.py).
- r2ben/r1/r24 e giri precedenti (#123 #127 #129 #130, D87-D98): vedi git log; ruoli extra in core/ruoli_extra_logic e cogs/utility/ruoli_extra.py.
- r2utl #128: tag (in coda, alias, divieti, ambito pausa, embed, info), risposte (finisce, maiuscole, esclusi, modifica, mostra), canale scorciatoia, orario guidato, embed (autore, link, data, colore, pausa), giveaway (chiudi, annulla, elenco), bacheca (esclusi, stato), compleanni stato, inviti per periodo, avatar. D100. Test: test_*_r2utl.py.
- r2ben #123/#117: core/ruoli_extra_logic, ruoli_guidata_logic, ruoli_immagini, phishing_azione_logic; repositories/ruoli_extra_repo; cogs/utility/ruoli_extra.py (admin-menu-ruoli: ruoli-extra, gruppo, immagine, colori, guidata, personale; utility: colore, ruolo-mio; admin-benvenuto: immagini); ganci in role_menus.py (_blocchi_per, _estendi, _applica atomico, immagine nel messaggio) e greetings.py (_immagine_a_caso). Decisione D98. Test: test_ruoli_extra_cog.py, test_ruoli_extra_logica.py, test_ruoli_guidata_logica.py, test_ruoli_immagini.py, test_phishing_azione_extra.py.

## Cose imparate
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
- Il catalogo vede UTL-047..050 solo con virgole (UTL-047, 048, 049): «..» non è un intervallo. Un test che costruisce tag finti (SimpleNamespace) deve avere i campi nuovi della dataclass (pausa_ambito, vietati, embed_nome).
- Un valore di innesco «ruolo/canale» passa da regex di 15-20 cifre: nei test usare id lunghi.
- Un cog nuovo che avvia un loop (watcher) lo fa in cog_load (super().cog_load() prima): così main.py non cambia. Picarto e eventi Twitch partono da cogs/utility/alert_piattaforme.py.
- Funzioni importate il cui nome inizia per «test» (testo_*) le raccoglie pytest: importarle con alias o nominarle altrimenti.
- discord.Streaming: .name = dettagli (titolo), .game = stato (gioco), .platform = nome del sito.
- Aggiungere una chiamata al DB (tetto totale degli avvisi) in un comando già testato con repo finti rompe quei test: patchare `cogs.utility.feed_alerts.tetto_e_pieno` nelle loro fixture.
- Tabelle nuove: dichiararle in core/data_registry.py (test_ogni_tabella_dello_schema_e_dichiarata); voice_roles (0647) mancava: aggiunta.
- Un autocomplete in un cog con comando_di_gruppo: funzione con @autocomplete_protetto(Livello.ADMIN) sopra il comando e @app_commands.autocomplete(param=funzione).
- Il catalogo vede i codici SOLO con il trattino (RUO-021) in codice o test: `RUO_021` nel nome non basta, `RUO-018..021` non è un intervallo. Ogni test ha un commento `# RUO-xxx`.
- Peso dei gruppi: /admin-ruoli era a 8.162: le funzioni nuove dei menu stanno in /admin-menu-ruoli (gruppo nuovo = command_groups + command_policy + generate_command_list + comandi.json nomi e descrizioni). test_command_groups.py ha 2 test già rotti su main (elenco gruppi vecchio).
- comandi.json: sezioni `nomi` (nome comando -> inglese, un nome per tutti) e `descrizioni`; mai riscrivere un nome già presente (es. «svuota» = clear). Script: scratchpad/en_agg.py.
- Tag: opzioni in colonne di custom_commands (0557), risposte con peso in custom_command_risposte; chi usa un tag passa da _rifiuto (sync) e _rifiuto_gruppo (async). Cancellazioni future via scheduler (AZIONE_CANCELLA_RISPOSTA).
- Un gruppo nuovo: _DEFINIZIONI in core/command_groups.py + AUDIENCE in tests/support/command_policy.py + nome in scripts/generate_command_list.py + descrizione in locales/en-US/comandi.json.
- Testi: locales/{it,en-US}/testi.json (indent 2, ordine libero) e comandi.json (indent 1; i nomi di parametri NON vanno in «nomi»). Aggiunta senza riscrivere: scratchpad/uti19_agg.py. 
- Scheduler: i messaggi programmati e i promemoria stanno nel payload di scheduled_actions (nessuna tabella). Handler che non rilancia = niente doppioni; per le serie metti in coda il prossimo giro PRIMA di inviare. get_pending_action non dà execute_at (usa payload["quando"]).
- Impostazioni di moduli senza passare da config_history/config_impostazioni (non miei): tabella propria + repo con copia in memoria che si riempie solo dopo lettura riuscita (messaggi_auto, suggestions_config).
- LayoutView: BaseLayoutView in core/ui_base.py (e nella lista del test ui_base_wiring). V2: 40 componenti, 4.000 caratteri, niente content/embed.
- DynamicItem per bottoni persistenti (cronometro, tag degli embed, ricordalo anche a me, chi l'ha scritto): template + add_dynamic_items in setup/cog_load.
- clean_db + Repo(pool_provider=lambda: clean_db) per i test su DB; i test di cog che toccano un repo nuovo devono patcharlo (suggestions_limiti, embed_builder).

- Migrazione già applicata in un DB di test: mai riscriverla, usare il numero dopo.
- Script dei tag: core/tag_script_logic (async). {nome} sconosciuto resta testo (poi render_template). args/username sono dati: escape_mentions. Output tag 4000, ogni valore 2000. Mai eval/exec: c'è un test che lo vieta nel sorgente.
- Gruppo /admin-automazioni: sottogruppi script/inneschi/slash in SOTTOGRUPPI. Nuovo repo con metodo mai chiamato = fallisce test_repository_callers: non aggiungere metodi non usati.
- Comandi del server (B28): l'albero mirror del DB (_monta, solo i nostri nomi), sync = tree.sync(guild) con impronta delle definizioni, non dell'albero. Rows asyncpg jsonb tornano come stringa.


## Aperto
- clip-bot: inoltro e ripubblicazione da provare dal vivo (CLIP-BOT); i messaggi dell'archivio non si tolgono quando la persona azzera i dati; i social (OAuth, redirect, quote YouTube 1 unità nel gruppo caricamenti, passi di caricamento X non letti per intero, Instagram vuole un video su indirizzo pubblico) restano spenti fino all'approvazione; anteprima Discord con og:video a link che scade; reverse proxy: 100 MB su /api/desktop/clip.
- hub-streamer: pagina Desktop e tipo `streamer` nel programma (blocco successivo); player.kick.com in iframe da confermare con Kick; endpoint Kick v2 livestreams / v1 categories da provare con le chiavi vere; Twitch del canale collegato solo da ruoli collegati; Kick senza OAuth (slug dichiarato e verificato, non provato che sia il proprio). test_repository_callers rosso già su main (desktop_repo, non mio).
- r1guidata: nessun fornitore dichiara ancora `ricerca` (l'owner aggiunge chiavi); i personaggi GIF contano solo con Giphy attiva; `/gif cerca` non usa le preferenze. Giveaway guidato: solo avvio immediato (niente inizia_tra, ruoli extra, immagine: restano in `avvia`). Pannello web senza preferenze GIF (D16).
- r3utl: da provare dal vivo che uscire dal canale interrompa il suono (FUN-078). Il pannello web non ha ancora gli strumenti del marchio né lo stato dell'azzeramento (D16). Il registro errori del marchio è in memoria (si svuota al riavvio). `reset anche_i_dati` non azzera la configurazione subito (D116).
- #123 resta solo RUO-005 (dimensioni libere dell'immagine). r2ben: le immagini del menu sono allegate (`menu.png`) e si rimandano a ogni modifica; il gruppo di menu usa `member.edit(roles=)` (un solo colpo); il ruolo personale non ha un tetto per chi lascia il server se il bot era spento (resta il ruolo: ripulire a mano).
- UTL-184 `/mod-ban massa invito codice:` non fatto: è in cogs/moderation (r19mod). Servono: completamento sul codice + ban di massa dei membri entrati con quel codice (invite_joins.code).
- #129 non fatto: ALR-049 (Linked Roles: OAuth e pagine web, D92). ALR-035: alternativa D90 (frequenze da .env). #127 non fatto: VOC-020 (D91).
- Feed noti (FEED_NOTI in alert_piattaforme_logic) e Bluesky: indirizzi da provare su Discord. YouTube live da link dipende da YOUTUBE_API_KEY.
- Alternative D18 non fatte: UTL-111 (comando programmato), azioni in borsa in /web prezzo (nessuna fonte gratis).

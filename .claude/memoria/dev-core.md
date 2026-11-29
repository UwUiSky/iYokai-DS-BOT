# Memoria di dev-core

## Aggiornata
24/11/2026 · ramo `feat/riordino` (pubblicato) · riordino dei comandi per famiglie e 10 comandi diretti (D137, #122). Prima: r1infra, r1premium.

## In corso
- Blocco E finito (vedi sotto): da unire dall'orchestratore.
- Riordino finito nel codice: migrazione 0972, `core/comandi_diretti.py`, `/help`, `/owner-radio`, `/monete balance immagine`, traduzioni en-US, elenchi dei comandi, D137, CLAUDE.md. Test dei cog toccati (512 file) girati e sistemati (resolver D137 in `tests/support/percorsi.py`). Resta la prova su Discord (`VERIFICA_LIVE.md`, voce D137). Da unire dall'orchestratore.
- Scheda successiva (NON fatta): alias a prefisso.
- Restano: r1dep (#161), r1cfg (CFG-024 con dev-moderazione, 001/002/003/006/027 dev-web), r15immagini (`/admin-automod immagini`), #67 11.11, 11.12; #70 14.10, 14.12-14.14. Rimandato: permessi per ruolo dal pannello (OAuth).

## Fatto
- Riordino D137 (24/11): 354 comandi spostati con un codemod sui decoratori `@comando_di_gruppo`; mappa 419 coppie nella 0972 (comandi spenti, ruoli richiesti, registro, ultimo comando, conteggio giornaliero); `GRUPPI_SOLO_OWNER`; peso con +30% (`caratteri_con_traduzioni`); tetto 100 globali, avviso 90; figli max 25.
- r1premium (D59, D124, D127): `core/piani.py` (livelli, concessioni, limiti, prezzi, sconti), `ai_chiavi_proprie.py`, `piani_comandi.py`, `everyone_programmati.py`, `patreon_logic/service/server.py` + cog `utility/patreon.py`; `/owner premium piano`, `/admin-bot premium chiave`; test `test_piani`, `test_patreon`, `test_everyone_programmati`.
- r1med: LOG-029 e 15 voci (0880-0888, D121). r1doc: LIV-013/046/053/061/090/091, CFG-011, VOC-017, MUS-043, FUN-030, AI-022.
- r1cfg (D96), r15immagini (D62), r14lingue (D58), r13ruoli (D60), r13gruppi (D56/D57), r1collaudo (D109): vedi `git log`.

## Cose imparate
- Comandi diretti: `ComandoDiretto` (core/comandi_diretti.py) copia permessi e livello del gruppo; ogni lettore del percorso (politica, statistiche, livelli funzione, traduttore) usa `percorso_vero(comando)`, mai `qualified_name`. Un test lo prova per la politica e le statistiche.
- Un gruppo che spostato deve restare sempre acceso va in `PREFISSI_SEMPRE_APERTI` (`admin-bot-config`, `owner-radio`).
- Codemod dei decoratori: prefissi vecchio→nuovo in una tabella, riscrittura per posizione AST; i testi nelle stringhe si riscrivono con tokenize (f-string incluse con Python 3.12+: `FSTRING_MIDDLE`).
- `locales/en-US/comandi.json` si scrive con `indent=1` e `\n` finale; `nomi` non può avere segmenti senza comando (test).
- Il livello di un server o di una persona passa solo da `piani.livello_server/livello_utente`; il limite di un modulo da `piani.limite_server_sicuro` (torna al predefinito se il database non risponde). `registra_bot` dà il bot ai repository.
- `livelli_funzione`: VIP5/VIP20 sono alias di ULTRA/VIP (valori `ultra`, `vip` nel database dalla 0910).
- `/owner` è a 6.333 su 8.000 (D132; un test lo tiene sotto 6.800). Il peso conta la traduzione più lunga: accorcia anche en-US. Gruppi di primo livello 60/60. Scelte di un'opzione: autocompletamento, non `choices` (pesano).
- Un testo per l'utente fuori dai cog passa da `t(chiave, ...)` passato come parametro (come `esegui_chiave`): il test i18n cerca frasi nei cog.
- Test del webhook: `webhook_rate_tracker._data.clear()` prima, il contatore è globale.
- `interaction.response` e `followup` sono `cached_slot_property`: si sostituiscono con `interaction._cs_response` / `_cs_followup`.
- `SETTINGS_SCHEMA` nuovo = anche `SETTINGS_VALIDE` in `tests/test_config_import_validation.py`.
- In sviluppo `PREMIUM_ALPHA_UNLOCK_ALL` è vero: i test premium sostituiscono `core.premium.config`.
- La macchina è condivisa: tree_invariants e i18n durano 3-4 minuti; `/rss` in `alert_piattaforme_logic` fa fallire `test_riferimenti_comandi` (non nostro).
- Lingue: `en`/`en-GB` alias di `en-US`; `testi.json` si riscrive con `json.dumps(indent=2, ensure_ascii=False)`; un testo inglese uguale all'italiano fa fallire `test_i18n_completo`.
- Ogni tabella nuova in `core/data_registry.py`; colonne `user_id`/`*_by` dichiarate; tabelle con id di utente o server: `filtro_server`.
- Il codice di una voce nel test conta come «fatta» per `scripts/stato_catalogo.py`: mai su una voce non fatta.
- Config è congelata: nei test si sostituisce `modulo.config` con un `SimpleNamespace`. `monkeypatch.undo()` con `clean_db` annulla il pool.
- Migrazione già applicata nel DB di prova: non si riesegue se cambia.

## Blocco A (sicurezza, ramo fix/sicurezza) — 25/11/2026
Scheda: /home/user/consiglio/schede/A_sicurezza.md. DB di prova iyokai_wsicurezza. Migrazioni mie: 0980-0989 (0980 fatta).
- FATTA voce 1 (ban globale con affidabilità, D140): `core/global_ban_logic.py`, `cogs/security/global_ban.py` (propagate_ban unito alla rete: proposte `rete_ban_proposte`, categoria `ban_globale`), mig. 0980, `security_raid_state.segna_nuke`. Test: `test_global_ban_affidabilita`, `test_global_ban_rete_unica` + vecchi riscritti.
- FATTE voci 2 e 3: tabella rotte `TABELLA_ROTTE` in `core/web_panel_accesso.py` + middleware `controllo_rotta` + `_server` che non scende sotto la tabella; `errore_ruolo_bot`/`RuoloBotNegato` in `core/command_access.py`; `imposta_modulo` chiede livello SECURITY per i 6 moduli di sicurezza e avvisa il proprietario. Test: `test_web_panel_tabella_rotte`, `test_config_schema_sicurezza`, `test_ruoli_bot_import`, aggiunte a `test_command_access`.
- FATTA voce 4 (Patreon, D141): stato legato alla sessione, conferma spostamento (`patreon_spostamenti`, mig. 0981), webhook vecchi ignorati, D96 annotata. Test: `test_patreon`, `test_web_panel_patreon`.
- FATTA voce 5: scadenza 90 giorni di `restore_oauth_tokens` nel registro dati (applicata da `pulisci_scaduti`); tolto il metodo morto `purge_expired_voluntary_leaves` e la voce da KNOWN_UNCALLED. Test in `test_restore_oauth_repo`.
- FATTA voce 6: nonce del ripristino in `restore_nonce` (mig. 0982, async), limiti marchio/sincronia/esporta in `pannello_limiti` (`LimitePersistente`). Test: `test_restore_oauth_logic`, `test_pannello_limiti`.
- FATTA voce 7 (Desktop): token a 90 giorni (mig. 0983), revoca se la persona non è più in nessun server, azioni dello staff con i cancelli dei comandi (modulo, panico, politica, caso del timeout), last_used_at ogni 10 minuti. Test in `test_desktop_api`, `test_desktop_staff`. Nota: il blocco/sblocco canale non scrive caso né programma lo sblocco (il comando sì).
- FATTA voce 8 (marchio): `collega_e_avvia` solo per il proprietario (`mar_solo_proprietario`), traccia nello storico + avviso `sicurezza` (`registra_modifica`), AAD `marchio:{guild_id}` con lettura delle righe vecchie e riscrittura. Test in `test_whitelabel_bot`, `test_panel_marchio`.
- FATTA voce 9 (SSRF Lavalink, D142): `link_diretto_ammesso` + `HOST_LINK_DIRETTI`, anche per brani `http` di playlist importate.
- FATTA voce 10: `ip_del_client` unica (voto, Patreon, webhook custom), default proxy `127.0.0.1,::1`, `nessuno` + bind locale = il bot non parte. Test `test_ip_client_unico`.
- FATTA voce 11 (D143): avviso VPN con solo il numero; tolta `verify_condividi_nome`.
- FATTE voci 12 e 13: 7 `assert` di produzione -> ValueError, 5 `or True` tolti (i test passano), secondo fattore TOTP (`core/secondo_fattore.py`, `OWNER_TOTP_SECRET`, opzione `codice` di eval/shell/load/reload-hotpatch), cricchetti `test_cricchetti_sicurezza` (assert, or True) e `test_web_panel_tabella_rotte`.
- BLOCCO A FINITO: resta il riepilogo all'orchestratore. Smoke da fare dopo il merge: albero comandi, migrazioni 0980-0983.
- Appunti: testi del pannello (ESITI) e `_assistente.py` restano in italiano nel codice (nessuna i18n del pannello); script chiavi lingue: scratchpad `chiavi.py`.

## Blocco E (alias a prefisso, #167, D146) — 28/11/2026, ramo feat/alias
- FATTO: migrazione 0986 (`alias_comandi`), `core/alias_comandi.py` (ALIAS_BASE 93, nomi, taglio e conversione argomenti, regole Integrazioni), `core/alias_servizio.py` (punto unico D16: prefisso, alias, percorsi), `core/alias_esecuzione.py` (interazione finta dal messaggio, stessi controlli dello slash), `cogs/utility/alias_comandi.py` (`/admin-bot alias aggiungi|togli|elenco|prefisso` + ascolto messaggi), passo prefisso in `/admin-bot setup guidato`, testi in 10 lingue, traduzioni comandi in 9. Prefisso: NULL = `!`, vuoto = spento (cambia il vecchio comportamento dei tag).
- Test: `test_alias_logica`, `test_alias_servizio` (cricchetti: alias di base esistenti, niente owner, `_do_call` solo nel modulo di esecuzione, ordine dei controlli, `_integration_owners`), `test_alias_esecuzione` (lista nera, politica, ruolo richiesto, livello, check, cooldown, Integrazioni, modal, privato).
- Trappola: `Interaction.is_guild_integration()` vuoto = la politica del server NON si applica (valuta_interazione ignora gli errori): `_integration_owners={0: guild_id}`.
- NON fatto: passo prefisso nel vecchio `setup wizard` (solo guidato); COMMAND_LIST_ENG da rigenerare (era già vecchio); regole del server sulle risposte non applicate agli alias.
- Smoke da fare: albero comandi, migrazione 0986, prova live D146.
## Blocco D2 (percorsi nei testi) — 25/11/2026, ramo feat/percorsi
Scheda: /home/user/consiglio/schede/D2_percorsi.md. DB iyokai_wpercorsi. Decisione D145. Nessuna migrazione.
- FATTE voci 1-3: segnaposto `{cmd:percorso italiano}` risolto in `t()` (`core/percorsi_comandi.py`: menzione `</p:ID>` se l'ID e' noto, `main.on_ready` li legge con `carica_id_comandi`; altrimenti `` `/nome-tradotto` ``); descrizioni di comandi.json con `sostituisci_percorsi_semplici`, aiuto con la versione piena; `moderazione_traduci._inverso` risolve i segnaposto. `scripts/percorsi_nei_testi.py` (+ `scripts/albero_comandi.py`) ha convertito ~2600 testi in 10 lingue (percorsi veri, vecchi D60/D137, tradotti). Cricchetti: `test_percorsi_nei_testi.py` (nessuna barra a mano, segnaposto verso comandi veri incluse le app separate, nomi validi, lunghezza <=100 dopo la sostituzione), `test_percorsi_segnaposto.py`.
- FATTA voce 4: opzione `codice` di /owner (4 comandi) in 9 lingue; en-US: 225 nomi mancanti scritti (6 erano italiani: antinuke/antiraid/verifica, limite, timeout-togli, storico-vpn). Cricchetto `test_traduzioni_comandi_complete.py` (nome, descrizione, opzione, menu; peso D137 <= 8000). NON FATTO: nomi delle OPZIONI e delle SCELTE (847 e 854) non sono tradotti: il traduttore non gestisce `parameter_name` e `choice_name`.
- FATTA voce 5: `scripts/elenco_comandi_per_lingua.py` -> `docs/comandi/<lingua>.md` (10 file, chiavi `elenco_cmd_*` in testi.json); test `test_elenco_comandi_lingue.py` fallisce se i file sono vecchi: dopo ogni merge che cambia i comandi si rilancia lo script.
- Appunti: `test_riferimenti_comandi` fallisce per citazioni nei docstring di altri blocchi (immagini_sandbox, secondo_fattore, web_panel_accesso).
- Prossimo: niente, blocco finito; resta lo smoke dopo il merge.

## Blocco D3 (nomi di opzioni e scelte) — 25/11/2026, ramo feat/opzioni
Scheda: /home/user/consiglio/schede/D3_opzioni.md. DB iyokai_wopzioni. Decisione D147. Nessuna migrazione.
- FATTO: traduttore con sezioni `opzioni` (nome, o `percorso:opzione`) e `scelte` (solo testo) in `core/command_translator.py` (`opzione_tradotta`, `nomi_opzioni_del_comando`, `scelta_tradotta`, peso D137 aggiornato); 847 opzioni e 854 scelte in 9 lingue; `scripts/opzioni_comandi.py` (mancanti, applica); test `test_traduttore_opzioni.py` + 3 cricchetti in `test_traduzioni_comandi_complete.py`.
- Appunti: i nomi di opzioni di fr/es/de sono scritti con gli accenti (`tools` di scratchpad `accenti.py`); i nomi ja/ko/zh in minuscolo; ogni nuova opzione/scelta richiede le 9 traduzioni.
- Prossimo: niente, blocco finito; smoke dopo il merge (albero comandi, `test_traduzioni_comandi_complete`).

## Blocco D1-bis frasi-mod (ramo feat/frasi-mod) — 28/11/2026
Scheda: /home/user/consiglio/schede/D1bis_frasi.md. DB iyokai_wfrasimod. Area: cogs/moderation, security, automod, core/automod_*, security_access, blacklist_tree, economia_sospensioni_view.
- FATTO: tutte le 188 frasi viste dallo scanner (KNOWN_FRASI senza righe della mia area), ~330 chiavi nuove in 10 lingue (prefissi modact_, banappeal_, casesys_, modopt_, antinuke_, antiraid_, traplog_, verify_, amviol_, amlog_, amphi_, amfil_, aescal_, amparole_, amodio_, amaz_, soslista_). Funzioni sincrone prendono `lingua: str = "it"`; Modal con titolo/etichetta costruiti in `__init__`.
- Strumenti (scratchpad `fm/`): `agg.py` (unisce chiavi in 10 lingue, controlla segnaposto), `sub.py` (sostituzione esatta), `prune.py` (abbassa KNOWN_FRASI), `hid.py` (cerca frasi che lo scanner non vede).
- Test: `test_spam_trap_punizione` ora confronta il titolo con `t("traplog_titolo","it")`. `test_moderation_actions_smoke::test_actions_cog_si_carica...` fallisce anche senza le mie modifiche (reason di /kick non obbligatorio): non mio.
- FATTO anche (secondo giro): testi di core della mia area con `lingua` (can_moderate, aggiungi/rimuovi_fiducia, testo_avviso, testo_carico, proponi_turni, attesa_a_parole, compute_security_score, bot_role_problems, riepilogo in massa, controlla_canale_extra), Spam Trap, Anti-Raid, AutoMod (sync, stato, inviti), D151. DA FARE quando il blocco livelli e' su main: parse_duration/format_duration (core/duration_logic.py non mio) -> nei miei cog `testo_errore(errore, lingua)` e `format_duration(x, lingua)`.
- APERTO residuo (dettagli di casi Anti-Nuke in italiano per D149/D151, descrizioni dei comandi, libreria odio owner, testi di restore.py): ~250 stringhe in cogs/security/anti_nuke.py, automod.py, escalation.py, parole_odio.py, moderation/* (riepiloghi di massa in actions.py, motivi di audit, dettagli registrati nel database), testi che arrivano da core (`can_moderate`, `aggiungi_fiducia`, `testo_avviso`, `testo_carico`, `proponi_turni`, `attesa_a_parole`, `parse_duration`, consigli di security_score). Elenco: `python hid.py <file>`.
## Blocco D1-ter nascoste-ticket (frasi nascoste di ticket, log, vocali) — 29/11/2026, ramo feat/nascoste-ticket
Scheda: /home/user/consiglio/schede/D1ter_nascoste.md. DB iyokai_wnascosteticket. Decisione D149. Nessuna migrazione.
- FATTO: `ErroreTesto`/`testo_errore` in core/i18n.py; errori, esiti e riassunti di `ticket_opzioni_logic` (Esito.testo(lingua)), `ticket_form_logic`, `ticket_gestione_logic`, `ticket_autoclose_worker`, `ticket_standard_logic`, `ticket_thread_logic`; transcript (testo e HTML) e ModMail nella lingua del server; avvisi di chiusura (`avviso_di_chiusura`); bottoni e finestre dei ticket, dei vocali (`PannelloVocaleView(lingua)`) e di config_history; interruttori e tipi di log (`etichetta_interruttore`, `descrizione_tipo`, `nome_post`); message_logs/advanced_logs/log_config/basic_logs/logs_query; forum dei log; voce temporanea; config_history (`DescrizioneTipo` = stringa italiana + chiave).
- Cricchetti: `test_cricchetto_nascoste.py` (elenco completo delle rimaste, chiavi degli errori esistono, niente `ValueError("frase")`), `test_nascoste_lingue.py`; message_logs tolto da KNOWN_FRASI.
- Resta: `core/config_impostazioni.py` (98 etichette del catalogo impostazioni: pannello web), `core/log_testi_logic.py` (pagina HTML), `core/ticket_modelli_logic.py` (due lingue per scelta), `NOME_PREDEFINITO` del vocale temporaneo, `can_moderate` (motivo italiano, area moderazione), `embed_builder.valida` e `check_role_assignable` (motivi italiani di altre aree), `cogs/ai/voce.py` deve passare `lingua` a `frase_apertura`, `cogs/moderation/clear.py` a `regex_non_valida`.
- Trappola: lo scratchpad è condiviso con altri agenti; script privati in scratchpad/ticket/. Un testo con `{{x}}` in un t() senza valori resta con le doppie graffe: passare un valore (`_=0`).

## Aperto
- Chiavi proprie: `MotoreAI.esegui(guild_id, user_id)` le usa (fuori da quote e pause, costo 0). Da provare live.
- `test_ticket_form::test_pubblica_due_pannelli_in_un_solo_messaggio` ha dato un `KeyError: 'view'` una volta sotto carico, passa da solo: da controllare.
- TKT-073 (Drive) non fatta. `admin-ticket` 7.142 caratteri; `/admin-ai` 19 figli; `/admin-ruoli` permesso `manage_roles` da decidere.
- Lingue: tetto richiesta giornaliero in memoria; lingua personale solo it/en; `aiuto` vuoto.
- NSFW RedGifs da controllare live; clan sciolto: categoria da togliere a mano; worker musicale senza blacklist all'ingresso.
- `tests/test_premium_invalidazione.py` assegna `db._pool`: da togliere.

## Blocco C (autonomia 24/7) — ramo fix/autonomia
- Migrazioni riservate al blocco C: 0984 e seguenti (0984 = giri_periodici).
- [1 FATTA] `core/giro_periodico.py`: `GiroPeriodico(tasks.Loop)` + decoratore `giro_periodico(...)` (stessi parametri di `tasks.loop`, più `subito=True`). Tutti i 56 loop convertiti con codemod. Errori contati, pause 5s..15min, stato in `giri_periodici`, attesa dopo riavvio (solo intervalli >= 5 min), lock `pg_try_advisory_lock` (`leadership`), ascoltatori caduta/ripresa (3 errori di fila) per gli avvisi owner, `stato_giri()`/`giri_in_difficolta()` per /salute. Cricchetto AST in `tests/test_giro_periodico.py`.
- [2 FATTA] Avvio sicuro: `load_all_cogs` -> lista dei falliti; `sincronizza_all_avvio(cog_falliti=)` non sincronizza se manca un cog; impronta salvata illeggibile -> `NON_VERIFICABILE` (niente sync, cambiato il vecchio test); `core/avvio_sicuro.py` (DM owner + giro `_riprova_avvio` che ricarica i cog e rifà la sync, silenzioso); `core/ripristino_differito.py` (view dei 4 cog con I/O nel setup in background con pause crescenti); `core/avvisi_owner.py` (voce 6 in gran parte: cadute raggruppate 30 s, pausa 5 min, "tornato" solo se avvisato; `collega_ai_giri` chiamato nel setup_hook). Chiavi `owner_*` in 10 lingue. Cricchetto no-I/O in setup() in `tests/test_avvio_sicuro.py`.
- [3 FATTA, tranne i defer] `core/pool_db.py` `PoolConCorsie` (attesa massima 10 s comandi / 15 s eventi, corsia eventi con semaforo: ne restano sempre 2+ ai comandi; `iYokaiBot._run_event` imposta `corsia_db`); `interaction_check` con tetto 2,5 s e risposta `err_bot_occupato`; stesso messaggio per TimeoutError in `handle_app_command_error`; `economia_sospensioni.attiva_in_cache` (TTL 30 s, invalidata dalle scritture; `tests/conftest.py clean_db` la svuota). NON fatto: `defer()` nei comandi pesanti (serve l'elenco dei comandi lenti dal guardiano-limiti).
- [4 FATTA] Musica: `MusicNodeManager.su_nodo_chiuso` (evento wavelink `on_wavelink_node_closed`, NON esiste `node_disconnected` in wavelink 3.x), `riparti_nodi_caduti`, `stato_per_servizio`; `core/music_sorveglianza.py` (giri 30 s nodi + 60 s slot, DM owner se un Lavalink che aveva funzionato resta giu' 120 s); `MusicFleet.sessione()` (rilascio in finally, usato in `play`), `indice_di`, `libera_slot_persi`; `release_session(..., worker_index)` con WHERE sul worker; rimossi i 11 rilasci a mano da `_play_nel_canale` e il parametro `rilascia` di `_con_jukebox`; metodi pubblici del player (`blocco_canale`, `controlli_base`, `ascoltatori_umani`, `privilegi`, `trova_worker`, `rilascia_se_libero`, `entra_in_canale`: rinominati ovunque, test compresi). Fake dei test: `tests/support/flotta_finta.py`.
- [5 FATTA] `deploy/systemd/iyokai-bot.service` (+README, `scripts/installa_servizio.sh --prova`), `core/salute.py` (/salute su `SALUTE_PORT` 8424, `MisuraCiclo`, metriche nei log ogni 5 min, avviato in main). Lavalink facoltativo nell'unita'. before_loop dei giri ora si riprova (non uccide il giro).
- [6 FATTA] avvisi: `core/avvisi_owner.py` + bot secondari riavviati in `bot_supervisor._supervisore` (5 s..15 min, un solo avviso per serie, LoginFailure non si riprova, chiavi `owner_bot_*`).
- [7 FATTA] avvia.sh/ps1: Lavalink assente = AVVISO, attesa 90 s, password via `curl --config -`; test `tests/test_avvia_script.py`.
- Falliti preesistenti (non nostri): `test_config_schema::test_imposta_lingua_server` (fallisce anche su main); `test_config_rollback_bug6` flaky sotto carico.
- [8 FATTA] `spegni_ordinatamente`: `_con_limite` per ogni passo (servizi 8 s, bot insieme 15 s, sessioni 8 s, db 8 s), poi `db.terminate()` (nuovo) se il pool non si chiude; `ferma_tutti_i_giri()` + `leadership.rilascia()` + `ferma_ripristini()`. TimeoutStopSec=75 nell'unita'. Il test `main_con_due_sigterm` ha il close a 0.3 s (i bot ora si chiudono in parallelo).
- [9 FATTA, in parte] retention a lotti (`LOTTO_RIGHE`, `TempoFinito`, ordine casuale, `sql_*_a_lotti` in data_registry); giveaway a stati (migrazione 0985 `fase_fine`, `prendi_fine` lock advisory, `concludi(solleva_se_discord_non_risponde)`); feed: `FreniInvio` (403/404 -> pausa, 5 rifiuti -> paused); log: `core/log_coda.py` (QueueHandler + thread); marchi: pause crescenti e spegnimento dopo 10 cadute; anti-nuke: `on_audit_log_entry_create` -> `security_audit.registra_voce`; `core/blocchi_deboli.py` al posto di tutti i dizionari/cache di Lock; transcript ticket: una lettura (tetto 10.000) e rendering in thread; cricchetto "giro senza try/except globale".
  NON fatto: `defer()` nei comandi pesanti; conversione in BoundedCache degli altri ~60 dizionari senza tetto (elenco: `grep -rnE "self\._[a-z_]+: dict\[" core cogs`); ban globale (blocco A).
- [10 FATTA] `tests/test_guasti.py` + `tests/support/proxy_guasto.py` (proxy TCP che si stacca): PostgreSQL giu'/su', Lavalink giu'/su'. NOTA: il test Lavalink end-to-end non e' discriminante col controllo negativo (wavelink a volte si ricollega da solo a proxy ripristinato); il gestore e' provato dal test unitario `test_music_autonomia::test_nodo_caduto_riparte...` (fallisce senza il gestore).
- Decisione D144 scritta; prova live `C-AUTONOMIA` in VERIFICA_LIVE.md.
- Migrazioni del blocco C: 0984 (giri_periodici), 0985 (giveaway fase_fine). Edit a `tests/conftest.py`: `clean_db` svuota la cache delle sospensioni.
- PROSSIMO: leggere l'esito di /tmp/claude-0/run_finale.txt (516 file, DB iyokai_wautonomia2) e correggere; poi rapporto.

## Blocco B — Sandbox obbligatoria (25/11/2026, ramo fix/sandbox)
Fatto (commit sul ramo):
- B1 (c4ac1ad9): niente ripiego. `immagini_sandbox`: tolti `unshare`/modo ridotta; `rete_isolata()` (if_nameindex solo `lo`); `esegui_locale` risponde `non_isolata` se il processo ha rete; `analizza`/`converti` senza servizio = `non_disponibile`. conftest: servizio vero in un thread (session, autouse) + `_interfacce_di_rete` finto («lo»).
- B2 (5f5f4ac0): `core/safe_image.apri_in_sandbox` (cliente sincrono, solo in thread) sostituisce `safe_open_image` ovunque; il decoder sta in `core/immagini_decodifica.py` (solo worker); nuova richiesta del servizio `pixel <lato> <std|png> <nome>` -> pixel grezzi, il bot fa `Image.frombytes`. `SandboxNonDisponibile` gestita in `core/premium.handle_app_command_error`, `ui_base._rispondi_con_errore`, wrapper di core (raise), chiave `err_sandbox_non_disponibile` in 10 lingue; tolta `amimg_sandbox_ridotta`.
- B3: `core/allegati_cancello.py` + `cogs/logging/message_logs.py` (posto PRIMA del download; sopra soglia solo scheda).
- B4: unita systemd + `docs/immagini-sandbox.md`.
- Cricchetti: `tests/test_sandbox_obbligatoria.py` (AST: nessun Image.open/PdfReader/pillow_heif/ZipFile in lettura fuori da decodifica+worker+conversioni_worker; worker avviato solo dal servizio; gestori larghi con SandboxNonDisponibile prima; unita systemd), `tests/test_allegati_cancello.py`.
Prossimo passo: blocco finito e pubblicato; resta la prova su Discord (servizio vero su Debian/Ubuntu) e la decisione su `conserva` dei ticket.

## Blocco D1 (frasi nel codice, ramo feat/frasi) — 28/11/2026
- FATTO: cricchetto AST `tests/test_cricchetto_frasi_nel_codice.py` (+ `tests/support/frasi_nel_codice.py`), `KNOWN_FRASI` per file (solo scende), owner_premium esente (motivato), Choice/opzioni esclusi (D3). `test_i18n_limiti` esteso (bottoni, tendine, campi, finestre, footer; chiavi `t(...)`/`testo_guild`). Cog `utility/` convertiti (91 chiavi, 10 lingue).
- RESTA: ~600 frasi in ~100 file (elenco = KNOWN_FRASI). Strumenti nello scratchpad (conv.py = codemod, callers.py, merge.py): codemod per funzioni async con `interaction`/`guild`, funzioni sincrone prendono `lingua: str = "it"`; restano a mano: attributi di classe (TextInput/Modal title), frasi composte, variabili con testo italiano, dizionari di etichette.
- Trappole: DM e `.send` fuori da interazione = `pubblica=True`; percorsi comandi sempre `{cmd:...}`; `t` come variabile nel file blocca il codemod.

## Blocco D1-bis frasi-ai (ramo feat/frasi-ai) — 28/11/2026
Scheda: /home/user/consiglio/schede/D1bis_frasi.md. DB iyokai_wfrasiai.
- FATTO: le 224 frasi viste dal cricchetto in cogs/ai, music, fun, nsfw, user_app e core (music_radio_view, nsfw_servizio, trascrizione) sono in `locales/*/testi.json` (279 chiavi nuove, 10 lingue); righe tolte da KNOWN_FRASI. Modal e bottoni a decoratore: etichette impostate in `__init__(lingua)`. Funzioni `avvia_evento`/`avvia_partita` restituiscono la CHIAVE del motivo (la traduce chi risponde).
- Strumenti (scratchpad `fai/`): `codemod.py` (converte), `h.py` (R/K/MODIFICA), `applica.py` (scrive le traduzioni da `tr/*.tsv`), `caccia.py` (cerca frasi italiane NON viste dal cricchetto).
- RESTA (frasi che lo scanner non vede, nei file dell'area): vedi `caccia.py` (~150 righe: errori restituiti da funzioni in music/player.py, playlist.py, nsfw_servizio.py, titoli passati a embed_risposta, riepiloghi, `_assistente.py`, `_lore_setup.py`, `_ricerca_web.py`, `config.py`). Contenuti delle storie pronte in core/dungeon_logic restano italiani.
- Prossimo passo: lanciare `caccia.py` sui file dell'area, convertire a gruppi (music, nsfw, ai), poi test mirati.
## Blocco D1-bis frasi-resto (ramo feat/frasi-resto, DB iyokai_wfrasiresto) — 28-29/11/2026
Scheda: /home/user/consiglio/schede/D1bis_frasi.md. Area: logging, leveling, tickets, utility (owner_premium escluso), voice_temp, core vari.
- FATTI (scanner a 0 nei miei file): leveling, logging (basic_logs, log_config, logs_query), tickets (modmail, opzioni, risposte, tickets), voice_temp, utility (tutti), core (alert_options_logic, backup_queue_worker, channel_router, economia_registro, monthly_winners_announcer, sondaggio_premio, starboard_logic, support_service, ui_base). Test mirati verdi per gruppo.
- NON toccato: cogs/logging/message_logs.py (19 frasi, del blocco B: chiedere all'orchestratore). Gli altri file ancora in KNOWN_FRASI (automod, core/automod_*, blacklist_tree, economia_sospensioni_view, music_radio_view, nsfw_servizio, security_access, trascrizione) sono di frasi-ai e frasi-mod.
- RESTA (frasi nascoste, strumento caccia_frasi): ~800 testi italiani che lo scanner non vede nei miei file: errori restituiti da funzioni, costanti, f-string composte, decoratori @discord.ui.button(label=...), dizionari di etichette. I piu' pesanti: tickets.py 75, leveling.py 70, server_stats 46, config_history 46, backup 41, ruoli_strumenti 33, advanced_logs 30, role_menus 26, voice_temp 24, progressi 24, inneschi 18, tickets/opzioni 15. Elenco completo: `.venv/bin/python /home/user/consiglio/strumenti/frasi-resto/caccia.py <file>` (rumore: log e motivi di audit).
- Strumenti salvati in /home/user/consiglio/strumenti/frasi-resto (conv.py piano/imposta/applica/trad/lingua, mancanti.py, ratchet.py, caccia.py). NON rilanciare `piano` dopo `applica`: perde i testi.
- Trappole: in tickets.py `avviso.replace("Questo canale verra' eliminato a breve.", ...)` dipende dal testo italiano degli avvisi (ancora italiani); un generatore con `await` dentro `join(...)` non e' iterabile: usare una lista; testi con `/percorso` a mano falliscono test_percorsi_nei_testi (usare {cmd:...}); etichette di campo max 45 caratteri in tutte le lingue.
- Prossimo passo: convertire le frasi nascoste partendo da tickets.py, leveling.py, progressi.py, role_menus.py (serve passare `lingua` alle funzioni che restituiscono errori); poi message_logs.py se l'orchestratore lo assegna.

## Blocco D1-ter nascoste-livelli — 29/11/2026, ramo feat/nascoste-livelli
- FATTO: cogs/leveling (tutti), core/progressi_logic+service, profile_logic, role_safety (`lingua`), `ErroreTesto` in core/i18n (identico a nascoste-ticket), errori con chiave di leveling_settings/shop/stipendi/lasciti/durate (`ErroreDurata`: str italiano per i vecchi chiamanti), `core/testo_con_chiave.py` (str con chiave, per note e rifiuti di logiche pure). Utility: invites, starboard, inneschi, server_stats, ruoli_strumenti, backup, role_menus, activity_stats, feed_alerts, restore. Musica: player (ingresso in vocale), request_channel. soundboard, giveaway_logic. D150 (cosa resta italiano). Cricchetto: tests/test_nascoste_livelli_chiavi.py.
- FATTO giro 3 (utility): forms, autoroles, greetings, custom_commands, autoresponder, suggestions, privacy, ruoli_extra, embed_builder(+valida), reminders, scheduled_messages, counters, alert_ruolo_live, schede(+schede_logic), livelli_comandi(+livelli_funzione). snipe, slash_server, tag_opzioni, identita_bot, conteggio, citazioni: nulla da spostare (solo nomi di Choice/comandi, già con chiavi).
- PROSSIMO: `git merge main` quando l'orchestratore unisce b5d896d5+; poi verify.py:311 (agente moderazione) deve passare `lingua` a proposta_consenso_restore; motivi di channel_router.avvisa_proprietario e core/azioni_sicure ancora in italiano.
- Trappola: lo scratchpad è condiviso tra agenti: usare scratchpad/livelli.

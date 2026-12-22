# Memoria di dev-core

## Aggiornata
06/12/2026 · ramo `feat/auto-installazione` (blocco AU, #108): vedi sotto. Prima: 30/11/2026 · ramo `feat/prefissi` · più prefissi per server (#167). Prima, 24/11: `feat/riordino` · riordino dei comandi per famiglie e 10 comandi diretti (D137, #122). Prima: r1infra, r1premium.

## Scheda B-SHA512 (D213, #150) — 21/12/2026, ramo feat/sha512-hmac-interno, DB iyokai_wsha512
FATTA (1 commit). HMAC-SHA-512 in `web_panel_logic._firma` (CSRF, state pannello) e `command_permissions` state OAuth2. Scartati: impronta sessione, segnali account, allegati, tornei, s3_firma, PKCE. Scheda `.claude/schede/B_sha512_hmac_interno.md` non esiste nel ramo: usate le istruzioni dell'orchestratore. Smoke da fare.

## Scheda L5 (motivi del registro di Discord, #180, D176) — 20/12/2026, ramo fix/motivi-registro, DB iyokai_wl5
Previsione: 1 voce, 8 commit per gruppo. FATTA. Smoke da fare dopo il merge (moderazione, sicurezza, ticket, vocali, utility, livelli, backup).
- Helper unico: `motivi_salvati.motivo_registro(origine, chiave, **valori)` (it per i server italiani, en-US per gli altri, tetto 512; `origine` = server, ID o oggetto con guild/guild_id). Chiavi `reg_<file>_<testo>` in 10 lingue (le 8 altre = inglese).
- Convertiti circa 230 punti: `reason=` fissi, dizionari {"reason": ...}, `audit_reason(f"...")`, `taglia(..., LIMITE_MOTIVO)`, costanti MOTIVO (backup_*, anti_nuke, spam_trap), `motivo_audit` di ruoli_strumenti (ora async, `chiave=`) e backup_pulizia (parametro `lingua`), motivi passati ai helper dei ticket, verifica e lockdown. Lasciati: `ban_vita.MOTIVO_PREDEFINITO` (dato globale), motivi scritti da persone, `AutoMod: {motivo}` (prefisso di prodotto + testo gia localizzato), REASON_* del libro mastro dei giochi (non e il registro di Discord), `t(...)` gia localizzati (ai boss/misteri).
- Cricchetto: tests/test_cricchetto_motivi_registro.py (zero eccezioni: `reason=`, `audit_reason=`, `motivo_audit=` fissi in cogs/ e core/, anche nei dizionari; chiavi `reg_*` in 10 lingue con gli stessi segnaposto). Tolte da AMMESSE le voci convertite.
- Aperto non mio (da main): test_cricchetto_frasi_nel_codice::test_nessuna_frase_nuova per cogs/ai/voce.py:58 'Annunci dei brani'; test_cricchetto_errori::test_gli_esenti per core/pannello/web_panel_server.py 'Parte inattesa.'; ruff F821 `discord` in core/log/log_ignora_filtro.py.
- Limite noto: i motivi passati in posizione a funzioni proprie (non come `reason=`) si trovano solo a mano; se ne compare uno nuovo il cricchetto non lo vede.
- Test: lanciare in primo piano a blocchi da 10-14 file (la macchina e lenta).

## Scheda L4 (lingue, controllo finale, #180) — 14/12/2026, ramo fix/lingue-residui, DB iyokai_wl4
Previsione: 1 correzione (le altre voci verificate nel codice, gia fatte). Smoke da fare.
- Verificate fatte: storie dungeon (17 chiavi x 10 lingue), mostri boss (48 chiavi x 10), `dati_*`, Noto, nomi gioco/moduli, istruzioni AI inglese (test_ai_istruzioni_inglese), barzellette it/en.
- CORRETTA: `image_effects_logic._testo_centrato` usa `font_immagini.carica` (nomi CJK/cirillico in lapide, ricercato, pingato). Test: test_font_immagini.
- Aperto: ~190 motivi del registro di Discord scritti dal bot restano in italiano (es. `ruoli_strumenti.motivo_audit`, voice_temp, tickets, spam_trap): D176 li vuole it/en per server; serve un giro dedicato con `testo_salvato`.

## Scheda PR1 (premium in un solo punto, #151) — 13/12/2026, ramo feat/premium-unico, DB iyokai_wpr1
Previsione: 4 voci, un commit ciascuna (tutte fatte). Smoke da fare dopo il merge. Migrazione usata: 1050.
- 1 (D196) FATTA: `livelli_funzione.server_puo_usare(guild, modulo)` e punto unico; usato da `requires_module`, `security_access.premium_sbloccato`, ai_servizio/ai_impostazioni, assistente, politica, desktop_comandi. `premium.py`/`piani.py` dicono solo chi ha cosa. Test: test_premium_fonte_unica (+ test_desktop_comandi_api patcha `core.premium.guild_has_premium_access`).
- 2 FATTA: la fonte di Ultra (VIP 5) e VIP (VIP 20) era gia `piani_concessioni` (0910: scadenza, concesso_da). Aggiunti `piani.concessioni_di`, `concessioni_in_scadenza`, azione owner `concessioni`, `revoca` toglie anche le concessioni a vita; mig. 1050 (indice scadenze). Test: test_piani.
- 3 FATTA: azione `livello` di `/owner premium piano` (nessun sotto-comando nuovo) e `panel_bridge.applica_livello_funzione` (solo owner) chiamano `imposta_livello`; vale subito. Test: test_livelli_funzione_chiamanti. La rotta web che lo usa e di dev-web.
- 4 FATTA: `blacklist_tree._controlli` salta il livello se `interaction.type` e autocomplete (le altre verifiche restano). Test: test_blacklist_tree_completamenti. PR1 finita: smoke da fare (blacklist_tree, albero comandi, /owner premium piano).

## Scheda L3 (lingue, residui, #180/#94) — 13/12/2026, ramo feat/lingue-3, DB iyokai_wl3
Previsione: 2 voci (le voci 2, 3, 4 della scheda sono gia fatte da L1: motivi_salvati, font_immagini, nomi_gioco; le storie del dungeon erano gia in 10 lingue). Smoke da fare.
- 1 (D175) FATTA: `mostro_pronto(tema, rng, lingua)` con chiavi `boss_mostro_<tema>_<i>_nome|aspetto|f1|f2` in 10 lingue; `scegli_mostro` passa la lingua. Test: test_boss_logic.
- 2 (D195) FATTA: `cogs/utility/owner_nsfw.py` (sottogruppo `nsfw` di /owner: stato, sblocca, correggi; /owner ha 10 figli, nsfw ne ha 3), `nsfw_eta.scheda_di`; chiavi `owner_nsfw_*` in 10 lingue; comandi.json 9 lingue + nome `correggi`; docs/comandi rigenerati. Test: test_owner_nsfw. Aperto: `test_traduzioni_comandi_complete` e rosso per i nomi `ban-rete`, `segnali-account`, `codice-caso` (non miei).

## Scheda L1 (lingue, parte 1, #180) — 07/12/2026, ramo feat/lingue-base, DB iyokai_wl1
Previsione: 3 voci, un commit ciascuna. Smoke da fare dopo il merge.
- 1 (D176) FATTA: `core/moderazione/motivi_salvati.py` (`lingua_dati`: it o en-US; `testo_salvato`); chiavi `dati_*` in 10 lingue; default salvati (motivo non indicato, caso esterno, chiusura di massa, blocco) nella lingua del server; `bottone_traduci()` unico, aggiunto a storico/scheda caso e appelli; `riconosci_salvato` prova anche la lingua dati. Test: test_motivi_salvati.
- 2 (D177) FATTA: `core/immagini/font_immagini.py` (script del testo -> Noto JP/KR/SC o NotoSans per il cirillico), `carica_font(dim, testo, lingua)` in rank_card_image e usato in welcome, wallet, citazione, casa, boss, meme, gruppo, grafici; font sottoinsieme (3,8 MB) + OFL.txt in assets/fonts. Test: test_font_immagini (+ immagini dei vicini verdi; test_fun_gruppo battitura è instabile in suite, verde da solo).
- 3 (D177) FATTA: `core/giochi/nomi_gioco.py` (`nome_gioco(categoria, chiave, lingua)`, ripiego = valore com'è per nomi personalizzati); chiavi `mon_colt_*` e `modulo_<nome>_nome/_desc` (44 moduli x 10 lingue); `PremiumModule.nome_in/descrizione_in`; pannello (`stato_server`) e `/fattoria`, `/casa` le usano. Nessuna migrazione: colture, mobili e specie sono già salvati come chiavi (1020-1024 non usate). Test: test_nomi_gioco. Un modulo nuovo deve avere le due chiavi (il test lo controlla).
- Aperto: `test_moderazione_traduci::test_ai_spenta_lo_dice_chiaramente` era già rosso (`errore.testo` non esiste in AINonDisponibile, moderazione_traduci.py ~275).

## Scheda B1 (prima del rilascio) — 07/12/2026, ramo fix/prima-del-rilascio, DB iyokai_wrel
Previsione: 7 voci, un commit ciascuno. Smoke da fare dopo il merge.
- 1 (#175, VOC-017) FATTA: `permessi_proprietario` in voice_temp.py (niente `manage_channels` se un divieto per ruolo tocca il proprietario o se le impostazioni non si leggono); `puo_gestire_dal_client` in core/voce/voice_azioni_ruoli.py. Test: test_voice_azioni_ruoli_client.
- 2 (#175) FATTA: pagina AI del pannello usa `regole.voci_menu` (spenti oltre il 200° restano). Test: test_web_panel_ai.
- 3 (#165) FATTA: copie PNG in cache a parte (`_png_cache`, tetto 64 MB, chiave SHA), se scartata il verdetto si rifà. Test: test_immagini_pipeline.
- 4 (#154) FATTA: `close_full_bot` chiama `ferma_tutti_i_giri()`. Test: test_full_tree_chiusura (+ test_alias_servizio che lo usa). I compiti `_prima` citati nell issue non esistono in giro_periodico: nulla da fermare.
- 5 (#77) FATTA: chiave `ac_spazio_oggetti_presenti` in uk; test `nessuna_lingua_ha_chiavi_mancanti` in test_lingue_struttura.
- 6 (#143) FATTA: youtube-plugin 1.18.2 in lavalink_yml.py e deploy/lavalink/application.yml (note di rilascio: nessuna opzione cambiata per noi; rimosso solo il client TVHTML5EMBEDDED, non lo usiamo). Test: test_music_lavalink_yml.
- 7 (#161) FATTA: deploy/postgres/README.md dice 16 su Ubuntu 24.04 (D171), niente «dalla 14 in su». Test: test_deploy_postgres_readme.
- Tutte le 7 voci fatte. Smoke da fare dopo il merge (voce 1: vocali; 2: pannello AI; 3: immagini).

## Blocco AU (installazione automatica) — 06/12/2026, ramo feat/auto-installazione, DB iyokai_wauto
Scheda `.claude/schede/AU_auto_installazione.md`. D161, migrazione 0990 (`bot_valori`). Tutte le 5 voci fatte, un commit ciascuna.
- 1 `clip_servizio.id_archivio()` / `prepara_archivio` / `avvia_preparazione` (main.py, dopo retention_worker; solo leader): il .env vince, poi ID in `bot_valori`, poi crea `archivio-clip` privato. 2 `core/utilita/cartelle.py` (`crea_cartelle` in `main()`). 3 `scripts/installa.sh` + `scripts/prepara_env.py` (mai sovrascrive il .env, segreti nostri generati, 600). 4 `costruisci.ps1` scarica ffmpeg (rilascio autobuild-2026-12-05-12-43, zip n8.1.4 win64 gpl, SHA-256 calcolato sul file scaricato). 5 `avvia.ps1 -Installa`.
- Test: test_clip_archivio_auto, test_cartelle_auto, test_installa_server, test_desktop_ffmpeg_costruzione, test_avvia_script, test_desktop_clip_api, test_data_registry, test_migrations: verdi. Smoke da fare dopo il merge.
- Trappole: i test del Desktop ora patchano `servizio.config_bot` (non `api.config_bot`); in questa macchina PostgreSQL va acceso (`service postgresql start`); niente shellcheck/pwsh qui: gli script PowerShell non sono eseguiti, solo letti da test.
- Resta all'owner: prova su Debian pulito (AU-INSTALLA), canale creato (AU-ARCHIVIO), Windows (AU-WINDOWS); token, OWNER_ID, MAIN_GUILD_ID.

## In corso (30/11/2026, ramo `feat/prefissi`, blocco E2, #167)
- FATTO: più prefissi per server. `!` vale sempre; un solo extra in `guild_config.prefix` (1-5 simboli, `/` da solo no). Punto unico `prefissi_server` / `prefisso_extra` / `imposta_prefisso` in `core/comandi/alias_servizio.py`; logica in `core/comandi/alias_comandi.py` (`trova_prefisso` = vince il più lungo). Alias, tag, `/admin-bot alias prefisso`, `/admin-messaggi-tag prefisso`, setup guidato aggiornati; 10 lingue; D146 e VERIFICA_LIVE (`D146-PREFISSI`); cricchetto `tests/test_prefissi_cricchetto.py`.
- Resta: unione dall'orchestratore + prova live.

- Blocco E finito (vedi sotto): da unire dall'orchestratore.
- Riordino finito nel codice: migrazione 0972, `core/comandi/comandi_diretti.py`, `/help`, `/owner-radio`, `/monete balance immagine`, traduzioni en-US, elenchi dei comandi, D137, CLAUDE.md. Test dei cog toccati (512 file) girati e sistemati (resolver D137 in `tests/support/percorsi.py`). Resta la prova su Discord (`VERIFICA_LIVE.md`, voce D137). Da unire dall'orchestratore.
- Scheda successiva (NON fatta): alias a prefisso.
- Restano: r1dep (#161), r1cfg (CFG-024 con dev-moderazione, 001/002/003/006/027 dev-web), r15immagini (`/admin-automod immagini`), #67 11.11, 11.12; #70 14.10, 14.12-14.14. Rimandato: permessi per ruolo dal pannello (OAuth).

## Fatto
- Riordino D137 (24/11): 354 comandi spostati con un codemod sui decoratori `@comando_di_gruppo`; mappa 419 coppie nella 0972 (comandi spenti, ruoli richiesti, registro, ultimo comando, conteggio giornaliero); `GRUPPI_SOLO_OWNER`; peso con +30% (`caratteri_con_traduzioni`); tetto 100 globali, avviso 90; figli max 25.
- r1premium (D59, D124, D127): `core/comandi/piani.py` (livelli, concessioni, limiti, prezzi, sconti), `ai_chiavi_proprie.py`, `piani_comandi.py`, `everyone_programmati.py`, `patreon_logic/service/server.py` + cog `utility/patreon.py`; `/owner premium piano`, `/admin-bot premium chiave`; test `test_piani`, `test_patreon`, `test_everyone_programmati`.
- r1med: LOG-029 e 15 voci (0880-0888, D121). r1doc: LIV-013/046/053/061/090/091, CFG-011, VOC-017, MUS-043, FUN-030, AI-022.
- r1cfg (D96), r15immagini (D62), r14lingue (D58), r13ruoli (D60), r13gruppi (D56/D57), r1collaudo (D109): vedi `git log`.

## Cose imparate
- Comandi diretti: `ComandoDiretto` (core/comandi/comandi_diretti.py) copia permessi e livello del gruppo; ogni lettore del percorso (politica, statistiche, livelli funzione, traduttore) usa `percorso_vero(comando)`, mai `qualified_name`. Un test lo prova per la politica e le statistiche.
- Un gruppo che spostato deve restare sempre acceso va in `PREFISSI_SEMPRE_APERTI` (`admin-bot-config`, `owner-radio`).
- Codemod dei decoratori: prefissi vecchio→nuovo in una tabella, riscrittura per posizione AST; i testi nelle stringhe si riscrivono con tokenize (f-string incluse con Python 3.12+: `FSTRING_MIDDLE`).
- `locales/en-US/comandi.json` si scrive con `indent=1` e `\n` finale; `nomi` non può avere segmenti senza comando (test).
- Il livello di un server o di una persona passa solo da `piani.livello_server/livello_utente`; il limite di un modulo da `piani.limite_server_sicuro` (torna al predefinito se il database non risponde). `registra_bot` dà il bot ai repository.
- `livelli_funzione`: VIP5/VIP20 sono alias di ULTRA/VIP (valori `ultra`, `vip` nel database dalla 0910).
- `/owner` è a 6.062 su 8.000 dopo l'accorciamento del 06/12 (era 7.222; D132, un test lo tiene sotto 6.800). Per accorciare serve toccare it, en e anche de/fr/es/ru/uk: la traduzione vera più lunga pesa. Il peso conta la traduzione più lunga: accorcia anche en-US. Gruppi di primo livello 60/60. Scelte di un'opzione: autocompletamento, non `choices` (pesano).
- Un testo per l'utente fuori dai cog passa da `t(chiave, ...)` passato come parametro (come `esegui_chiave`): il test i18n cerca frasi nei cog.
- Test del webhook: `webhook_rate_tracker._data.clear()` prima, il contatore è globale.
- `interaction.response` e `followup` sono `cached_slot_property`: si sostituiscono con `interaction._cs_response` / `_cs_followup`.
- `SETTINGS_SCHEMA` nuovo = anche `SETTINGS_VALIDE` in `tests/test_config_import_validation.py`.
- In sviluppo `PREMIUM_ALPHA_UNLOCK_ALL` è vero: i test premium sostituiscono `core.premium.config`.
- La macchina è condivisa: tree_invariants e i18n durano 3-4 minuti; `/rss` in `alert_piattaforme_logic` fa fallire `test_riferimenti_comandi` (non nostro).
- Lingue: `en`/`en-GB` alias di `en-US`; `testi.json` si riscrive con `json.dumps(indent=2, ensure_ascii=False)`; un testo inglese uguale all'italiano fa fallire `test_i18n_completo`.
- Ogni tabella nuova in `core/base/data_registry.py`; colonne `user_id`/`*_by` dichiarate; tabelle con id di utente o server: `filtro_server`.
- Il codice di una voce nel test conta come «fatta» per `scripts/stato_catalogo.py`: mai su una voce non fatta.
- Config è congelata: nei test si sostituisce `modulo.config` con un `SimpleNamespace`. `monkeypatch.undo()` con `clean_db` annulla il pool.
- Migrazione già applicata nel DB di prova: non si riesegue se cambia.

## Blocco A (sicurezza, ramo fix/sicurezza) — 25/11/2026
Scheda: /home/user/consiglio/schede/A_sicurezza.md. DB di prova iyokai_wsicurezza. Migrazioni mie: 0980-0989 (0980 fatta).
- FATTA voce 1 (ban globale con affidabilità, D140): `core/moderazione/global_ban_logic.py`, `cogs/security/global_ban.py` (propagate_ban unito alla rete: proposte `rete_ban_proposte`, categoria `ban_globale`), mig. 0980, `security_raid_state.segna_nuke`. Test: `test_global_ban_affidabilita`, `test_global_ban_rete_unica` + vecchi riscritti.
- FATTE voci 2 e 3: tabella rotte `TABELLA_ROTTE` in `core/pannello/web_panel_accesso.py` + middleware `controllo_rotta` + `_server` che non scende sotto la tabella; `errore_ruolo_bot`/`RuoloBotNegato` in `core/comandi/command_access.py`; `imposta_modulo` chiede livello SECURITY per i 6 moduli di sicurezza e avvisa il proprietario. Test: `test_web_panel_tabella_rotte`, `test_config_schema_sicurezza`, `test_ruoli_bot_import`, aggiunte a `test_command_access`.
- FATTA voce 4 (Patreon, D141): stato legato alla sessione, conferma spostamento (`patreon_spostamenti`, mig. 0981), webhook vecchi ignorati, D96 annotata. Test: `test_patreon`, `test_web_panel_patreon`.
- FATTA voce 5: scadenza 90 giorni di `restore_oauth_tokens` nel registro dati (applicata da `pulisci_scaduti`); tolto il metodo morto `purge_expired_voluntary_leaves` e la voce da KNOWN_UNCALLED. Test in `test_restore_oauth_repo`.
- FATTA voce 6: nonce del ripristino in `restore_nonce` (mig. 0982, async), limiti marchio/sincronia/esporta in `pannello_limiti` (`LimitePersistente`). Test: `test_restore_oauth_logic`, `test_pannello_limiti`.
- FATTA voce 7 (Desktop): token a 90 giorni (mig. 0983), revoca se la persona non è più in nessun server, azioni dello staff con i cancelli dei comandi (modulo, panico, politica, caso del timeout), last_used_at ogni 10 minuti. Test in `test_desktop_api`, `test_desktop_staff`. Nota: il blocco/sblocco canale non scrive caso né programma lo sblocco (il comando sì).
- FATTA voce 8 (marchio): `collega_e_avvia` solo per il proprietario (`mar_solo_proprietario`), traccia nello storico + avviso `sicurezza` (`registra_modifica`), AAD `marchio:{guild_id}` con lettura delle righe vecchie e riscrittura. Test in `test_whitelabel_bot`, `test_panel_marchio`.
- FATTA voce 9 (SSRF Lavalink, D142): `link_diretto_ammesso` + `HOST_LINK_DIRETTI`, anche per brani `http` di playlist importate.
- FATTA voce 10: `ip_del_client` unica (voto, Patreon, webhook custom), default proxy `127.0.0.1,::1`, `nessuno` + bind locale = il bot non parte. Test `test_ip_client_unico`.
- FATTA voce 11 (D143): avviso VPN con solo il numero; tolta `verify_condividi_nome`.
- FATTE voci 12 e 13: 7 `assert` di produzione -> ValueError, 5 `or True` tolti (i test passano), secondo fattore TOTP (`core/base/secondo_fattore.py`, `OWNER_TOTP_SECRET`, opzione `codice` di eval/shell/load/reload-hotpatch), cricchetti `test_cricchetti_sicurezza` (assert, or True) e `test_web_panel_tabella_rotte`.
- BLOCCO A FINITO: resta il riepilogo all'orchestratore. Smoke da fare dopo il merge: albero comandi, migrazioni 0980-0983.
- Appunti: testi del pannello (ESITI) e `_assistente.py` restano in italiano nel codice (nessuna i18n del pannello); script chiavi lingue: scratchpad `chiavi.py`.

## Blocco E (alias a prefisso, #167, D146) — 28/11/2026, ramo feat/alias
- FATTO: migrazione 0986 (`alias_comandi`), `core/comandi/alias_comandi.py` (ALIAS_BASE 93, nomi, taglio e conversione argomenti, regole Integrazioni), `core/comandi/alias_servizio.py` (punto unico D16: prefisso, alias, percorsi), `core/comandi/alias_esecuzione.py` (interazione finta dal messaggio, stessi controlli dello slash), `cogs/utility/alias_comandi.py` (`/admin-bot alias aggiungi|togli|elenco|prefisso` + ascolto messaggi), passo prefisso in `/admin-bot setup guidato`, testi in 10 lingue, traduzioni comandi in 9. Prefisso: NULL = `!`, vuoto = spento (cambia il vecchio comportamento dei tag).
- Test: `test_alias_logica`, `test_alias_servizio` (cricchetti: alias di base esistenti, niente owner, `_do_call` solo nel modulo di esecuzione, ordine dei controlli, `_integration_owners`), `test_alias_esecuzione` (lista nera, politica, ruolo richiesto, livello, check, cooldown, Integrazioni, modal, privato).
- Trappola: `Interaction.is_guild_integration()` vuoto = la politica del server NON si applica (valuta_interazione ignora gli errori): `_integration_owners={0: guild_id}`.
- NON fatto: passo prefisso nel vecchio `setup wizard` (solo guidato); COMMAND_LIST_ENG da rigenerare (era già vecchio); regole del server sulle risposte non applicate agli alias.
- Smoke da fare: albero comandi, migrazione 0986, prova live D146.
## Blocco D2 (percorsi nei testi) — 25/11/2026, ramo feat/percorsi
Scheda: /home/user/consiglio/schede/D2_percorsi.md. DB iyokai_wpercorsi. Decisione D145. Nessuna migrazione.
- FATTE voci 1-3: segnaposto `{cmd:percorso italiano}` risolto in `t()` (`core/comandi/percorsi_comandi.py`: menzione `</p:ID>` se l'ID e' noto, `main.on_ready` li legge con `carica_id_comandi`; altrimenti `` `/nome-tradotto` ``); descrizioni di comandi.json con `sostituisci_percorsi_semplici`, aiuto con la versione piena; `moderazione_traduci._inverso` risolve i segnaposto. `scripts/percorsi_nei_testi.py` (+ `scripts/albero_comandi.py`) ha convertito ~2600 testi in 10 lingue (percorsi veri, vecchi D60/D137, tradotti). Cricchetti: `test_percorsi_nei_testi.py` (nessuna barra a mano, segnaposto verso comandi veri incluse le app separate, nomi validi, lunghezza <=100 dopo la sostituzione), `test_percorsi_segnaposto.py`.
- FATTA voce 4: opzione `codice` di /owner (4 comandi) in 9 lingue; en-US: 225 nomi mancanti scritti (6 erano italiani: antinuke/antiraid/verifica, limite, timeout-togli, storico-vpn). Cricchetto `test_traduzioni_comandi_complete.py` (nome, descrizione, opzione, menu; peso D137 <= 8000). NON FATTO: nomi delle OPZIONI e delle SCELTE (847 e 854) non sono tradotti: il traduttore non gestisce `parameter_name` e `choice_name`.
- FATTA voce 5: `scripts/elenco_comandi_per_lingua.py` -> `docs/comandi/<lingua>.md` (10 file, chiavi `elenco_cmd_*` in testi.json); test `test_elenco_comandi_lingue.py` fallisce se i file sono vecchi: dopo ogni merge che cambia i comandi si rilancia lo script.
- Appunti: `test_riferimenti_comandi` fallisce per citazioni nei docstring di altri blocchi (immagini_sandbox, secondo_fattore, web_panel_accesso).
- Prossimo: niente, blocco finito; resta lo smoke dopo il merge.

## Blocco D3 (nomi di opzioni e scelte) — 25/11/2026, ramo feat/opzioni
Scheda: /home/user/consiglio/schede/D3_opzioni.md. DB iyokai_wopzioni. Decisione D147. Nessuna migrazione.
- FATTO: traduttore con sezioni `opzioni` (nome, o `percorso:opzione`) e `scelte` (solo testo) in `core/comandi/command_translator.py` (`opzione_tradotta`, `nomi_opzioni_del_comando`, `scelta_tradotta`, peso D137 aggiornato); 847 opzioni e 854 scelte in 9 lingue; `scripts/opzioni_comandi.py` (mancanti, applica); test `test_traduttore_opzioni.py` + 3 cricchetti in `test_traduzioni_comandi_complete.py`.
- Appunti: i nomi di opzioni di fr/es/de sono scritti con gli accenti (`tools` di scratchpad `accenti.py`); i nomi ja/ko/zh in minuscolo; ogni nuova opzione/scelta richiede le 9 traduzioni.
- Prossimo: niente, blocco finito; smoke dopo il merge (albero comandi, `test_traduzioni_comandi_complete`).

## Blocco D1-bis frasi-mod (ramo feat/frasi-mod) — 28/11/2026
Scheda: /home/user/consiglio/schede/D1bis_frasi.md. DB iyokai_wfrasimod. Area: cogs/moderation, security, automod, core/automod_*, security_access, blacklist_tree, economia_sospensioni_view.
- FATTO: tutte le 188 frasi viste dallo scanner (KNOWN_FRASI senza righe della mia area), ~330 chiavi nuove in 10 lingue (prefissi modact_, banappeal_, casesys_, modopt_, antinuke_, antiraid_, traplog_, verify_, amviol_, amlog_, amphi_, amfil_, aescal_, amparole_, amodio_, amaz_, soslista_). Funzioni sincrone prendono `lingua: str = "it"`; Modal con titolo/etichetta costruiti in `__init__`.
- Strumenti (scratchpad `fm/`): `agg.py` (unisce chiavi in 10 lingue, controlla segnaposto), `sub.py` (sostituzione esatta), `prune.py` (abbassa KNOWN_FRASI), `hid.py` (cerca frasi che lo scanner non vede).
- Test: `test_spam_trap_punizione` ora confronta il titolo con `t("traplog_titolo","it")`. `test_moderation_actions_smoke::test_actions_cog_si_carica...` fallisce anche senza le mie modifiche (reason di /kick non obbligatorio): non mio.
- FATTO anche (secondo giro): testi di core della mia area con `lingua` (can_moderate, aggiungi/rimuovi_fiducia, testo_avviso, testo_carico, proponi_turni, attesa_a_parole, compute_security_score, bot_role_problems, riepilogo in massa, controlla_canale_extra), Spam Trap, Anti-Raid, AutoMod (sync, stato, inviti), D151. DA FARE quando il blocco livelli e' su main: parse_duration/format_duration (core/moderazione/duration_logic.py non mio) -> nei miei cog `testo_errore(errore, lingua)` e `format_duration(x, lingua)`.
- APERTO residuo (dettagli di casi Anti-Nuke in italiano per D149/D151, descrizioni dei comandi, libreria odio owner, testi di restore.py): ~250 stringhe in cogs/security/anti_nuke.py, automod.py, escalation.py, parole_odio.py, moderation/* (riepiloghi di massa in actions.py, motivi di audit, dettagli registrati nel database), testi che arrivano da core (`can_moderate`, `aggiungi_fiducia`, `testo_avviso`, `testo_carico`, `proponi_turni`, `attesa_a_parole`, `parse_duration`, consigli di security_score). Elenco: `python hid.py <file>`.
## Blocco D1-ter nascoste-ticket (frasi nascoste di ticket, log, vocali) — 29/11/2026, ramo feat/nascoste-ticket
Scheda: /home/user/consiglio/schede/D1ter_nascoste.md. DB iyokai_wnascosteticket. Decisione D149. Nessuna migrazione.
- FATTO: `ErroreTesto`/`testo_errore` in core/base/i18n.py; errori, esiti e riassunti di `ticket_opzioni_logic` (Esito.testo(lingua)), `ticket_form_logic`, `ticket_gestione_logic`, `ticket_autoclose_worker`, `ticket_standard_logic`, `ticket_thread_logic`; transcript (testo e HTML) e ModMail nella lingua del server; avvisi di chiusura (`avviso_di_chiusura`); bottoni e finestre dei ticket, dei vocali (`PannelloVocaleView(lingua)`) e di config_history; interruttori e tipi di log (`etichetta_interruttore`, `descrizione_tipo`, `nome_post`); message_logs/advanced_logs/log_config/basic_logs/logs_query; forum dei log; voce temporanea; config_history (`DescrizioneTipo` = stringa italiana + chiave).
- Cricchetti: `test_cricchetto_nascoste.py` (elenco completo delle rimaste, chiavi degli errori esistono, niente `ValueError("frase")`), `test_nascoste_lingue.py`; message_logs tolto da KNOWN_FRASI.
- Resta: `core/base/config_impostazioni.py` (98 etichette del catalogo impostazioni: pannello web), `core/log/log_testi_logic.py` (pagina HTML), `core/ticket/ticket_modelli_logic.py` (due lingue per scelta), `NOME_PREDEFINITO` del vocale temporaneo, `can_moderate` (motivo italiano, area moderazione), `embed_builder.valida` e `check_role_assignable` (motivi italiani di altre aree), `cogs/ai/voce.py` deve passare `lingua` a `frase_apertura`, `cogs/moderation/clear.py` a `regex_non_valida`.
- Trappola: lo scratchpad è condiviso con altri agenti; script privati in scratchpad/ticket/. Un testo con `{{x}}` in un t() senza valori resta con le doppie graffe: passare un valore (`_=0`).

## Blocco D1-errori (messaggi di errore con chiave) — 29/11/2026, ramo feat/frasi-errori
Scheda: /home/user/consiglio/schede/D1errori.md. DB iyokai_wfrasierrori. Nessuna migrazione, nessuna decisione nuova (vale D152: pannello web in italiano con `testo_errore(errore, "it")`).
- FATTO: `ImpostazioneNonValida` e' un `ErroreTesto` (chiavi `impval_*`, 52 testi in 10 lingue; i valori con `.testo(lingua)` si traducono insieme); `RuoloAdminNegato`/`RuoloBotNegato` (chiavi), `errore_ruolo_admin(lingua)`; `imposta_impostazione(..., lingua)`; INTERVALLI dell'AI senza frammenti (`impval_ai_<campo>`); `etichetta_livello` (gratuito tradotto); ValueError dell'automod (parole), animali, ricerca moderazione, `leggi_ora`, opzioni immagini/account rubato -> `ErroreTesto` (`errval_*`); tutti i gestori nei cog usano `testo_errore(errore, lingua)` (durate di reminders, sondaggi, poll, scheduled, user_app, sospensioni, config_permessi, wizard, AI, inviti).
- Cricchetti: `tests/test_cricchetto_errori.py` (nessun `raise ValueError/ImpostazioneNonValida/ErroreTesto` con frase salvo `ESENTI_ERRORI` motivato; chiavi vere in 10 lingue con gli stessi segnaposto; niente `str(errore)` dopo `parse_duration` nei cog; nessun gestore mostra l'errore senza `testo_errore`, salvo `ESENTI_GESTORI`), `tests/test_errori_tradotti.py`.
- Trappola: in un test non importare `testo_errore` col nome nudo (pytest lo raccoglie come test): `from core.i18n import testo_errore as frase_dell_errore`.
- RESTA (Aperto): le sottoclassi di ValueError con frasi italiane non sono nel cricchetto: `RegolaNonValida` (automod, ~38), `ImportNonValido` (livelli_import, 15), `ImmagineNonValida` (6), `LivelloNonValido` (4), `FileTroppoGrande`, `ModuloNonCambiabile`; `PatchRifiutata` e' dell'owner. `errore_durata_caso` di moderation_casi_logic restituisce ancora testo italiano (`errore_durata` di user_app e' fatto).

## Aperto
- Chiavi proprie: `MotoreAI.esegui(guild_id, user_id)` le usa (fuori da quote e pause, costo 0). Da provare live.
- `test_ticket_form::test_pubblica_due_pannelli_in_un_solo_messaggio` ha dato un `KeyError: 'view'` una volta sotto carico, passa da solo: da controllare.
- TKT-073 (Drive) non fatta. `admin-ticket` 7.142 caratteri; `/admin-ai` 19 figli; `/admin-ruoli` permesso `manage_roles` da decidere.
- Lingue: tetto richiesta giornaliero in memoria; lingua personale solo it/en; `aiuto` vuoto.
- NSFW RedGifs da controllare live; clan sciolto: categoria da togliere a mano; worker musicale senza blacklist all'ingresso.
- `tests/test_premium_invalidazione.py` assegna `db._pool`: da togliere.

## Blocco C (autonomia 24/7) — ramo fix/autonomia
- Migrazioni riservate al blocco C: 0984 e seguenti (0984 = giri_periodici).
- [1 FATTA] `core/base/giro_periodico.py`: `GiroPeriodico(tasks.Loop)` + decoratore `giro_periodico(...)` (stessi parametri di `tasks.loop`, più `subito=True`). Tutti i 56 loop convertiti con codemod. Errori contati, pause 5s..15min, stato in `giri_periodici`, attesa dopo riavvio (solo intervalli >= 5 min), lock `pg_try_advisory_lock` (`leadership`), ascoltatori caduta/ripresa (3 errori di fila) per gli avvisi owner, `stato_giri()`/`giri_in_difficolta()` per /salute. Cricchetto AST in `tests/test_giro_periodico.py`.
- [2 FATTA] Avvio sicuro: `load_all_cogs` -> lista dei falliti; `sincronizza_all_avvio(cog_falliti=)` non sincronizza se manca un cog; impronta salvata illeggibile -> `NON_VERIFICABILE` (niente sync, cambiato il vecchio test); `core/sicurezza/avvio_sicuro.py` (DM owner + giro `_riprova_avvio` che ricarica i cog e rifà la sync, silenzioso); `core/backup/ripristino_differito.py` (view dei 4 cog con I/O nel setup in background con pause crescenti); `core/base/avvisi_owner.py` (voce 6 in gran parte: cadute raggruppate 30 s, pausa 5 min, "tornato" solo se avvisato; `collega_ai_giri` chiamato nel setup_hook). Chiavi `owner_*` in 10 lingue. Cricchetto no-I/O in setup() in `tests/test_avvio_sicuro.py`.
- [3 FATTA, tranne i defer] `core/base/pool_db.py` `PoolConCorsie` (attesa massima 10 s comandi / 15 s eventi, corsia eventi con semaforo: ne restano sempre 2+ ai comandi; `iYokaiBot._run_event` imposta `corsia_db`); `interaction_check` con tetto 2,5 s e risposta `err_bot_occupato`; stesso messaggio per TimeoutError in `handle_app_command_error`; `economia_sospensioni.attiva_in_cache` (TTL 30 s, invalidata dalle scritture; `tests/conftest.py clean_db` la svuota). NON fatto: `defer()` nei comandi pesanti (serve l'elenco dei comandi lenti dal guardiano-limiti).
- [4 FATTA] Musica: `MusicNodeManager.su_nodo_chiuso` (evento wavelink `on_wavelink_node_closed`, NON esiste `node_disconnected` in wavelink 3.x), `riparti_nodi_caduti`, `stato_per_servizio`; `core/musica/music_sorveglianza.py` (giri 30 s nodi + 60 s slot, DM owner se un Lavalink che aveva funzionato resta giu' 120 s); `MusicFleet.sessione()` (rilascio in finally, usato in `play`), `indice_di`, `libera_slot_persi`; `release_session(..., worker_index)` con WHERE sul worker; rimossi i 11 rilasci a mano da `_play_nel_canale` e il parametro `rilascia` di `_con_jukebox`; metodi pubblici del player (`blocco_canale`, `controlli_base`, `ascoltatori_umani`, `privilegi`, `trova_worker`, `rilascia_se_libero`, `entra_in_canale`: rinominati ovunque, test compresi). Fake dei test: `tests/support/flotta_finta.py`.
- [5 FATTA] `deploy/systemd/iyokai-bot.service` (+README, `scripts/installa_servizio.sh --prova`), `core/base/salute.py` (/salute su `SALUTE_PORT` 8424, `MisuraCiclo`, metriche nei log ogni 5 min, avviato in main). Lavalink facoltativo nell'unita'. before_loop dei giri ora si riprova (non uccide il giro).
- [6 FATTA] avvisi: `core/base/avvisi_owner.py` + bot secondari riavviati in `bot_supervisor._supervisore` (5 s..15 min, un solo avviso per serie, LoginFailure non si riprova, chiavi `owner_bot_*`).
- [7 FATTA] avvia.sh/ps1: Lavalink assente = AVVISO, attesa 90 s, password via `curl --config -`; test `tests/test_avvia_script.py`.
- Falliti preesistenti (non nostri): `test_config_schema::test_imposta_lingua_server` (fallisce anche su main); `test_config_rollback_bug6` flaky sotto carico.
- [8 FATTA] `spegni_ordinatamente`: `_con_limite` per ogni passo (servizi 8 s, bot insieme 15 s, sessioni 8 s, db 8 s), poi `db.terminate()` (nuovo) se il pool non si chiude; `ferma_tutti_i_giri()` + `leadership.rilascia()` + `ferma_ripristini()`. TimeoutStopSec=75 nell'unita'. Il test `main_con_due_sigterm` ha il close a 0.3 s (i bot ora si chiudono in parallelo).
- [9 FATTA, in parte] retention a lotti (`LOTTO_RIGHE`, `TempoFinito`, ordine casuale, `sql_*_a_lotti` in data_registry); giveaway a stati (migrazione 0985 `fase_fine`, `prendi_fine` lock advisory, `concludi(solleva_se_discord_non_risponde)`); feed: `FreniInvio` (403/404 -> pausa, 5 rifiuti -> paused); log: `core/log/log_coda.py` (QueueHandler + thread); marchi: pause crescenti e spegnimento dopo 10 cadute; anti-nuke: `on_audit_log_entry_create` -> `security_audit.registra_voce`; `core/base/blocchi_deboli.py` al posto di tutti i dizionari/cache di Lock; transcript ticket: una lettura (tetto 10.000) e rendering in thread; cricchetto "giro senza try/except globale".
  NON fatto: `defer()` nei comandi pesanti; conversione in BoundedCache degli altri ~60 dizionari senza tetto (elenco: `grep -rnE "self\._[a-z_]+: dict\[" core cogs`); ban globale (blocco A).
- [10 FATTA] `tests/test_guasti.py` + `tests/support/proxy_guasto.py` (proxy TCP che si stacca): PostgreSQL giu'/su', Lavalink giu'/su'. NOTA: il test Lavalink end-to-end non e' discriminante col controllo negativo (wavelink a volte si ricollega da solo a proxy ripristinato); il gestore e' provato dal test unitario `test_music_autonomia::test_nodo_caduto_riparte...` (fallisce senza il gestore).
- Decisione D144 scritta; prova live `C-AUTONOMIA` in VERIFICA_LIVE.md.
- Migrazioni del blocco C: 0984 (giri_periodici), 0985 (giveaway fase_fine). Edit a `tests/conftest.py`: `clean_db` svuota la cache delle sospensioni.
- PROSSIMO: leggere l'esito di /tmp/claude-0/run_finale.txt (516 file, DB iyokai_wautonomia2) e correggere; poi rapporto.

## Blocco B — Sandbox obbligatoria (25/11/2026, ramo fix/sandbox)
Fatto (commit sul ramo):
- B1 (c4ac1ad9): niente ripiego. `immagini_sandbox`: tolti `unshare`/modo ridotta; `rete_isolata()` (if_nameindex solo `lo`); `esegui_locale` risponde `non_isolata` se il processo ha rete; `analizza`/`converti` senza servizio = `non_disponibile`. conftest: servizio vero in un thread (session, autouse) + `_interfacce_di_rete` finto («lo»).
- B2 (5f5f4ac0): `core/safe_image.apri_in_sandbox` (cliente sincrono, solo in thread) sostituisce `safe_open_image` ovunque; il decoder sta in `core/immagini/immagini_decodifica.py` (solo worker); nuova richiesta del servizio `pixel <lato> <std|png> <nome>` -> pixel grezzi, il bot fa `Image.frombytes`. `SandboxNonDisponibile` gestita in `core/premium.handle_app_command_error`, `ui_base._rispondi_con_errore`, wrapper di core (raise), chiave `err_sandbox_non_disponibile` in 10 lingue; tolta `amimg_sandbox_ridotta`.
- B3: `core/log/allegati_cancello.py` + `cogs/logging/message_logs.py` (posto PRIMA del download; sopra soglia solo scheda).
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
- FATTO: cogs/leveling (tutti), core/progressi_logic+service, profile_logic, role_safety (`lingua`), `ErroreTesto` in core/i18n (identico a nascoste-ticket), errori con chiave di leveling_settings/shop/stipendi/lasciti/durate (`ErroreDurata`: str italiano per i vecchi chiamanti), `core/base/testo_con_chiave.py` (str con chiave, per note e rifiuti di logiche pure). Utility: invites, starboard, inneschi, server_stats, ruoli_strumenti, backup, role_menus, activity_stats, feed_alerts, restore. Musica: player (ingresso in vocale), request_channel. soundboard, giveaway_logic. D150 (cosa resta italiano). Cricchetto: tests/test_nascoste_livelli_chiavi.py.
- FATTO giro 3 (utility): forms, autoroles, greetings, custom_commands, autoresponder, suggestions, privacy, ruoli_extra, embed_builder(+valida), reminders, scheduled_messages, counters, alert_ruolo_live, schede(+schede_logic), livelli_comandi(+livelli_funzione). snipe, slash_server, tag_opzioni, identita_bot, conteggio, citazioni: nulla da spostare (solo nomi di Choice/comandi, già con chiavi).
- PROSSIMO: `git merge main` quando l'orchestratore unisce b5d896d5+; poi verify.py:311 (agente moderazione) deve passare `lingua` a proposta_consenso_restore; motivi di channel_router.avvisa_proprietario e core/azioni_sicure ancora in italiano.
- Trappola: lo scratchpad è condiviso tra agenti: usare scratchpad/livelli.

## Blocco G (cancello dei download, #69) — 29/11/2026, ramo feat/cancello-allegati
Scheda: /home/user/consiglio/schede/G_cancello.md. DB iyokai_wcancelloallegati. Nessuna migrazione, nessuna decisione nuova.
- FATTO: `core/log/allegati_cancello.py` ha `leggi_allegato(allegato)` + `AllegatiSottoCarico`; tutti gli `await x.read()` di file degli utenti (33 punti in cogs/ e core/) passano dal cancello unico. `allegati_sicuri.conserva` (ticket/ModMail) senza posto: solo scheda, `Copia.sotto_carico`, il transcript scrive «allegato non copiato: il bot è sotto carico». Backup: `preparare_allegati` (riga `allegato_non_copiato_carico_nome`) e `scarica_file` sotto `posto`. Listener (automod immagini, spam trap, risposte ticket, allegati_mostra): saltano l'allegato. Comandi: `AllegatiSottoCarico` va al gestore errori (`premium.handle_app_command_error`, `ui_base`) -> `err_allegati_sotto_carico`. Chiavi in 10 lingue.
- Cricchetto: `tests/test_cancello_cricchetto.py` (AST: ogni `await x.read/save/to_file` in cogs/core sta sotto `async with ...posto` o in ESENTI motivato; avatar/icone/emoji di Discord esclusi). Carico: `tests/test_cancello_carico.py` (50 allegati: max 4 in volo, <=48 MiB).
- Fuori dal cancello (motivato): emoji/sticker/suoni/avatar webhook del clone dei backup (risorse del server, piccole, una alla volta); avatar. NON toccati: download da URL scritti dall'utente (`ruoli_extra` via `safe_richiesta_byte`, `fusione_logic`): non sono allegati Discord, hanno tetto proprio.
- Smoke da fare dopo il merge: cricchetto, test_allegati_*, test_message_logs, backup_messages, i18n_completo.
## Blocco D1-fine (chiusura delle frasi) — 29/11/2026, ramo feat/frasi-fine
Scheda: /home/user/consiglio/schede/D1fine.md. DB iyokai_wfrasifine. Decisione D152. Nessuna migrazione.
- FATTO scanner esteso (`tests/support/frasi_nel_codice.py`): bottoni/tendine a decoratore (`button`, `select`...), `title=` delle classi Modal, `discord.ui.Label`, valori stringa dei dizionari di etichette (con il nome del dizionario), `raise ErroreTesto("frase")`. Cricchetto UNICO `tests/test_cricchetto_frasi_nel_codice.py` (frasi + cacciatore ticket/log/vocali + chiavi composte + dizionari di base con chiave); tolti `test_cricchetto_nascoste.py` e `test_nascoste_livelli_chiavi.py`. KNOWN_FRASI vuoto; eccezioni in `ESENTI_FILE` e `ESENTI_DIZIONARI` con il motivo.
- FATTO conversioni: ~45 bottoni di conferma e simili (label tolta dal decoratore, impostata in `__init__(lingua)`, chiavi `btn_*`), AINonDisponibile.testo_in(lingua), ETICHETTE_STATO, backup livelli, channel_access (`permessi_mancanti(..., lingua)`), command_access ruolo bot, contatori `etichetta_di_base`, export dati (`esporta_utente(lingua=)`), UsciteModal, inviti (modalita, esiti), livelli_funzione (`livfun_*`, tolto `testo_elenco`), nomi storico, comportamenti menu ruoli, stati richieste comandi, temi AI, 91 etichette di `config_impostazioni` (`cfgimp_*`, `etichetta(chiave, lingua)`), nome predefinito vocali, azioni sicure dei tag, parse/format_duration nei cog di moderazione, clear (rif. messaggio).
- Trappole: `t()` senza valori lascia le graffe singole; `scripts/percorsi_nei_testi.py --scrivi` converte i `/percorso` nei testi nuovi; `lingua: str = "it"` in fondo alla firma; per i bottoni a decoratore `self.<metodo>.label = t(...)` dopo `super().__init__`.
- RESTA (Aperto): `ImpostazioneNonValida` (48 raise italiani), ~100 `ValueError("frase")` fuori da ticket/log/vocali (elenco: scratchpad frasi-fine), `errore_ruolo_admin`/`MESSAGGIO_RUOLO_ADMIN` e altri messaggi hidden di command_access, `ETICHETTE[gratuito]` in piani.

## Blocco D1-sottoclassi (errori delle sottoclassi di ValueError, #77) — 29/11/2026, ramo feat/frasi-sottoclassi
Scheda: /home/user/consiglio/schede/D1sottoclassi.md. DB iyokai_wfrasisottoclassi. Decisione D153. Nessuna migrazione.
- FATTO: RegolaNonValida (48 raise, `regola_err_*`; `leggi_durata` rilancia la chiave di ErroreDurata), ImportNonValido (15, `liv_import_err_*`, riga come numero), ImmagineNonValida (6, `ai_img_err_*`), LivelloNonValido, FileTroppoGrande, ModuloNonCambiabile, TroppeRegole (1) e `errore_durata_caso(…, lingua)`: 72 chiavi in 10 lingue; chi li mostra usa `testo_errore(errore, lingua)` (pannelli AutoMod, `/admin-livelli importa`, immagine ingrandita, durata di un caso).
- `ErroreTesto.__init__(chiave, /, **valori)`: chiave solo posizionale (un segnaposto puo' chiamarsi `chiave`).
- Cricchetto: `tests/test_cricchetto_errori.py` ricava le sottoclassi di ValueError dal codice; `ESENTI_CLASSI` (PatchRifiutata, solo owner) e `ESENTI_ERRORI` (ErroreLog, difesa); tolte le 2 voci «ancora da convertire» di ESENTI_GESTORI. Test nuovi: `tests/test_errori_sottoclassi.py`.
- Appunti: in `liv_import_err_*` la riga e' un numero (`Riga {riga}`), non un testo; un nome di test che inizia per «test» importato in un file di test lo raccoglie pytest (alias).
- Prossimo: niente, blocco finito; smoke dopo il merge (cricchetti errori, i18n_*, test_automod_*, test_livelli_import).

## Sicurezza B1-B14, A2, W6 — 22/12/2026, ramo fix/sic-core (#150)
FATTO e committato: B1 (D217), B2+B12 (`core/comandi/owner_totp.py`, D218, migr. 1200), B9+W6 (cestino, D219, migr. 1201),
B11, B13+A2 (D220, `scripts/permessi.sh`), B14. Un comando `/owner` nuovo va classificato in `tests/test_owner_comandi_totp.py`.
RESTA: smoke da fare + suite completa (toccato database.py); prove SC-* in VERIFICA_LIVE. Le copie automatiche ruotano
ancora con cancellazione vera (dopo un nuke le nuove sostituiscono le buone). Pagine owner del pannello senza TOTP.

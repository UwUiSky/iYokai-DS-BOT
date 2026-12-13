# Copertura del pannello (D16, #91)

Ogni impostazione che un comando scrive deve poter essere cambiata anche dal pannello web, **dallo stesso punto unico** (D16).
Questo file è l'inventario; il cricchetto sta in `tests/test_panel_copertura.py` (un nome che ora ha il pannello si toglie dall'insieme e da qui; non se ne aggiungono).

Come si legge: **modulo → funzione → rotta**, oppure «manca».

## 1. Impostazioni dei server: schede dei moduli

Pagina `/server/{id}/modulo/{nome}` (rotta `salva_impostazione`), funzione `core.config_impostazioni.imposta_impostazione`
(stessi controlli di `SETTINGS_SCHEMA`, con lo storico). I ruoli che il bot dà da solo passano da `check_role_assignable`.

| Modulo | Impostazioni (chiavi) |
|---|---|
| `automod` | `automod_parole_nick`, `automod_nomi_dehoist`, `automod_nomi_simboli`, `automod_avviso_attivo`, `automod_avviso_testo`, `odio_blocco_attivo`, `odio_blocco_messaggio`, `odio_richiami_soglia`, `odio_richiami_minuti`, `odio_timeout_minuti`, `immagini_filtro_attivo`, `immagini_azione`, `immagini_timeout_minuti`, `immagini_canale_log_id`, `sandbox_secondi_giorno`, `account_rubato_attivo`, `account_rubato_minuti_uguali`, `account_rubato_minuti_malevole` |
| `custom_commands` | `custom_command_requests_channel_id`, `tag_ruolo_creatori` |
| `fun` | `fun_immagini_post`, `fun_gif_cerca`, `fun_telefono` |
| `invites` | `inviti_log_channel_id`, `inviti_link_mode` |
| `leveling` | `progressi_attivi`, `progressi_obiettivo_server`, `negozio_web` |
| `logging_advanced` | `log_webhook`, `log_webhook_utente` |
| `logging_basic` | `log_channel_id`, `log_webhook` |
| `moderation_actions` | `mod_log_channel_id`, `mod_ban_giorni_messaggi`, `mod_timeout_predefinito`, `mod_casi_esterni`, `mod_avviso_warn_soglia`, `mod_avviso_rientro`, `mod_motivo_obbligatorio`, `mod_scadenza_automod_giorni`, `mod_utente_vede_casi`, `mod_conferma`, `mod_risposte`, `mod_risposte_secondi`, `mod_anonimo`, `mod_dm_testo_warn`, `mod_dm_testo_kick`, `mod_dm_testo_ban`, `mod_dm_testo_tempban`, `mod_dm_testo_softban`, `mod_dm_testo_timeout`, `mod_dm_testo_mute`, `mod_avviso_canale_id`, `mod_storico_nomi`, `mod_persistenza`, `mod_registro_chat`, `appelli_channel_id`, `appelli_timeout`, `mute_role_id`, `isolamento_role_id`, `isolamento_channel_id` |
| `moderation_report` | `report_channel_id` |
| `music` | `music_max_volume`, `music_max_track_minutes`, `music_stay_when_queue_ends`, `music_allowed_voice_channel_id`, `music_banned_words`, `music_idle_minutes`, `music_known_sites_only`, `music_queue_mode`, `music_fallback_playlist`, `music_daily_playlist`, `music_persist_queue`, `music_announce`, `music_announce_channel_id`, `music_default_search`, `music_dj_mode`, `music_dj_role_id`, `music_skip_vote_percent`, `music_empty_pause`, `music_bot_status`, `music_search_country`, `music_jukebox_price`, `music_audio_only` |
| `spam_trap` | `spam_trap_punizione` |
| `suggestions` | `suggestions_channel_id`, `suggestions_decided_channel_id` |
| `tickets` | `ticket_support_role_id`, `ticket_max_per_utente` |
| `verify` | `verify_unverified_role_id`, `verify_captcha_tipo`, `verify_log_compatto`, `verify_promemoria_minuti`, `verify_scadenza_minuti`, `verify_azione_scadenza`, `verify_azione_fallita`, `verify_solo_sospetti`, `verify_azione_eta`, `verify_blocca_vpn`, `verify_paesi`, `verify_paesi_soglia`, `verify_paesi_minuti`, `verify_paesi_canale_id`, `verify_alt_ruolo_id`, `verify_captcha_lunghezza`, `verify_captcha_misura`, `verify_captcha_colore`, `verify_dm_ingresso`, `verify_testo_pagina` |
| `voice_temp` | `voicetemp_scorta` |

## 2. Pagine proprie (stesso punto unico del comando)

| Pagina | Rotta | Funzione del punto unico |
|---|---|---|
| Modulo acceso/spento | `POST /server/{id}/modulo` | `config_schema.imposta_modulo` (i moduli di sicurezza chiedono il livello SECURITY: ``anti_nuke`, `anti_raid`, `global_ban`, `lockdown`, `spam_trap`, `verify``) |
| Lingua del server | `POST /server/{id}/lingua` | `config_schema.imposta_lingua_server` |
| Ruoli admin / mod / modban | `POST /server/{id}/ruolo` | `command_access.imposta_ruolo` |
| Permessi dei comandi | `POST /server/{id}/permessi` | `panel_bridge.risincronizza_permessi` |
| Marchio e aspetto del bot | `/server/{id}/marchio`, `/aspetto` | `panel_bridge.applica_marchio`, `applica_aspetto` |
| AI del server | `/server/{id}/ai`, `/ai/interruttori`, `/ai/altro` | `ai_impostazioni.imposta_*`, `panel_bridge.applica_ai` |
| Tornei: spazio, regole, varianti, **canale dello staff** | `POST /server/{id}/tornei` | `ac_spazio_servizio.imposta_spazio`, `iyokai_ac_servizio.imposta_regole`, `aggiungi_variante`, `imposta_canale_staff` |
| Proprietario: premium, AI, licenza Desktop, **livello delle funzioni** | `/proprietario/*` | `applica_premium_modulo`, `applica_manutenzione_ai`, `applica_licenza_desktop`, `applica_livello_funzione` |
| Risposte del bot (private, cancellazione, colori premium, canale dei bot) | `POST /server/{id}/risposte` | `risposte_server.imposta_risposte` |
| Inviti (canale, ruolo, modalità, età minima, rientri finti) | `POST /server/{id}/inviti` | `invite_service.imposta_opzioni` |
| Ticket: categoria, ruolo e ruoli di supporto, Roblox, chiave Bloxlink, archivio | `POST /server/{id}/ticket/impostazioni` | `ticket_setup.imposta_configurazione`, `aggiungi_ruolo_supporto`, `togli_ruolo_supporto`, `ticket_integrazioni_servizio.imposta`, `ticket_archivio_canale.imposta` |
| Backup: modalità di ripristino e DM automatico ai nuovi membri | `POST /server/{id}/join/modo` | `backup_ripristino_modo.imposta_modo` |
| Moderazione: DM per azione, aspetto dei casi | `POST /server/{id}/moderazione` | `moderation_opzioni.imposta_dm`, `moderation_aspetto.imposta_aspetto` |
| AutoMod: emergenza (blocco per menzioni, panico), parole di base, nomi, proprie e lecite | `POST /server/{id}/automod/emergenza`, `/parole`, `/voce` | `automod_emergenza.imposta_config`, `automod_parole_opzioni.imposta_base`, `imposta_nick`, `imposta_pulizia_nomi`, `aggiungi_voce`, `rimuovi_voce` |
| Politica dei comandi: comandi spenti, canali, ruoli e utenti ignorati, ruoli richiesti (selezione multipla con tetto 250) | `POST /server/{id}/politica/elenchi`, `/comando`, `/richiesto` | `command_policy.modifica_elenco`, `modifica_ruolo_richiesto` |
| Sicurezza: ruoli extra e modalità cieca della verifica, ruoli staff e canali in più della Spam Trap | `POST /server/{id}/sicurezza/verifica`, `/trappola` | `verify_opzioni.imposta_ruoli_extra`, `imposta_sospensione`, `security_access.modifica_ruoli_staff`, `SpamTrapCog.imposta_canali_extra` |
| Alias e prefisso | `POST /server/{id}/alias/aggiungi`, `/togli`, `/prefisso` | `alias_servizio.imposta_alias`, `togli_alias`, `imposta_prefisso` |
| Log personalizzati: canale e testo per evento, forum delle viste | `POST /server/{id}/log-personalizzati` | `log_personalizza_servizio.imposta_rotta`, `imposta_formato`, `imposta_forum` |
| Gruppi di tag (canale e ruolo) | `POST /server/{id}/tag-gruppi` | `tag_gruppi_servizio.imposta_gruppo_tag`, `togli_gruppo_tag` |
| Modello e tetto dei fornitori AI (proprietario) | `POST /proprietario/ai-modello` | `ai_servizio.imposta_scelte_owner` |
| Musica del proprietario: fonti, parole vietate, paese | `POST /proprietario/musica` | `music_owner_servizio.imposta_stato_fonte`, `cambia_parola`, `imposta_paese` |
| Menu dei ruoli: gruppo e tavolozza dei colori | `POST /server/{id}/menu-ruoli` | `ruoli_menu_servizio.imposta_gruppo_menu`, `imposta_colori_menu` |
| Pannelli dei ticket: aspetto, chiusura automatica, voto, risposte standard, sollecito | `POST /server/{id}/ticket/pannelli` | `ticket_pannello_opzioni.imposta_aspetto_pannello`, `imposta_chiusura_pannello`, `imposta_voto_pannello`, `imposta_standard_pannello`, `imposta_sollecito_pannello` |
| ModMail e accesso dei pannelli ticket | `POST /server/{id}/ticket/pannelli` (azione modmail, accesso) | `modmail_servizio.imposta_modmail`, `ticket_pannello_opzioni.imposta_regola_accesso`, `imposta_accesso_pannello` |
| Strumenti: gruppo di canali del lockdown, pesi dei ruoli nei sondaggi, colore predefinito degli embed | `POST /server/{id}/strumenti` | `strumenti_servizio.imposta_gruppo_blocco`, `imposta_peso_sondaggio`, `togli_peso_sondaggio`, `imposta_colore_embed` |
| Negozio: oggetti a rotazione, azione di un oggetto | `POST /server/{id}/negozio` | `negozio_servizio.imposta_rotazione_negozio`, `imposta_oggetto_a_rotazione`, `imposta_azione_oggetto` |
| AI nei ticket (prima risposta, riassunto) | `POST /server/{id}/ticket/pannelli` | `ticket_pannello_opzioni.imposta_ai_pannello` |
| Backup, vocali, statistiche, classifica, avvisi, benvenuto, embed, join | `web_panel_*.py` | le funzioni dei rispettivi servizi |

## 3. Funzioni `imposta_*` coperte perché scrivono solo chiavi già nelle schede

| Funzione | Chiave (o una delle chiavi) della scheda |
|---|---|
| `account_rubato_opzioni.imposta_minuti` | `account_rubato_minuti_uguali` |
| `log_webhook.imposta_a_nome_utente` | `log_webhook_utente` |
| `moderation_opzioni.imposta_anonimo` | `mod_anonimo` |
| `moderation_opzioni.imposta_avviso_rientro` | `mod_avviso_rientro` |
| `moderation_opzioni.imposta_avviso_warn` | `mod_avviso_warn_soglia` |
| `moderation_opzioni.imposta_casi_esterni` | `mod_casi_esterni` |
| `moderation_opzioni.imposta_conferma` | `mod_conferma` |
| `moderation_opzioni.imposta_dm_testo` | `mod_dm_testo_warn` |
| `moderation_opzioni.imposta_durata_timeout` | `mod_timeout_predefinito` |
| `moderation_opzioni.imposta_giorni_ban` | `mod_ban_giorni_messaggi` |
| `moderation_opzioni.imposta_motivo_obbligatorio` | `mod_motivo_obbligatorio` |
| `moderation_opzioni.imposta_scadenza_automod` | `mod_scadenza_automod_giorni` |
| `moderation_opzioni.imposta_utente_vede_casi` | `mod_utente_vede_casi` |
| `odio_opzioni.imposta_blocco` | `odio_blocco_attivo` |
| `odio_opzioni.imposta_richiami` | `odio_richiami_soglia` |
| `progressi_service.imposta_attivo` | `progressi_attivi` |
| `progressi_service.imposta_obiettivo_server` | `progressi_obiettivo_server` |

## 4. Manca (il cricchetto)

### 4.1 Chiavi dei server senza pannello


### 4.2 Funzioni `imposta_*` senza rotta

- `ai_voce_repo.imposta_evento` — AI
- `iyokai_ac_servizio.imposta_documento` — AI
- `automod_regole_service.imposta_azioni_filtro` — AutoMod
- `odio_libreria_repo.imposta_stato` — AutoMod
- `alert_gestione_repo.imposta_modello` — Avvisi dei feed
- `auto_repo.imposta_foto` — Giochi
- `fun_impostazioni_repo.imposta_carte` — Giochi
- `messaggi_auto_repo.imposta_citazioni` — Giochi
- `tela_repo.imposta_blocco` — Giochi
- `telefono_repo.imposta_canale` — Giochi
- `inviti_extra_repo.imposta_etichetta` — Inviti
- `web_repo.imposta_accorcia` — Link e sito
- `contenuti_repo.imposta_righe` — Livelli
- `mondo_repo.imposta_eventi` — Livelli
- `nsfw_servizio.imposta_attivo` — NSFW
- `nsfw_servizio.imposta_autopost` — NSFW
- `autorisposte_globali_repo.imposta_spente` — Risposte automatiche
- `ruoli_extra_repo.imposta_immagine_menu` — Ruoli extra
- `immagini_trappola_service.imposta_stato` — Sicurezza

### 4.3 Escluse di proposito (elenchi espliciti nel test, non cricchetto)

Personali: scelte di una sola persona (dispositivo Desktop, promemoria, assistente AI personale, GIF, voto). Non sono del server: stanno nei comandi personali e nell'app.

- `ai_repo.imposta_assistente`
- `ai_repo.imposta_stile_consentito`
- `desktop_repo.imposta_ambiti`
- `desktop_repo.imposta_menzioni`
- `desktop_repo.imposta_parole`
- `desktop_repo.imposta_token`
- `gif_privacy_repo.imposta_blocca_tutti`
- `progressi_repo.imposta_promemoria`
- `progressi_service.imposta_promemoria`
- `voto_repo.imposta_auto`

Di stato: riferimenti o passaggi di stato su una cosa precisa (id del messaggio di un evento o sondaggio, punti di reputazione dati dallo staff, ciclo di vita di un torneo), non scelte del server.

- `eventi_repo.imposta_evento_discord`
- `eventi_repo.imposta_messaggio`
- `iyokai_ac_servizio.imposta_stato`
- `music_cartella_repo.imposta_dettagli`
- `music_paese_logic.imposta_paese_globale`
- `music_settings_logic.imposta_parole_globali`
- `music_sources.imposta_override`
- `reputazione_repo.imposta_punti`
- `sondaggi_nativi_repo.imposta_messaggio`
- `sondaggi_repo.imposta_messaggio`
- `ticket_repo.imposta_note_thread`
- `ticket_standard_repo.imposta_messaggio`

Dismesse: la chiave resta nello schema (i vecchi valori si leggono ancora) ma non va nel pannello.

- `verify_condividi_nome` — D143: gli altri server non si nominano più

## 5. Cosa il pannello non farà mai (di proposito)

- Le chiavi che decidono **chi può fare cosa** (`CHIAVI_SOLO_PROPRIETARIO`: livello dei permessi del backup, ruoli immuni, parole base dell'AutoMod): restano ai comandi.
- `logging_soundboard_watermark`: lo scrive il bot, non un comando.


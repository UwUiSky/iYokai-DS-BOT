# Memoria dev-moderazione
## Aggiornata
2026-12-20, giro SCF3 (ramo fix/sicurezza-iniezioni, wt /home/user/wt-sc-inj, DB iyokai_wsic1; nessuna migrazione; #150): 5 voci su 5 fatte, smoke da fare.
2026-12-07, giro BAN1 (ramo feat/ban-secondi-account, wt /home/user/wt-ban, DB iyokai_wban, migr. 1010-1014; #182). Voci 1-5 fatte (giro BAN1 finito).
2026-12-06, giro MOD1 (ramo fix/moderazione-caccia, wt /home/user/wt-mod-caccia, DB iyokai_wmod; nessuna migrazione): correzioni della caccia ai bug. Smoke da fare.
(prima) 2026-11-23, r3mod (migr. 0930, restano 0931-0939) e r1rete (0820).

## In corso
BAN1 finito (5 voci su 5): ban_vita, account_segnali, secondi_account, nome_caso, avvisi_giocatore+ban_rete (migr. 1010-1013 usate, 1014 libera). Smoke da fare. Dopo il merge: test_moderation_ban_vita, test_security_segnali_account, test_security_secondi_account, test_privacy_nome_di_caso, test_security_ban_rete_avvisi, test_backup_dati_personali, test_log_istantanee, test_forget_user, test_desktop_*api, tree/i18n/riferimenti.
Giro MOD2 finito (2 voci su 2: #168, #169). Dopo il merge: smoke (test_security_esiti_tradotti_168, test_anti_nuke_guardie_117, test_lockdown, test_catalogo_r2mod_blocco_mirato, test_verify_*, test_cricchetto_frasi_nel_codice, test_i18n_completo), prova su Discord.
## Fatto
- SCF3 #150: Traduci senza regex (pezzi fissi + str.find, to_thread); import ban salta owner/sopra tetto/sopra bot; CSV backup e verifica con neutralizza_cella; regex admin da core/regex_utente (max_mem); sfide: _chiusa resta True. Test: tests/test_sicurezza_iniezioni_sc1.py
- MOD2 #169: la cache di verify_repo (_config_cache, _versioni) non si svuotava tra i test con DB pulito: la fixture `scenario` (test_verify_risposta_subito) la svuota; test in test_verify_ruoli_extra
- MOD2 #168: esiti anti-nuke (ruolo, membro, link, bot, prune) e riepilogo blocco/panico tradotti (chiavi antinuke_int_*, lockdown_riep_*); testo_riepilogo(lingua, canali_scelti); test_security_esiti_tradotti_168
- MOD1: untimeout con check_can_moderate e test del log con gerarchia vera (voci 1,10); unmute con gerarchia/ruoli immuni (2); lock/unlock/slowmode: view_channel+manage_channels nel canale scelto, chiave channelcontr_non_hai_il_permesso_nel_canale (3); esiti verifica con `chiave` in VerifyOutcome, `testo_esito` in verify.py, reason stabile nel db (4); anti-nuke `EsitoPunizione(testo, ruoli_tolti, fermato)`, rete avvisata solo se fermato (5,6); testi panico/blocco tradotti (lockdown_*); warn/timeout con defer (7); warn togli non su se stessi (8); anti-raid primo_del_raid segnato prima dell'await (9)
- r3mod: gradino `mute` della scala, shadowban (D127, D128); test_moderation_shadowban, test_moderation_mute_scala
- r3automod: core/automod_avviso.py, core/moderazione_traduci.py + bottone Traduci; test_automod_avviso, test_moderazione_traduci
- r2mod (parti 1-3), r15-r19: vedi git log e REGISTRO_RISOLTE (MOD-008/016/018/019/033/034/035/040/051/053/060/063/091-097/103/104, AMD-030/031/057/071, VER-002...028, UTL-204/205, AutoMod A1-A9)
## Cose imparate
- Rotta nuova del pannello: va anche in core/web_panel_accesso.py (tabella rotte), se no 403. Locales testi.json: json.dumps indent=2 ensure_ascii=False riscrive identico (aggiunge in coda); comandi.json: righe inserite a mano dopo il comando vicino
- Test con fake_role: is_default() e' vero solo per id 0, quindi @everyone finto = fake_role(0); i canali finti vogliono .guild e overwrites_for/set_permissions a mano; guild.get_member va registrato o check_can_moderate dice «non riesco a verificare»
- Cog con CogConGruppi: se sovrascrivi cog_load/cog_unload chiama super(), altrimenti i comandi non entrano nell'albero
- Config e` frozen: nei test l'OWNER_ID e` quello di conftest (123456789); i test non scaricano liste (LINK_LISTE_ATTIVE=nessuna in conftest)
- Metodi di repo senza chiamante in produzione rompono test_repository_callers; stringhe «/qualcosa» nel codice sono lette da test_riferimenti_comandi
- Chiavi guild nuove: aggiungi tipo in config_history (SETTINGS_SCHEMA + CONTROLLI_PER_TIPO) e un valore in SETTINGS_VALIDE di test_config_import_validation; descrizioni di opzioni e comandi entro 95 caratteri
- Nei test fake_member(1) e' il proprietario (owner_id=1): usa altri id per chi deve essere sanzionato
- Locales: json.dumps(ensure_ascii=False, indent=2 testi / 1 comandi)+newline riscrive il file identico: si puo' usare; i comandi in en-US vanno in `descrizioni` (percorso intero) e `nomi` (nome singolo)
- Un comando nuovo: aggiungilo agli ATTESI di test_f7_moderazione_gruppi; `$3 - INTERVAL` in asyncpg vuole il cast ::timestamptz
- Anti-giri-a-vuoto (A9): esegui_azioni segna in automod_eventi_logic.effetti ruolo/nome/uscita PRIMA di agire; casi con origine automod ignorati; thread creati dal bot ignorati (e_un_nostro_bot sull'autore)
- Testi: locales/it e en-US testi.json, riga in coda (no json.dump); un test che mette un'opzione nuova letta da db va patchato (db non connesso nei test di cog)
- Scadenze IP (verify_ip): il ban vince sempre (on_member_remove arriva anche dopo il ban); kick riconosciuto dal registro audit, senza permesso = uscita volontaria; log IP: mai exc_info, solo type(errore)
- data_registry: test_riferimenti_comandi legge anche le note: mai «/privacy», scrivere «/utility privacy cancella»
- Regole AutoMod: azioni vecchie (delete,warn,mute,kick,ban) -> azioni_dai_nomi_vecchi (ordine di prima); actions-set/mute-duration scrivono anche via servizio (doppia scrittura fino ad A4)
- Verifica web: i segnali delle intestazioni si ignorano se il socket e' privato o proxy fidato (reverse proxy non dichiarato bloccherebbe tutti); IP non globali mai bloccati (is_global)
- Locales comandi.json: mai riscrivere con json.dump (chiavi ordinate/escape): inserire la riga di testo
- CSP del pannello: script solo su /verifica/ (CSP_VERIFICA); resto default-src none
- Chiavi guild nuove con tipo nuovo: CONTROLLI_PER_TIPO in config_history; i campi in SCHEDE di core/config_impostazioni.py (pannello)
- D15: Mod non ha listener; azioni di sicurezza via bot_roles; e_un_nostro_bot per "e' il bot"
- discord.RateLimited NON e' HTTPException: va preso a parte
- Tabelle sicurezza e verify in run_migrations dei repo; config anti-raid/anti-nuke in JSON: campi nuovi senza migrazione
- Colonne nuove su tabelle dei repo: migrazione numerata (gira dopo i repo). Tabella nuova: anche in core/data_registry.py
- Smoke e suite oltre 2 min: run_in_background su log in scratchpad (grep sul log, mai pipe con tail nel foreground)
- Il bot non puo' scrivere a un bannato/espulso: DM prima, cancellato se l'azione fallisce
- Stato su DB PRIMA dell'azione irreversibile; job di scadenza protetti con controllo nell'handler
- Opzione facoltativa nuova: va DOPO le obbligatorie (test che chiamano callback per posizione)
- test_riferimenti_comandi legge anche docstring e messaggi: citare il percorso intero
- Nuove chiavi guild settings: SETTINGS_SCHEMA + CONTROLLI_PER_TIPO + tests/test_config_import_validation.py; chi-puo'-cosa anche CHIAVI_SOLO_PROPRIETARIO
- Comando nuovo: ATTESI in test_f7_moderazione_gruppi e locales/comandi.en.json (nome e descrizione)
- Ogni modulo in cogs/ ha setup(): codice senza cog va in core/ (test_command_tree_invariants lo controlla)
- Tabelle senza chiamante in produzione = cricchetto di test_repository_callers: meglio cancellare il metodo
- normalizza() del filtro legge "!" come i: per le chiavi di cache usare parole+casefold, non normalizza
- Test del cog automod: db finto passato come `archivio` alle funzioni (mai db._pool); libreria_odio va finta (AsyncMock) senza pool
- Str.replace sostituisce TUTTE le occorrenze; con piu' decorator uguali cercare l'indice dopo il nome del comando
- Migrazioni: girano in ordine di numero: un ALTER su una tabella creata da 0512 deve avere numero maggiore (0532, non 0511)
- Sostituire un blocco con slice: ancorare sul sottogruppo (SOTTOGRUPPO_MOTIVI), mai sul solo nome=«aggiungi» (ce ne sono due): ho cancellato 3 comandi e l'ha visto test_f7
- Un comando che esegue un altro comando (applica, tasti scheda) deve ricontrollare il livello: /mod-sanzioni e /mod-ban hanno livelli diversi (D2)
- Test che chiamano il callback di un cog: get_member deve conoscere sia il moderatore sia il bersaglio (side_effect per id), se no «su te stesso»
- Il DM delle sanzioni legge le opzioni dal db: i test dei cog senza db vanno patchati (core.moderation_dm.costruisci)
- pytest raccoglie come test ogni nome `test*` importato nel file (testo_esito): importare il modulo, non la funzione
- Test che aspettano una race: i fake non cedono il controllo; serve un await lungo (sleep 0.3) nel punto lento, o il secondo ingresso arriva a cosa fatta
- Test con DB vero + comando che ora fa defer: l'esito va letto da followup.send, non response.send_message
## Aperto
- SCF3: ogni regex degli admin passa da core/regex_utente.compila (test_nessun_re2_compile_fuori_dal_punto_unico); ogni cella CSV da neutralizza_cella
- r3automod: l'avviso si salta se la regola ha gia' mandato dm/warn/kick/ban/avviso_canale (scelta mia, D110); il bottone Traduci riconosce i testi fissi solo per testo esatto o modello; i motivi misti (testo fisso + dati) vanno all'AI
- re2 non ha re2.IGNORECASE: usare il prefisso (?i). Comando che deve continuare dopo una conferma: ritorna l'interazione del tasto e il comando sostituisce `interaction` (la prima e` gia` risposta)
- Mai lanciare pytest di altri file sullo stesso DB mentre ne gira uno in background: e anche modificare cog durante la run falsa i test dell'albero comandi
- M5: _prepara_massa dà (ids, motivo); nel DM il nome locale del messaggio inviato è dm_inviato (il parametro dm del comando è un bool)
- MOD2: restano italiani in lockdown_service gli Esito di errore («gia' bloccato», «Blocco interrotto», «Non c'e' nessun blocco») e i motivi dell'audit log; test_verify_ruoli_extra order-dependent: risolto in MOD2 (cache config)

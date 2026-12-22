## Aggiornata
2026-12-20, giro SCF5 (ramo fix/sicurezza-lacune, wt /home/user/wt-sc-lac, DB iyokai_wsic2; nessuna migrazione numerata, tabella clan_creazioni nel repo; #150): 6 voci su 6 fatte, smoke da fare.
(prima) SCF3 (iniezioni), BAN1 (migr. 1010-1014), MOD1/MOD2, r3mod (0930).

## In corso
SCF5 finito. Dopo il merge: smoke (test_sicurezza_lacune_sc5, test_server_sync_logic, test_moderation_tempban_modi, test_moderation_appelli, test_guild_clan_*, test_clan_*, test_voice_temp_*, test_data_registry, test_giro_periodico, test_i18n_completo, test_cricchetto_frasi_nel_codice, test_repository_callers) e passo live SC-LACUNE.

## Fatto
- SCF5 #150: sincronia ban (backup.py _ban_sincronizzato: autore da resolve_voce, staff MODBAN in B con command_access.ha_livello, bersaglio sotto autore e bot, motivo [iyokai-sync:ID], sban solo se ban nato da lì, riga nel mod-log); tempban (sban a mano cancella la scadenza, scadenza sbanna solo caso attivo con stesso motivo); gilde (clan_creazioni 1/24h, tetto 50, core/gilda_nome_logic, NESSUNA_MENZIONE, manage_channels solo sui canali, ripara_gilda + giro 6h); vocali (pausa 10 s sul generatore, rename filtrato). Test: tests/test_sicurezza_lacune_sc5.py
- SCF3 #150: Traduci senza regex (pezzi fissi + str.find, to_thread); import ban salta owner/sopra tetto/sopra bot; CSV backup e verifica con neutralizza_cella; regex admin da core/regex_utente (max_mem); sfide: _chiusa resta True. Test: tests/test_sicurezza_iniezioni_sc1.py
- MOD2 #169: la cache di verify_repo (_config_cache, _versioni) non si svuotava tra i test con DB pulito: la fixture `scenario` (test_verify_risposta_subito) la svuota; test in test_verify_ruoli_extra
- MOD2 #168: esiti anti-nuke (ruolo, membro, link, bot, prune) e riepilogo blocco/panico tradotti (chiavi antinuke_int_*, lockdown_riep_*); testo_riepilogo(lingua, canali_scelti); test_security_esiti_tradotti_168
- MOD1: untimeout con check_can_moderate e test del log con gerarchia vera (voci 1,10); unmute con gerarchia/ruoli immuni (2); lock/unlock/slowmode: view_channel+manage_channels nel canale scelto, chiave channelcontr_non_hai_il_permesso_nel_canale (3); esiti verifica con `chiave` in VerifyOutcome, `testo_esito` in verify.py, reason stabile nel db (4); anti-nuke `EsitoPunizione(testo, ruoli_tolti, fermato)`, rete avvisata solo se fermato (5,6); testi panico/blocco tradotti (lockdown_*); warn/timeout con defer (7); warn togli non su se stessi (8); anti-raid primo_del_raid segnato prima dell'await (9)
- r3mod: gradino `mute` della scala, shadowban (D127, D128); test_moderation_shadowban, test_moderation_mute_scala
- r3automod: core/automod/automod_avviso.py, core/moderazione/moderazione_traduci.py + bottone Traduci; test_automod_avviso, test_moderazione_traduci
- r2mod (parti 1-3), r15-r19: vedi git log e REGISTRO_RISOLTE (MOD-008/016/018/019/033/034/035/040/051/053/060/063/091-097/103/104, AMD-030/031/057/071, VER-002...028, UTL-204/205, AutoMod A1-A9)
## Cose imparate
- Rotta nuova del pannello: va anche in core/pannello/web_panel_accesso.py (tabella rotte), se no 403. Locales testi.json: json.dumps indent=2 ensure_ascii=False riscrive identico (aggiunge in coda); comandi.json: righe inserite a mano dopo il comando vicino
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
- Staff in un altro server senza interazione: command_access.ha_livello(guild, membro, Livello); chi ha agito: security_audit.resolve_voce (se il bot stesso ha agito, il moderatore e` nel caso)
- Fake di followup.send nei test dei cog (test_guild_clan_cog_behavior) vanno allargati quando un messaggio prende allowed_mentions; tabella nuova di un repo: DELETE nelle pulizie dei test che cancellano clans
- Metodo di repo che prima non aveva chiamante e ora lo ha: toglilo da KNOWN_UNCALLED (test_repository_callers)
## Aperto
- SCF3: ogni regex degli admin passa da core/regex_utente.compila (test_nessun_re2_compile_fuori_dal_punto_unico); ogni cella CSV da neutralizza_cella
- r3automod: l'avviso si salta se la regola ha gia' mandato dm/warn/kick/ban/avviso_canale (scelta mia, D110); il bottone Traduci riconosce i testi fissi solo per testo esatto o modello; i motivi misti (testo fisso + dati) vanno all'AI
- re2 non ha re2.IGNORECASE: usare il prefisso (?i). Comando che deve continuare dopo una conferma: ritorna l'interazione del tasto e il comando sostituisce `interaction` (la prima e` gia` risposta)
- Mai lanciare pytest di altri file sullo stesso DB mentre ne gira uno in background: e anche modificare cog durante la run falsa i test dell'albero comandi
- M5: _prepara_massa dà (ids, motivo); nel DM il nome locale del messaggio inviato è dm_inviato (il parametro dm del comando è un bool)
- MOD2: restano italiani in lockdown_service gli Esito di errore («gia' bloccato», «Blocco interrotto», «Non c'e' nessun blocco») e i motivi dell'audit log; test_verify_ruoli_extra order-dependent: risolto in MOD2 (cache config)

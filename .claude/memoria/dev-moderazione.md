# Memoria di dev-moderazione

Le trappole dell'area che valgono anche domani. Il lavoro fatto sta nella storia di git.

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

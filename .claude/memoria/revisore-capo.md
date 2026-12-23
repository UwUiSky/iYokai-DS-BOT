# Memoria di revisore-capo

Le trappole dell'area che valgono anche domani. Il lavoro fatto sta nella storia di git.

- Chiave di impostazione nuova: SETTINGS_SCHEMA + SCHEDE (config_impostazioni) + `imposta_impostazione`; senza schema l'export del server non si re-importa. Test del dizionario SETTINGS_VALIDE in test_config_import_validation.
- Viste che chiamano `comando.callback(...)`: i controlli del gruppo (Livello) saltano; ricontrollare il livello di OGNI azione alla conferma e non scrivere «fatto» dopo la callback (può aver rifiutato). Modali con lavoro lento: defer prima.
- Ticket a thread: `guild.get_channel` non vede i thread (usare `get_channel_or_thread`), la cancellazione arriva da `on_raw_thread_delete`; i finti con `get_channel` vanno allineati. Giri con tetto: cursore per id. Riserve di canali: ogni uscita dalla tabella senza uso = eliminare il canale.
- Ticket: ogni percorso che rimette permessi ai ruoli staff (presa, rilascio, sposta, riapri) deve passare da `ruoli_con_accesso` (solo admin); i permessi personali (reperibili, titolare) vanno guardati a parte. Completamenti: stesso controllo del comando, non un Livello a caso.
- Stati decisi dallo staff (attesa/rifiuto) si leggono PRIMA di ogni uscita anticipata (dato mancante = porta aperta). Soglie a conteggio: salvare poi contare. Il ramo senza issue: `Refs D<n>`, mai un numero a caso.
- Riordino a regex: tabelle di percorsi SENZA `/` (es. COMANDI_VICINI) e sotto-comandi già vecchi sfuggono; confronto albero base/HEAD (livello, permesso, autocomplete) con uno script di dump; scansione `/percorso` contro l'albero vero.
- Riordino dei comandi: i test cercano i percorsi in molti modi (`get_command` a catena, `comando_nel_gruppo(g, f"…")`, `percorsi_del_gruppo`, insiemi ATTESI). Scansione con la tabella della migrazione su tutti i test, poi le corse. Controlli scritti nel corpo (`puo_usare`) sfuggono ai test che leggono solo `.checks`.
- Corse lunghe: `-v --tb=no -rf` (righe man mano), mai `timeout` esterno (niente riepilogo); due metà su due database propri; `pkill -f` col proprio comando: usare `[.]`.
- Lingue: `testo_per` senza `pubblica=True` = lingua personale; embed costruiti a pezzi li trova `tests/test_i18n_pubblica.py`. `comandi.en.json`: "nomi" per SEGMENTO, "descrizioni" per percorso; modificarlo a testo (json.dumps cambia il rientro).
- Controllare il contenuto di ogni commit, non il messaggio; testi che promettono una funzione vanno confrontati col codice; voci `[x]` col catalogo e col test citato (D18).
- Ambiente: `source` dello script env in ogni bash, mai riavviare postgres, database proprio per ramo. Regola owner: niente smoke né suite, «smoke da fare» nel rapporto. Commit senza righe di attribuzione (CLAUDE.md del ramo).
- Database di test condiviso con altri agenti = fallimenti a caso (tabelle di altri rami, righe sparite): rifare la corsa su un database proprio creato e poi tolto.
- Elenchi scaricati: reindirizzamenti https→http (urllib li segue) e reti enormi (0.0.0.0/0) da scartare. Righe aggiunte a messaggi pubblici: `testo_guild`.
- Diff di `.gitignore` e file di configurazione: leggerli sempre (una riga fusa coi commenti smette di ignorare `.env`); test con `git check-ignore --no-index`.
- Merge di main: conflitti nei documenti e in `comandi.en.json`; `docs/comandi/` con `scripts/elenco_comandi_per_lingua.py` (errore finale innocuo; se cambia solo la data, scartare).
- Migrazioni per NOME: mai modificarle; numeri confrontati su tutti i rami (`git ls-tree`). Test di una migrazione: `read_text()` ed `execute`, due volte (rilancio).
- `db._…` usate da un cog = manca una funzione pubblica. `SETTING_X` in `SETTINGS_SCHEMA`; tabelle in `core/base/data_registry.py`; metodi senza chiamanti rompono `test_repository_callers.py`.
- Mutazioni: test scritto prima del fix e visto rosso; script con `str.replace` contato. Test appeso: `asyncio.wait_for`.
- Doppio clic: `asyncio.gather` con `tests/support/concorrenza.apri_connessioni`; segno sincrono prima del primo await. Compiti differiti: un cambio durante il lavoro in corso deve chiedere un altro giro.
- Validare tutto PRIMA del primo salvataggio. Task per chiave: uno solo, fermato in `cog_unload`. Giri con `LIMIT`: righe mai chiuse bloccano le altre.
- Finti: `member.roles` vivo; `fake_member` ha `Permissions.none()`; `Thread.permissions_for` = padre; `monkeypatch.setattr(asyncio, "sleep")` è globale.
- `AllowedMentions(roles=...)` ha `everyone=True`. Azioni automatiche: tetto = ciò che può fare il moderatore (D28, D29). Bot secondari (D15); App utente: `guild_id=None`.
- Sandbox: ogni attesa del figlio dentro il tempo vero; dopo che il servizio ha preso il lavoro, niente ripiego più debole; uscita >0 da interprete rotto ≠ malevola. Unità systemd: mai il gruppo del bot al servizio (il PNG torna nei log = canale di fuga).
- Cache in memoria caricata «una volta»: segno messo DOPO la lettura riuscita, con un Lock; insiemi per chiave con scadenza: togliere le scadute (chi non torna resta per sempre). Tabelle per canale: listener on_guild_channel_delete.
- Regex native Discord 10×260; jolly ripetuti = tempo esponenziale. Soglie a conteggio condivise (canale): dopo lo scatto serve quiete, non solo azzerare. Cicli che «segnano prima»: try per voce, o le altre perdono il giro. Campi ID scritti a mano: ogni voce validata (un nome non deve diventare «qualsiasi»).
- `purge` di discord.py: dopo il primo messaggio oltre 14 giorni passa a cancellare uno per uno TUTTO il resto; con `after` legge dal più vecchio: serve `oldest_first=False`. Scadenze automatiche dei casi: mai su sanzioni in corso (active = in corso per ban/tempban/timeout/mute).
- Motore azioni: 403 su chi Discord non lascia toccare (proprietario, ruolo ≥ bot) non è un permesso mancato: niente sospensione per server. Finti: posizione 0 = raggiungibile. «Applica» dello staff = il bot agisce per lui: permessi di ogni sanzione + gerarchia. Soglie: scatta solo chi consuma (UPDATE conta righe).
- Scadenze legate all'uscita del bot: usare `guild_presence.left_at` (punto unico, sincronizzato all'avvio), mai listener on_guild_join/remove che riscrivono `scade_il` (il rientro le allunga). `LEAST` in Postgres ignora i NULL.
- Ascoltatori in RAM per difese a raffica (spam): serratura per persona prima di avviso/timeout; una sintesi deve portare solo i messaggi nuovi. Code con `maxlen` fisso < soglia ammessa = regola muta. Funzioni «chiede_intent» vanno cercate in main.py.
- AI: `pulisci_dati_personali` verso servizi non AI; filtro «addestra» in `scegli_fornitori` (D55). File di esempio con segnaposto: il caricatore li scarta.

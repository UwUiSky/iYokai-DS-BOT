# Memoria di dev-backup

Le trappole dell'area che valgono anche domani. Il lavoro fatto sta nella storia di git.

- Un IP non va mai a `verify_vpn_staff.controlla` se non deve restare: usa `verify_vpn.rileva` e scarta. Test «niente IP»: cerca il testo in `row_to_json` di tutte le tabelle.
- Routes web: il test dei comandi citati (`test_riferimenti_comandi`) legge anche le stringhe con `/nome`: scrivere `"/" + "nome"`.
- Migrazioni: file `core/migrations/NNNN_*.sql`; repository in `core/repositories/` (non `repositories/`).
- Il nome `test*` importato in un file di test viene raccolto da pytest: non chiamare funzioni `testo_*`.
- I fake dei test clone sono minimi: dopo ogni nuova chiamata a Discord aggiungere il metodo al fake.
- Test di concorrenza: `apri_connessioni` + `gather`, e controllare l'esito esatto. Fixture del worker: pulire anche `backup_pairs`.
- Metodi di repo senza chiamante rompono `tests/test_repository_callers.py`: aggiungere il comando nello stesso commit.
- Cifrato token: formato `v2.<idchiave>.<b64>`, AAD `guild:utente`; `OAUTH_ENCRYPTION_KEY` può avere più chiavi con virgola.
- `main.py` (non mio) chiama `finalize_backup_job`, `backup_queue_worker.start(creator, bot, perms)`.
- Pesi: script `pesi.py` nella scratchpad; `/backup` 3.794 caratteri (22 comandi) a fine r7, `/admin` 5.502. Traduzioni: `locales/comandi.en.json` (`nomi` globali, `descrizioni` per percorso).
- Caricamenti lunghi: `BackupCog.avvia_lavoro(interaction, fonte, totale, dettaglio, lavoro)` (stato e annullo in `backup_caricamenti`, riepilogo nel canale).
- Registro: `registra_uso` (cogs/utility/backup.py) non fa fallire l'azione se il database non risponde.
- Un file importato è dato non fidato: `valida_struttura` prima di tutto; immagini solo da cdn.discordapp.com / media.discordapp.net.
- Nei fake di discord.py non usare isinstance per i canali: `canale.type` (ChannelType) funziona con oggetti semplici.

- Espressioni: i fake dei test non hanno `me`/`premium_tier`: nel codice `getattr` con valore di ripiego. Il tetto suoni è `tetto_suoni(tier)`.
- Mirror: `BackupMirrorDispatcher._send` è il punto da sostituire nei test; dopo `handle_message` si fa `await dispatcher.svuota()`.
- Aggiornamento continuo: `popola_server_backup(..., con_messaggi=False)`; un test del worker con `popola_server_backup` finto deve accettare `con_messaggi`.

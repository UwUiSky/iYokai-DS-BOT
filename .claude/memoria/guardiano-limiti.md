# Memoria di guardiano-limiti

Le trappole dell'area che valgono anche domani. Il lavoro fatto sta nella storia di git.

- `/setup` era rotto per 35 voci in un menu da 25: ogni elenco che
  cresce con i moduli va diviso o paginato **dal disegno**.
- Comandi di primo livello: 97 su 100. `/owner`: 25 su 25.
- Dal luglio 2025 un bot non crea server (`create_guild` deprecato).
- Dal 23/02/2026 permessi divisi: `PIN_MESSAGES`, `BYPASS_SLOWMODE`,
  `CREATE_GUILD_EXPRESSIONS`, `CREATE_EVENTS`.
- Voce cifrata (DAVE) obbligatoria dal 01/03/2026: Lavalink 4.2.0+.
- Intent privilegiati: soglia a 10.000 utenti, domanda da rifare ogni
  anno. Verifica dell'app: 100 server.
- Un nodo wavelink vale per **un solo** bot (LIM-40).
- Invio file: 20 MiB di base anche nelle interazioni (03/09/2026); vero limite in `interaction.filesize_limit`.
- Docs ora su `docs.discord.com/developers/...`. App solo-utente: mai membro dei server, ogni REST sul server = 403.
- Offuscamento dei canali obbligatorio dal 16/11/2026: da seguire.
- Le chiamate dirette all'API passano da `bot.http.request(Route(...))`;
  `/restore-users` usa ancora `aiohttp` a mano.

- Gli 8000 caratteri contano tutti i figli, anche nei sotto-gruppi: i sotto-gruppi risolvono i 25 figli, non gli 8000. Misura: `tree.get_commands()` + `to_dict(tree)`.
- Oggi nessun comando ha `default_permissions` né `guild_only`; `/owner` è globale.
- `/config language set` è già a 3 livelli: sotto un gruppo va appiattito.

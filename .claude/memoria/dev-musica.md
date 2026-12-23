# Memoria di dev-musica

Le trappole dell'area che valgono anche domani. Il lavoro fatto sta nella storia di git.

- D203: l'annuncio vive nascosto in `CodaConAnnunci` (`PlayerCapitoli.queue`), non in `_items`: indici, len, iter, mescola, coda equa restano giusti. `get()` lo dà prima del brano; cade se il primo brano cambia. `put()` ignora gli annunci (cronologia). Marcatura: `extras["annuncio"]`, helper `e_annuncio`/`corrente_reale` in `music_queue_logic`; i clip della radio (`voce_radio`) restano come prima. Rifiuti: `MusicCog.annuncio_non_saltabile` (piano: `server_puo_saltare`).
- #175: `su_nodo_pronto` (resumed=False) e `su_nodo_disconnesso` staccano i player del nodo; lo slot lo libera `handle_worker_voice_update`. `decodifica_brani(..., impostazioni)` filtra i siti (MUS-064). Karaoke: il compito sta nel dict prima di ogni await, il messaggio lo manda `_avvia_karaoke`. Radio: `play` prima di risolvere il resto.
- MU1: i bottoni del canale richieste usano `_giocatore_attivo(dj=...)` e `voto_per_saltare`; le stazioni di `/music mondo radio` passano da `accoda(cerca=...)` con `cerca_stazione` (D168); `MusicSessionRepository.move_session` dà False se la destinazione e' occupata (il worker va scollegato).
- MU1: i giri e gli ascoltatori dei nodi stanno su `bot.music_giri`/`bot.music_ascolti` e `cog_unload` li toglie; funzioni pure con frasi: parametro `lingua="it"` + chiave in locales.
- r7mus: il player e' `PlayerCapitoli` (sottoclasse di wavelink.Player): inizio/fine di una voce in `extras`; i test confrontano `canale.cls.func`.
- r7mus: un brano `local` suona solo su un player del nodo locale; i dati mostrati agli utenti passano da `dati_traccia_pulita` (niente uri/percorso/copertina); `brano_da_traccia` rifiuta `source == local`.
- r7mus: `.env`/locales: `locales/*/testi.json` = indent 2 + a capo; `en-US/comandi.json` = indent 1 + a capo (scrivere con json.dumps, mai a mano).
- r6mus: `/music` ha 22 figli (tetto 25): comandi nuovi solo in sotto-gruppi (`coda`, `brano`). Il `remove-track` esistente e' della radio.
- r6mus: in un file di test non importare funzioni che iniziano per `test` (pytest le raccoglie): usare un alias di modulo.
- r6mus: nuove chiavi di impostazione = `music_settings_logic` + `config_history.py` (tipo) + `config_impostazioni.py` + `test_config_import_validation.py`.
- r6mus: `comandi.json` en-US ha formato non standard (1 spazio, poi 2): scriverlo con lo script che rifa' lo stesso formato, mai `json.dump(indent=2)`.
- r6mus: LRCLIB `/api/get` da' 404 se non trova (safe_get = None): solo `/api/search` (200 anche vuota) dice se il servizio c'e'.
- B3: i comandi che tolgono brani usano `_togli_dalla_coda` (clear + put senza await); l'ordine equo/mescola fisso passa da `_aggiungi_in_fondo`.
- Nei test dei comandi con permessi l'utente deve essere un `discord.Member` (`_controlli_base`): sottoclasse con `guild_permissions`.
- Opzioni dei comandi di gruppo: i test leggono `callback.__discord_app_commands_param_choices__` (il Command vero nasce dopo).
- Link Deezer: mai a Lavalink (niente `url_e_sicuro`): metadati da API, poi `cerca_testo` su altre fonti; un album diventa `wavelink.Playlist` da `raw_data`.
- Fonti (D73): tutto passa da `core/musica/music_sources.py`; chiavi solo presenti sì/no (`chiavi_presenti`), `ripulisci()` per ogni testo d'errore; mai valori in log/messaggi.
- Un errore wavelink con `severity == "common"` (video tolto) NON è un guasto della fonte: non conta per la pausa. Risultato vuoto neppure.
- Il gate `fonte_usabile` consuma la «prova» dopo la pausa: chiamarlo una volta sola per ricerca (sta in `_cerca_su`).
- `deploy/lavalink/application.yml` è generato (`scripts/genera_lavalink_yml.py`); un test lo confronta col generato senza chiavi: rigenerare dopo ogni modifica.
- Il bot legge le chiavi dall'env solo per sapere se ci sono: senza `SPOTIFY_*` nell'.env del bot i link Spotify sono rifiutati anche se i nodi pubblici hanno LavaSrc.
- Pausa/filtri degli avvisi: `motivo_silenzio` in `alert_options_logic`; se zittito lo stato NON avanza (riprova al giro dopo), tranne i feed RSS che avanzano in silenzio.
- Player 24/7: `is_nonstop`/`is_radio` + `inactive_channel_tokens=None`; il default wavelink e' 3 (`CANALE_VUOTO_BRANI_DEFAULT`).
- Autocomplete nei sotto-gruppi: `@app_commands.autocomplete(nome=_metodo)` con il metodo del cog.
- Un bot assordato (self_deaf) NON manda suoni della soundboard: entrare con `sordo=False` o togliere
  la sordità prima di `send_sound`.
- Playlist salvate: decodifica in una richiesta sola `POST v4/decodetracks`; l'`encoded` decide cosa
  suona Lavalink (sorgente e identificatore), non il campo `uri` del file: va controllato DOPO la decodifica.
- Eventi wavelink dei worker arrivano al worker: ascoltarli con `worker.add_listener` (e toglierli in cog_unload).
- Mai `Playable.search` su testo utente: testo -> `Pool.fetch_tracks("ytmsearch:...")`; `local:` solo radio.
- D10: un nodo per bot (`<base>@<chiave>`); mai `Pool.get_node()`, usare `MusicNodeManager.node_for`.
- Nodo morto con retries finiti: `Pool.connect` non solleva; controllare `node.status`, `close(eject=True)`.
- Il player nasce sul nodo che ha dato i risultati: cerca, poi entra.
- Sessioni per (guild, canale); ogni azione su un player passa da `MusicCog._lock_canale`.
- Radio: `player.is_radio=True` + `inactive_channel_tokens=None`.
- Le View vanno in `core/` (ogni file di cogs/ e' un'estensione), salvo view legate al cog con add_view in setup.

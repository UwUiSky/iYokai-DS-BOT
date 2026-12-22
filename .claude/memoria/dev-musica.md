# Memoria di dev-musica

## Aggiornata
20/12/2026 · ramo `feat/annunci-nodo` (VO5, #142, D206) · nessuna migrazione

## In corso
- VO5 (#142, D206) FATTO su feat/annunci-nodo: `annunci` acceso/spento da ogni server (tolto `voce_annunci_serve_piano`), nodo locale preferito con annunci accesi (`music_logic.scegli_nodo_player`, `node_for(chiave, preferisci_locale)`, `annunci_accesi`). Sponsor: solo regola in docstring. Prossimo: smoke, prova live `MUS-ANNUNCIO` (9). Test: `tests/test_music_annuncio_nodo206.py`.
- VO4 (#142, D203) FATTO sul ramo feat/annuncio-coda: annuncio in coda dei player normali. Prossimo: smoke dall'orchestratore (`tests/test_music_annuncio142.py`), prova live `MUS-ANNUNCIO`. Sponsor non costruiti (tipo `TIPO_ANNUNCIO_SPONSOR` pronto).
- Plausibili #175 (ramo fix/musica-plausibili) FATTI: voci 10, 13, 14, 15 in 4 commit + 1 test. Prossimo: smoke dall'orchestratore, prova live `MUS-PLAUS`. Non fatto: tetto karaoke per canale (resta per server). Test: `tests/test_music_plausibili175.py`, `test_music_autonomia.py`.
- Giro MU1 (issue #171, ramo fix/musica-caccia) FATTO: voci 1-9 + tetto coda + join (non unito). Prossimo: smoke dall'orchestratore, prova live `MUS-CACCIA`. Resta nel rapporto: plausibili 10, 13, 14, 15. Test: `tests/test_music_caccia171.py`.
- r7mus e r6mus fatti (non uniti): prove live in VERIFICA_LIVE; `/owner` pesa vicino a 7,5k: niente altri comandi owner senza controllare.

## Fatto
- MU1 (#171): voci 1-9 + tetto coda + join, un commit per voce su `fix/musica-caccia`.
- r7mus: MUS-017 video lunghi (D115): max 8 ore, elenco da `pluginInfo.chapters` o descrizione (`YOUTUBE_API_KEY`), voci con start/end (`PlayerCapitoli`).
- r7mus: MUS-015 paese delle ricerche (D115): `music_paese_logic`, `/owner radio paese`, `/admin-musica impostazioni paese:`; filtro solo se la fonte dice i paesi.
- r7mus: MUS-018 cartella dell'owner (D115): scansione ogni 5 min, `/owner radio cartella`, `/music coda anteprime` (nel gruppo `coda`: `playlist` e' a 18 figli).
- r6/r10: 8.16 defer, sordo, allegato, canale richieste, playlist, suoni, nonstop, ALR-030..036, MUS-054/062/064.
- F2 (#64, #47+#48, #45, #126 parti 1-2), F7 3b (#76): nodi per bot, radio, deploy Lavalink, catalogo MUS, impostazioni.
- r6: `2d0b176` defer prima di Lavalink, bot sordo, allegato a play; `7ee6e39` canale richieste
  (`request_channel.py`, view persistente, aggiornamento max 1 ogni 5 s), playlist salva/carica/elenco/
  elimina/esporta/importa (tetti 25 x 200, file 256 KB), `/music suono` (soundboard; bot libero entra ed esce).
- Migrazioni: 0170 `music_request_channels`, 0171 `music_playlists`. Cacciatore r6: tracce decodificate filtrate, import robusto, pausa 3 s per utente, uscita del bot dei suoni col lock (`6b8faaf`, `b4a5cd1`, `3d93028`).

## Cose imparate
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

## Aperto
- r5mus: il messaggio player del canale richieste non e' zittito durante «indovina la canzone» (provare live); i brani locali dell'owner sono esclusi dal gioco.
- r5mus: server radio-browser (de1/de2/fi1) e condizioni d'uso da verificare live (LIM-59).
- Domanda all'owner (MUS-027): pulizia AUTOMATICA all'uscita di un utente dal canale? Ora c'e' solo `/music coda pulisci` a mano.
- `mescola_fisso` si perde a un riavvio (solo in memoria, come da disegno).
- B2: l'API pubblica Deezer non e' stata letta nelle condizioni d'uso (dubbio D2 dell'owner); `_scarica_json` e' l'unico punto di rete.
- Prove live in VERIFICA_LIVE.md (Musica F2 e r6) da eseguire.

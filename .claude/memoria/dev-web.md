# Memoria di dev-web

## Aggiornata (ultima)
06/12/2026 · ramo `feat/clip-desktop` (CL1, #108) · clip «come Medal» in Desktop fatte e pubblicate, smoke da fare, prova su Windows in `DSK-CLIP`.
- Fatto: `clip.py` (logica pura: codificatori, comandi ffmpeg a liste, buffer a segmenti da 2 s, bitrate, `decidi` invia/comprimi/oltre_limite), `clip_registratore.py` (`Registratore`, `Strumenti`), `clip_galleria.py`, `clip_windows.py` (processo in primo piano, solo il nome), rotte `/api/desktop/clip*` in `servizio.py` (multipart a pezzi), `Programma.clip_*`, `gui/pagine/clip.py`, tasto `clip` (Ctrl+Alt+C), 81 chiavi x 10 lingue, `Impostazioni.clip()`. Test: `test_desktop_clip_{logica,registratore,servizio,cricchetti}`, `test_desktop_gui_clip` (ffmpeg vero per taglio, miniatura, compressione, unione).
- Contratto con il bot (CL2, da allineare): `GET /api/desktop/clip/destinazioni` -> `{server:[{id,nome,canali:[{id,nome}]}]}`; `POST /api/desktop/clip` multipart (campi titolo, gioco, durata; file `clip` mp4/webm) -> `{codice}` (4-40 caratteri `[A-Za-z0-9_-]`); `POST /api/desktop/clip/<codice>/condividi` JSON `{server, canale}` -> `{esito:"ok"}`; errori con `{"errore": parola}`: `clip_spenta`, `clip_limite`, `permesso_negato` (i testi esistono). Il link `/clip/<codice>` lo compone il programma.
- Prossimo passo: provare su Windows (`DSK-CLIP`): nomi delle opzioni di `gfxcapture` e `ddagrab`, audio del PC (ffmpeg non ha WASAPI loopback: serve Stereo Mix o cavo virtuale), sincronia, peso sul gioco; mettere `costruzione/ffmpeg/ffmpeg.exe`. Poi: YouTube nelle alternative quando c'è, anteprima video nell'editor (manca QtMultimedia), popup di traduzione, WebSocket, aggiornamenti firmati, icona .ico.
- Cose imparate: ffmpeg vero in test trova errori che i finti nascondono (pass 1 con `[a]` non collegato; `-encoders` scrive su stdout, `-i` su stderr); un file letto 16 byte per il tipo va riavvolto prima del caricamento; una chiave di lingua con testo uguale all'italiano in 3+ lingue va composta nel codice (`clip_riga` -> parti).

## In corso
- AG (`feat/desktop-aggiornamenti`, #108, D163, migrazione 0991): lato servizio fatto (`core/rilasci.py`, `web_panel_rilasci.py`, `desktop_licenze.py`, `scripts/firma_rilascio.py`, `ospita_ffmpeg.py`, 426/403, limite 3 dispositivi). Prossimo: Desktop `aggiornamenti.py`, `integrita.py`, GUI, .iss, `/owner` e pannello per la revoca, documenti (D163, SPEC D.16, FIRMA.md, VERIFICA_LIVE `DSK-AGGIORNA`).
- CL1 chiuso (vedi sopra). DK2 chiuso. DK1 `feat/desktop-finestra` e DK0 `feat/desktop-basi` (0987 `desktop_dispositivi`): smoke da fare. Mancano per Desktop: popup di traduzione, produttori di avvisi (giveaway, dirette dei server), WebSocket, aggiornamenti firmati, icona .ico.
06/12/2026 · ramo `feat/indice-comandi` (IC, #108, D160) · indice dei comandi e wiki in Desktop fatti e pubblicati, smoke da fare, prova su Windows in `DSK-COMANDI`.
- Fatto: `core/desktop_comandi.py` (`elenco`, `wiki`, `motivi_del_comando` con i controlli veri; `negato_da_discord` estratto da `alias_esecuzione`; `ComandoInfo.comando`), rotte `/api/desktop/comandi` e `/wiki` (ETag, cache 30 s, 20/min), Desktop: `gui/pagine/comandi.py`, `wiki.py`, `gui/incolla.py` (SendInput solo Ctrl+V, flag `incolla_discord` spento), `libreria` (testo_del_comando, cerca_comandi, wiki con copia sul PC), 73 chiavi x 10 lingue. Test: `test_desktop_comandi_api`, `test_desktop_prog_comandi`, `test_desktop_gui_comandi`, `test_desktop_gui_incolla` + cricchetti.
- Prossimo passo: provare su Windows (`DSK-COMANDI`: Discord in primo piano e Ctrl+V reali, `ApiWindows` non è provata su Windows); poi popup di traduzione, WebSocket, aggiornamenti firmati, icona .ico (e QtWebView di DK2).
- Cose imparate: l'indice di ~1000 comandi pesa ~700 KB: niente valori «di solito», aiuto solo nella wiki, JSON compatto, tetto client 4 MB; D159/D.14 sono di clip-bot: io D160/D.15.

- IC chiuso (vedi sopra). DK2 `feat/desktop-streamer` chiuso. DK1 `feat/desktop-finestra` e DK0 `feat/desktop-basi` (0987 `desktop_dispositivi`): smoke da fare. Mancano per Desktop: popup di traduzione, produttori di avvisi (giveaway, dirette dei server), WebSocket, aggiornamenti firmati, icona .ico.
- B-ponte (`feat/app-ponte`, #107, D154): `core/app_ponte.py`, `cogs/user_app/ponte.py` (`/canale riassumi|traduci|cerca|promemoria`), `core/app_pagine.py`. Restano liste note/playlist/risposte/storico senza pagine; menu oltre 5 followup solo in `/canale`.
- Blocco W (`feat/pannello-lingue`): pannello nella lingua del sito. Restano titoli/descrizioni dei moduli e registro dati in italiano; wiki: opzioni dei comandi solo italiano; `tests/test_web_panel_moduli.py` ha 2 errori già presenti (firma di `Campo`).
- Prossimo (pannello): Kick nei ruoli collegati solo se l'owner sceglie il metadato da togliere (D131); pannello web per l'identità dei bot; avatar periodico nella verifica. Migrazioni usate: 0987. Libere: 0961-0969 (0960 usata).

## Fatto
- CL1 (#108): clip in Desktop, vedi Aggiornata; commit su `feat/clip-desktop` (logica, registratore, servizio, pagina, documenti).
- IC (D160): rotte comandi/wiki, pagine Comandi e Wiki, Incolla in Discord (SendInput solo in `gui/incolla.py`, cricchetto).
- DK0 (D155): 0987 (`desktop_tokens` con id, nome, ambiti; `desktop_accoppiamenti`); `core/desktop_dispositivi.py` (DM); `desktop_api.py` (ambito per rotta, accoppia, dispositivi, riepilogo ETag, `api: 2`); cog `/desktop collega codice|dispositivi|staff`; programma: `libreria.py`, keyring in `impostazioni.py`, `collega` con codice breve. Test: `test_desktop_dispositivi_api|dispositivi|prog_dk0|prog_e2e` + repo/logic/cog.
- r1-r12 (giri vecchi): pannello `web_panel_*` e `core/bot_identita.py` (D118), r4web (ALR-049 giro 12 ore, TKT-085 stato con ETag, MUS-015, AI-010; D131), app utente `cogs/user_app/*`, `core/user_app_*`, `config_impostazioni.py`, `web_editor.py`, wiki statica, Activity radio. Test `tests/test_panel_*`, `test_user_app_*`.

## Cose imparate
- Pannello: `t`/`th` nel contesto jinja (`web_panel_lingua.py`); un dato di pagina non può chiamarsi `t`, `th`, `lingua_pagina`, `lingue_sito`. Mai scrivere l'indirizzo della richiesta dentro la pagina (le 403 devono restare uguali): il ritorno dal cambio lingua usa il `Referer`.
- I testi con `{cmd:...}` sul web passano da `testo_pagina` (mai la menzione di Discord).
- Discord tiene UN collegamento di ruolo per persona e applicazione: ogni PUT lo sostituisce tutto, quindi Twitch e verifica scrivono insieme (`corpo_unico`).
- `Member.edit(nick=, avatar=)` di discord.py 2.7.1 cambia il profilo del bot nel server; ogni bot secondario lo fa con il suo client (`core/bot_identita.py`).
- Pagine che mettono colori scelti dal server: foglio di stile servito a parte (la CSP non ammette `style=`), solo `#rrggbb`.
- `OWNER_ID` e `config` sono congelati: nei test si sostituisce `panel_bridge.e_proprietario`.
- Percorsi di pagine (`/privacy`...) vanno in ECCEZIONI di test_riferimenti_comandi; niente stringhe `/parola` nel codice.
- aiohttp: chiavi della richiesta con `web.RequestKey`; redirect come `web.Response(status=302)`; TestClient su 127.0.0.1 vuole `CookieJar(unsafe=True)`.
- `_pagina(..., **dati)`: nessun parametro chiamato come una variabile del template.
- Le migrazioni numerate girano DOPO le `run_migrations` dei repository.
- discord.py 2.7.1 conta 5 menu per tipo e non crea il comando d'ingresso delle Activity.
- `lingua_utente` solleva senza database: nei cog usare `lingua_risposta(None, user_id)` (tollerante).
- Funzioni passate come argomento predefinito (`apri=webbrowser.open`) non si sostituiscono con monkeypatch: risolvere alla chiamata.
- Mai due pytest insieme sullo stesso database di test: i fallimenti sono falsi.
- `_server(request, solo_admin=, personale=)`: GET = lettura, POST = scrittura (+ politica dei comandi); pagine che rendono pubblico qualcosa = solo_admin; preferenze personali = personale.
- Pagine pubbliche e API: limite per IP proprio, 404/401 uguali per «non esiste» e «non puoi»; CSP senza `style=` in linea (barre con `<progress>`).
- Test dei moduli nuovi: importare `ambiente`, `_come`, `_imposta` da `tests/test_panel_accesso.py` (fixture con ruoli e membri finti).
- Pagine che portano un `guild_id`: la scheda del ticket e della copia si cerca per id e si confronta con `guild.id` (stessa 404 per «non esiste» e «non puoi»).
- I `state` OAuth di ruoli collegati sono monouso in memoria (un solo processo) e portano l'utente della sessione.
- Pagina con script (tempo reale): CSP a parte per percorso (`CSP_TICKET`), script solo in `/static/*.js` elencati in `file_radio` e nella rotta.
- Un nome di test che comincia per `test` (anche importato, es. `testo_lore`) viene raccolto da pytest: importarlo con un alias.
- Discord `Interaction.data` nei test dei menu: `i.data = {"values": [...]}` e si chiama `vista._revoca(i)` direttamente; i bottoni di una View si provano con `vista._conferma(i)`.
- Il pannello ha un limite generale per IP (120/min) in `web_panel_server.py`: un test non può mandare più di ~100 richieste a una rotta.
- Ogni rotta nuova di `/api/desktop/` va anche in `DESKTOP` di `core/web_panel_accesso.py` (altrimenti 403 «fuori dalla tabella»).
- Un `raise ValueError("frase")` in `core/` fa fallire `test_cricchetto_errori`: per errori di programmazione usare `assert`.
- File JSON delle lingue: `comandi.json` indent=1 + riga finale; `testi.json` indent=2.
- Un oggetto con `.command` finto basta ai controlli veri (`puo_usare`, `valuta_percorso`, `ha_livello`): `_richiesta()` in `desktop_comandi.py`; nei test i comandi di un file prendono i `MODULE_*` del file (`cmd.module = "builtins"` per neutralizzarli).
- Cricchetto «niente tastiera» di DK1: `SendInput` ammesso solo in `gui/incolla.py`; un nome di metodo `incolla` è preso da `cli.py` (usare `porta_e_incolla`).
## Aperto
- Clip: la cattura vera (ddagrab, gfxcapture, NVENC/AMF/QSV, dshow) non gira qui: solo comandi provati come stringhe e con ffmpeg di prova. Nessun lettore video nell'editor (taglio a secondi, parte dal fotogramma chiave).
- `ApiWindows` (EnumWindows, OpenProcess, SendInput) è provata solo con finti: da vedere su Windows. Discord nel browser non è supportato (solo l'app).
- Accoppiamento: chi convince una persona a scrivere un suo codice breve ottiene un dispositivo `base` (mitigato: nome mostrato e conferma, DM, elenco, limite 5 tentativi/min). Un token `base` rubato può scollegare gli altri dispositivi (accettato).
- Il DM «nuovo dispositivo» parte dal bot principale (`bot.get_user`): dalla prova live va verificato con DM chiusi.
- Kick: nessun ruolo collegato (D131: niente campo affiliato o partner, 5 metadati già usati).
- Il tempo reale della scheda mostra solo lo stato, non il testo (D74): se l'owner vuole la chat dal vivo serve una scelta su cosa leggere da Discord.
- I metadati dei ruoli collegati sono al massimo 5 (2 Twitch + 3 verifica): per aggiungerne uno se ne toglie uno.
- `tests/test_forget_user.py::test_ogni_action_type_dei_cog_e_dichiarato` (automod) fallisce già su main, non mio.
- Da attivare: Activities nel Portal + mappa URL, `SUPPORT_CHANNEL_ID`, `RADIO_STREAM_URL`, ID app della rich presence, scope rpc.
- ALR-049 fatta in r2web con rete finta nei test: la prova dal vivo (console Twitch, Developer Portal) è in VERIFICA_LIVE. Email degli avvisi: nessun servizio di posta.
- Giveaway non esiste come cog: il pannello rapido dello staff non lo include.
- #109: il bot del marchio non risponde ai comandi (secondo albero per applicazione: da decidere).

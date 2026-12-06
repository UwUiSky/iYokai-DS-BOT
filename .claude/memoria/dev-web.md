# Memoria di dev-web

## Aggiornata (ultima)
06/12/2026 · ramo `feat/clip-editor` (CL3, #108, D162) · buffer lungo, due tasti, editor dei momenti salienti fatti e pubblicati, smoke da fare, prova su Windows in `DSK-CLIP` (passi 10-16).
- Fatto: `clip.py` (DURATE fino a 900 s, `BITRATE_QUALITA`, `stima_buffer`, `controlla_spazio` = doppio libero, `apri_editor`, `sessioni_da_cancellare`), `clip_editor.py` (parti, intervalli di segmenti, comando preciso), `clip_sessioni.py` (hard link, segnalibri, estendi, pulizia), `Strumenti.taglia_segmenti/unisci_selezioni`, `Programma.clip_saliente/clip_sessione_*`, `clip_windows.gioco_a_schermo_intero`, `gui/pagine/editor_clip.py` (finestra a parte, miniature, linea del tempo), scheda «Momenti salienti» in Clip, tasti `clip`=F10 e `salienti`=F11 (F da soli solo per `windows.TASTI_CLIP`, registrati solo a buffer acceso), 48 chiavi x 10 lingue. Test: `test_desktop_clip_buffer_lungo` (ffmpeg vero per i tagli), `test_desktop_gui_editor_clip` + cricchetti.
- Scelte: disco del buffer = base con due sottocartelle nostre (`clip_buffer`, `clip_sessioni`) perché `rmtree` non tocchi altro; sessione aperta finché l'editor non la apre o il buffer si spegne; «auto» = segna soltanto sopra un programma a schermo intero (non il desktop).
- Prossimo passo: provare su Windows (`DSK-CLIP` 10-16: `gioco_a_schermo_intero`/ctypes, F10/F11 reali, hard link su NTFS, scrittura continua sull'SSD). Poi: video nell'editor (QtMultimedia manca), popup di traduzione, WebSocket, aggiornamenti firmati, icona .ico.
- Cose imparate: `QListWidget` emette `currentRowChanged` al primo focus (usare `itemClicked` per scelte della persona); `galleria.percorso_nuovo` ora non sovrascrive un nome già preso (`-2`); le prove dei tasti partono da buffer spento (`ed.reg.vivo=False`); un segmento «in scrittura» diventa finito alla pressione dopo (le durate crescono di 2 s in più).
- Contratto con il bot (CL2): invariato (vedi sotto in Fatto, CL1).

## In corso
- IC (`feat/indice-comandi`, D160): fatto e pubblicato, smoke da fare, prova su Windows `DSK-COMANDI` (`ApiWindows`, Ctrl+V reali). L'indice di ~1000 comandi pesa ~700 KB: niente valori «di solito», JSON compatto, tetto client 4 MB. D159/D.14 sono di clip-bot, D160 mio, D162 CL3.
- DK2 chiuso. DK1 `feat/desktop-finestra` e DK0 `feat/desktop-basi` (0987 `desktop_dispositivi`): smoke da fare. Mancano per Desktop: popup di traduzione, produttori di avvisi (giveaway, dirette dei server), WebSocket, aggiornamenti firmati, icona .ico.
- B-ponte (`feat/app-ponte`, #107, D154): `core/app_ponte.py`, `cogs/user_app/ponte.py` (`/canale riassumi|traduci|cerca|promemoria`), `core/app_pagine.py`. Restano liste note/playlist/risposte/storico senza pagine; menu oltre 5 followup solo in `/canale`.
- Blocco W (`feat/pannello-lingue`): pannello nella lingua del sito. Restano titoli/descrizioni dei moduli e registro dati in italiano; wiki: opzioni dei comandi solo italiano; `tests/test_web_panel_moduli.py` ha 2 errori già presenti (firma di `Campo`).
- Prossimo (pannello): Kick nei ruoli collegati solo se l'owner sceglie il metadato da togliere (D131); pannello web per l'identità dei bot; avatar periodico nella verifica. Migrazioni usate: 0987. Libere: 0961-0969 (0960 usata).

## Fatto
- CL1 (#108): clip in Desktop (`clip*.py`, rotte `/api/desktop/clip*`; contratto con il bot: `GET clip/destinazioni` -> `{server:[{id,nome,canali}]}`, `POST clip` multipart -> `{codice}`, `POST clip/<codice>/condividi` `{server,canale}`; errori `clip_spenta`, `clip_limite`, `permesso_negato`); commit su `feat/clip-desktop` (logica, registratore, servizio, pagina, documenti).
- IC (D160): rotte comandi/wiki, pagine Comandi e Wiki, Incolla in Discord (SendInput solo in `gui/incolla.py`, cricchetto).
- DK0 (D155): 0987 (`desktop_tokens` con id, nome, ambiti; `desktop_accoppiamenti`); `core/desktop_dispositivi.py` (DM); `desktop_api.py` (ambito per rotta, accoppia, dispositivi, riepilogo ETag, `api: 2`); cog `/desktop collega codice|dispositivi|staff`; programma: `libreria.py`, keyring in `impostazioni.py`, `collega` con codice breve. Test: `test_desktop_dispositivi_api|dispositivi|prog_dk0|prog_e2e` + repo/logic/cog.
- r1-r12 (giri vecchi): pannello `web_panel_*` e `core/bot_identita.py` (D118), r4web (ALR-049 giro 12 ore, TKT-085 stato con ETag, MUS-015, AI-010; D131), app utente `cogs/user_app/*`, `core/user_app_*`, `config_impostazioni.py`, `web_editor.py`, wiki statica, Activity radio. Test `tests/test_panel_*`, `test_user_app_*`.

06/12/2026 · ramo `feat/desktop-aggiornamenti` (AG, #108, D163) · fatto e pubblicato, smoke da fare, prova su Windows in `DSK-AGGIORNA`.
- Fatto: rilasci ospitati (`core/rilasci.py`, `web_panel_rilasci.py`: `/api/desktop/versione`, `/scarica/...`), firma Ed25519 (`scripts/firma_rilascio.py` con `--authenticode`, `ospita_ffmpeg.py`, `installa.sh --ospita-ffmpeg`), Desktop (`aggiornamenti.py`, `integrita.py`, `chiave_rilasci.py`, `gui/aggiornamento.py`, `.iss`, `costruisci.ps1`), 426/403, licenza (`desktop_licenze`, 3 dispositivi, revoca, blacklist), `/owner desktop licenza`, sezione in `/proprietario`.
- Test: `test_desktop_rilasci`, `test_desktop_aggiornamenti*`, `test_desktop_gui_aggiornamento`, `test_desktop_licenze_owner`, `test_panel_proprietario` (+ cricchetti pannello, comandi, migrazioni, registro dati).
- Prossimo passo: l'owner genera le chiavi (`FIRMA.md`), prova su Windows (`DSK-AGGIORNA`). Poi: popup di traduzione, WebSocket, icona .ico, produttori di avvisi.

## In corso
- Niente di aperto per AG. CL1 (`feat/clip-desktop`), IC (`feat/indice-comandi`), DK0/DK1/DK2: smoke da fare. Clip: prova su Windows in `DSK-CLIP` (gfxcapture/ddagrab, audio del PC, sincronia); IC: `DSK-COMANDI`.
- B-ponte (`feat/app-ponte`, #107): restano liste note/playlist/risposte/storico senza pagine. Blocco W: restano titoli dei moduli e registro dati in italiano.
- Prossimo (pannello): Kick nei ruoli collegati solo se l'owner sceglie il metadato (D131); pannello per l'identità dei bot. Migrazioni usate: 0987, 0991.

## Fatto
- AG (D163): vedi Aggiornata. CL1: clip in Desktop (logica, registratore, galleria, `/api/desktop/clip*`, 81 chiavi x 10 lingue; contratto con CL2 del bot: `clip/destinazioni`, `POST clip`, `clip/<codice>/condividi`). IC (D160): comandi e wiki, `gui/incolla.py`.
- DK0 (D155): token con id e ambiti, accoppiamento, `/desktop collega|dispositivi|staff`. r1-r12: pannello `web_panel_*`, `bot_identita.py`, app utente `cogs/user_app/*`, wiki, Activity radio.

## Cose imparate
- Pannello: `t`/`th` nel contesto jinja (`web_panel_lingua.py`); un dato di pagina non può chiamarsi `t`, `th`, `lingua_pagina`, `lingue_sito`. Mai scrivere l'indirizzo della richiesta dentro la pagina (le 403 devono restare uguali): il ritorno dal cambio lingua usa il `Referer`.
- I testi con `{cmd:...}` sul web passano da `testo_pagina` (mai la menzione di Discord).
- Discord tiene UN collegamento di ruolo per persona e applicazione: ogni PUT lo sostituisce tutto, quindi Twitch e verifica scrivono insieme (`corpo_unico`).
- `Member.edit(nick=, avatar=)` di discord.py 2.7.1 cambia il profilo del bot nel server; ogni bot secondario lo fa con il suo client (`core/bot_identita.py`).
- Pagine che mettono colori scelti dal server: foglio di stile servito a parte (la CSP non ammette `style=`), solo `#rrggbb`.
- `OWNER_ID` e `config` sono congelati: nei test si sostituisce `panel_bridge.e_proprietario`.
- Percorsi di pagine (`/privacy`...) vanno in ECCEZIONI di test_riferimenti_comandi; niente stringhe `/parola` nel codice. aiohttp: chiavi della richiesta con `web.RequestKey`; redirect come `web.Response(status=302)`; TestClient su 127.0.0.1 vuole `CookieJar(unsafe=True)`.
- `_pagina(..., **dati)`: nessun parametro chiamato come una variabile del template. Le migrazioni numerate girano DOPO le `run_migrations` dei repository.
- discord.py 2.7.1 conta 5 menu per tipo e non crea il comando d'ingresso delle Activity. `lingua_utente` solleva senza database: nei cog usare `lingua_risposta(None, user_id)` (tollerante).
- Funzioni passate come argomento predefinito (`apri=webbrowser.open`) non si sostituiscono con monkeypatch: risolvere alla chiamata.
- Mai due pytest insieme sullo stesso database di test: i fallimenti sono falsi. `_server(request, solo_admin=, personale=)`: GET = lettura, POST = scrittura (+ politica dei comandi); pagine che rendono pubblico qualcosa = solo_admin; preferenze personali = personale.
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
- File JSON delle lingue: `comandi.json` indent=1 + riga finale; `testi.json` indent=2. Un oggetto con `.command` finto basta ai controlli veri (`puo_usare`, `valuta_percorso`, `ha_livello`): `_richiesta()` in `desktop_comandi.py`; nei test i comandi di un file prendono i `MODULE_*` del file (`cmd.module = "builtins"` per neutralizzarli).
- Cricchetto «niente tastiera» di DK1: `SendInput` ammesso solo in `gui/incolla.py`; un nome di metodo `incolla` è preso da `cli.py` (usare `porta_e_incolla`).
- iYokai AC (blocco AC, #108, D164, ramo `feat/iyokai-ac`, db `iyokai_wac`): FATTO backend (migrazioni 0995-0997, tornei, consenso per modulo con scadenza, verdetto, coda partner dal .env, punteggi e classifiche con SSE, registrazioni con impronte SHA-256; contratto per il client in `revisione/02-piano/CONTRATTO_API_AC.md`). Test: `tests/test_iyokai_ac*.py`, `test_tornei_*`, `test_ac_registrazioni.py`. Prossimo: destinazione S3 del server con URL firmati e credenziali cifrate (`core/oauth_crypto`), ripiego con quota piccola, controllo diretto del file caricato; client come modulo del Desktop (altro blocco).
- Test AC: sempre `export DATABASE_URL=...iyokai_wac`; dopo una migrazione modificata ripulire le tabelle e le righe di `schema_migrations`. Ogni rotta `/api/ac/` nuova va anche in `DESKTOP` di `web_panel_accesso.py`; un metodo di repository senza chiamante in produzione fa fallire `test_repository_callers`.
- Mai due pytest insieme sullo stesso database di test: i fallimenti sono falsi.
- Comando `/owner` nuovo: servono voci in `locales/*/comandi.json` (nomi, descrizioni, parametri, opzioni, scelte) in 10 lingue, poi `scripts/elenco_comandi_per_lingua.py` e `scripts/generate_command_list.py` (servono le variabili d'ambiente del docstring).
- `DesktopRepository.motivo_di_blocco`: blacklist e licenza con il pool del repo (il pool globale di `blacklist_repo` non è aperto nei test). Migrazione 0991 = `desktop_licenze`.
- Sezione nuova del pannello: testi `pw_*` in 10 lingue, `th()` per HTML, `{cmd:percorso}` per i comandi (mai `/owner ...` a mano), mai testo fuori da `t()` nei template.

## Aperto
- Clip: la cattura vera (ddagrab, gfxcapture, NVENC/AMF/QSV, dshow) non gira qui: solo comandi provati come stringhe e con ffmpeg di prova. Nessun lettore video nell'editor (solo miniature). Se il disco si riempie a buffer acceso ffmpeg si ferma senza avviso (il controllo è solo prima di accendere).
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
- AG: un client modificato può mandare build e versione giuste (la protezione vera è il codice dispositivo legato all'account); nessuna prova su Windows/Inno; SHA del sorgente ffmpeg fissato al primo scaricamento (github era bloccato).

# Memoria di dev-web

## Aggiornata (ultima)
30/11/2026 · ramo `feat/desktop-finestra` (DK1, #108, D157) · finestra PySide6 (Widgets) fatta, smoke da fare, prova su Windows in `DSK-DK1`.
- Fatto: `desktop/iyokai_desktop/gui/` (app, finestra, contesto, esecutore, tray, windows, ascolto, istanza, tema, pagine/*), `testi.py` + `lingue/*.json` (150 chiavi x 10 lingue, generate da uno script nello scratchpad: ora si modificano a mano), `costruzione/` (Nuitka, Inno, firma spenta, FIRMA.md), workflow `.github/workflows/desktop-windows.yml`, `requisiti-gui|prove-gui|costruzione.txt`. Test: `test_desktop_gui_finestra` (richiede PySide6 e pytest-qt: si salta senza), `test_desktop_gui_impostazioni`, `test_desktop_gui_cricchetti`.
- Prossimo passo: popup di traduzione al posto del messaggio nella barra, produttori di avvisi per Desktop, WebSocket al posto del long-poll, aggiornamenti firmati, icona .ico per l'exe.
- Cose imparate: PySide6 sta nella `.venv` della copia (`.venv/bin/python -m pip install PySide6-Essentials pytest-qt`), su Linux servono `libegl1 libgl1`; test Qt con `QT_QPA_PLATFORM=offscreen` e `EsecutoreSincrono`; un `SimpleNamespace` messo al posto del tray va rimesso a None prima della fine del test (closeEvent).

## Aggiornata
30/11/2026 · ramo `feat/app-ponte` · blocco B-ponte (#107, D154)

## In corso
- B-ponte chiuso: `core/app_ponte.py` (ponte_per, bot_nel_server, motivo_politica, leggi_*, pubblica, rispondi_lungo), `cogs/user_app/ponte.py` (`/canale riassumi|traduci|cerca|promemoria`), `core/app_pagine.py` (Precedente/Successiva), Traduci col ponte. Test: `test_app_ponte`, `test_user_app_ponte_cog`. Smoke da fare. Restano: liste note/playlist/risposte/storico senza pagine (hanno tetto, non `dopo`); menu e comandi che superano 5 followup solo in `/canale`.
- 30/11/2026 blocco W (ramo `feat/pannello-lingue`): pannello nella lingua del sito fatto (D152 aggiornata). Resta: titoli/descrizioni dei moduli e registro dati in italiano; wiki: opzioni dei comandi solo italiano; `tests/test_web_panel_moduli.py` ha 2 errori già presenti (firma di `Campo`). Smoke da fare.
- Giro r4web chiuso (4 voci su 4). Ramo `feat/r4web`, nessun push. Smoke da fare (lo lancia l'orchestratore).
- Prossimo passo: Kick nei ruoli collegati solo se l'owner sceglie il metadato da togliere (D131); pannello web per l'identità dei bot; avatar periodico nella verifica; produttori di avvisi per Desktop.
- Migrazioni usate: 0960. Libere: 0961-0969.
30/11/2026 · ramo `feat/desktop-basi` (DK0, #108, D155) · 6 voci su 6 chiuse, smoke da fare (lo lancia l'orchestratore)

## In corso
- DK0 chiuso. Prossimo passo: F1 (finestra QML con `Programma` di `libreria.py`, tray, toast, editor stato) e WebSocket al posto del long-poll; i produttori di avvisi per Desktop (`core/desktop_eventi.avvisa_utente`) non sono ancora collegati.
- Migrazioni usate: 0987 (desktop_dispositivi). Prima: 0960.

## Fatto
- DK0 (D155): 0987 (`desktop_tokens` con id, nome, ambiti; `desktop_accoppiamenti`); `core/desktop_dispositivi.py` (DM); `desktop_api.py` (ambito per rotta, accoppia, dispositivi, riepilogo ETag, `api: 2`); cog `/desktop collega codice|dispositivi|staff`; programma: `libreria.py`, keyring in `impostazioni.py`, `collega` con codice breve. Test: `test_desktop_dispositivi_api|dispositivi|prog_dk0|prog_e2e` + repo/logic/cog.
- r4web: ALR-049 giro 12 ore `core/ruoli_collegati_giro.py` + invito `connections` (0960, `ruoli_collegati_connessioni_repo`); TKT-085 stato con ETag `/ticket/<n>/stato`, `ticket_live.js`, webhook anonimo; MUS-015 Spotify `core/music_spotify_mercati.py`; AI-010 `lore_massima` 1000/2000. Test: `test_panel_ruoli_collegati_giro|invito`, `test_panel_ticket_live`, `test_music_spotify_mercati`, `test_ai_lore_limite`. Scelte: D131.
- r1web-r3web: pannello `web_panel_*` (accesso, panoramica, vocali, pubblico, avvisi, backup, ticket, ruoli collegati, join), `core/bot_identita.py`, `cogs/utility/identita_bot.py`. Test `tests/test_panel_*`, `test_bot_identita`. Scelte D118.
- r12: A) 0450, intent_usage, privacy; B) `cogs/user_app/*`, `core/user_app_*`, `AlberoApp`; Activity radio; D) `desktop/iyokai_desktop` + `core/desktop_*`; 24.2 `core/config_impostazioni.py`; 24.5 `core/web_editor.py`; #147 wiki statica; 21.6 chiavi `rm_*`, `verify_*`, `trap_*`, `greet_base_*`.
- r10 AI/manutenzione; r8 NF-21, #148, marchio, aspetto, «I miei dati»; r6 pannello (`web_panel_server.py`, `panel_bridge.py`, `config_schema.py`), D27.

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
- Script di aiuto: `.../scratchpad/spec_set.py ID SIMBOLO "testo"` aggiorna la riga SPEC (niente backtick nei testi da shell).

- `_server(request, solo_admin=, personale=)`: GET = lettura, POST = scrittura (+ politica dei comandi); pagine che rendono pubblico qualcosa = solo_admin; preferenze personali = personale.
- Pagine pubbliche e API: limite per IP proprio, 404/401 uguali per «non esiste» e «non puoi»; CSP senza `style=` in linea (barre con `<progress>`).
- Test dei moduli nuovi: importare `ambiente`, `_come`, `_imposta` da `tests/test_panel_accesso.py` (fixture con ruoli e membri finti).

- Pagine che portano un `guild_id`: la scheda del ticket e della copia si cerca per id e si confronta con `guild.id` (stessa 404 per «non esiste» e «non puoi»).
- I `state` OAuth di ruoli collegati sono monouso in memoria (un solo processo) e portano l'utente della sessione.

- Il giro scrive su Discord solo se tipo o nome del canale cambiano; 401 sul rinnovo = chiavi nostre, non revoca (solo 400 scollega).
- Pagina con script (tempo reale): CSP a parte per percorso (`CSP_TICKET`), script solo in `/static/*.js` elencati in `file_radio` e nella rotta.
- Un nome di test che comincia per `test` (anche importato, es. `testo_lore`) viene raccolto da pytest: importarlo con un alias.

- Discord `Interaction.data` nei test dei menu: `i.data = {"values": [...]}` e si chiama `vista._revoca(i)` direttamente; i bottoni di una View si provano con `vista._conferma(i)`.
- Il pannello ha un limite generale per IP (120/min) in `web_panel_server.py`: un test non può mandare più di ~100 richieste a una rotta.
- Ogni rotta nuova di `/api/desktop/` va anche in `DESKTOP` di `core/web_panel_accesso.py` (altrimenti 403 «fuori dalla tabella»).
- Un `raise ValueError("frase")` in `core/` fa fallire `test_cricchetto_errori`: per errori di programmazione usare `assert`.
- File JSON delle lingue: `comandi.json` indent=1 + riga finale; `testi.json` indent=2.

## Aperto
- Accoppiamento: chi convince una persona a scrivere un suo codice breve ottiene un dispositivo `base` (mitigato: nome mostrato e conferma, DM, elenco, limite 5 tentativi/min). Un token `base` rubato può scollegare gli altri dispositivi (accettato).
- Il DM «nuovo dispositivo» parte dal bot principale (`bot.get_user`): dalla prova live va verificato con DM chiusi.
- Kick: nessun ruolo collegato (D131: niente campo affiliato o partner, 5 metadati già usati).
- Il tempo reale della scheda mostra solo lo stato, non il testo (D74): se l'owner vuole la chat dal vivo serve una scelta su cosa leggere da Discord.
- I metadati dei ruoli collegati sono al massimo 5 (2 Twitch + 3 verifica): per aggiungerne uno se ne toglie uno.
- `tests/test_forget_user.py::test_ogni_action_type_dei_cog_e_dichiarato` (automod) e `test_riferimenti_comandi` (`web_panel_ticket_trascrizioni.py:136`) falliscono già su main, non miei.
- Da attivare: Activities nel Portal + mappa URL, `SUPPORT_CHANNEL_ID`, `RADIO_STREAM_URL`, ID app della rich presence, scope rpc.
- Produttori di avvisi per Desktop non collegati (giveaway vinti, dirette, avvisi staff): chiamare `core/desktop_eventi.avvisa_utente`.
- ALR-049 fatta in r2web con rete finta nei test: la prova dal vivo (console Twitch, Developer Portal) è in VERIFICA_LIVE. Email degli avvisi: nessun servizio di posta.
- `tests/test_riferimenti_comandi.py` fallisce già su main per `cogs/leveling/negozio_extra.py:5` (non mio).
- Giveaway non esiste come cog: il pannello rapido dello staff non lo include.
- #109: il bot del marchio non risponde ai comandi (secondo albero per applicazione: da decidere).

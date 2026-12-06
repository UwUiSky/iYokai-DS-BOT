# Memoria di dev-web

## Aggiornata (ultima)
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
- Percorsi di pagine (`/privacy`...) vanno in ECCEZIONI di test_riferimenti_comandi; niente stringhe `/parola` nel codice.
- aiohttp: chiavi della richiesta con `web.RequestKey`; redirect come `web.Response(status=302)`; TestClient su 127.0.0.1 vuole `CookieJar(unsafe=True)`.
- `_pagina(..., **dati)`: nessun parametro chiamato come una variabile del template.
- Le migrazioni numerate girano DOPO le `run_migrations` dei repository.
- discord.py 2.7.1 conta 5 menu per tipo e non crea il comando d'ingresso delle Activity.
- `lingua_utente` solleva senza database: nei cog usare `lingua_risposta(None, user_id)` (tollerante).
- Funzioni passate come argomento predefinito (`apri=webbrowser.open`) non si sostituiscono con monkeypatch: risolvere alla chiamata.
- Mai due pytest insieme sullo stesso database di test: i fallimenti sono falsi.
- Comando `/owner` nuovo: servono voci in `locales/*/comandi.json` (nomi, descrizioni, parametri, opzioni, scelte) in 10 lingue, poi `scripts/elenco_comandi_per_lingua.py` e `scripts/generate_command_list.py` (servono le variabili d'ambiente del docstring).
- `DesktopRepository.motivo_di_blocco`: blacklist e licenza con il pool del repo (il pool globale di `blacklist_repo` non è aperto nei test). Migrazione 0991 = `desktop_licenze`.
- Sezione nuova del pannello: testi `pw_*` in 10 lingue, `th()` per HTML, `{cmd:percorso}` per i comandi (mai `/owner ...` a mano), mai testo fuori da `t()` nei template.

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
- AG: un client modificato può mandare build e versione giuste (la protezione vera è il codice dispositivo legato all'account); nessuna prova su Windows/Inno; SHA del sorgente ffmpeg fissato al primo scaricamento (github era bloccato).

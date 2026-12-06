# Memoria di dev-web

## Aggiornata (ultima)
06/12/2026 · ramo `feat/desktop-tornei` (TM, #108, D166) · fatto, smoke da fare, prova su Windows in `DSK-TORNEI`.
- Fatto: `moduli.py` (3 moduli spenti, mai salvati, consenso `{consenso_id, scadenza}`, spegnimento da soli, anticheat `ANTICHEAT_DISPONIBILE=False`),
  `tornei.py` (accendi con documenti accettati, codice, match, classifica ETag, registrazione, punteggio), `tornei_registrazione.py` (pezzi da 2 min
  720p30 4 Mbit/s in `tornei_registrazioni/<match>/`, `manifesto.json` = coda persistente, impronta SHA-256 per pezzo, `carica` solo a richiesta,
  protezione fino a `finestra_fino`), `tornei_punteggio.py` (ricevitore GSI su 127.0.0.1 con token), `Servizio.torneo_*|registrazione_*|punteggio_*|moduli_*`
  + `carica_a_url_firmato`, `clip.comando_a_segmenti` (cfr, wallclock, aresample, GOP fisso), pagina `gui/pagine/tornei.py` + indicatore in barra e tray, 92 chiavi x 10 lingue.
- Test: `test_desktop_tornei_{sincronia,moduli,registrazione,servizio,punteggio,cricchetti}`, `test_desktop_gui_tornei`; servizio finto `tests/support/tornei_finto.py`.
- Contratto con il backend (`feat/iyokai-ac`, NON ancora su origin: c'è solo `feat/ac-driver`): bozza della scheda + aggiunte mie da allineare: `GET /api/moduli/<m>/documenti`,
  `POST registrazione/impronta {indice,sha256,byte}`, `GET registrazione/richiesta` -> `{richiesta:{id,scadenza,motivo}|null}`, `POST registrazione/parte {indice}` -> `{url}`,
  `POST punteggio/conferma {esito}`, `match.registrazione.{attiva,microfono,carica_sempre,durata_massima_s,finestra_fino,carica_entro}`, `match.punteggio.{fonte,proposto,da_confermare}`.
  Errori nuovi attesi: `consenso_scaduto`, `codice_scaduto`, `torneo_non_trovato`.
- Prossimo passo: allineare al backend appena pubblicato; prova su Windows (`DSK-TORNEI`). Poi: SSE della classifica, caricamento a blocchi dentro il pezzo, popup di traduzione, WebSocket, icona .ico.
- Altri rami miei con smoke da fare: CL1/CL3 clip, IC indice comandi, AG aggiornamenti (`DSK-AGGIORNA`), DK0-DK2. Migrazioni usate: 0987, 0991.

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
- Pagina con script (tempo reale): CSP a parte per percorso (`CSP_TICKET`), script solo in `/static/*.js` elencati in `file_radio` e nella rotta.
- Un nome di test che comincia per `test` (anche importato, es. `testo_lore`) viene raccolto da pytest: importarlo con un alias.
- Ogni rotta nuova di `/api/desktop/` va anche in `DESKTOP` di `core/web_panel_accesso.py` (altrimenti 403 «fuori dalla tabella»).
- Un `raise ValueError("frase")` in `core/` fa fallire `test_cricchetto_errori`: per errori di programmazione usare `assert`.
- File JSON delle lingue: `comandi.json` indent=1 + riga finale; `testi.json` indent=2. Un oggetto con `.command` finto basta ai controlli veri (`puo_usare`, `valuta_percorso`, `ha_livello`): `_richiesta()` in `desktop_comandi.py`; nei test i comandi di un file prendono i `MODULE_*` del file (`cmd.module = "builtins"` per neutralizzarli).
- Cricchetto «niente tastiera» di DK1: `SendInput` ammesso solo in `gui/incolla.py`; un nome di metodo `incolla` è preso da `cli.py` (usare `porta_e_incolla`).

- Comando `/owner` nuovo: servono voci in `locales/*/comandi.json` (nomi, descrizioni, parametri, opzioni, scelte) in 10 lingue, poi `scripts/elenco_comandi_per_lingua.py` e `scripts/generate_command_list.py` (servono le variabili d'ambiente del docstring).
- `DesktopRepository.motivo_di_blocco`: blacklist e licenza con il pool del repo (il pool globale di `blacklist_repo` non è aperto nei test). Migrazione 0991 = `desktop_licenze`.
- Sezione nuova del pannello: testi `pw_*` in 10 lingue, `th()` per HTML, `{cmd:percorso}` per i comandi (mai `/owner ...` a mano), mai testo fuori da `t()` nei template.
- Moduli del Desktop: lo stato NON si salva mai (nemmeno la scadenza); osservatori su `GestoreModuli` fermano registrazione e ricevitore; scadendo `tornei` scade `registrazione`.
- Servizio dei tornei: ogni metodo prende `consenso` e lo manda come `X-Iyokai-Consenso` (solo id validato); i pezzi vanno a URL firmati con una richiesta SENZA Bearer né `X-Iyokai-*`.
- Un `rangeChanged` di QPlainTextEdit dopo `setPlainText` fa credere «letto» il documento nuovo: bloccare i segnali della barra mentre si cambia testo.
- Test GUI delle pagine con tempo: orologio iniettato (`Tornei(programma, GestoreModuli(ora), ora)`) e `giro_secondo()` a mano; i timer partono solo con `avvia_timer()` (Finestra con `ascolta=True`).
- SPEC D.16 era già AG: tornei = D.17. Cricchetto lingue: nessuna chiave uguale all'italiano oltre 12 caratteri (anche es-ES).

## Aperto
- Clip: la cattura vera (ddagrab, gfxcapture, NVENC/AMF/QSV, dshow) non gira qui: solo comandi provati come stringhe e con ffmpeg di prova. Nessun lettore video nell'editor (solo miniature). Se il disco si riempie a buffer acceso ffmpeg si ferma senza avviso (il controllo è solo prima di accendere).
- `ApiWindows` (EnumWindows, OpenProcess, SendInput) è provata solo con finti: da vedere su Windows. Discord nel browser non è supportato (solo l'app).
- Accoppiamento: chi convince una persona a scrivere un suo codice breve ottiene un dispositivo `base` (mitigato: nome mostrato e conferma, DM, elenco, limite 5 tentativi/min). Un token `base` rubato può scollegare gli altri dispositivi (accettato).
- Il DM «nuovo dispositivo» parte dal bot principale (`bot.get_user`): dalla prova live va verificato con DM chiusi.
- Kick: nessun ruolo collegato (D131: niente campo affiliato o partner, 5 metadati già usati).
- Il tempo reale della scheda mostra solo lo stato, non il testo (D74): se l'owner vuole la chat dal vivo serve una scelta su cosa leggere da Discord.
- `tests/test_forget_user.py::test_ogni_action_type_dei_cog_e_dichiarato` (automod) fallisce già su main, non mio.
- Da attivare: Activities nel Portal + mappa URL, `SUPPORT_CHANNEL_ID`, `RADIO_STREAM_URL`, ID app della rich presence, scope rpc.
- ALR-049 fatta in r2web con rete finta nei test: la prova dal vivo (console Twitch, Developer Portal) è in VERIFICA_LIVE. Email degli avvisi: nessun servizio di posta.
- Giveaway non esiste come cog: il pannello rapido dello staff non lo include.
- #109: il bot del marchio non risponde ai comandi (secondo albero per applicazione: da decidere).
- AG: un client modificato può mandare build e versione giuste (la protezione vera è il codice dispositivo legato all'account); nessuna prova su Windows/Inno; SHA del sorgente ffmpeg fissato al primo scaricamento (github era bloccato).
- TM: la registrazione e la richiesta del moderatore valgono solo a modulo `registrazione` acceso (senza consenso non si parla col servizio): a modulo scaduto le ultime impronte restano da mandare. La registrazione vera (ddagrab, dshow) non gira qui: solo comandi e ffmpeg con ingressi di prova.

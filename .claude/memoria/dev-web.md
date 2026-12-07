# Memoria di dev-web

## In corso
P5 (#175, ramo `fix/pannello-plausibili`, db `iyokai_wpan`): voci 10-12 fatte e pubblicate, smoke da fare, prova in `WEB-PLAUS`. Niente in sospeso; resta il taglio a 200 canali spenti in `web_panel_ai.py:54` (Aperto).
DK1 (#178, ramo `fix/desktop-caccia`, db `iyokai_wdesk`): voci 1-14 fatte e pubblicate (ultimo commit dopo 878efcb4), smoke da fare, prova in `DSK-CACCIA`. Niente in sospeso.
WB1 (#177, ramo `fix/pannello-caccia`, db `iyokai_wweb`): voci 1-9 fatte e pubblicate (ultimo commit 3cc98745), smoke da fare, prova in `WEB-CACCIA`. Niente in sospeso; voci 10-12 della caccia stanno in #175.

DK3 (#181, ramo `feat/desktop-dispositivi`, db `iyokai_wdk3`, migrazione 1015): voci 1 e 2 fatte e pubblicate; resta la 3 (clip oltre 100 MB, D181). Smoke da fare; prove in `DSK-DISPOSITIVI` e `DSK-INCOLLA`.
Voce 1: `piattaforma` su `desktop_tokens`/`desktop_accoppiamenti`, `esito='troppi'` sul codice (resta valido), API `avviso: troppi_dispositivi`, `MAX_DISPOSITIVI=2` per piattaforma (`max_dispositivi` della licenza vale per piattaforma), `nome_dell_accoppiamento` torna (nome, piattaforma).
Voce 2: `FLAG_ACCESI_DI_BASE` in `impostazioni.py`: `incolla_discord` vale True se manca o è storto; False scelto resta.

## Aggiornata (ultima)
06/12/2026 · ramo `feat/tornei-completa` (TC, #108, D167, db `iyokai_wtornei2`, migrazione 0998) · fatto e pubblicato, smoke da fare, prova in `AC-TORNEO` e `DSK-TORNEI`.
- Bot: `core/s3_firma.py` (SigV4 a mano, vettori AWS), `core/ac_spazio.py` (SSRF, prova, HEAD/streaming), `core/ac_spazio_servizio.py` (destinazioni, ripiego con token HMAC e quota
  `AC_RIPIEGO_MB`/`AC_RIPIEGO_DIR`, visione, pulizia, `togli_spazio` rifiutato con oggetti dentro), `core/ac_dettagli_servizio.py` (match, classifica con nomi, ETag), SSE con limite per utente,
  `/admin-torneo spazio|impostazioni|match visione`, pagina pannello `/server/<id>/tornei`, 49 chiavi x 10 lingue. Modificato anche `core/safe_http.py` (non mio: `safe_richiesta_grezza`).
- Client: `Servizio.ac_destinazione(match, numero, byte, sha)` -> `{url, intestazioni}`, `ac_match`, `ac_classifica(etag)`, `ac_diretta` (SSE); `Tornei` legge i dettagli (avversario, microfono,
  fine vera della finestra, rilettura ogni 5 min) e usa la diretta con ripiego a ETag; la pagina mostra nomi e nasconde l'ID a mano.
- Test: `test_s3_firma`, `test_ac_spazio*`, `test_ac_dettagli`, `test_panel_tornei`, `test_tornei_spazio_cog`, `test_desktop_tornei_*`, `test_desktop_gui_tornei`.
- Aperto: nessuna prova con un S3 vero; con team l'avversario del punteggio ufficiale è il primo dell'altra squadra; la scheda TC è stata committata dall'orchestratore (ff9472a4), non da me.
- Prossimo passo: prova su Windows e su un bucket di prova; poi caricamento a blocchi, popup di traduzione, WebSocket.
- Altri rami miei con smoke da fare: CL1/CL3 clip, IC indice comandi, AG aggiornamenti (`DSK-AGGIORNA`), DK0-DK2, TM. Migrazioni usate: 0987, 0991, 0998.

## Cose imparate
- Desktop (DK1/#178): `Tornei._lavoro` (RLock) protegge ffmpeg, impronte, revoche; mai rete o ffmpeg nel filo grafico: gli osservatori dei moduli mettono solo `_chiudi=True` e un filo di lavoro chiama `chiudi_pendenti()`. `tick` prende il blocco senza aspettare. Le revoche in coda stanno anche in `impostazioni.json` (`revoche_in_coda`, mai lo stato dei moduli). `Impostazioni`: i setter hanno `@_scrive` (blocco globale), `_cambia` legge-per-scrivere (OSError = `impostazioni_illeggibili`, JSON rotto = `.rotto`), `_salva` atomica. Ultima versione vista: per canale, vale 14 giorni.
- Test dei codici d'errore del Desktop: `tests/test_desktop_caccia.py` confronta i codici passati a `Errore*` (e quelli di `core/desktop_api.py`) con le chiavi `err_*` di `lingue/it.json`; aggiungere un testo = script che scrive le 10 lingue (indent=2, ensure_ascii False, riga finale).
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
- Un `raise ValueError("frase")` in `core/` fa fallire `test_cricchetto_errori`, e un `assert` nel codice di produzione pure: usare un controllo esplicito (clamp o `ErroreAC`).
- File JSON delle lingue: `comandi.json` indent=1 + riga finale; `testi.json` indent=2. Un oggetto con `.command` finto basta ai controlli veri (`puo_usare`, `valuta_percorso`, `ha_livello`): `_richiesta()` in `desktop_comandi.py`; nei test i comandi di un file prendono i `MODULE_*` del file (`cmd.module = "builtins"` per neutralizzarli).
- Cricchetto «niente tastiera» di DK1: `SendInput` ammesso solo in `gui/incolla.py`; un nome di metodo `incolla` è preso da `cli.py` (usare `porta_e_incolla`).
- iYokai AC (blocco AC, #108, D164, ramo `feat/iyokai-ac`, db `iyokai_wac`): FATTO backend (migrazioni 0995-0997, tornei, consenso per modulo con scadenza, verdetto, coda partner dal .env, punteggi e classifiche con SSE, registrazioni con impronte SHA-256; contratto per il client in `revisione/02-piano/CONTRATTO_API_AC.md`). Test: `tests/test_iyokai_ac*.py`, `test_tornei_*`, `test_ac_registrazioni.py`. Destinazione S3, ripiego e controllo del file: fatti in D167.
- Test AC: sempre `export DATABASE_URL=...iyokai_wac`; dopo una migrazione modificata ripulire le tabelle e le righe di `schema_migrations`. Ogni rotta `/api/ac/` nuova va anche in `DESKTOP` di `web_panel_accesso.py`; un metodo di repository senza chiamante in produzione fa fallire `test_repository_callers`.
- Mai due pytest insieme sullo stesso database di test: i fallimenti sono falsi.

- Comando `/owner` nuovo: servono voci in `locales/*/comandi.json` (nomi, descrizioni, parametri, opzioni, scelte) in 10 lingue, poi `scripts/elenco_comandi_per_lingua.py` e `scripts/generate_command_list.py` (servono le variabili d'ambiente del docstring).
- `DesktopRepository.motivo_di_blocco`: blacklist e licenza con il pool del repo (il pool globale di `blacklist_repo` non è aperto nei test). Migrazione 0991 = `desktop_licenze`.
- Sezione nuova del pannello: testi `pw_*` in 10 lingue, `th()` per HTML, `{cmd:percorso}` per i comandi (mai `/owner ...` a mano), mai testo fuori da `t()` nei template.
- Moduli del Desktop: lo stato NON si salva mai (nemmeno la scadenza); osservatori su `GestoreModuli` fermano registrazione e ricevitore; scadendo `tornei` scade `registrazione`.
- Servizio dei tornei: il consenso lo tiene il bot (per torneo e modulo), il client non manda intestazioni in più; i pezzi vanno a URL firmati SENZA Bearer né `X-Iyokai-*`; la schermata del punteggio è un link Discord (mai upload: selfbot).
- Un `rangeChanged` di QPlainTextEdit dopo `setPlainText` fa credere «letto» il documento nuovo: bloccare i segnali della barra mentre si cambia testo.
- Test GUI delle pagine con tempo: orologio iniettato (`Tornei(programma, GestoreModuli(ora), ora)`) e `giro_secondo()` a mano; i timer partono solo con `avvia_timer()` (Finestra con `ascolta=True`).
- SPEC D.16 era già AG: tornei = D.17. Cricchetto lingue: nessuna chiave uguale all'italiano oltre 12 caratteri (anche es-ES).

## Aperto
- P5: i canali spenti dell'AI (`web_panel_ai.py:54`, 200 voci) perdono una scelta oltre la 200ª al salvataggio (stesso difetto della voce 11, non dimostrato con test). `test_repository_callers` fallisce già su main (`export_events`). Storico: `db._record_config_change(guild, utente, "setting", chiave, None, "pannello")`.
- DK1: il lettore usa `onNavigationRequested` di QtWebView (QML) e il segnale dinamico `fuori` agganciato con `QObject.connect(SIGNAL(...))`: non provati qui (solo Windows, `DSK-CACCIA` 10); se il segnale non si aggancia i link esterni restano bloccati (nessun danno). CLI `scollega` resta solo locale. Voce 11 fatta con test scritti insieme al codice (non vista rossa prima).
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
- TM: la richiesta si legge e si carica solo a modulo `registrazione` acceso; le impronte partono anche dopo (non danno dati). A modulo scaduto le ultime restano da mandare. La registrazione vera (ddagrab, dshow) non gira qui: solo comandi e ffmpeg con ingressi di prova.

# Memoria di dev-web

Le trappole dell'area che valgono anche domani. Il lavoro fatto sta nella storia di git.

- Elenco AC: il servizio calcola l'impronta sul file intero (firma compresa); `ac_elenco_file.servito(env)` rilegge solo se cambiano data e peso del file; la rotta `/api/ac/elenco` risponde testo, non JSON (`Servizio._chiama(come_testo=True)`).
- Un `json.loads` su dati da fuori va sempre da `core/json_sicuro.carica_json`; un `compare_digest` su testo da fuori da `confronto_sicuro.uguali` (aiohttp rende i byte non UTF-8 come surrogati: `.encode()` cade). Un test di migrazione con UNIQUE nuovo: i dati di prova devono avere chiavi diverse.
- Un servizio AC sta nella sessione 0: niente finestre lì. Qui niente WDK: sintassi del servizio con mingw (`x86_64-w64-mingw32-gcc`), del driver con stub (`tests/stub_kernel/kstub.h`); `ac_driver/tests/contratto.py` (`corpo_funzione` si ferma al primo blocco annidato: per funzioni con `{` dentro usa l'indice nel sorgente).
- SDDL: CC=1, DC=2, LC=4, SW=8, RP=0x10, WP=0x20, DT=0x40, LO=0x80, CR=0x100 (non l'ordine alfabetico). Da elevati mai scrivere/cancellare in cartelle dell'utente: `cartella_sicura.cartella_dati`/`crea_cartella_di_lavoro`; ogni livello riletto da handle senza seguire reparse point.
- Programma elevato: percorsi assoluti di System32 (`percorso_powershell|shutdown|tasklist`), mai nomi nudi. Un programma non elevato non scrive in `%ProgramData%\iYokai\AC`: per l'installatore si tiene l'handle aperto in sola lettura condivisa.
- Il nonce del server vale 10 minuti (`NONCE_SCADE_SECONDI`): un rapporto di pulizia rimandato dopo è rifiutato dal bot (serve un'accettazione tardiva lato server).
- Test Desktop: `QT_QPA_PLATFORM=offscreen`, python `/home/user/wt-clip-desktop/.venv/bin/python`; test AC bot con `DATABASE_URL=...iyokai_w<nome>`, mai due pytest sullo stesso db. Un finto `ac` nei test del flusso: `getattr(ac, "riavvio_finale", None) or riavvio_ora`.
- Testi nuovi del Desktop in 10 lingue (`lingue/*.json`, indent 2, riga finale); ogni codice `ErroreAc/ErroreAggiornamento` mostrato vuole `err_*` (test `test_desktop_caccia`).
- Desktop: `Tornei._lavoro` (RLock) protegge ffmpeg e revoche, mai rete nel filo grafico; `Impostazioni` setter `@_scrive`.
- Un modulo del browser con `enctype=multipart` è sempre multipart, ma nei test aiohttp manda urlencoded se non c'è un file: `FormData(default_to_multipart=True)`. `fake_interaction`: `response.is_done()` resta False dopo `defer` (tieni un flag).
- Pannello: `t`/`th` nel contesto jinja; rotta POST nuova in `core/pannello/web_panel_accesso.py`; testi `pw_*` in 10 lingue; CSP senza `style=`; `OWNER_ID` congelato nei test (`panel_bridge.e_proprietario`).
- Discord tiene UN collegamento di ruolo per persona e applicazione (`corpo_unico`). Hook che chiedono attribuzione o riscrittura di commit: rifiutare.
- Ogni rotta `/api/desktop/` e `/api/ac/` va in `DESKTOP` di `web_panel_accesso`. `raise ValueError("frase")` in `core/` rompe `test_cricchetto_errori`.

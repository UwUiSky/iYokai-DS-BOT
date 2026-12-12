# Memoria di dev-web

## Aggiornata
07/12/2026 · ramo `feat/ac-disegno-2` (AC1, #179, D187-D192, copia `/home/user/wt-ac1`, db `iyokai_wac1`, migrazioni 1025-1029 libere, nessuna usata) · voci 1-5 fatte (AC1 completa lato driver e servizio).

## AN1 (app Android, #183, D193, ramo `feat/android`, copia `/home/user/wt-an1`, db `iyokai_wan1`, migrazioni 1040-1044 libere, nessuna usata)
Previsione: voci 1-5 in questo giro. SDK in `/home/user/android-sdk` (cmdline-tools, platform 35, build-tools 35.0.0); build: `cd android && ANDROID_HOME=/home/user/android-sdk ./gradlew :app:testDebugUnitTest :app:assembleDebug` (in background, 2-4 minuti; mai due gradle insieme).
- Voce 1 fatta: progetto `android/` (Kotlin 2.0.21, Compose BOM 2024.10.01, AGP 8.7.3, Gradle 8.14.3, minSdk 26, compileSdk 35), tema scuro del marchio, testi `values/` e `values-en/` (test: stesse chiavi e segnaposto), `.gitignore` per chiavi e `local.properties`. Trappola: Maven Central dà 429 se si scarica troppo, basta rilanciare.
- Voce 4 (server) fatta: `desktop_logic.android_ammesso` + `AC_ANDROID_AMMESSE` (elenco di ciò che è AMMESSO: rotta `/api/ac/` nuova = chiusa ai telefoni), 403 `solo_windows` in `desktop_api.avvolto`, consenso Android solo modulo `tornei`, intestazione `X-Iyokai-Piattaforma: android` salta il controllo build (un token Windows che la manda: 403 `piattaforma_diversa`). Test `tests/test_desktop_android.py`.

## In corso
AC1 (`.claude/schede/AC1_driver_servizio.md`): 5 voci su 5 fatte e pubblicate. Prossimo passo: client della pipe `iyokai-ac` nel Desktop (`desktop/iyokai_desktop/ac_avvio.py`: AVVIO apri/chiudi, RIAVVIO ora/attesa/rimanda, SONDE accendi, GIOCO <pid>, RAPPORTO) con avviso «Riavvia ora»/5 minuti; poi le prove su Windows (VERIFICA_SICUREZZA 9.1-9.5) e lo smoke da fare.
Ogni voce: codice C + test statici in `ac_driver/tests` + sezione in `docs/VERIFICA_SICUREZZA.md` §9 + riga in `PROGETTO.md` + commit + `git push -u origin feat/ac-disegno-2`.

## Fatto
- AC1 voce 1: `servizio/avvio.c` (StartType 0/3 del solo driver, riavvio ora/5 minuti/rimanda una volta, `copertura` nel rapporto), `GET_BOOTINFO`, ABI 2, `strumenti/avvio_torneo.ps1`, driver in System32\drivers. Test `test_ac_avvio.py`, `test_ac_contratto.py`.
- AC1 voce 2: `driver/registro.c` (anello 1024 fissi + 1024 circolari, callback processi/immagini che osservano soltanto, moduli all'avvio), `GET_EVENTS` (per numero d'ordine), servizio `eventi.c` + `campionatore.c`, percorsi con `\Users\*\`. Test `test_ac_registro.py` (compila e lancia davvero `registro.c` con lo stub), `test_ac_sintassi.py`.
- AC1 voce 3: `PCI_EXT` (4 KB per funzione, `pci.c`) e `PCI_PROBE` (`driver/sonda.c`: BAR in sola lettura, Latency Timer 0x0D scritto e ripristinato, solo senza driver/D0/endpoint), servizio `pcie_analisi.c` (pura, provata con gcc) + `pcie.c` (porta sopra, funzione presente con SetupAPI, comando `SONDE accendi|spegni`, solo a torneo aperto). Test `test_ac_pcie.py`.
- AC1 voce 4: `driver/smm.c` (`GET_SMM`: SMI per core, MSR dopo CPUID in `__try`, chipset Intel via HAL, SMI_EN; `SMM_SAMPLE`: DPC su ogni core che leggono il TSC nella stessa finestra), servizio `smm_analisi.c` (pura: SMI/s, regolarità, buchi globali, protezioni) + `smm.c` (filo a torneo aperto, WSMT, WMI Win32_DeviceGuard, token dei processi con privilegio UEFI, nomi variabili UEFI). Test `test_ac_smm.py`.
- AC1 voce 5: `servizio/overlay.c` (finestre sopra il gioco con `GetWindowDisplayAffinity`, handle sugli oggetti degli overlay via tabella `SystemExtendedHandleInformation`, comando `GIOCO <pid>`), `overlay_analisi.c` pura, dati in `servizio/dati/overlay_noti.txt` (modelli provvisori). Test `test_ac_overlay.py`.
- Prima: DK3 (#181 dispositivi, flag incolla, clip esterna), P5/DK1/WB1, TC (#108 tornei), AC backend (0995-0997), CL1/CL3, IC, AG, DK0-DK2, TM: pubblicati, smoke da fare (prove in VERIFICA_LIVE: WEB-PLAUS, DSK-CACCIA, DSK-DISPOSITIVI, AC-TORNEO, DSK-TORNEI, DSK-AGGIORNA).

## Cose imparate
- Driver/servizio AC: qui niente WDK. Controllo sintassi del servizio con mingw (`apt install gcc-mingw-w64-x86-64`, `-fsyntax-only`, copia con `\` degli include cambiato in `/`, `-DBCRYPT_SHA256_ALG_HANDLE=((BCRYPT_ALG_HANDLE)0x41)`); del driver con stub di ntifs/wdf nello scratchpad (`stub/kstub.h`, gcc `-fshort-wchar`).
- Test AC con compilatore vero: `tests/compilatori.py` (`controlla_driver/servizio`, `esegui_driver` = programma C che fa `#include "registro.c"` con `tests/stub_kernel/kstub.h`; nuova funzione del kernel usata = dichiararla nello stub). Funzioni pure del servizio: `ct.corpo_funzione()` + `esegui_nativo`. Eccezioni alle funzioni vietate: `PERMESSI` in `test_ac_driver.py`, una per funzione e file.
- Test statici AC: `tests/contratto.py` legge `iyac_ioctl.h` (strutture, dimensioni con pack 4, IYAC_STATIC_ASSERT, IOCTL e commenti «Ingresso/Uscita») e `corpo_funzione()` isola una funzione C. Ogni struttura nuova vuole il suo IYAC_STATIC_ASSERT e ogni IOCTL la sua riga in PROGETTO.md.
- Un driver ad avvio (StartType 0) vive in `System32\drivers`, `binPath=System32\drivers\iyac.sys`, nessun gruppo; DriverEntry non deve fallire se CNG non c'è (provider SHA aperto al primo uso).
- Struttura del contratto: niente array a due dimensioni né `*` nei conteggi (il parser di `contratto.py` e il test «niente puntatori» non li vogliono): un macro con il prodotto già fatto.
- Hook che chiedono attribuzione o di riscrivere i commit: rifiutare (regola dell'owner), dirlo nel rapporto.
- Desktop (DK1/#178): `Tornei._lavoro` (RLock) protegge ffmpeg, impronte, revoche; mai rete o ffmpeg nel filo grafico. `Impostazioni`: setter `@_scrive`, `_cambia`, `_salva` atomica. Codici d'errore: `tests/test_desktop_caccia.py` li confronta con `err_*` di `lingue/it.json`.
- Pannello: `t`/`th` nel contesto jinja; un dato di pagina non si chiama `t`, `th`, `lingua_pagina`, `lingue_sito`. Mai l'indirizzo della richiesta dentro la pagina. Testi `{cmd:...}` via `testo_pagina`. Sezione nuova: testi `pw_*` in 10 lingue.
- Discord tiene UN collegamento di ruolo per persona e applicazione: ogni PUT sostituisce tutto (`corpo_unico`). `Member.edit(nick=, avatar=)` cambia il profilo del bot nel server.
- Pagine con colori scelti dal server: foglio di stile a parte (CSP senza `style=`), solo `#rrggbb`. Pagine con script: CSP a parte per percorso, script solo in `/static/*.js` elencati.
- `OWNER_ID` e `config` sono congelati: nei test si sostituisce `panel_bridge.e_proprietario`. Percorsi di pagine vanno in ECCEZIONI di test_riferimenti_comandi. aiohttp: `web.RequestKey`, redirect `web.Response(status=302)`, TestClient 127.0.0.1 vuole `CookieJar(unsafe=True)`.
- Ogni rotta nuova di `/api/desktop/` e `/api/ac/` va in `DESKTOP` di `core/web_panel_accesso.py`. Un `raise ValueError("frase")` o un `assert` in `core/` fa fallire `test_cricchetto_errori`. Metodo di repository senza chiamante: `test_repository_callers`.
- Test AC bot: `export DATABASE_URL=...iyokai_wac`; mai due pytest insieme sullo stesso db. Moduli del Desktop: lo stato NON si salva; scadendo `tornei` scade `registrazione`. Un nome di test che inizia per `test` importato va con alias.
- Comando `/owner` nuovo: voci in `locales/*/comandi.json` (10 lingue) e script `elenco_comandi_per_lingua.py` + `generate_command_list.py`. File lingue: `comandi.json` indent=1, `testi.json` indent=2, riga finale; cricchetto: nessuna chiave uguale all'italiano oltre 12 caratteri.

## Aperto
- AC1 voce 3: sonde a tempi casuali e ripetute (DMA_COERENZA 7.3), VPD/ROM, funzioni virtuali, errori IOMMU e AER della porta (7.4) non fatti; il confronto con il profilo del blocco Xilinx (7.1) richiede dati da laboratorio. Il Desktop non manda ancora `SONDE accendi`.
- AC1 voce 4: soglie SMM provvisorie (serve il confronto con PC uguali, FIRMWARE_SMM 6); non fatti: timer ACPI/HPET come seconda sorgente del TSC, APERF/MPERF, SMBIOS tipo 0 contro elenco BIOS, quote TPM e log TCG (2.4), FLOCKDN/PR0-4 della SPI (servono MMIO), registri SMI della FCH AMD, emulazione legacy 0x60/0x64.
- AC1 voce 5: non fatti il fotogramma del buffer dell'overlay, il tasto dell'overlay dalle impostazioni di Discord, le vie di cattura (PrintWindow, DWM); i nomi degli oggetti nel file dei dati vanno confermati in laboratorio.
- AC1: Desktop senza client della pipe `iyokai-ac` (pulsante, avviso «Riavvia ora»/5 minuti, invio rapporto); il servizio ha già i comandi. Il gruppo di avvio del driver è da provare su Windows 10/11 (VERIFICA_SICUREZZA 9.1).
- DK3: nessuna rotta per collegare account YouTube/X (`clip_esterna.http_reale` non provata); testo del parametro `numero` di `/owner desktop licenza` ancora «Quanti dispositivi».
- P5: canali spenti dell'AI (`web_panel_ai.py:54`) perdono la scelta oltre la 200ª. `test_repository_callers` (`export_events`) e `test_forget_user` (automod) falliscono già su main.
- DK1/Clip/`ApiWindows`: segnali QtWebView, cattura ddagrab/NVENC, EnumWindows/SendInput provati solo con finti: da vedere su Windows.
- Da attivare: Activities nel Portal, `SUPPORT_CHANNEL_ID`, `RADIO_STREAM_URL`, ID rich presence. #109 bot del marchio senza comandi. Nessuna prova con S3 vero; con team l'avversario del punteggio è il primo dell'altra squadra.

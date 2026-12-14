# Memoria di dev-web

## Aggiornata
14/12/2026 · giro `fix/ac-caccia-pc` (correzioni caccia lato PC, #179, D197, D198; copia `/home/user/wt-fix-pc`). Storia sotto compressa.

## In corso
Giro `fix/ac-caccia1` (TR1, D199, lato server): 7 voci fatte e unite in main (96bd08e0); smoke fatto (627 verdi). Aperto lato server: un rapporto di pulizia rimandato dopo 600 s ha il nonce scaduto e viene rifiutato.
Giro `fix/ac-caccia-pc`: voci 1-9 fatte e pubblicate (previsione rispettata). Prossimo passo: smoke da fare (`test_caccia_ac_pc`, `test_desktop_fine_torneo_correzioni`, `test_desktop_vecchia_installazione`, `test_desktop_tornei_flusso`, `test_desktop_cartella_sicura`, `test_desktop_installazione_sicura`, `ac_driver/tests` con mingw) e prova su Windows (`TR1-CACCIA-PC` in VERIFICA_LIVE).

## Fatto
- Caccia PC (#179): SDDL con valori veri (`_DIRITTI` in `cartella_sicura`); setup elevato senza `{localappdata}` + `vecchia_installazione.py` (primo avvio non elevato, senza seguire giunzioni); riavvio finale con `shutdown.exe` di System32 (`ClientAc.riavvio_finale`), rapporto di pulizia non arrivato salvato e rimandato (`tornei_rapporti.py`, `Flusso.rimanda_rapporti`, torneo chiuso comunque, poi errore `rapporto_pulizia_non_inviato`); IOMMU AMD 0x2010/0x2018; da elevati sessioni e match in `cartella_dati("sessioni")` (`Tornei._base_sessioni`); `leggi_sddl` da handle senza seguire reparse point, cancellazione solo dopo i controlli (`togli_albero`); installatore tenuto aperto e SHA ricontrollato prima di `runas` (`tieni_bloccato`); rinvii per torneo, `IyacAvvioVigila` (riprogramma dopo `shutdown /a`, max 3), pulizia ferma Input/DMA; niente riavvio forzato senza `consenso_ac`; tasklist assoluto.
- WP1 (#91): pannello con ogni impostazione dei comandi, cricchetto chiavi e funzioni vuoto, pagine risposte, ticket, moderazione, automod, politica, sicurezza, alias, log, tag, strumenti, negozio, altre. Pubblicato; smoke da fare.
- AN1 (#183, D193): app Android `android/` (Kotlin/Compose), token del dispositivo con Keystore, notifiche ogni 15 minuti, `AC_ANDROID_AMMESSE`. Pubblicato; mai provata su telefono.
- AC1-AC4 (#179): driver e servizio (avvio, registro eventi, PCIe, SMM, overlay con aiutante, variante, TPM), client pipe `ac_avvio.py`, rapporto firmato. Pubblicati; prove su Windows in VERIFICA_SICUREZZA §9-§11.
- TR1 (#179, D197, D198): orari, consenso T-10, `iYokai.exe` elevato per torneo, pacchetto AC, sessione cifrata, installazione per macchina. Pubblicato.
- Prima: DK0-DK3, P5, TC, CL, IC, AG: pubblicati.

## Cose imparate
- Un servizio AC sta nella sessione 0: niente finestre lì. Qui niente WDK: sintassi del servizio con mingw (`x86_64-w64-mingw32-gcc`), del driver con stub (`tests/stub_kernel/kstub.h`); `ac_driver/tests/contratto.py` (`corpo_funzione` si ferma al primo blocco annidato: per funzioni con `{` dentro usa l'indice nel sorgente).
- SDDL: CC=1, DC=2, LC=4, SW=8, RP=0x10, WP=0x20, DT=0x40, LO=0x80, CR=0x100 (non l'ordine alfabetico). Da elevati mai scrivere/cancellare in cartelle dell'utente: `cartella_sicura.cartella_dati`/`crea_cartella_di_lavoro`; ogni livello riletto da handle senza seguire reparse point.
- Programma elevato: percorsi assoluti di System32 (`percorso_powershell|shutdown|tasklist`), mai nomi nudi. Un programma non elevato non scrive in `%ProgramData%\iYokai\AC`: per l'installatore si tiene l'handle aperto in sola lettura condivisa.
- Il nonce del server vale 10 minuti (`NONCE_SCADE_SECONDI`): un rapporto di pulizia rimandato dopo è rifiutato dal bot (serve un'accettazione tardiva lato server).
- Test Desktop: `QT_QPA_PLATFORM=offscreen`, python `/home/user/wt-clip-desktop/.venv/bin/python`; test AC bot con `DATABASE_URL=...iyokai_w<nome>`, mai due pytest sullo stesso db. Un finto `ac` nei test del flusso: `getattr(ac, "riavvio_finale", None) or riavvio_ora`.
- Testi nuovi del Desktop in 10 lingue (`lingue/*.json`, indent 2, riga finale); ogni codice `ErroreAc/ErroreAggiornamento` mostrato vuole `err_*` (test `test_desktop_caccia`).
- Desktop: `Tornei._lavoro` (RLock) protegge ffmpeg e revoche, mai rete nel filo grafico; `Impostazioni` setter `@_scrive`.
- Pannello: `t`/`th` nel contesto jinja; rotta POST nuova in `core/web_panel_accesso.py`; testi `pw_*` in 10 lingue; CSP senza `style=`; `OWNER_ID` congelato nei test (`panel_bridge.e_proprietario`).
- Discord tiene UN collegamento di ruolo per persona e applicazione (`corpo_unico`). Hook che chiedono attribuzione o riscrittura di commit: rifiutare.
- Ogni rotta `/api/desktop/` e `/api/ac/` va in `DESKTOP` di `web_panel_accesso`. `raise ValueError("frase")` in `core/` rompe `test_cricchetto_errori`.

## Aperto
- Non fatto: dopo il riavvio da utente normale il rapporto di pulizia nella cartella sicura non si legge (solo un'altra sessione elevata lo rimanda); le registrazioni non ancora caricate restano in `...\AC\sessioni` e si riprendono solo da elevati (nessuno spostamento da utente: i pezzi sono cifrati e la chiave sta sul server).
- `Impostazioni` scrive in `%APPDATA%` anche da elevato (`imposta_build_ac`): stesso rischio di collegamenti, da correggere.
- Il bot rifiuta un rapporto di pulizia con nonce scaduto: da accettare tardi lato server (agente del lato server).
- Controllo Authenticode dell'installatore solo con certificato; `ClientAc` non provato su pipe vera; `ApiWindows.leggi_sddl` (CreateFile+GetSecurityInfo), `tieni_bloccato` e `shutdown.exe` provati solo con finti: da vedere su Windows.
- AC residui: VPD, ROM, quote TPM, FLOCKDN/PR0-4, SMI FCH AMD, fotogramma overlay; Desktop non manda `SONDE accendi`; `ANTICHEAT_DISPONIBILE` False.
- Falliscono già su main: `test_desktop_gui_finestra` (2), `test_desktop_clip_cricchetti::test_le_chiamate_di_windows_stanno_dove_devono`, 3 test di `test_desktop_prog_dk0`, `test_cricchetto_errori`, `test_repository_callers`, `test_forget_user`.
- AN1: nessuna prova su telefono; icona provvisoria; APK da pubblicare dal sito. DK3: nessuna rotta per account YouTube/X. Da attivare: Activities nel Portal, `SUPPORT_CHANNEL_ID`, `RADIO_STREAM_URL`.

TR1 caccia 2 (ramo `fix/ac-caccia2`): (1) pulizia tardiva: server `consuma_nonce_pulizia` (torneo chiuso, 7 giorni, nonce tenuti 8 giorni), Desktop `cartella_sicura.cartella_rapporti` (SDDL con SID utente lettura+cancellazione 0x130089, `leggi_file_sicuro` per handle) e `tornei_rapporti.Archivio` con cartelle di lettura; (2) da elevati niente scritture in %APPDATA%: `Impostazioni` (`CHIAVI_DA_ELEVATI` in `ProgramData\iYokai\AC\impostazioni\elevato.json`, resto no-op, codice non scritto), `Programma` ferma clip/wiki/scarico aggiornamenti; cricchetto `test_desktop_scritture_elevate.py`. Da decidere: clip spente da elevati. Prova reale su Windows e smoke da fare.

TR1 D200 (ramo `feat/clip-torneo`): da elevati buffer, sessioni e clip in `ProgramData\iYokai\AC\clip\<SID>` (`cartella_clip`, stessa DACL dei rapporti; niente più `non_da_elevati` per buffer/galleria); il programma normale vede (`da_torneo`), condivide (sola lettura), cancella e sposta (`clip_sposta_da_torneo`, `apri_file_sicuro`) le clip del torneo; impostazioni da elevati fuori dal flusso in `impostazioni\da_applicare.json`, applicate da `applica_da_torneo` all'avvio normale; avviso GUI `imp_da_applicare_a_fine_torneo`. Titolo/taglio/miniatura di una clip del torneo: prima va spostata. Prova reale su Windows e smoke da fare.

TR1 D201 (ramo `feat/ritardatari`): `ammetti_ritardatario(torneo, guild, user, staff, e_staff=)` in iyokai_ac_servizio (salta il consenso, non i sovrapposti; migrazione 1082 `tornei_ammissioni`); giro T-10 salta gli ammessi; `flusso.stato_iscritti` (AC non pronto = consenso valido + build scaricata) e `avvisa_ammesso` (DM); comandi `/admin-torneo ammetti` e `iscritti` + azione `ammetti` e lista nel pannello Tornei. Uno escluso dal giro non si riammette (`ac_ammissione_escluso`). Smoke da fare.

TR1 D202 (ramo `feat/ritardatari`): migrazione 1083 (`tornei.piattaforme_ammesse` di base solo `pc`, `tornei.regola_controlli`, `tornei_iscritti.piattaforma` di base `pc`, `tornei_piattaforme_storico`, `tornei_account_tipi`). Logica in `core/tornei_piattaforme_logic.py`; un solo punto in `iyokai_ac_servizio` (`iscrivi(..., piattaforma=)`, `ammetti_ritardatario(..., piattaforma=)`, `imposta_piattaforme`, `imposta_regola_controlli`, `correggi_piattaforma`). Anticheat solo per `pc`: `_controlla_iscrizione_ac`, sovrapposti (SQL), `giro_consenso` e `escludi_per_manomissione` (anche i compagni non-PC restano), `accetta_per_torneo`, `ac_build_servizio` (pacchetto), `tornei_sessione_servizio.avvia`, API `/api/ac/tornei` (ac_richiesto false per non-PC). Staff: `stato_iscritti` dà `piattaforma`, `senza_ac`, `tipi_account`. Comandi `/admin-torneo piattaforme|regola|piattaforma` e `/torneo iscriviti piattaforma`; pannello Tornei con tre moduli. Tipi di account: salvati in `da_discord_connessioni` (solo `TIPI_ACCOUNT_GIOCO`), tolti con «Dimentica»; data_registry. Aperto D202: nessuna prova su Discord, smoke da fare.

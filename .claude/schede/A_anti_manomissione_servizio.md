# Scheda A — Anti-manomissione del servizio AC (richiesta dell'owner)

## Dove lavori
- Worktree: `/home/user/wt-tamper` (ramo `feat/ac-anti-manomissione`). **Mai** su `main`, mai in altri worktree.
- DB di test tuo: `postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wtamper`.
- Venv dei test: `/home/user/wt-clip-desktop/.venv/bin/python` (NON rimuovere mai `wt-clip-desktop`).
- Issue: **Refs #179** (iYokai AC). Lingua: **italiano** (codice, commenti, commit, docstring).
- Autore commit: `Yokai Bot Dev <dev@yokai-bot.local>`, messaggio italiano con `Refs #179`, **nessuna riga di attribuzione in fondo**. Un codice (o gruppo legato) per commit.

## Cosa chiede l'owner
Il servizio AC user-mode deve accorgersi se qualcuno lo sta **manomettendo** (debugger agganciato al processo del servizio, binario o codice del servizio modificato/patchato in memoria, funzioni chiave con hook inline) e, quando lo rileva:
1. **Cancella i segreti di sessione** che tiene in memoria (chiave di firma di sessione e AIK del TPM, più ogni copia in RAM del segreto della build).
2. **Segnala la manomissione al server** come segnale firmato (allarme per lo staff), con gli altri segnali del rapporto.
3. **Si rifiuta di continuare la sessione protetta**: non firma più nulla e si ferma pulito.

## Confini di sicurezza NON negoziabili (D164, D190, D210, D213)
- **MAI** azioni distruttive automatiche contro l'utente: niente autocancellazione dell'eseguibile, niente toccare/cancellare file dell'utente, niente ban automatico, niente crash della macchina, niente disinstallazioni. L'AC **solo rileva e segnala**; lo staff decide. «Rifiutarsi di continuare» = smette di partecipare/firmare, azzera i propri segreti, lo comunica. Nient'altro.
- **Niente rilevamento di piattaforma per auto-cancellarsi** (rifiutato dall'owner). Niente logica «se Linux allora…».
- **Non toccare** curve ECDSA (resta P-256), AES (resta AES-256), né lo SHA-256 legato al TPM/driver. Il segnale di manomissione si firma con la **stessa** catena di firma di sessione già esistente.
- Evita falsi positivi che chiuderebbero fuori giocatori legittimi: il debugger del **kernel** è GIÀ solo segnalato (vedi `rapporto.c`), **non** replicare quel comportamento come «rifiuto». Il rifiuto scatta solo su manomissione del **processo del servizio stesso** (debugger user-mode agganciato a NOI, o integrità del nostro codice fallita), non su stati generali del sistema.

## Dove sta il codice (già esistente, da leggere prima)
- `ac_driver/servizio/main.c`, `ac_driver/servizio/avvio.c` — avvio del servizio.
- `ac_driver/servizio/sessione.c` — nasce/muore la chiave di firma di sessione (`c->firma`, `IyacFirmaChiudi`), AIK TPM (`IyacTpmChiudi`), segreto della build (`IYAC_BUILD_*` in `iyac_build.h`).
- `ac_driver/servizio/rapporto.c` — come si emettono i **segnali** al server (`IyacSegnale(...)`), già usato per `debugger_kernel_attivo`, `test_signing_attivo`, ecc. **Usa lo stesso meccanismo** per il nuovo segnale (nome suggerito: `servizio_manomesso`, e più preciso se utile: `debugger_utente_agganciato`, `integrita_servizio_fallita`).
- `ac_driver/servizio/cripto.c` — helper cripto e `SecureZeroMemory`.
- `ac_driver/servizio/iyac_servizio.h` — struct `IYAC_CONTESTO`, macro, codici errore.
- `ac_driver/driver/protezione.c` — il driver già toglie i diritti pericolosi al processo del servizio (ObCallbacks). Il tuo lavoro è il **lato user-mode** (auto-controllo del servizio), complementare.

## Cosa implementare (lato servizio, C, Windows)
1. **Auto-controllo all'avvio, PRIMA di elaborare qualunque comando e prima di usare i segreti:**
   - Debugger user-mode agganciato a NOI: `IsDebuggerPresent`, `CheckRemoteDebuggerPresent(GetCurrentProcess(), …)`, e `NtQueryInformationProcess` con `ProcessDebugPort` / `ProcessDebugObjectHandle` / `ProcessDebugFlags` (dichiara i prototipi necessari; attenzione a `/analyze /WX`).
   - Integrità del proprio codice: calcola lo SHA-256 della propria sezione `.text` mappata in memoria (o del proprio file su disco) e confrontalo con un valore atteso prodotto al build; se non combacia → integrità fallita. Scegli l'approccio più robusto che passi `/analyze /WX /sdl` e che i test di contratto possano verificare. (Se un confronto esatto non è praticabile nel servizio, documenta con chiarezza cosa fa e perché, senza ridurre la protezione a nulla.)
2. **All'esito «manomesso»:** azzera i segreti ( `IyacFirmaChiudi(&c->firma)`, `IyacTpmChiudi()`, `SecureZeroMemory` di ogni buffer con materiale segreto), emetti il/i segnale/i nel rapporto, e ferma la partecipazione (non firmare, esci pulito con il codice d'errore adatto). Nessuna azione oltre a questa.
3. **Ricontrollo periodico** durante la sessione se sensato (es. prima di firmare un rapporto/sessione), riusando la stessa funzione — ma senza introdurre falsi positivi o costi che blocchino il servizio.

## Test (obbligatori, prima il test che fallisce poi il codice)
- Aggiungi test in `ac_driver/tests/` sullo stile di `test_ac_avvio.py` / `test_ac_sicurezza_driver.py`, usando `contratto.py` (controlli di contratto statici sui sorgenti) e, dove possibile, `compilatori.py` (sintassi mingw del servizio, piccoli programmi nativi per la logica pura come il confronto dell'impronta).
- I test devono dimostrare: l'auto-controllo gira all'avvio prima dell'elaborazione dei comandi; all'esito manomesso si azzerano i segreti E si emette il segnale E non si firma; **non** compaiono chiamate distruttive (nessuna `DeleteFileW`/`remove`/`ExitWindowsEx`/disinstallazione/ban); non si cambia ECDSA/AES/SHA-256-TPM.
- Esegui i test del servizio AC localmente con il venv indicato: `cd /home/user/wt-tamper && env -u OWNER_ID -u MAIN_GUILD_ID DATABASE_URL="postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wtamper" /home/user/wt-clip-desktop/.venv/bin/python -m pytest ac_driver/tests/ -q` (installa mingw se manca: `x86_64-w64-mingw32-gcc`; se non c'è, i test di sola sintassi si saltano da soli, ma scrivi lo stesso i controlli di contratto).
- La build vera (`/analyze /WX /sdl`) la fa la CI `ac-driver-windows` su push: **scrivi C che passi quell'analisi** (inizializza le variabili, controlla i ritorni delle API, niente warning).

## Docstring e documentazione
- Aggiorna la docstring in testa ai file toccati (formato del CLAUDE.md).
- Aggiungi le prove da fare su Windows a `revisione/03-verifica/VERIFICA_LIVE.md` (sezione AC): debugger user-mode aggancia il servizio → segreti azzerati + segnale allo staff + niente firma; patch del binario → integrità fallita + stesso esito; verifica che **nessun** file dell'utente viene toccato.
- Aggiorna `revisione/SPEC.md` (§ del simbolo AC / D.18) con la voce dell'anti-manomissione.

## Quando hai finito
- Committa sul tuo ramo, **non** unire a main. Segna «smoke/CI Windows da fare».
- Riporta all'orchestratore: file toccati, nuovi segnali, come li verifichi, cosa resta per le prove Windows, e **ogni** dubbio su falsi positivi. Se qualcosa ti sembra bloccato, **chiedi all'orchestratore**, non aggirare.

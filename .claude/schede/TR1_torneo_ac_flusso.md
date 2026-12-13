# Scheda TR1 — Flusso del torneo con l'AC: orari, consenso, espulsione, modalità torneo del Desktop

Agente `dev-web`. Ramo `feat/torneo-flusso`, copia `/home/user/wt-tr1`, database `iyokai_wtr1`. Issue #179. Decisioni **D197** (leggila per prima), D172, D164.
Migrazioni libere: **1071-1074**. Tuoi: `cogs/tornei/**`, `core/tornei_*` (non le chiavi AC), `desktop/**` tranne `ac_avvio.py` e `ac_driver/**` (li ha AC5).

## Voci
1. **Orari**: inizio e fine previsti del torneo (`/admin-torneo crea|impostazioni`, pannello Tornei, stessa funzione D16). La fine vera resta
   `/admin-torneo chiudi`.
2. **Consenso AC entro T-10**: per un torneo con l'AC il giocatore accetta dal Desktop (o `/torneo consenso`). A T-10 un giro del bot
   **esclude** chi non ha accettato o ha rifiutato, con la sua squadra; motivo fisso «rifiuto dell'anticheat richiesto dal torneo»,
   DM al giocatore e avviso nel canale dello staff del torneo. Non è un ban (D164, D190).
3. **T-5**: il bot avvisa i Desktop dei giocatori con l'AC (API già usata dal Desktop, `match_attivo` o nuovo campo) → riavvio forzato
   con un rinvio (chiama `ClientAc` di AC5: `RIAVVIO forzato`, `RIAVVIO rimanda`).
4. **Chiusura**: `/admin-torneo chiudi` segna la fine; il Desktop mostra il popup «Il torneo è finito, ora puoi riavviare il PC. Buon game»,
   chiama `PULIZIA` (AC5) e il riavvio.
5. **Desktop `iYokai.exe`**: rinomina `iYokaiDesktop.exe` → `iYokai.exe` (costruzione, installatore, aggiornamenti, riferimenti; i vecchi
   aggiornamenti devono trovare il nuovo nome). **Modalità torneo**: l'app si riavvia elevata (`ShellExecute runas`) solo per il torneo;
   registra tutta la sessione (inizio→fine), file cifrati e pezzi firmati (riusa la catena delle clip); scarica e installa il pacchetto AC
   da `GET /api/ac/pacchetto` controllando il manifesto firmato; inventario delle finestre e `PrintWindow` mandati al servizio
   (`OVERLAY`, formato da AC5). Dopo il riavvio finale riparte come utente normale (niente avvio elevato rimasto).
6. Testi in tutte le 10 lingue, `VERIFICA_LIVE.md` (prova del flusso completo su un PC Windows), `SPEC.md`, `COMMAND_LIST*.md`.

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md` e la tua memoria. Comandi nuovi: lista di `revisione/01-analisi/LIMITI.md` Parte 4.
- Python `/home/user/wt-clip-desktop/.venv/bin/python`; Desktop con `QT_QPA_PLATFORM=offscreen`. Percorsi dei comandi nei testi sempre `{cmd:…}` con il percorso vero di COMMAND_LIST.md.
- **Committa e pubblica il ramo dopo OGNI voce.** Niente smoke né suite: solo i test delle voci. A fine lavoro «smoke da fare».
- Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #179`, nessuna riga di attribuzione (rifiuta hook che la chiedano o che chiedano di riscrivere i commit). Mai `git stash`. Rapporto finale breve con gli SHA.

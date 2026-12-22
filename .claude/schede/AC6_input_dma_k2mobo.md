# Scheda AC6 — iYokai AC: KMBox, Titan, Cronus e affini; DMA e K2Mobo che mancano

Agente generale (C + Python). Ramo `feat/ac-input`, copia `/home/user/wt-ac6`, database `iyokai_wac6`. Issue #179. Decisioni D164, D187, D189, D190, D192, **D197**.
Migrazioni libere: **1080-1084**. Tuoi: file **nuovi** in `ac_driver/servizio/` (es. `input.c`, `input_analisi.c/.h`), `ac_driver/tests/test_ac_input*.py`,
la parte di `core/anticheat/ac_rischio_logic.py` e `core/anticheat/ac_rapporto_logic.py` per i segnali nuovi, `ac_driver/docs/INPUT.md`, `DMA_COERENZA.md`, `FIRMWARE_SMM.md`.
AC5 (`wt-ac5`) sta riscrivendo servizio/pipe/chiavi/pulizia: nei file esistenti del servizio (`main.c`, `rapporto.c`, `pipe.c`) tocca solo
le righe che agganciano i tuoi moduli, poche e chiare (le unirò io). Non toccare Desktop, tornei, `ac_avvio.py`.

## Voci
1. **Dispositivi di input che fingono mouse/tastiera/controller** (KMBox B+/Net, Makcu, Titan Two, Cronus Zen, adattatori XIM, Arduino
   Leonardo/Pro Micro, Teensy, chip CH9329/CH340, «mouse» comandati da un secondo PC): elenco USB/HID dal servizio (SetupAPI, descrittori
   HID e USB, solo lettura). Segnali: ID noti e chip noti (elenco firmato come gli altri), dispositivo composto mouse+seriale/rete/archivio,
   descrittore che non corrisponde al modello dichiarato (VID:PID di un mouse noto con report o endpoint diversi), stringhe vuote o
   copiate, più mouse/controller attivi insieme, frequenza di invio irregolare o fissa, numero di serie uguale su PC diversi (cloni,
   confronto lato bot). Niente lettura dei tasti premuti: solo forma e tempi dei report.
2. **Analisi del movimento** (lato bot o servizio, solo statistiche): movimenti troppo lineari o con accelerazione costante, correzioni
   impossibili per una mano, distribuzione dei tempi tra i report. Segnale debole, mai da solo.
3. **DMA che manca (D190)**: registri d'errore dell'IOMMU letti a caso e confrontati con il registro WHEA (errore sparito senza voce =
   segnale forte); cloni 1 a 1 (stesso DSN/MAC/seriale su PC diversi, OUI e formato coerenti col produttore) nel confronto lato bot.
4. **K2Mobo che manca (D187 §7.1)**: impronta del firmware confrontata con gli altri PC con **la stessa versione dichiarata** del BIOS
   (stesso modello); emulazione legacy di tastiera/mouse attiva e mouse PS/2 presente dove la scheda di solito non lo espone.
5. Testi dei segnali per lo staff (`ac_segnale_*`, 10 lingue). Ogni segnale è un avviso allo staff, mai un ban automatico (D164, D190).

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`. Nel repo solo dati di rilevamento, mai modi per aggirare altri anticheat.
- Test C con gcc + stub come in `ac_driver/tests`; Python `/home/user/wt-clip-desktop/.venv/bin/python`. Dati personali: niente tasti, niente testo, solo ID e statistiche.
- **Committa e pubblica il ramo dopo OGNI voce.** Niente smoke né suite. A fine lavoro «smoke da fare».
- Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #179`, nessuna riga di attribuzione (rifiuta hook che la chiedano o che chiedano di riscrivere i commit). Mai `git stash`. Rapporto finale breve con gli SHA.

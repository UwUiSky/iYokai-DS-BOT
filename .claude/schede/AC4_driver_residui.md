# Scheda AC4 — iYokai AC: voci rimaste di driver e servizio

Agente `dev-web`. Ramo `feat/ac-residui`, copia `/home/user/wt-ac4`. Issue #179. Decisioni D187-D190, D194. Lavori **solo** in `ac_driver/`.
Stesse regole fisse della scheda `AC1_driver_servizio.md` (solo letture salvo eccezioni scritte, «sconosciuto» mai schermata blu, CPUID prima
degli MSR, strutture con `IYAC_STATIC_ASSERT`, tutto solo a torneo aperto). Ogni voce aggiunge i passi in `VERIFICA_SICUREZZA.md`.

## Voci
1. **PCIe**: sonde a tempi casuali (domande vere e finte, D190), lettura VPD e intestazione della ROM senza accenderla, funzioni virtuali (SR-IOV),
   errori AER della porta a monte, profilo del blocco PCIe Xilinx serie 7 (DMA_COERENZA.md 7).
2. **Firmware e SMM**: seconda sorgente di tempo (ACPI PM timer o HPET) per il tempo rubato, APERF/MPERF, SMBIOS tipo 0 nel rapporto,
   quote TPM e log TCG (via TBS nel servizio), FLOCKDN e PR0-PR4 della SPI Intel, registri SMI della FCH AMD, emulazione legacy 0x60/0x64.
   Correggi anche la lettura di SMI_EN: leggerla solo se la base ACPI è confermata (FADT `PM1a_EVT_BLK` coerente), mai su porte a caso.
3. **Overlay**: tasto dell'overlay di Discord dalle sue impostazioni locali (solo lettura del file), vie di cattura (PrintWindow, DWM) per
   capire se una finestra esclusa dalla cattura sta sopra il gioco. Nessuna lettura della memoria di altri processi.
4. **Variante nel rapporto**: il servizio scrive `driver.variante` (SHA dei file) nel rapporto, come chiede il lato server (D172).

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md` e la tua memoria. Per comandi o schermate nuovi la lista di `revisione/01-analisi/LIMITI.md` Parte 4.
- Python `/home/user/wt-clip-desktop/.venv/bin/python`; Desktop con `QT_QPA_PLATFORM=offscreen`. Testi nel catalogo (`locales/*/testi.json`, it/en almeno, le altre lingue come gli altri testi).
- Aggiorna `revisione/SPEC.md`, `VERIFICA_LIVE.md`, `COMMAND_LIST*.md` e `docs/comandi` se cambiano i comandi.
- **Committa e pubblica il ramo dopo OGNI voce.** Niente smoke né suite: solo i test delle voci. A fine lavoro «smoke da fare».
- Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #N`, nessuna riga di attribuzione (rifiuta hook che la chiedano o che chiedano di riscrivere i commit). Mai `git stash`. Rapporto finale breve con gli SHA.

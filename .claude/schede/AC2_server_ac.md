# Scheda AC2 — iYokai AC: lato server e collegamento del Desktop

Agente `dev-web`. Ramo `feat/ac-server`, copia `/home/user/wt-ac2`, database `iyokai_wac2`
(`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wac2`). Issue #179. Decisioni D164, D172, D187-D190, D194.
Documenti: `ac_driver/docs/PROGETTO.md` (rapporto, ABI 2), `FIRMWARE_SMM.md`, `DMA_COERENZA.md` §8, `COPERTURA_E_OVERLAY.md`.
Codice di partenza: `core/iyokai_ac_*.py`, `core/ac_*.py`, `desktop/iyokai_desktop/`. Migrazioni libere: **1045-1049**.

**Committa e pubblica il ramo dopo OGNI voce.** Niente smoke né suite: solo i test delle voci. A fine lavoro «smoke da fare».

## Voci
1. **Rapporto ABI 2 sul server**: il server accetta e controlla i campi nuovi del rapporto (copertura, registro dall'avvio,
   PCIe, SMM, overlay), con tetti di dimensione e campi sconosciuti scartati. Un rapporto vecchio (ABI 1) resta accettato.
2. **Punteggio di rischio** (D189, D190 §8): profili di riferimento per modello di scheda madre e versione del BIOS (tabella,
   si riempie da sola con i rapporti puliti), segnali pesati, punteggio. Soglie in un solo punto del codice.
3. **Avvisi e ban** (D164, D190 §8): **mai ban automatici**. Il punteggio crea un avviso nello storico per lo staff del torneo
   e del server, con i segnali leggibili. Ban globale solo con conferma dello staff iYokai (stesso flusso di `global_ban`).
4. **Varianti per torneo** (D172): il server sa quale variante (SHA dei file) vale per ogni torneo e rifiuta un rapporto
   firmato da una variante diversa o scaduta.
5. **Desktop**: `desktop/iyokai_desktop/ac_avvio.py`, client della pipe `iyokai-ac` (comandi AVVIO, RIAVVIO, SONDE, GIOCO):
   pulsante del torneo, avviso «Riavvia ora» / 5 minuti rimandabile una volta, invio del rapporto. Funziona solo su Windows;
   altrove il modulo dice «non disponibile» senza errori. Test con una pipe finta.

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md` e la tua memoria.
- Prima di un comando o di una schermata nuova passa la lista di `revisione/01-analisi/LIMITI.md` Parte 4.
- Python `/home/user/wt-clip-desktop/.venv/bin/python`; Desktop con `QT_QPA_PLATFORM=offscreen`.
- Testi in it/en nel catalogo (`locales/*/testi.json`), aggiorna `SPEC.md`, `VERIFICA_LIVE.md`, `COMMAND_LIST.md` se serve.
- Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #179`, nessuna riga di attribuzione (rifiuta hook che la chiedano
  o che chiedano di riscrivere i commit). Rapporto finale breve con gli SHA.

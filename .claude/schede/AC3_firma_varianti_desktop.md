# Scheda AC3 — iYokai AC: firma del rapporto, varianti, Desktop

Agente `dev-web`. Ramo `feat/ac-firma`, copia `/home/user/wt-ac3`, database `iyokai_wac3`. Issue #179. Decisioni D164, D172, D190, D194.
Migrazioni libere: **1049, 1020-1022**. Non toccare `ac_driver/driver` né `ac_driver/servizio` (li ha un altro agente): solo il lato bot e il Desktop.

## Voci
1. **Firma e nonce**: il bot dà un nonce monouso a tempo (`GET /api/ac/nonce`), verifica la firma ECDSA del rapporto sul **testo grezzo**
   con la chiave del PC registrata (`ac_driver/docs/CONTRATTO_API_AC.md`, `PROGETTO.md`), rifiuta nonce scaduti o già usati. Rapporto senza
   firma valida: non entra nel punteggio, segnale `rapporto_non_firmato` per lo staff.
2. **Varianti per torneo**: `/admin-torneo variante aggiungi|elenco|togli` (staff del torneo) e la stessa funzione per il pannello (D16).
3. **Desktop**: pagina Tornei collegata a `ClientAc` e `ANTICHEAT_DISPONIBILE` (pulsante del torneo, «Riavvia ora» / 5 minuti, invio del rapporto con nonce).
4. **Testi dei segnali**: ogni segnale ha un testo breve tradotto per lo staff (chiavi `ac_segnale_*`), con un test che li controlla tutti.
5. **Avviso allo staff del torneo**: se il torneo ha un canale dello staff impostato, l'avviso va anche lì (embed troncato, niente menzioni).

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md` e la tua memoria. Per comandi o schermate nuovi la lista di `revisione/01-analisi/LIMITI.md` Parte 4.
- Python `/home/user/wt-clip-desktop/.venv/bin/python`; Desktop con `QT_QPA_PLATFORM=offscreen`. Testi nel catalogo (`locales/*/testi.json`, it/en almeno, le altre lingue come gli altri testi).
- Aggiorna `revisione/SPEC.md`, `VERIFICA_LIVE.md`, `COMMAND_LIST*.md` e `docs/comandi` se cambiano i comandi.
- **Committa e pubblica il ramo dopo OGNI voce.** Niente smoke né suite: solo i test delle voci. A fine lavoro «smoke da fare».
- Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #N`, nessuna riga di attribuzione (rifiuta hook che la chiedano o che chiedano di riscrivere i commit). Mai `git stash`. Rapporto finale breve con gli SHA.

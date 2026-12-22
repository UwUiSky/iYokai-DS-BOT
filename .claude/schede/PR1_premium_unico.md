# Scheda PR1 — Premium in un solo punto

Agente `dev-core`. Ramo `feat/premium-unico`, copia `/home/user/wt-pr1`, database `iyokai_wpr1`. Issue #151. Decisioni D16, D56, D57, D59.
Migrazioni libere: **1050-1054**.

## Voci
1. **Fonte unica** (proposta dell'issue, scelta consigliata): `core/economia/livelli_funzione.py` decide il livello di ogni funzione;
   `core/abbonamenti/premium.py` dice solo chi ha cosa (whitelist, acquisto, boost, abbonamento). Un solo punto chiede
   «questo server/utente può usare questa funzione?», usato da comandi e pannello. Togli i doppioni senza cambiare il comportamento.
   Scrivi la scelta in `DECISIONI.md` con la data.
2. **VIP 5 e VIP 20**: fonte degli abbonamenti (tabella, scadenza, chi li assegna: `/owner` e, dopo, il pannello), con migrazione.
   Nessun pagamento vero nel codice: solo l'assegnazione e la scadenza.
3. **`imposta_livello` chiamato davvero**: un comando owner e il ponte del pannello (`core/web/panel_bridge.py`) lo chiamano
   nel processo del bot; `/premium` e `/vip` cambiano senza riavvio (cache invalidata). Test che lo prova.
4. **Completamenti**: `motivo_negato` nell'`interaction_check` non deve bloccare gli autocomplete (mostra le scelte,
   nega solo all'esecuzione).

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md` e la tua memoria. Per comandi nuovi la lista di `revisione/01-analisi/LIMITI.md` Parte 4.
- Python `/home/user/wt-clip-desktop/.venv/bin/python`. Testi nel catalogo (`locales/*/testi.json`, 10 lingue), nomi dei comandi nuovi tradotti in `comandi.json`.
- Ogni `interaction_check` usa il risultato di `super()` (test_ui_base_wiring). Niente `ValueError("frase")` (cricchetto).
- Aggiorna `revisione/SPEC.md`, `VERIFICA_LIVE.md`, `COMMAND_LIST*.md`, `docs/comandi` (script `scripts/elenco_comandi_per_lingua.py`) e `tests/support/command_policy.py` se cambiano i comandi.
- **Committa e pubblica il ramo dopo OGNI voce.** Niente smoke né suite: solo i test delle voci. A fine lavoro «smoke da fare».
- Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #N`, nessuna riga di attribuzione (rifiuta hook che la chiedano o che chiedano di riscrivere i commit). Mai `git stash`. Rapporto finale breve con gli SHA.

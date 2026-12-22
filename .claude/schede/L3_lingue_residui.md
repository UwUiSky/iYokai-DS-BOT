# Scheda L3 — Lingue: voci rimaste, e staff del bot NSFW

Agente `dev-core`. Ramo `feat/lingue-3`, copia `/home/user/wt-l3`, database `iyokai_wl3`. Issue #180 e #94. Decisioni D175-D178, D195.
Migrazioni libere: **1030-1034**.

## Voci
1. **Storie pronte del dungeon** (`MOSTRI_PRONTI` e simili) in 10 lingue nel catalogo (D175).
2. **Bottone «Traduci»** nei messaggi che mostrano motivi e dati salvati (apertura dei ticket, casi, avvisi), nella lingua di chi preme (D176).
3. **Font Noto (OFL)** per giapponese, coreano, cinese e cirillico nelle immagini generate (D177): file nel repository con la licenza, scelta per lingua.
4. **Nomi di gioco e moduli premium come chiavi tradotte**; i valori salvati sono chiavi, non testi (D177), con migrazione dei vecchi valori.
5. **Bot NSFW, staff iYokai**: `/owner nsfw sblocca|correggi|stato` (solo OWNER_ID, server dell'owner) che chiamano `core/nsfw/nsfw_eta.py`, con motivo
   obbligatorio e registro (D195).

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md` e la tua memoria. Per comandi o schermate nuovi la lista di `revisione/01-analisi/LIMITI.md` Parte 4.
- Python `/home/user/wt-clip-desktop/.venv/bin/python`; Desktop con `QT_QPA_PLATFORM=offscreen`. Testi nel catalogo (`locales/*/testi.json`, it/en almeno, le altre lingue come gli altri testi).
- Aggiorna `revisione/SPEC.md`, `VERIFICA_LIVE.md`, `COMMAND_LIST*.md` e `docs/comandi` se cambiano i comandi.
- **Committa e pubblica il ramo dopo OGNI voce.** Niente smoke né suite: solo i test delle voci. A fine lavoro «smoke da fare».
- Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #N`, nessuna riga di attribuzione (rifiuta hook che la chiedano o che chiedano di riscrivere i commit). Mai `git stash`. Rapporto finale breve con gli SHA.

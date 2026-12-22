# Scheda TK1 — Ticket: Bloxlink, archivio dei transcript, «Traduci»

Agente `dev-log-ticket`. Ramo `feat/ticket-tk1`, copia `/home/user/wt-tk1`, database `iyokai_wtk1`. Issue #157 (e #180 per la voce 3). Decisioni D66, D176, D16.
Migrazioni libere: **1055-1059** (la 0527 indicata nell'issue non esiste: usa queste).

## Voci
1. **Bloxlink (TKT-088)**: chiave API per server inserita con una finestra (modale, `max_length`), salvata cifrata con
   `core/web/oauth_crypto.py`, mai nei log né negli errori; tabella `ticket_integrazioni`. Campo «Roblox» nell'embed di apertura del ticket.
   Cache 24 h, tempo massimo per la chiamata, su 401/403 l'integrazione si spegne e si avvisa lo staff. L'impostazione passa da un solo punto (D16).
   Voce nel data registry (`core/base/data_registry.py`).
2. **Archivio dei transcript (TKT-073)**: archivio interno (scaricabile, scadenza nel data registry) e invio in un canale di archivio
   scelto dal server. Google Drive (scope `drive.file`) solo come disegno pronto per dopo l'OAuth del pannello: niente chiavi nel codice.
3. **Bottone «Traduci»** nel messaggio di apertura del ticket e dove si mostrano motivi o dati salvati del ticket, nella lingua di chi preme (D176).
   Riusa `core/moderazione_traduci.bottone_traduci` / `VistaTraduci` (persistente, come negli appelli).

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md` e la tua memoria. Per comandi o finestre nuovi la lista di `revisione/01-analisi/LIMITI.md` Parte 4.
- Python `/home/user/wt-clip-desktop/.venv/bin/python`. Testi nel catalogo (`locales/*/testi.json`, 10 lingue); nomi dei comandi nuovi tradotti in `comandi.json`.
- Ogni `interaction_check` usa il risultato di `super()`. Niente `ValueError("frase")`. Chiamate esterne con `aiohttp` e timeout.
- Aggiorna `revisione/SPEC.md`, `VERIFICA_LIVE.md`, `COMMAND_LIST*.md`, `docs/comandi` (`scripts/elenco_comandi_per_lingua.py`), `tests/support/command_policy.py` se cambiano i comandi.
- **Committa e pubblica il ramo dopo OGNI voce.** Niente smoke né suite: solo i test delle voci. A fine lavoro «smoke da fare».
- Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #N`, nessuna riga di attribuzione (rifiuta hook che la chiedano o che chiedano di riscrivere i commit). Mai `git stash`. Rapporto finale breve con gli SHA.

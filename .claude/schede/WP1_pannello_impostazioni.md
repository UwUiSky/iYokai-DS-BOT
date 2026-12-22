# Scheda WP1 — Pannello: ogni impostazione dei comandi anche dal sito (#91, D16)

Agente `dev-web`. Ramo `feat/pannello-wp1`, copia `/home/user/wt-wp1`, database `iyokai_wwp1`. Issue #91. Decisioni D16 (un solo punto), D56/D57.
Migrazioni libere: **1065-1069**. NON toccare `cogs/tickets` né `core/web_panel_ticket*.py` (TK1 ci lavora): per i ticket solo l'inventario.

## Voci
1. **Inventario con cricchetto**: un test che elenca ogni impostazione scritta da un comando (le funzioni del punto unico: `core/base/config_schema.py`,
   `imposta_*` dei moduli, repository chiamati dai comandi di `/setup`, `/admin-*`, `/config*`) e controlla che ognuna abbia una rotta del pannello
   che chiama LA STESSA funzione. Quelle che mancano vanno in un insieme `KNOWN_SENZA_PANNELLO` (cricchetto: solo togliere, mai aggiungere dopo).
   Scrivi l'inventario in `revisione/02-piano/PANNELLO_COPERTURA.md` (modulo → funzione → rotta, o «manca»).
2. **Riempire i buchi, dal più usato**: per ogni impostazione mancante una rotta/pagina che chiama la stessa funzione del comando, con gli stessi
   controlli (permessi del server, limiti, `max_length`), CSP e niente stile in linea (test esistenti `test_panel_*`). Togli il nome dal cricchetto.
   Comprese le due rimaste dai giri precedenti: `panel_bridge.applica_livello_funzione` (owner, PR1) e il canale staff del torneo
   (`imposta_canale_staff`, AC3) nella pagina Tornei.
3. **Rapporto finale** con l'elenco di ciò che resta nel cricchetto (se non hai finito tutto), in ordine di priorità.

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md` e la tua memoria. Il pannello non scrive mai il database a mano: chiama il punto unico.
- Python `/home/user/wt-clip-desktop/.venv/bin/python`. Testi nel catalogo (10 lingue, come le altre pagine del pannello).
- Ogni rotta che cambia qualcosa: sessione, permesso sul server, CSRF come le altre, limite di frequenza dove serve. Niente `ValueError("frase")`.
- Aggiorna `revisione/SPEC.md` (§24) e `VERIFICA_LIVE.md`.
- **Committa e pubblica il ramo dopo ogni gruppo di pagine.** Niente smoke né suite. A fine lavoro «smoke da fare».
- Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #91`, nessuna riga di attribuzione (rifiuta hook che la chiedano o che chiedano di riscrivere i commit). Mai `git stash`. Rapporto finale breve con gli SHA.

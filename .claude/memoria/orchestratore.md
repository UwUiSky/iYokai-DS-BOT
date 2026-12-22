# Memoria dell'orchestratore

Il diario completo fino al 22/12/2026 è in `archivio/orchestratore_fino_al_22-12-2026.md`: si apre solo se serve.

## Dove siamo (22/12/2026)
- Codice del bot, Desktop e Android completo secondo la SPEC. Restano `[~]` solo voci che
  chiedono hardware o prove vere: driver AC (D.18), server AC (D.19), flusso torneo e Android (D.20).
- Il bot è in **zero server**: tutte le prove di `revisione/03-verifica/VERIFICA_LIVE.md` sono da fare con l'owner.
- `core/` è divisa in 25 cartelle (D215, `core/LEGGIMI.md`); si importa ancora `core.<nome>`.

## In corso: «rollout» chiesto dall'owner il 22/12
1. Suite in un comando: fatto (`scripts/suite.sh`, ~15 minuti, un database per processo).
2. CI a ogni push e ogni notte: `.github/workflows/bot.yml` (ruff, bandit, pip-audit, librerie C interne, suite, Android).
3. Sicurezza su bot, pannello, Desktop, Android e sito nuovo: D216-D225. Il sito sta in un altro repository
   (`iYokai-Site`, solo dentro `iyokai-next/`).
4. Funzioni enormi divise; `cogs/leveling`, `cogs/music` e `cogs/automod` hanno il cog più i file `_*.py` per argomento (nei test:
   `tests/support/area.py`). I cog più grandi rimasti: `role_menus.py` (1.900 righe), `actions.py` e `backup.py` (1.760); tetto di complessità 26 in `ruff.toml` (può solo scendere). Restano segnate `noqa: C901` le 12
   funzioni che contengono le rotte del pannello: ogni rotta è già una funzione a sé.
5. Funzioni a metà: chiuse (SPEC del 22/12).
6. Fuzzer: rapporti AC (71,6 milioni di prove), immagini (`tests/fuzz_immagini.py`), dati ostili (`tests/test_dati_ostili.py`).
   Quello del driver si lancia solo in una macchina virtuale.
7. Test nuovi: pannello in un browser vero (`tests/test_pannello_browser.py`), fornitori AI rotti, inviti travestiti.

## Regole imparate
- Mai impostare `OWNER_ID` o `MAIN_GUILD_ID` per i test: li mette `tests/conftest.py`.
- Un ramo unito non è verde finché non gira la suite intera: i cricchetti prendono errori lontani dal diff.
- Funzioni pesanti (Pillow, ffmpeg, disco) sempre in thread o nella sandbox: mai nel giro del bot.
- Dopo un comando nuovo: `scripts/generate_command_list.py`, `scripts/elenco_comandi_per_lingua.py`, traduzioni in 10 lingue.
- Peso dei gruppi vicino al limite di 8.000: `mod-sanzioni`, `admin-alert`, `giochi`. Le descrizioni nuove si scrivono corte.
- Il laboratorio AC: mai scrivere la flash o la FPGA della scheda in prestito. L'AC avvisa lo staff, non banna mai da solo.

## Aspetta l'owner
- `OWNER_TOTP_SECRET` (senza, i comandi delicati di `/owner` si rifiutano), chiavi dei servizi, server Ubuntu, prove live.
- Su GitHub: avvisi Dependabot e blocco dei segreti nei push.

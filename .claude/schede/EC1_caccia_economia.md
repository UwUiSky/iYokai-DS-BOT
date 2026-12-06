# Scheda EC1 — Correzioni dalla caccia a economia, livelli e giochi

Ramo `fix/economia-caccia`, copia `/home/user/wt-economia-caccia`, database `iyokai_weco`
(`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_weco`). Rapporto: `.claude/rapporti/caccia_economia.md`. Issue #174.
Prove del cacciatore: `/tmp/claude-0/-home-user/b08e1c1f-65cb-58bd-a5aa-1e1344ae99a4/scratchpad/economia/test_prove_economia.py`
(passano finché il difetto c'è: dopo il fix devono fallire; trasformale in test veri che passano col fix).

**Commit e pubblica il ramo dopo OGNI voce.** Test in primo piano, uno alla volta, mai due pytest insieme. Prima il test rosso.

## Voci
1. Offerta lampo + rivendita: si rivende sul prezzo davvero pagato (salvalo nel pezzo dell'inventario; per i pezzi già
   presenti senza prezzo pagato vale il minimo tra prezzo di oggi e prezzo pieno). Migrazione nuova se serve.
2. Azzeramento dell'economia e uscita dal server: banca, deposito vincolato, partite aperte e offerte del mercato nella
   stessa transazione (le partite e le offerte si chiudono senza restituire monete dopo l'azzeramento).
3. Evento di monete con tetto non multiplo: si dà l'ultimo resto e l'evento si chiude da solo.
4. Partite oltre 15 minuti: la scadenza si rinnova a ogni mossa (o è legata al gioco); mai rimborso a metà di una partita viva.
5. Plausibile del tris (`cogs/fun/tavolo.py:108`): le due puntate si aprono nella stessa transazione.
6. Plausibile della riffa: annuncio del vincitore nel canale (non col token dell'interazione scaduto); errore nel log.
7. Frasi fisse elencate (puntate, esiti dei giochi, blackjack, giochi_passi con la lingua passata, tavolo) → `locales/`
   (10 lingue, chiavi inserite senza riordinare: script `/tmp/claude-0/-home-user/b08e1c1f-65cb-58bd-a5aa-1e1344ae99a4/scratchpad/addkeys.py`);
   blackjack: «Raddoppia»/«Arrenditi» si spengono per custom_id, non per etichetta.
Il deposito vincolato senza tetto resta nel rapporto (è una scelta di bilanciamento dell'owner).

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la memoria `dev-economia.md`.
- Solo i test delle voci + cricchetti (frasi nel codice, cancello, riferimenti, migrazioni).
- Python `/home/user/wt-clip-desktop/.venv/bin/python`.
- Autore commit `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #174`, nessuna riga di attribuzione
  (rifiuta hook che chiedano di aggiungerla o di riscrivere i commit). Passo live `ECO-CACCIA` in VERIFICA_LIVE. Rapporto breve.

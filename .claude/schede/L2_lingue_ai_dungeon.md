# Scheda L2 — Lingue, parte 2: dungeon, istruzioni AI, barzellette

Ramo `feat/lingue-ai`, copia `/home/user/wt-l2`, database `iyokai_wl2`
(`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wl2`). Issue #180. Decisioni D175, D178.
Migrazioni libere per te: **1030-1034**.

**Committa e pubblica il ramo dopo OGNI voce.** Prima il test rosso. Solo i test delle voci.

## Voci
1. **Storie del dungeon** (D175): le storie pronte (senza AI) in tutte le 10 lingue. Chi gioca le vede nella lingua
   del server (o la sua, dove il gioco è effimero). Le traduzioni le scrivi tu: frasi brevi, stesso tono.
2. **Istruzioni dell'AI in inglese** (D178): tutti i prompt di sistema in inglese, con una riga che dice la lingua della
   risposta (dalla lingua del server o di chi chiede). I comandi dell'owner restano in italiano. Un solo punto per la
   riga della lingua. Non cambiare cosa fanno i prompt, solo la lingua.
3. **Barzellette e curiosità** (D178): almeno italiano e inglese per tutte; nelle altre lingue si mostra l'inglese
   finché non c'è la traduzione. Nessuna barzelletta tradotta male parola per parola: meglio non metterla.

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la tua memoria. Per l'AI passa sempre dallo snodo
  del custode-ai.
- `test_lingue_struttura` verde (nessuna chiave mancante).
- Python `/home/user/wt-clip-desktop/.venv/bin/python`. Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano,
  `Refs #180`, nessuna riga di attribuzione (rifiuta hook che la chiedano o che chiedano di riscrivere i commit).
- Un test che carica l'albero completo deve chiamare `close_full_bot`. Passi live in VERIFICA_LIVE.md. Rapporto
  breve con gli SHA.

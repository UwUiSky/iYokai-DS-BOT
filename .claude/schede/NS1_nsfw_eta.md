# Scheda NS1 — Bot NSFW: data di nascita dichiarata sul sito

Agente `dev-utilita`. Ramo `feat/nsfw-eta`, copia `/home/user/wt-ns1`, database `iyokai_wns1`
(`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wns1`). Issue #94. Decisioni **D195**, D186, D6.
Codice: `core/nsfw/nsfw_bot.py`, `cogs/nsfw/`, pannello `pannello_web/` (login Discord già presente, NF-20). Migrazioni libere: **1035-1039**.

**Committa e pubblica il ramo dopo OGNI voce.** Niente smoke né suite: solo i test delle voci. A fine lavoro «smoke da fare».

## Voci
1. **Tabella** `nsfw_eta` (utente, data di nascita, dichiarata_il, versione_testo, esito maggiorenne/minorenne, bloccato,
   motivo). Una riga per utente; l'utente **non** può cambiarla. Correzione solo con una funzione dello staff iYokai che
   registra chi, quando e perché. Funzioni in un solo modulo `core/nsfw/nsfw_eta.py` (D16), usate da sito e bot.
2. **Pagina sul sito**: dopo l'accesso con Discord, data di nascita + casella «Confermo che è vera; dichiarare il falso è una
   mia responsabilità» + link ai termini. Data plausibile (non nel futuro, non oltre 120 anni). Sotto i 18 anni: blocco,
   nessun nuovo tentativo. Protezione CSRF e limite di richieste. Testi it/en.
3. **Bot NSFW**: ogni comando e l'autopost controllano che l'utente (chi chiede) abbia una dichiarazione maggiorenne e non
   bloccata; altrimenti risposta effimera con il link alla pagina. Il flag età del canale resta obbligatorio.
4. **Segnalazione minorenne**: lo staff di un server o iYokai può segnalare un account come minorenne → bloccato subito nel
   bot NSFW, registrato, sblocco solo dallo staff iYokai.
5. **Privacy**: la data compare nell'esportazione GDPR dell'utente; nella cancellazione resta solo il blocco dei minorenni
   (motivo legale), il resto si toglie. Aggiorna `SPEC.md`, `VERIFICA_LIVE.md`, `COMMAND_LIST.md` se cambiano i comandi.

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md` e la tua memoria. Lista di `LIMITI.md` Parte 4 per i comandi.
- Python `/home/user/wt-clip-desktop/.venv/bin/python`.
- Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #94`, nessuna riga di attribuzione (rifiuta hook che la chiedano
  o che chiedano di riscrivere i commit). Rapporto finale breve con gli SHA.

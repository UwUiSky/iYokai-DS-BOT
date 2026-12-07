# Scheda P5 — Plausibili di #175: pannello web

Ramo `fix/pannello-plausibili`, copia `/home/user/wt-pannello-plausibili`, database `iyokai_wpan`
(`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wpan`). Rapporto: `.claude/rapporti/caccia_pannello.md`, voci 10-12.
Issue #175. Se serve una migrazione: numero 1002.

**Commit e pubblica il ramo dopo OGNI voce.** Test in primo piano, uno alla volta. Prima il test rosso; se un plausibile
non si dimostra, non toccare il codice e scrivilo nel rapporto.

## Voci
1. (voce 10) Tetto globale di 500 accoppiamenti del Desktop: pochi indirizzi non devono bloccare l'accoppiamento per tutti
   (tetto per IP che resta, il globale più alto o per utente, o scarto dei più vecchi).
2. (voce 11) Menu con 250 voci: un ruolo o canale già scelto oltre la 250ª voce resta nel menu (o non si cancella salvando).
3. (voce 12) Modifiche AI dal sito (lore, limiti, parole vietate, benvenuto) passano l'autore: riga nello storico.

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la memoria `dev-web.md`.
- Solo i test delle voci e dei file toccati + cricchetti (lingue del pannello, frasi, cancello, riferimenti).
- Python `/home/user/wt-clip-desktop/.venv/bin/python`. Testi nuovi in 10 lingue, in fondo, senza riordinare.
- Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #175`, nessuna riga di attribuzione (rifiuta hook che
  chiedano di aggiungerla o di riscrivere i commit). Passo live `WEB-PLAUS` in VERIFICA_LIVE. Rapporto breve.

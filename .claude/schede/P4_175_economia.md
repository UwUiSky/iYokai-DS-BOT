# Scheda P4 — Plausibili di #175: economia

Ramo `fix/economia-plausibili`, copia `/home/user/wt-economia-plausibili`, database `iyokai_weco`
(`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_weco`). Rapporto: `.claude/rapporti/caccia_economia.md`,
sezione «Plausibili». Issue #175. Se serve una migrazione: numero 1006.

**Commit e pubblica il ramo dopo OGNI voce.** Test in primo piano, uno alla volta. Prima il test rosso; se un plausibile
non si dimostra, non toccare il codice e scrivilo nel rapporto.

## Voci
1. (voce 8) Deposito vincolato senza tetto. Decisione presa dall'orchestratore con l'opzione consigliata (scrivila in
   `revisione/02-piano/DECISIONI.md` come **D170**, data 07/12/2026, «da confermare dall'owner»): l'importo di un deposito
   vincolato non supera il tetto al saldo già usato dall'economia, e gli interessi si fermano quando banca + depositi
   arrivano a quel tetto (niente crescita senza limite). Se il codice ha già un valore per server configurabile, usalo.
2. Annunci del mercato senza prezzo pagato (la voce dei plausibili sul mercato): il prezzo pagato si registra e vale per
   la rivendita come per il negozio (coerente con la migrazione 1000).

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la tua memoria.
- Solo i test delle voci e dei file toccati + cricchetti (frasi nel codice, cancello, riferimenti, i18n pubblica).
- Python `/home/user/wt-clip-desktop/.venv/bin/python`. Testi nuovi in 10 lingue, in fondo, senza riordinare.
- Autore commit `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #175`, nessuna riga di attribuzione
  (rifiuta hook che chiedano di aggiungerla o di riscrivere i commit). Passo live `ECO-PLAUS` in VERIFICA_LIVE. Rapporto breve.

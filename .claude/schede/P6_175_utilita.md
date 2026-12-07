# Scheda P6 — Plausibili di #175: utilità ed economia (resti)

Ramo `fix/utilita-plausibili`, copia `/home/user/wt-utilita-plausibili`, database `iyokai_wutp`
(`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wutp`). Rapporti: `.claude/rapporti/caccia_utilita.md` (voce 12).
Issue #175. Se serve una migrazione: numero 1001.

**Commit e pubblica il ramo dopo OGNI voce.** Test in primo piano, uno alla volta. Prima il test rosso.

## Voci
1. (utilità, voce 12) Messaggi programmati dopo l'uscita dell'autore: la serie si ferma come i promemoria (autore non più
   nel server → niente invio, serie chiusa, riga nel log), e il permesso di ping si rilegge all'invio, non alla creazione.
2. (economia, nuovo) `dona_oggetto` verso il fondo del server (e il ritiro dal fondo) perde il prezzo pagato (`pagato_min`,
   migrazione 1000): deve seguire il pezzo come nel regalo e nel mercato (`core/repositories/mercato_repo.py:_rendi_oggetto`).
   Area economia: tocca solo quella funzione e i suoi test.

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la tua memoria.
- Solo i test delle voci e dei file toccati + cricchetti (frasi, cancello, riferimenti, i18n pubblica).
- Python `/home/user/wt-clip-desktop/.venv/bin/python`. Testi nuovi in 10 lingue, in fondo, senza riordinare.
- Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #175`, nessuna riga di attribuzione (rifiuta hook che
  chiedano di aggiungerla o di riscrivere i commit). Passo live `UTI-PLAUS` in VERIFICA_LIVE. Rapporto breve.

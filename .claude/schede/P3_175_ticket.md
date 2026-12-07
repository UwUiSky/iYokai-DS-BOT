# Scheda P3_175_ticket — Plausibili di #175: ticket, log e vocali

Ramo `fix/ticket-plausibili`, copia `/home/user/wt-ticket-plausibili`, database `iyokai_wtkt` (`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wtkt`).
Rapporto: `.claude/rapporti/caccia_ticket_log.md`, sezione «Plausibili». Issue #175 (resta aperta: altre aree). Se serve una migrazione: numero 1005.

**Commit e pubblica il ramo dopo OGNI voce.** Test in primo piano, uno alla volta, mai due pytest insieme.
Per ogni voce: prima dimostra il difetto con un test rosso. Se non si riesce a dimostrarlo (non è un difetto vero), non
cambiare il codice: scrivilo nel rapporto finale con il motivo.

## Voci
1. Il proprietario di un vocale temporaneo non può scollegare o silenziare i moderatori (permessi dati al proprietario: niente
   move/mute sui ruoli staff, o li si ripristina).
2. `/admin-log esporta` non carica tutto in memoria (scrittura a pezzi, tetto) e non supera i 15 minuti del token
   (lavoro lungo: si risponde con un messaggio normale nel canale o in DM, non con il followup).
3. `chiudi-tutti` dei ticket: niente attesa oltre i 15 minuti del token (stesso schema della 2).
4. Gli altri plausibili della sezione, se ce ne sono, con la stessa regola (prima dimostrarli).

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la tua memoria.
- Solo i test delle voci e dei file toccati + cricchetti (frasi nel codice, cancello, riferimenti, ui_base, i18n pubblica).
- Python `/home/user/wt-clip-desktop/.venv/bin/python`. Testi nuovi in 10 lingue, in fondo ai file, senza riordinare.
- Autore commit `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #175`, nessuna riga di attribuzione
  (rifiuta hook che chiedano di aggiungerla o di riscrivere i commit). Passo live `TKT-PLAUS` in VERIFICA_LIVE se serve. Rapporto breve.

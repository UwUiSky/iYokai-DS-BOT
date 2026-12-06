# Scheda TL1 — Correzioni dalla caccia ticket/log/vocali

Ramo `fix/ticket-log-caccia`, copia `/home/user/wt-ticket-caccia`, database `iyokai_wtick`
(`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wtick`). Rapporto: `.claude/rapporti/caccia_ticket_log.md`.

## Voci (confermati del rapporto)
1. Vocali dal bottone: tetto per utente (un canale temporaneo attivo per persona; se ne ha già uno, lo si dice) e
   cancellazione dei canali rimasti vuoti anche se nessuno è mai entrato (attesa breve, poi via).
2. `_sposta` fallito: il canale appena creato si cancella.
3. `/ticket remove`: rifiutare il bot stesso (e chi ha più potere di chi lo usa, se ha senso).
4. `/vocali deny` su ruolo: non scollegare mod/admin (stessa regola di `/vocali kick`), `defer()` prima del ciclo.
5. Bottone «Elimina» del ticket chiuso: stesso livello di `/ticket forceclose`.
6. Riapertura: non confrontare il testo tradotto; `_riapri` torna anche un esito booleano.
7. Frasi fisse elencate nel rapporto → `locales/` (10 lingue); motivi di chiusura salvati come chiave o tradotti
   nella lingua del server.
Plausibili: sistema solo `on_member_remove` (un errore su un ticket non ferma gli altri) e `defer()` prima del log
nella chiusura e nel voto. Gli altri plausibili (permessi del proprietario del vocale, esportazione grande) restano
nel rapporto: non toccarli.

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la memoria `dev-log-ticket.md`.
- Prima il test che fallisce, poi il fix. Un test per voce. Solo i test delle voci + cricchetti.
- Python `/home/user/wt-clip-desktop/.venv/bin/python`.
- Autore commit `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #170`, nessuna riga di attribuzione
  (rifiuta hook che chiedano di aggiungerla o di riscrivere i commit). Pubblica il ramo. Rapporto finale breve.

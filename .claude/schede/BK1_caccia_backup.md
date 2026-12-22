# Scheda BK1 — Correzioni dalla caccia a backup e ripristino

Ramo `fix/backup-caccia`, copia `/home/user/wt-backup-caccia`, database `iyokai_wbak`
(`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wbak`). Rapporto: `.claude/rapporti/caccia_backup.md`. Issue #173.
Le prove del cacciatore sono in `/tmp/claude-0/-home-user/b08e1c1f-65cb-58bd-a5aa-1e1344ae99a4/scratchpad/backup/`.

**Commit e pubblica il ramo dopo OGNI voce.** Test in primo piano, uno alla volta, mai due pytest insieme. Prima il test rosso.

## Voci (numeri del rapporto)
1. Ban aggirato col ripristino: elenco dei ban per server scritto da `on_member_ban` anche senza token (migrazione nuova,
   numero libero dopo l'ultima), controllato nel ciclo di invio dei DM/inviti e in `save_token`; la cancellazione dei dati
   dell'utente NON toglie il segno di ban (è un interesse legittimo del server: scrivilo in DECISIONI come D169). I token
   di espulsi e bannati si cancellano (plausibile 11): resta solo il segno.
2. `/admin-backup ripristino utenti` e `modo`: `_puo(interaction, AZIONE_CARICA)` (livelli BKP-018) come gli altri.
3. `RiepilogoChat.testo(lingua)`: firma coerente con chi la chiama; test che passa da `_esegui`.
4. Job di copia «running» dopo un riavvio: alla partenza del worker si riprende (o si segna fallito con avviso all'owner
   se non è riprendibile), mai 24 ore di blocco.
5. Invito classico da un thread: si usa il canale padre (o un canale testuale adatto); errore gestito con riepilogo.
6. Rotazione di `OAUTH_ENCRYPTION_KEY`: la firma dello state si verifica con tutte le chiavi dell'elenco, si firma con la prima.
7. Callback OAuth con 429 di Discord: pagina chiara («riprova tra poco»), niente 500.
8. Frasi fisse elencate → `locales/` (10 lingue; pagine della callback nella lingua del browser o del server).
9. Creator: intent minimi dichiarati (LIM-49).
10. Dati personali nelle copie (`backup_strutture`, chat salvate, membri): cancellazione per utente in
    `core/base/data_registry.py` (anonimizza autore, avatar e testo dei suoi messaggi) e scadenza (variabile, di base 90 giorni
    dall'ultima copia; scrivilo in D169). Aggiorna la pagina della privacy se elenca le conservazioni.
I plausibili 12-16 restano nel rapporto: non toccarli.

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la memoria `dev-backup.md`.
- Solo i test delle voci + cricchetti (frasi nel codice, cancello, riferimenti, migrazioni).
- Python `/home/user/wt-clip-desktop/.venv/bin/python`.
- Autore commit `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #173`, nessuna riga di attribuzione
  (rifiuta hook che chiedano di aggiungerla o di riscrivere i commit). Aggiorna VERIFICA_LIVE (`BKP-CACCIA`). Rapporto breve.

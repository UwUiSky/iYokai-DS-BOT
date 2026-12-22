# Caccia ai bug: backup, ripristino, OAuth, Creator, Mod, marchio

06/12/2026 · `main` 16587570 · solo lettura. Prove in
`/tmp/claude-0/-home-user/b08e1c1f-65cb-58bd-a5aa-1e1344ae99a4/scratchpad/backup/`
(`test_prova_ban.py`, `test_prova_chat.py`, `test_prova_429.py`), database `iyokai_wbak`.
Lancio: `PYTHONPATH=. pytest -p tests.conftest -c pytest.ini <file>`.

## Confermati

1. **Il ban si aggira con il ripristino** · alta
   `cogs/utility/restore.py:488-492` e `core/repositories/restore_oauth_repo.py:299-306`: il ban si segna solo
   su una riga di token che c'è già. `restore.py:340-370`: chi ha solo il consenso ai DM riceve il link OAuth;
   `restore_oauth_repo.py:133-157` `save_token` lo salva «active».
   Scenario: membro clicca «Sì, avvisami», viene bannato, il ripristino parte entro la settimana dello snapshot
   → riceve il DM, autorizza, entra nel server di backup. Uguale con l'invito classico. Anche la cancellazione dei
   dati dell'utente (`core/base/data_registry.py:1044`) toglie il segno di ban.
   Prova: `test_prova_ban.py` (passa = difetto presente).
   Correzione: tabella dei ban per server (o riga «banned» anche senza token) scritta da `on_member_ban`,
   controllata nel ciclo e in `save_token`; il segno di ban non va via con la cancellazione dei token.

2. **Ripristino utenti senza i livelli BKP-018** · alta
   `cogs/utility/restore.py:220-270` (`utenti`) e `:182-206` (`modo`): nessun `_puo(..., AZIONE_CARICA)`.
   Col livello di default («solo l'owner carica») un admin qualunque del server di backup manda i DM a tutti
   e fa entrare a forza chi ha il token, anche col principale vivo.
   Prova: i test di `tests/test_restore_cog_behavior.py` girano con un utente senza owner né admin.
   Correzione: `_puo(interaction, AZIONE_CARICA)` in testa a `utenti` e `modo`, come `promuovi`.

3. **Ricarica di una chat: il riepilogo è sempre «errore»** · media
   `core/backup/backup_messages_logic.py:256` `RiepilogoChat.testo()` non prende la lingua;
   `cogs/utility/backup.py:452` chiama `testo(lingua)` → TypeError. Il caricamento si chiude «finito»,
   nel canale arriva «❌ Caricamento interrotto da un errore». Prova: `test_prova_chat.py` (fallisce).
   Correzione: `testo(self, lingua="it")` con chiavi i18n; un test che passi da `_esegui`.

4. **Copia del backup interrotta da un riavvio: ferma 24 ore** · media
   `core/backup/backup_queue_worker.py:112` segna «running»; `core/repositories/backup_repo.py:377-390` prende solo
   «pending»; nessuno rimette in coda i «running» all'avvio. Per 24 ore (`expire_stale_jobs`) `/admin-backup
   crea` e `collega` rispondono «già in coda», l'allineamento salta la coppia; poi «timed_out» lascia la coppia
   registrata con un server a metà. Confermato in lettura.
   Correzione: all'avvio `running` → `pending` (o fallito con `rimuovi_coppia`).

5. **Invito classico lanciato da un thread: il ripristino si rompe** · media
   `cogs/utility/restore.py:472-482`: `interaction.channel.create_invite` non esiste su `discord.Thread`
   (verificato) → AttributeError non preso; ciclo fermo, nessun riepilogo.
   Correzione: usare il canale padre o `guild.text_channels`; prendere anche AttributeError.

6. **Rotazione di OAUTH_ENCRYPTION_KEY: tutti i link muoiono** · media
   `core/backup/restore_oauth_logic.py:208` decodifica l'intera stringa «nuova,vecchia»: la firma deriva solo dalla
   prima chiave. I link già mandati (7 giorni) non valgono più e `gia_contattato` blocca un nuovo DM per 7 giorni.
   Prova: script in linea (prima True, dopo la rotazione False).
   Correzione: firmare con la prima chiave, verificare con tutte (come `oauth_crypto._carica_chiavi`).

7. **Callback OAuth: un 429 di Discord dà «500 Internal Server Error»** · bassa
   `core/backup/restore_orchestrator.py:170` solleva `LimiteDiFrequenza`; `core/backup/restore_web_server.py:108` non la
   prende. Prova: `test_prova_429.py`. Correzione: pagina «riprova tra poco» (status 503).

8. **Frasi fisse in italiano** · bassa
   `core/backup/restore_web_server.py:43-47,88,101,123,132,144,161,166,177,183` (pagine della callback);
   `core/backup/backup_orchestrator.py:347-382` (riassunto nel DM all'owner); `core/backup/backup_queue_worker.py:116,121,129,166,
   181,187` (esiti mostrati da `/admin-backup stato`); `core/backup/backup_copia_logic.py:37,41,61,65` (errori
   mostrati con `⚠️`); `core/backup/backup_messages_logic.py:257-265`.

9. **Creator con `Intents.default()`** (LIM-49 ancora aperto) · bassa
   `core/backup/backup_creator_bot.py:250`: riceve i messaggi del mirror e ne tiene 1000 in cache. I worker musicali
   sono già stati sistemati. Correzione: `Intents(guilds=True)`, `max_messages=None`.

10. **Chat salvate e copie con messaggi/membri: niente cancellazione per utente** · media
    `core/base/data_registry.py:1008-1011`: `backup_strutture` senza `colonne_utente` né scadenza. Nome, avatar e
    testo di un utente restano dopo la sua richiesta di cancellazione.
    Correzione: scadenza o pulizia dei campi dell'utente nel JSON; almeno dichiararlo.

## Plausibili

11. Token di espulsi e bannati tenuti per sempre (credenziali vive solo per un segno) · media ·
    `restore_oauth_repo.py:290-306`. Correzione: cancellare i cifrati, tenere lo stato.
12. Mirror: cancellazioni e modifiche nel principale non arrivano al backup (GDPR) · media ·
    `cogs/utility/backup_mirror.py:33`.
13. Snapshot sostituito per intero a ogni giro e a ogni riavvio (`backup_user_snapshot_repo.py:78`,
    `backup_snapshot_worker.py:93`): dopo un nuke con il bot ancora dentro la lista buona va persa · media.
    Correzione: non sostituire se il calo supera una soglia; tenere la precedente.
14. `promuovi` senza controllo che il principale sia perso (`backup.py:645-660`); la coppia storica dà per
    sempre il ripristino al proprietario del backup (`backup_repo.py:218`) · bassa.
15. Auto-join anche di chi è uscito da solo (left_at) nei 7 giorni dello snapshot (`restore.py:321`) · bassa.
16. Blocco per server di destinazione: due destinazioni (coppia storica e attuale) sulla stessa origine
    rinnovano lo stesso refresh token insieme (`restore.py:262`) · bassa.

## Test che non provano il fix
- `tests/test_backup_chat.py`: prova `ricarica_chat`, mai `_esegui` con il suo riepilogo (n. 3).
- `tests/test_restore_cog_behavior.py:359` bannato saltato: solo con riga di token già salvata (n. 1);
  nessun test dei permessi di `utenti`/`modo` (n. 2).

## Controllato e a posto
AES-GCM con dato associato e id chiave; token con `repr=False`; access log redatto; state firmato, scadenza,
nonce in DB con ripresa a 5 minuti; SEC-19 (account diverso rifiutato); `collega_atomico` con lock e codice
personale; codici modello `token_urlsafe(9)`; pannello web con `guild_id` in ogni query; download solo da CDN
Discord senza redirect; import senza membri; menzioni spente nei webhook; marchio: token cifrato legato al
server, solo l'owner collega, interazioni fuori server ignorate.

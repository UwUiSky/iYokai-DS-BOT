# Caccia ai bug: ticket, ModMail, log, vocali temporanei, router

06/12/2026 · `main` 31ef128d · solo lettura. Prove in
`/tmp/claude-0/-home-user/b08e1c1f-65cb-58bd-a5aa-1e1344ae99a4/scratchpad/caccia/` (`prova_vocali.py`, `prova_ticket.py`).

## Confermati

1. **alta** · `cogs/voice_temp/voice_temp.py:361-392` (`create_voice`, bottone manuale) · non c'è un tetto per utente e
   il canale non viene mai eliminato se nessuno ci entra. Scenario: un membro clicca 50 volte → 50 vocali vuoti, la
   categoria è piena (cap o limite di 50), nessuno può più creare vocali. Restano fino al riavvio del bot (la pulizia
   gira solo in `on_ready`). Prova: 5 clic dello stesso utente → 5 canali, 0 eliminati.
   Correzione: un canale per proprietario (con `voice_temp_repo.canali_di`, sotto `_blocchi_numero`); se ne ha già uno,
   si risponde col link. In più un lavoro nello scheduler che elimina il canale se è ancora vuoto dopo 2-5 minuti.
2. **media** · `voice_temp.py:1383-1387` (`_sposta`), chiamato a 1423 e 1436 · se lo spostamento fallisce (l'utente
   esce dal generatore prima del `move_to`, 40032) il canale appena creato resta vuoto per sempre. Il messaggio di log
   dice «creato ma impossibile spostare», ma nessuno lo elimina. Prova: `move_to` → HTTPException, canale non
   cancellato. Correzione: se `_sposta` fallisce e il canale è vuoto, `delete()` + `unregister_channel`.
3. **media** · `cogs/tickets/tickets.py:3266-3296` (`/ticket remove member:`) · si può scegliere il bot stesso:
   `set_permissions(guild.me, overwrite=None)` toglie l'unica sovrascrittura che dava la vista al bot (@everyone ha
   `view_channel=False`). Senza Amministratore il bot non legge più il canale: transcript vuoto o fallito, eliminazione
   403 (solo un log), il canale resta. Il ramo dei ruoli protegge già i ruoli del bot, quello dei membri no. Prova:
   `set_permissions(me, overwrite=None)` chiamato. Correzione: rifiutare `member == guild.me` (e chi ha aperto il ticket,
   se non lo si vuole).
4. **media** · `cogs/voice_temp/voice_temp.py:1110-1123` (`/vocali deny` con un ruolo) · `_ruolo_vietabile` guarda solo i
   permessi del ruolo; poi tutti i membri del ruolo presenti vengono scollegati, anche moderatori e admin che hanno quel
   ruolo. `/vocali kick` sullo stesso moderatore è rifiutato da `_puo_espellere`. Prova: un non-staff vieta «Membri»
   e il moderatore viene scollegato. Correzione: nel ciclo saltare chi non passa `_puo_espellere`. Mettere anche un
   `defer()` prima del ciclo: un `move_to` per ogni membro può superare i 3 secondi.
5. **media** · `cogs/tickets/tickets.py:1874` (bottone «Elimina» del ticket chiuso) · basta essere staff: un addetto
   elimina il canale, mentre `/ticket forceclose` sullo stesso ticket chiuso chiede l'admin dei ticket (TKT-045, riga
   4393). Prova: addetto non admin → il bottone arriva all'eliminazione, forceclose rifiutato. Correzione: per
   `azione == "e"` usare `_is_ticket_admin`.
6. **bassa** · `cogs/tickets/tickets.py:4251` · `if esito == "Ticket riaperto."` confronta il testo tradotto: in
   inglese (e nelle altre lingue: `locales/*/testi.json:5516`) i bottoni Riapri/Transcript/Elimina restano sul
   messaggio dopo la riapertura. Correzione: `_riapri` restituisca anche un esito booleano.
7. **bassa** · frasi fisse in italiano mostrate agli utenti:
   `tickets.py:3371` «Ticket passato a …»; `cogs/logging/basic_logs.py:511,514` «*(nessuno)*»;
   `cogs/logging/logs_query.py:78,80` «da», «(caso #»; `:259` «Storico eventi —»; `:301,304` «Export completo…»;
   `core/base/ui_base.py:26` `_MESSAGGIO_ERRORE` (errore di ogni bottone dei ticket, `tickets.py` on_error);
   motivi salvati e poi mostrati (transcript, DM, log): `tickets.py:1939, 3964, 4067, 4101`.
   Correzione: chiavi in `locales/` e `testo_per`/`testo_guild`; per i motivi salvare la chiave, tradurre in uscita.

## Plausibili

8. **media** · `voice_temp.py:107` `OWNER_PERMISSIONS` · il proprietario riceve `manage_channels`, `move_members` e
   `mute_members` sul canale: dal client Discord scollega o silenzia admin e mod (aggira `_puo_espellere`) e rinomina o
   cambia il limite anche se VOC-017 glielo vieta. Correzione: togliere `move_members`/`mute_members` (o dichiararlo in
   SPEC); per VOC-017 togliere `manage_channels` quando ci sono azioni vietate.
9. **media** · `cogs/logging/logs_query.py:280` `/admin-log esporta` · `export_events` carica tutto l'event_log del
   server (180 giorni, anche messaggi e voce) in memoria, `json.dumps` nel ciclo principale, poi N file da 8 MiB in
   follow-up: con molti eventi blocca il bot e può superare i 15 minuti del token. Correzione: lettura a pagine
   (cursore), `asyncio.to_thread` per il JSON, tetto di file (o un solo ZIP).
10. **bassa** · `tickets.py:4341-4365` `esegui_close` (e `BottoneVoto.callback` a 1444) · prima della risposta fanno
    `registra_azione`, che manda un messaggio nel canale dei log: sotto rate limit la risposta può superare i 3 secondi.
    Correzione: `defer()` all'inizio, oppure log dopo la risposta.
11. **bassa** · `tickets.py:4038-4078` `/admin-ticket chiudi-tutti` · 25 transcript completi in fila sotto un solo
    token di follow-up: con ticket lunghi si superano i 15 minuti e l'esito finale si perde. Correzione: transcript in
    un task a parte, oppure un messaggio normale nel canale per l'esito.
12. **bassa** · `tickets.py:4088-4103` `on_member_remove` · un'eccezione di `_chiudi_da_sistema` (scheduler giù)
    interrompe il ciclo: gli altri ticket dello stesso utente restano aperti. Correzione: try/except per ticket.

## Controllato e a posto

- Doppio ticket: `ticket_repo.create_ticket` con `pg_advisory_xact_lock` per utente e per pannello; il canale doppio si
  elimina. ModMail: indice unico, serratura FIFO per utente e canale doppio eliminato.
- Numero dei vocali: `_blocchi_numero` per server. Presa della scorta e `claim`/`transfer` atomici
  (`cambia_proprietario` condizionato).
- Permessi: claim/rilascia/passa/add/note/riapri chiedono lo staff; «Gestisci» chiede l'admin; ModMail `rispondi`,
  `dm-chiudi` e «inoltra tutto» ricontrollano lo staff; il pannello controlla `guild_id`.
- Segreti: token dei webhook dei log cifrato (`log_webhook_repo`); nessun token o URL nei `logger`.
- Limiti: embed dei log tagliati (`tronca`, controllo a 5900), campi allegati ≤ 1024, transcript divisi in file
  ≤ 8 MiB, nomi dei canali ≤ 100, motivi `[:512]`.
- Cache: `_attivita_scritta`/`_chi_scrive` con tetto, `LimitatoreDM` con tetto, `_post_noti` è una BoundedCache.
- Canali spariti: NotFound gestito nell'eliminazione, nel ModMail (`_canale_sparito`) e nel router (avviso all'owner).

## Test che non provano il fix

Nessun test copre: tetto per utente del bottone manuale, canale orfano dopo `move_to` fallito, `/ticket remove` sul bot,
`deny` di un ruolo con dentro dei mod, livello admin sul bottone «Elimina», riapertura in inglese.

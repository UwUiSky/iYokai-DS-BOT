# VERIFICA_LIVE.md — Test da fare con il bot vero

> **Nota del 04/10/2026.** Questo file ora si trova in
> `revisione/03-verifica/`. In fondo ci sono le prove dei fix della
> fase R1-bis. Le prove che riguardano il vecchio backup con il bot
> Creator sono segnate "non eseguibile": si rifanno alla fine della
> fase F3 (vedi `../archivio/PRIORITA.md`).

Qui finiscono i fix che i test automatici non possono certificare
(servono Discord, il database reale o Lavalink). Li esegue l'owner sul
suo PC con il `.env` locale, seguendo `CLAUDE_MANDATORY_TEST_RULES.md`.

**Mai** scrivere qui token, password, `DATABASE_URL` o log che li
contengono.

## Preparazione (una volta)

- Server Discord di test con il bot invitato e con ruoli sopra e sotto
  quello del bot.
- Un secondo account Discord **senza** permessi, per le prove negative.
- `.env` locale compilato da `.env.example`, con `DATABASE_URL` di Aiven
  (`sslmode=require`).
- Per la musica: Lavalink in locale (`deploy/lavalink/`, quando esiste).

## Voci da verificare

Formato: `- [ ] CODICE (#issue) — commit SHA — passi — risultato atteso`.
Quando l'owner ha provato: `[x]` con data ed esito, poi l'issue si può
chiudere.

- [ ] SEC-4/SEC-17 (#10, #14, #29, #32) — commit 599a2d4 — passi:
  1. Crea un ruolo con permesso `Amministratore` e prova a impostarlo
     con `/level-roles add`, `/shop add-item`, `/rolemenu add-option`,
     `/verify setup`, `/voicetemp-platform-setup`: ognuno deve
     rifiutare con un messaggio che nomina il permesso pericoloso.
  2. Configura un ruolo-premio "innocuo" (nessun permesso pericoloso,
     sotto il ruolo del bot) con `/level-roles add`, poi sali di
     livello nel server di test: il ruolo deve arrivare da solo.
  3. Dopo il punto 2, aggiungi `Amministratore` al ruolo-premio già
     configurato (dal pannello ruoli di Discord) e sali di un altro
     livello: stavolta il ruolo NON deve essere assegnato (ricontrollo
     al momento dell'assegnazione, non solo alla configurazione).
  4. Stesso schema del punto 3 per `/verify` (verifica un secondo
     account dopo aver reso pericoloso il ruolo verificato) e per un
     role menu in modalità bottone/select/reazione (clicca dopo aver
     reso pericoloso il ruolo dell'opzione).
  Risultato atteso: nei punti 1 e 3-4 nessun ruolo pericoloso viene
  mai assegnato; nel punto 2 il ruolo innocuo arriva normalmente.
- [ ] SEC-3, BUG-21, SEC-19 (#8) — commit 4d5e4a4, poi 8590e89 — passi:
  con OAUTH2_CLIENT_ID/SECRET/REDIRECT_URI e OAUTH_ENCRYPTION_KEY veri,
  un server "main" e uno "backup" collegati, e uno snapshot con almeno
  due utenti senza token salvato (A e B):
  1. `/restore-users` nel server di backup, verso l'ID del main: A e B
     ricevono un DM con il link. Il testo dice che il link è personale
     e vale **7 giorni**.
  2. A clicca il suo link e autorizza: entra nel server di backup e
     riceve il ruolo verificato, se configurato.
  3. A riclicca lo stesso link: errore "link non valido, scaduto o già
     usato", nessuna azione ripetuta.
  4. B apre il link **di A** (copiato a mano): deve essere rifiutato,
     perché il link è legato al destinatario.
  5. Clicca un link dopo più di 10 minuti (ma entro 7 giorni): deve
     funzionare ancora.
  6. Con un utente segnato "bannato, in blacklist" nel restore: anche
     con un link valido non entra e resta in blacklist.
  Risultato atteso: un link vale una volta, solo per il suo
  destinatario, per 7 giorni. Un errore temporaneo di Discord non
  brucia il link (si può riprovare).
  **Nota:** finché non c'è il backup nuovo (D8, fase F3) non esiste una
  coppia di server su cui lanciare `/restore-users`: questa prova si fa
  alla fine di F3.
- [ ] SEC-5 (#7) — commit bde6f00 — passi:
  1. Con un account admin (ma non owner del bot) su un server
     qualsiasi, prova `/nonstop-main add-track`, `add-local`,
     `remove-track`, `list-tracks`, `start`, `stop`: ognuno deve
     rifiutare con "riservato al proprietario del bot" senza
     eseguire nulla.
  2. Con l'account owner, verifica che tutti e 6 i sottocomandi
     funzionino normalmente (nessuna regressione).
  3. Con l'account owner, prova `/nonstop-main add-local` con un nome
     file tipo `../../.env` o `..\..\.env`: deve rifiutare con "Nome
     file non valido" e non deve leggere/aggiungere nulla fuori dalla
     cartella configurata.
  Risultato atteso: la playlist condivisa resta modificabile solo dal
  proprietario del bot, su qualunque server; il path traversal in
  add-local è bloccato anche con un vero filesystem (non solo con
  `pathlib` simulato nei test).
- [ ] SEC-8b (#11) — commit e24059f — passi:
  1. Con un secondo account che ha "Gestisci messaggi" (o un ruolo
     sopra quello del bot), scrivi nel canale trappola: non deve
     scattare nessun ban, nessun DM, nessuna riga in #spam-log.
  2. Configura un ruolo con `/spamtrap-setup staff_role_add:@ruolo`,
     assegnalo a un account senza altri permessi speciali, fallo
     scrivere nella trappola: stesso risultato del punto 1.
  3. Con un account senza permessi/ruoli esentati, scrivi nella
     trappola: il ban scatta come prima (nessuna regressione).
  4. Apri un thread di appello (o riusa uno esistente) e prova a
     cliccare Unban/Reject/Reply con un account SENZA "Bannare i
     membri": deve arrivare il rifiuto effimero, nessuna azione
     eseguita. Con un account che ha il permesso, i bottoni
     funzionano come prima.
  Risultato atteso: lo staff non viene mai bannato dalla propria
  trappola, e solo chi può bannare può decidere l'esito di un appeal.
- [ ] SEC-10 (#20) — commit 9d52a82 — passi:
  1. Metti un account di prova in blacklist globale con
     `/owner blacklist-user add`. Con quell'account, prova ad
     aprire un ticket, cliccare "Verificati", cliccare un bottone di
     un role menu, e cliccare "Partecipa" a un giveaway: ognuno deve
     rifiutare (per i bottoni, con un messaggio effimero "Sei stato
     bloccato dall'uso di questo bot."; per i menu/modali la stessa
     risposta), nessuna azione eseguita.
  2. Con lo stesso account in blacklist, reagisci con l'emoji giusta
     a un pannello di verifica in modalità reaction e a un role menu
     in modalità reaction: nessun ruolo assegnato, nessuna verifica
     completata (nessuna risposta visibile, è un secondo livello di
     difesa silenzioso).
  3. Con lo stesso account, scrivi qualche messaggio in un canale con
     la leveling attiva e resta in vocale per un paio di minuti:
     `/rank` deve mostrare XP e coin invariati.
  4. Rimuovi l'account dalla blacklist e ripeti i punti 1-3: tutto
     deve tornare a funzionare normalmente (nessuna regressione).
  Risultato atteso: un utente in blacklist globale non ottiene più
  nulla dal bot — né tramite interazioni (bottoni/menu/modali) né
  tramite i listener che assegnano XP, ruoli o verifica fuori da
  un'interazione.
- [ ] SEC-11 — commit ac11f7a — passi:
  1. Genera un PNG con dimensioni enormi ma tinta unita (es. con
     Pillow: `Image.new("RGB", (10000, 10000), (10, 20, 30)).save
     ("bomba.png")` — pochi KB su disco) e allegalo a `/immagini grayscale`
     (o invert/blur/pixelate/meme): deve rispondere che non è stato
     possibile elaborare l'immagine, senza errori e senza un picco di
     RAM del processo visibile (`htop`/`docker stats` durante la
     prova).
  2. Stesso file allegato a un messaggio nel canale trappola
     anti-spam (o come avatar di un account di prova che ci scrive):
     il transcript generato deve saltare la thumbnail di quell'
     allegato senza fallire l'intero report.
  3. Con un'immagine normale (una foto qualsiasi), verifica che tutti
     i comandi `/fun` di manipolazione immagine e il transcript della
     trappola continuino a funzionare come prima (nessuna
     regressione).
  Risultato atteso: un'immagine "bomba" non fa mai allocare al
  processo la RAM per i suoi pixel decompressi — solo i test
  automatici possono simulare le dimensioni dichiarate, non l'effetto
  reale su un processo Discord con limiti di memoria veri (Oracle
  Free Tier).
- [ ] SEC-12 — commit 647b680 — passi:
  1. Con un account bannato dallo spam-trap in un server di prova,
     manda un DM al bot: deve aprire il thread di appello nel canale
     di log come prima (nessuna regressione).
  2. Subito dopo, manda un secondo DM entro 30 secondi: non deve
     succedere nulla (né un nuovo thread né una risposta) — il
     limite di elaborazione lo ignora silenziosamente.
  3. Aspetta più di 30 secondi e manda un altro DM: deve tornare a
     funzionare (rifiutato dal cooldown di 24h sull'appello vero e
     proprio, che è un limite diverso e resta invariato).
  4. Con un account bannato con un `/ban` normale (non dallo
     spam-trap) in un server di prova, manda un DM al bot: non si apre
     un thread dello spam-trap. Se il server ha gli appelli accesi
     (`/mod-ban appelli canale`) il bot risponde con il bottone «Fai
     appello» (NF-30, giro r7); senza, non succede nulla.
  Risultato atteso: il flusso di appello funziona come prima per chi
  è davvero bannato dalla trappola, ma un DM ripetuto o un ban non
  legato alla trappola non fanno più lavoro — solo la prova su
  Discord vero conferma i tempi reali del cooldown.
- [ ] SEC-13 — commit 8a96320 — passi:
  1. Con `.env` senza `ENABLE_EVAL` (vuoto) e `ENVIRONMENT=production`,
     avvia il bot ed esegui `/owner eval 1+1` (o `/owner shell`,
     `/owner cog-load`) da owner: deve rispondere subito con "Questo
     comando è disattivato su questa istanza (ENABLE_EVAL=false)...",
     effimero, senza eseguire nulla.
  2. Con `.env` con `ENABLE_EVAL=true` (o `ENVIRONMENT` diverso da
     production e `ENABLE_EVAL` vuoto), stesso comando: deve mostrare
     la view di conferma come prima.
  3. Conferma un `/owner eval` che richiede più di 3 secondi (es.
     `import time; time.sleep(4)`): non deve comparire l'errore
     "This interaction failed" — la risposta finale deve arrivare
     comunque, modificando il messaggio di conferma.
  4. Esegui `/owner shell` con un comando che non termina mai (es.
     `sleep 999`) e aspetta il timeout: verifica con `ps`/`htop` sulla
     macchina che il processo `sleep` non resti vivo dopo che il bot
     ha risposto col messaggio di timeout.
  5. Controlla nel database (tabella `eval_shell_log`) che per il
     comando del punto 4 esista comunque una riga (con `success` a
     `NULL` se non hai ancora aspettato `mark_result`, altrimenti
     `false`) — prova che il tentativo è stato registrato subito,
     prima dell'esecuzione.
  Risultato atteso: `ENABLE_EVAL` blocca davvero i tre comandi quando
  spento; la conferma non scade più su esecuzioni lunghe; un comando
  shell appeso non lascia processi orfani — solo la prova su Discord
  vero e sulla macchina reale conferma questi tre punti.
- [ ] SEC-14 — commit 0e9eb3b — passi:
  1. Avvia il bot con `.env` di default (`WEB_BIND_HOST=127.0.0.1`,
     nessun webhook custom ancora creato): con `netstat -tlnp` (o
     `ss -tlnp`) sulla macchina, verifica che NON ci sia nulla in
     ascolto sulla porta `ALERTS_WEBHOOK_PORT` (8421) — il server
     webhook non deve partire senza webhook configurati.
  2. Con le credenziali OAuth2 configurate (`OAUTH2_CLIENT_ID/SECRET/
     REDIRECT_URI`, `OAUTH_ENCRYPTION_KEY`), verifica invece che la
     porta `RESTORE_WEB_PORT` (8420) sia in ascolto solo su
     `127.0.0.1` (`curl http://127.0.0.1:8420/oauth/callback` risponde,
     `curl http://<ip-esterno-della-macchina>:8420/oauth/callback` no).
  3. Con `OAUTH_ENCRYPTION_KEY` vuota, riavvia il bot e controlla i
     log all'avvio: deve comparire un WARNING (non un INFO) che dice
     che il server callback restore è disattivato.
  4. Su un server di prova, esegui `/alerts webhook-create`: la
     risposta deve avvisare che il server webhook non è ancora attivo
     e serve un riavvio (è il primo webhook dell'istanza). Riavvia il
     bot e verifica con `netstat`/`curl` che la porta 8421 sia ora in
     ascolto e che una POST a `/webhook/<token>` pubblichi nel canale
     come previsto.
  5. Manda più di 10 richieste POST allo stesso `/webhook/<token>` in
     meno di un minuto (es. con un piccolo script o `for i in
     {1..12}; do curl -s -o /dev/null -w "%{http_code}\n" -X POST
     -H "Content-Type: application/json" -d '{"message":"test"}'
     http://127.0.0.1:8421/webhook/<token>; done`): le prime 10
     devono rispondere 200, le successive 429, senza pubblicare altri
     messaggi nel canale.
  Risultato atteso: nessuna delle due porte resta esposta su tutte le
  interfacce di rete per default; il server webhook non occupa una
  porta finché nessuno lo usa; un token non può inondare il canale di
  destinazione oltre il limite — solo la prova su una macchina reale
  (con `netstat`/`curl` veri) conferma che i server ascoltano dove e
  quando devono.
- [ ] SEC-15 — commit bf2a772 — passi:
  1. Sulla macchina reale (non nel sandbox di sviluppo), in un
     ambiente virtuale pulito: `pip install -r requirements.lock` e
     verifica che finisca senza errori di conflitto tra pacchetti.
  2. Avvia il bot (`python main.py`) e verifica che parta come prima
     (nessuna regressione da `structlog` rimosso o da `aiohttp`
     aggiornato — i due server web di SEC-14, il feed watcher e i
     comandi che usano aiohttp sotto banco devono continuare a
     funzionare).
  Risultato atteso: l'installazione da `requirements.lock` è
  riproducibile sulla macchina reale (non solo nel sandbox dove è
  stato generato) e il bot si avvia e funziona come prima.
- [ ] #41 — commit 576f155 — passi:
  1. Con `.env` con `ENVIRONMENT=production` e
     `PREMIUM_ALPHA_UNLOCK_ALL` vuoto, avvia il bot: nei log non deve
     comparire il WARNING di PREMIUM_ALPHA_UNLOCK_ALL (è spento di
     default). Verifica anche a comando (es. `/premium status` su un
     server senza whitelist/boost) che le feature premium NON siano
     sbloccate.
  2. Con `.env` con `ENVIRONMENT=production` e
     `PREMIUM_ALPHA_UNLOCK_ALL=true` (forzato esplicitamente), avvia
     il bot: nei log deve comparire il WARNING che lo segnala.
  Risultato atteso: in produzione le feature premium non sono più
  sbloccate per tutti "per dimenticanza" — solo la prova su Discord
  vero con un server senza whitelist/boost conferma che il
  comportamento a comando corrisponde al valore di configurazione.
- [ ] DB-1/#25 — commit 659d9fa — passi:
  1. Su un database che rappresenta la produzione (dump reale o
     un'istanza avviata almeno una volta con lo schema vecchio, PRIMA
     di questo commit): avvia il bot con il codice di questo commit e
     controlla i log all'avvio — deve applicare `schema_migrations`
     (nuova tabella) e poi `core/migrations/0001_db2_indici.sql` senza
     errori. Verifica con `psql`: `SELECT * FROM schema_migrations;`
     deve contenere la riga `version = 1`.
  2. Con `psql` sullo stesso database, verifica che gli indici vecchi
     siano spariti e i nuovi presenti:
     `SELECT indexname FROM pg_indexes WHERE tablename IN ('event_log',
     'clans', 'leveling_totals');` — non deve comparire
     `idx_event_log_guild_role` né `idx_event_log_guild_case`; devono
     comparire `idx_clans_unofficialized_deadline` e
     `idx_leveling_totals_weekly_decay_due`.
  3. Riavvia il bot una seconda volta sullo stesso database (migrazione
     già applicata): nei log NON deve comparire nessun errore "relation
     already exists" o simile — la migrazione deve risultare già fatta
     e essere saltata in silenzio.
  4. Con `EXPLAIN ANALYZE` sulla query reale usata da
     `core/guild_clan_expiry_worker.py` (`SELECT ... FROM clans WHERE
     officialized = false AND officialize_deadline <= now()`) e da
     `core/weekly_personal_decay_worker.py` (`SELECT ... FROM
     leveling_totals WHERE coins_total > 1 AND
     last_weekly_decay_period IS DISTINCT FROM $1`) sul database di
     produzione (con dati veri, non vuoto): verifica che il piano usi i
     due nuovi indici parziali (`Index Scan` su
     `idx_clans_unofficialized_deadline`/
     `idx_leveling_totals_weekly_decay_due`) invece di un `Seq Scan`
     sull'intera tabella.
  5. Se possibile, avvia il bot su due processi/macchine
     contemporaneamente puntati allo stesso database (simulando un
     doppio avvio accidentale): nei log di uno dei due deve comparire
     un'attesa sul lock (o comunque nessun errore di doppia
     applicazione), e `schema_migrations` deve avere una sola riga per
     `version = 1` alla fine, non due tentativi falliti a metà.
  Risultato atteso: la migrazione numerata si applica una volta sola
  su un database vero, è sicura da rieseguire ad ogni riavvio, non
  lascia schema a metà in caso di errore, e i due nuovi indici sono
  davvero usati dalle query orarie che dovevano velocizzare — solo la
  prova su un database con dati reali (via `EXPLAIN ANALYZE`) conferma
  che l'indice viene scelto dal query planner, non solo che esiste.
- [ ] BUG-1/#2/#42 — commit 6c724d3 — passi:
  1. Su un server Discord di prova, apri un ticket e usa `/ticket
     close`: deve rispondere subito "Ticket chiuso. Questo canale
     verrà eliminato tra 10 secondi." senza errori (prima: crash
     immediato con TypeError, visibile nei log come interazione
     fallita).
  2. Aspetta i 10 secondi reali e controlla che il canale sparisca
     davvero da Discord (prima restava lì per sempre, anche col
     ticket già "closed" nel database).
  3. Ripeti con `/ticket forceclose` (che non ha mai avuto questo bug,
     nessun ritardo): verifica che il canale sparisca subito, senza
     regressioni.
  4. (Sostituito dalla voce BUG-30 più sotto: l'eliminazione ora
     passa dallo scheduler e sopravvive a un riavvio.)
  Risultato atteso: `/ticket close` non va più in crash e il canale
  viene davvero eliminato dopo 10 secondi — solo la prova su Discord
  vero conferma che l'eliminazione arriva a buon fine (i test usano un
  `fake_text_channel()`, non un canale Discord reale).
- [ ] BUG-2/#4/#38/#43/#49 — commit c9534fb — passi:
  1. Su un server di prova esegui `/setup` senza categoria: deve mostrare l'elenco di sola lettura con lo stato di tutti i moduli.
  2. Esegui `/setup categoria:Utility`, cambia la selezione e premi Salva: lo stato deve cambiare davvero (controlla con `/setup` senza categoria).
  3. Ripeti per ogni categoria: nessun errore e nessuna categoria troncata.
  Risultato atteso: nessun "interazione fallita" e nessun rifiuto; solo Discord vero lo conferma.
- [ ] BUG-6 — commit 071504a — passi:
  1. Su un server di prova: `/setup` attiva un modulo, poi `/config reset`, poi `/config history` e `/config rollback` sulla voce del reset: moduli, impostazioni e lingua devono tornare come prima.
  2. Cambia la lingua con `/config language`, poi rollback di quella voce: `/config language` deve mostrare di nuovo la lingua precedente.
  3. Imposta per la prima volta `/ticket-support-role add`, poi rollback: `/ticket-support-role list` deve funzionare senza errori (niente null).
  Risultato atteso: ogni "✅ Rollback eseguito" corrisponde a un ripristino reale.
- [ ] /config import (validazione) — commit 80322ff — passi:
  1. Esporta con `/config export`, importa lo stesso file: deve riuscire.
  2. Modifica il file a mano (es. `"tickets": "si"` o `"language": "xx"`) e importalo: deve rispondere con un ❌ chiaro e non cambiare nulla (controlla con `/config export`).
  Risultato atteso: nessun dato sbagliato viene scritto.
- [ ] BUG-7/#12/#28 — commit 8a218d1 — passi:
  1. Metti un token musicale sbagliato in `.env` (es. `MUSIC_TOKEN_3`) e avvia il bot: nei log deve comparire un ERROR per 'Music worker 3', il bot principale e gli altri devono restare online e l'owner deve ricevere un DM.
  2. Con tutti i token giusti, ferma il bot con Ctrl+C (o `kill -TERM`): nei log deve comparire "Arresto richiesto", poi "Database disconnesso. Arresto completato." senza warning di sessioni aiohttp non chiuse.
  3. Metti un token sbagliato per il bot principale: il processo deve uscire con errore (codice diverso da 0).
  Risultato atteso: un bot secondario non ne spegne altri; lo spegnimento è pulito. Solo l'avvio con i token veri lo conferma.
- [ ] BUG-8/#13 — commit 9683b36 — passi:
  1. Al primo avvio con il codice nuovo controlla nei log che la migrazione `0002_scheduled_actions_failed` si applichi senza errori (`SELECT * FROM schema_migrations;`).
  2. Sul database di produzione: `SELECT id, action_type, failed_reason FROM scheduled_actions WHERE failed_reason IS NOT NULL;` — eventuali righe sono azioni di tipo non più registrato, da esaminare.
  3. Crea un promemoria con `/remind` a 1 minuto e verifica che arrivi (lo scheduler gira ancora dopo il nuovo codice).
  Risultato atteso: lo scheduler continua a girare e non rilegge azioni orfane ad ogni giro.
- [ ] BUG-9 — commit 376ff6b — passi:
  1. Avvia il bot, fai partire `/play` in un canale vocale, poi riavvia il processo senza fermare la musica.
  2. Dopo il riavvio lancia di nuovo `/play` nello stesso server: deve partire e non rispondere che i bot musicali sono occupati.
  3. Controlla con `SELECT * FROM music_sessions;` che dopo l'avvio sia vuota.
  Risultato atteso: nessun worker resta bloccato dopo un riavvio.
- [ ] LC-8 — commit 45d2a78 — passi:
  1. Avvia il bot con almeno due server e lascialo girare un giro dei worker (retention, soundboard, XP vocale): nei log non devono comparire errori inattesi.
  2. Se compare un errore "…: errore su <id>, passo al successivo", verifica che gli altri server abbiano comunque completato il giro (es. XP vocale accreditata).
  Risultato atteso: nessun server blocca gli altri; la prova vera richiede server reali.
- [ ] BUG-3/#26 — commit 3547e4c — **non eseguibile oggi** (il flusso con il Creator non esiste più: si riprova a fine F3) — passi:
  1. Lancia un backup completo (`/admin-backup`), autorizza iYokai Main nel server creato e attendi la fine del job.
  2. `SELECT * FROM backup_pairs;`: deve esserci la riga con `main_guild_id` = il tuo server e `backup_guild_id` = il nuovo server.
  3. Nel server backup, `/promuovi-backup` non deve più rispondere "non registrato"; dopo una settimana (o forzando il worker) lo snapshot utenti deve partire.
  Risultato atteso: la coppia viene registrata a fine backup. Solo un backup vero su Discord lo conferma.

- [ ] BUG-4/#21 — commit b6eeb81 — **non eseguibile oggi** (il flusso con il Creator non esiste più: si riprova a fine F3) — passi:
  1. Fai fallire un backup (es. rimuovi iYokai Main prima della clonazione) oppure lascia scadere un job.
  2. Controlla in Discord che il server creato da iYokai Creator sia sparito e che gli slot (max 10) siano tornati liberi.
  3. Riavvia il bot: eventuali server del Creator più vecchi di un'ora e non legati a una coppia devono essere cancellati.
  Risultato atteso: nessun server orfano resta nel Creator. Solo Discord reale lo conferma.

- [ ] Snapshot settimanale — commit 1098bb2 — **non eseguibile oggi** (il flusso con il Creator non esiste più: si riprova a fine F3) — passi:
  1. Con un backup attivo, riavvia il bot e controlla nel log "Snapshot settimanale completato" con un numero di utenti > 0.
  2. `SELECT count(*) FROM backup_user_snapshots;` per il tuo server.
  Risultato atteso: lo snapshot del primo giro contiene i membri reali.

- [ ] §12 11.5–11.7 limiti emoji/sticker/suoni — commit e502c1f — **non eseguibile oggi** (il flusso con il Creator non esiste più: si riprova a fine F3) — passi:
  1. Fai un backup di un server con più di 50 emoji (o più di 5 sticker / 8 suoni).
  2. Il backup deve completarsi; nel log compare "saltati N emoji, N sticker, N suoni".
  Risultato atteso: il backup non fallisce per i limiti. Solo Discord reale lo conferma.

## Fase R1-bis (fix del 04/10/2026)

- [ ] D9 intent `message_content` (#6, #36, #39, #44) — commit 783329e — passi:
  1. Nel Developer Portal attiva "Message Content Intent" per il bot
     principale, poi avvia il bot: deve collegarsi. (Senza
     l'interruttore il bot non si collega.)
  2. Nel log di avvio la riga degli intent deve contenere
     `message_content`.
  3. Attiva `/admin-automod-filtri anti-caps` e scrivi un messaggio tutto in
     maiuscolo: il filtro deve scattare.
  4. Apri un ticket, scrivi due messaggi, chiudilo: il transcript deve
     contenere il testo.
  Risultato atteso: il bot legge il contenuto dei messaggi.
- [ ] BUG-19 — commit fba882e, b0d5302 — passi:
  1. Avvia il bot e leggi il log: nessun `RuntimeError` dai worker.
  2. Con un token sbagliato per un bot secondario: il bot principale
     resta acceso e il log non mostra `RuntimeError`.
  3. Dopo 10 minuti controlla che i feed siano stati letti almeno una
     volta (un feed di prova pubblica un elemento nuovo).
  Risultato atteso: i lavori periodici partono tutti dopo il login.
  La parte "il job di `/define-backup` esce da `pending`" non è più
  eseguibile (D8).
- [ ] BUG-20 — commit c5ebd0f — passi:
  1. `/alerts add` con `http://x:99999/`: deve rifiutare subito.
  2. Con due feed validi attivi, aspetta un giro (5 minuti): entrambi
     vengono letti.
  Risultato atteso: un indirizzo sbagliato non ferma i feed degli altri
  server.
- [ ] SEC-18 e test SSRF — commit 6509fec, 307941e — passi:
  1. `/alerts add` con `http://127.0.0.1:8420/` e con
     `http://169.254.169.254/`: rifiutati.
  2. `/alerts add` con un feed vero (es. un feed Reddit): accettato e
     pubblicato al giro dopo.
  Risultato atteso: nessun indirizzo interno viene letto; i feed veri
  funzionano ancora.
- [ ] Feed con codifica dichiarata — commit d6bda5e — passi:
  1. Segui un feed in ISO-8859-1 con lettere accentate nel titolo.
  Risultato atteso: gli accenti escono giusti ("Città", non "Citt�").
- [ ] Ruolo verificato del restore — commit 67e5771 — passi:
  1. Dai al ruolo verificato il permesso Amministratore, poi fai
     rientrare un utente con il restore.
  Risultato atteso: l'utente entra ma il ruolo **non** viene dato, e il
  riepilogo lo dice. (Eseguibile a fine F3.)
- [ ] BUG-33 — commit eceedc8 — passi:
  1. Manda 12 richieste al minuto allo stesso `/webhook/<token>` per 5
     minuti.
  Risultato atteso: ogni minuto 10 accettate e 2 rifiutate con 429. Mai
  un blocco permanente.
- [ ] SEC-22 — commit 690a5b6 — passi:
  1. Con un mirror attivo, scrivi `@everyone` nel server principale.
  Risultato atteso: nel server di backup il testo compare ma nessuno
  viene pingato. (Eseguibile a fine F3.)
- [ ] BUG-22, BUG-24 — commit ea2e897, 77e0fe1, 263fdf2 — passi:
  1. Fatti bannare dalla trappola, poi `/unban`, rientra, fatti bannare
     di nuovo.
  2. Scrivi al bot in DM due volte entro 10 secondi, poi una volta dopo
     30 secondi: il terzo messaggio deve aprire **un solo** thread di
     appello.
  3. Dopo `/unban` scrivi ancora in DM: nessuna risposta.
  4. Con ban della trappola su due server: il bot chiede "quale
     server?"; la risposta viene accettata anche se arriva entro 30
     secondi.
  Risultato atteso: l'appello si apre sempre, una volta sola.
- [ ] BUG-25 — commit 3046fda — passi:
  1. Su un server già configurato: `/spamtrap-setup staff_role_add:@ruolo`.
  Risultato atteso: nessun canale nuovo; i canali di prima restano
  attivi.
- [ ] SEC-21 — commit 7b96e8c — passi:
  1. Metti un utente di prova in blacklist.
  2. Fallo entrare nel canale generatore dei vocali: nessun canale
     creato.
  3. Tienilo in un vocale di clan: l'XP di clan non sale.
  4. `/assegna-lobby` con lui in vocale: viene saltato e la cassa non
     paga la sua quota. `/assegna-winner` su di lui: rifiutato.
  Risultato atteso: la blacklist ferma anche questi tre punti.
- [ ] SEC-20 — commit b2303a5 — passi:
  1. `/immagini blur` con una foto da 7 MB: compare "sta pensando", poi il
     risultato.
  2. Un file da 9 MB: rifiutato subito.
  3. Un PNG 5000×5000: "Non sono riuscito a elaborare".
  4. Durante una raffica di `/fun`, scrivi nella trappola con un altro
     account: il ban non deve ritardare.
  Risultato atteso: nessun picco di memoria, nessuna interazione
  scaduta.
- [ ] BUG-23 — commit 9e8cc1e — passi (Windows e Linux):
  1. Imposta per la prova `SHELL_TIMEOUT_SECONDS` a 5.
  2. `/owner shell` con `ping -n 60 127.0.0.1` (Windows) oppure
     `sleep 60 | cat` (Linux).
  Risultato atteso: risposta dopo circa 5 secondi; in Gestione attività
  o con `ps` non resta nessun processo. Il ramo Windows non è mai stato
  eseguito nei test: questa è la sua prima prova.
- [ ] Ruoli clan (SEC-17) — commit 42f227d — passi:
  1. Dai al ruolo "Admin Clan" il permesso Amministratore, poi promuovi
     un membro di un clan.
  Risultato atteso: il ruolo non viene dato e nel log c'è un avviso.
- [ ] BUG-30 — commit 10d16f1 — passi:
  1. `/ticket close`, poi riavvia il bot entro 5 secondi: il canale
     sparisce entro un minuto dal riavvio.
  2. Segna a mano un ticket come `closed` nel database, poi
     `/ticket forceclose` nel suo canale: il canale viene eliminato.
  Risultato atteso: nessun canale ticket resta per sempre.
- [ ] BUG-27 — commit cf6eea0 — passi:
  1. Al primo avvio controlla che la migrazione `0003` sia applicata
     (`SELECT * FROM schema_migrations;`).
  2. Inserisci in `scheduled_actions` una riga scaduta con un
     `action_type` sconosciuto.
  Risultato atteso: `attempts` e `next_attempt_at` crescono a ogni
  tentativo; dopo 8 tentativi la riga diventa `failed`.
- [ ] BUG-31, BUG-32 — commit 965ab35, c2a9582 — passi:
  1. Controlla che la migrazione `0004` sia applicata.
  2. `/config export`, poi `/config import` dello stesso file, poi
     `/config rollback <id>`: il bottone Conferma compare e funziona.
  3. `/config history limit:25`: l'elenco compare.
  4. Importa un file con `"ticket_support_role_ids": null`: rifiutato
     con un messaggio chiaro.
  Risultato atteso: nessun messaggio troppo lungo, nessun valore
  sbagliato salvato.
- [ ] Migrazioni (DB-1, DB-2) — commit 5fa15fb, d17f071 — passi:
  1. Avvia il bot sul database reale: nessun errore di migrazione.
  2. `EXPLAIN ANALYZE` sulla query del decadimento settimanale: il
     piano usa l'indice `idx_leveling_totals_weekly_decay_due`.
  Risultato atteso: migrazioni applicate una volta sola, indice usato.
- [ ] `ENVIRONMENT` obbligatoria (SEC-13) — commit 2596734 — passi:
  1. `ENVIRONMENT=prod` nel `.env`: il bot rifiuta di partire e dice
     quali valori accetta.
  2. `ENVIRONMENT=development`: parte, con un avviso nel log se eval è
     acceso.
  Risultato atteso: solo `development` o `production`.
- [ ] Flotta musicale (worker non partito) — commit b1452be — passi:
  1. Con un token musicale sbagliato, lancia `/play` da admin con gli
     altri worker occupati.
  Risultato atteso: messaggio chiaro, nessun errore nel log.
- [ ] Spegnimento (BUG-7) — commit 44ede43 — passi:
  1. `kill -TERM` due volte a un secondo di distanza.
  Risultato atteso: il log finisce con "Arresto completato".
- [ ] Sicurezza F1 (#133, unione `Unione di fix/f1-133`) — passi:
  1. Anti-nuke con soglia canali a 2: cancella 3 canali di fila → tornano tutti, nella stessa categoria. Cancella un ruolo con membri in posizione alta → torna con posizione e membri. Cancella un forum con tag → tornano anche i tag.
  2. Raid (più di 10 ingressi in 60 s) con canale allarmi: un solo messaggio, aggiornato. Nessun DM di benvenuto agli entrati durante il raid (il canale di benvenuto sì).
  3. Server con "Quarantined" fatto a mano: dopo un raid viene adottato e i canali negano scrittura, thread, reazioni, voce e connessione.
  4. `/admin-automod-filtri anti-link-domain` oltre 100 domini per lista: messaggio chiaro.
  5. Riavvio: pannello di verifica e reazioni ancora funzionanti.
  Risultato atteso: nessun errore nel log.
- [ ] Clan e config F1 (#135, #136) — passi:
  1. `/monete-clan boost gilda` e `individuale` con due clic quasi insieme: un solo pagamento, l'altro riceve "già attivo" (vedi la voce #146).
  2. `/monete-clan tesoreria dona`: saldo tesoreria e registro coerenti.
  3. `/monete-clan promuovi` ad Admin/Mod con la gilda già al tetto: rifiuto chiaro.
  4. `/config export` su server con impostazioni vuote, poi `/config import` del file: nessun errore.
  Risultato atteso: nessuna moneta persa o doppia.
- [ ] Vocali, ticket e log avanzati F1 (#134) — passi:
  1. Nel tuo vocale temporaneo imposta su @everyone un permesso extra (es. "Parla" negato), poi `/vocali lock` e `/vocali unlock`: "Parla" resta negato in entrambi i casi, cambia solo "Connetti".
  2. `/vocali kick` di un utente che non è nel canale: messaggio "non è nel canale", nessuna espulsione. Con un utente nel canale: espulso.
  3. `/ticket support-role remove` su un ruolo impostato con `/ticket-setup`: ruolo tolto, la chiave sparisce (`/config history` la mostra rimossa).
  4. `/owner premium` rende premium "Logging Avanzato"; su un server non sbloccato con il modulo acceso, modifica un ruolo o entra in un vocale: nessun log (entro un minuto dal cambio). Con whitelist o boost: i log riprendono (entro un minuto).
  Risultato atteso: nessun errore nel log.
- [ ] Boost del clan per tipo (#146, D23, migrazione 0020) — passi:
  1. `/monete-clan boost individuale` mostra l'opzione `tipo` con 3 scelte (exp, coin, super); stessa cosa per `/monete-clan boost gilda`.
  2. Compra `coin` poi `exp`: entrambi riescono (2 addebiti). Con `coin` attivo prova `coin` e `super`: "Hai già il boost coin attivo fino a ...: puoi comprare solo il boost exp", nessun addebito.
  3. Con `super` attivo: ogni tipo rifiutato con "non puoi comprare altri boost finché non scade".
  4. Due clic quasi insieme sullo stesso tipo: un solo addebito.
  5. Boost che c'era prima dell'aggiornamento: ora vale come super fino alla stessa scadenza.
  6. In vocale con soli exp attivo: XP della gilda raddoppiati, coin della tesoreria no (e viceversa con coin). `/monete-clan info` elenca i boost di gilda attivi per tipo.
  Risultato atteso: nessun errore nel log, nessuna coin persa o doppia.
- [ ] Vocali temporanei (#144) — passi:
  1. Da proprietario non staff di un vocale temporaneo, `/vocali kick` su un admin e su un moderatore: rifiutato con messaggio chiaro; su un membro normale: espulso.
  2. Imposta a mano `Connetti = consentito` per @everyone su un vocale temporaneo, `/vocali lock` poi `/vocali unlock`: torna `consentito`, gli altri permessi non cambiano.
  3. `/vocali lock`, riavvia il bot, `/vocali unlock`: torna il valore di prima (`consentito`).
  Risultato atteso: nessun permesso perso.
- [ ] `VOC-007/008/011/012/015/018` (#127) — passi:
  1. `/admin-vocali opzioni nome:Stanza {numero} · {utente} chiusi:True registro:#log-vocali`; entra due volte nel generatore con due account: nascono «Stanza 1 · …» e «Stanza 2 · …», bloccati (il proprietario entra). Nel registro compaiono le creazioni.
  2. Nel canale, `/vocali stato testo:Ranked`: lo stato compare sotto il nome (serve il permesso «Impostare lo stato del canale vocale»); `/vocali stato` senza testo lo toglie.
  3. `/vocali invita member:@B`: B riceve in DM un invito monouso e riesce a entrare nonostante il blocco. Con i DM chiusi il link compare a chi invita.
  4. `/vocali unlock`, `/vocali kick`, chiusura del canale: ogni azione ha la sua riga nel registro, senza menzioni che suonano.
  Risultato atteso: numeri riusati quando una stanza si chiude; nessun errore nel log.
- [ ] Ordine dei comandi (D24) — passi:
  1. Scrivi `/` nel server di prova e guarda l'ordine dei comandi di iYokai (anche aprendo solo l'icona dell'app).
  2. Segna dove stanno `/help` e `/help` rispetto agli altri.
  Risultato atteso: i due sono i primi. Se no, annota come Discord ordina (nome? uso?) e si cambiano i nomi in `core/command_groups.py`.
- [ ] Ordine per nome e posto dell'app (D24, prove del 06/10) — passi:
  1. `python3 scripts/prova_ordine_comandi.py registra` (server di prova, con `YOKAI_BOT_TOKEN` e `PROVA_GUILD_ID` nel tuo `.env`).
  2. Scrivi `/` e clicca l'icona di iYokai: annota l'ordine dei comandi `_prova`, `-prova`, `ʼprova`, `0prova`, `1prova`, `aprova`, `mprova`, `zprova` (da telefono e da PC).
  3. `python3 scripts/prova_ordine_comandi.py rimuovi`.
  4. Dal Developer Portal rinomina per un minuto l'app (es. `AAA iYokai` o `1 iYokai`), poi guarda se cambia il posto di iYokai tra le app nel selettore (accanto al bot che comincia per M), e rimetti il nome.
  Risultato atteso: si capisce se simboli e numeri vengono prima delle lettere e se il nome dell'app decide il posto. Scrivi i risultati nella issue.
- [ ] Avvisi feed, Twitch e YouTube (#67, voci 11.1-11.9, migrazione 0023) — passi:
  1. YouTube live (serve `YOUTUBE_API_KEY`): `/admin-alert piattaforme youtube-live` su un canale che sta facendo una diretta; entro 5 minuti arriva l'avviso. Poi la diretta finisce: arriva l'avviso di fine. Sulla Google Cloud Console la quota usata sale di 1 unità per giro, non di 100 per canale.
  2. 304 reale con ETag: `/admin-alert piattaforme feed` su un feed vero che manda `ETag` (es. un RSS di Reddit o di un blog); nel log di debug del server o con un proxy si vede il secondo giro rispondere 304. Quando esce un contenuto nuovo, arriva un solo messaggio.
  3. Twitch oltre 20 stream: segui più di 20 streamer che sono live insieme; tutti ricevono l'avviso (prima ne arrivavano solo 20).
  4. 26º feed rifiutato: con 25 feed attivi, il 26º dà "ha già 25 feed"; `/admin-alert piattaforme elenco` resta leggibile e mostra sempre gli ID.
  5. Modulo spento: `/admin-bot setup` disattiva `feed_alerts`; nessun messaggio da feed, Twitch o YouTube, e nessuna quota YouTube consumata. Riattivalo: riprendono.
  Risultato atteso: nessun errore nel log, nessun avviso doppio.

## Sicurezza — passaggio `feat/sicurezza-audit` (#59, #117)

Prima: server di test con il bot (premium acceso per anti-nuke, anti-raid, heatmap, ban globale), tre account: **P** (proprietario), **A** (amministratore, non fidato), **U** (utente semplice). Il ruolo del bot deve stare sotto quello di P e sopra a quelli di A e U. Dettaglio dei file in `AUDIT_SICUREZZA.md`. Commit: anti-nuke `8895c79`, anti-raid `e684371`, score/heatmap/ban globale `ccdc53b`, spam-trap/verify/inviti `012e083`.

- [ ] SIC-001, SIC-002, SIC-017 (#117) — commit 8895c79 — passi:
  1. Come P: `/admin-sicurezza-antinuke enable true`; `/admin-sicurezza-antinuke limits category:Canali max_actions:50 seconds:60 max_per_hour:3`.
  2. Come A (con Gestisci canali): crea e cancella 2 canali di prova nell'arco di qualche minuto (meno di 50 al minuto). Ogni creazione e ogni cancellazione contano: sono 4 azioni, più di 3 in un'ora.
  3. Come P: `/admin-sicurezza-antinuke status` e `/admin-sicurezza-antinuke casi`.
  4. Come P: `/admin-sicurezza-antinuke rilascia caso:1`.
  Risultato atteso: al **secondo** canale (alla quarta azione) A perde i ruoli e riceve "Quarantined" (resta nel server, non scrive); il proprietario riceve il DM "Anti-Nuke — channel (caso #1)"; `casi` elenca il caso, `casi numero:1` mostra i ruoli tolti; `rilascia` rimette i ruoli e toglie la quarantena; un secondo `rilascia caso:1` dice "già rilasciato".
- [ ] SIC-018 (#117) — commit 8895c79 — passi: come A: `/admin-sicurezza-antinuke trusted-add user_id:<id di A>`; poi `/admin-sicurezza-antinuke enable false`; poi come P: `/admin-sicurezza-antinuke trusted-add user_id:<id di A> livello:Extra owner`; poi come A: `/admin-sicurezza-antinuke trusted-add user_id:<id di U>`, e `... livello:Extra owner` per U. Risultato atteso: A viene rifiutato ai primi due ("Solo il proprietario…"); P nomina A extra owner; A aggiunge U come fidato ma non come extra owner; `trusted-list` mostra tutto.
- [ ] SIC-019, SIC-020 (#117) — commit 8895c79 — passi: 1) Come P: crea la categoria "Ticket"; `/admin-sicurezza-antinuke trusted-add user_id:<id di un bot di prova> azione:Canali categoria_canali:Ticket`. Il bot di prova (o A, con la stessa voce) crea e cancella 6 canali **dentro** Ticket: nessuna punizione. Poi 6 canali fuori da Ticket: punizione. 2) Crea un webhook in un canale, copia il suo ID e fai `trusted-add user_id:<id webhook> tipo:Webhook`; con `limits category:Webhook max_actions:0` crea e cancella quel webhook come A: nessuna punizione; con un altro webhook sì. Risultato atteso: come descritto; `trusted-list` mostra categoria e webhook.
- [ ] SIC-005, SIC-006, SIC-008 (#117) — commit 8895c79 — passi: come P: `/admin-sicurezza-antinuke guardie permessi_ruoli:Ogni ruolo ruoli_ai_membri:Sì`. Come A: dai `Amministratore` a un ruolo di prova; poi dai a U un ruolo che ha già `Gestisci ruoli`. Poi come P: `trusted-add` per A e ripeti. Risultato atteso: prima volta il permesso torna com'era (log in `casi`, avviso al proprietario) e il ruolo viene tolto a U; dopo `trusted-add` A non viene fermato. Con modalità "Solo @everyone e ruoli di quasi tutti" un ruolo piccolo non viene toccato, `@everyone` sì.
- [ ] SIC-007 (#117) — commit 8895c79 — passi: `limits category:Permessi dei canali max_actions:2 seconds:60`; come A modifica i permessi di 3 canali di fila. Risultato atteso: al terzo A viene punito e i permessi dei 3 canali tornano come prima (se il recupero è attivo).
- [ ] SIC-009 (#117) — commit 8895c79 — passi: serve un server con link personalizzato (livello boost 3). `guardie link_personalizzato:Sì`; come A cambia il link in Impostazioni → Panoramica. Risultato atteso: il caso dice se il link è stato ripristinato; **se la chiamata `PATCH /guilds/{id}/vanity-url` è rifiutata ai bot**, il caso dice "ripristino fallito… rimettilo a mano" (annota l'esito vero qui: è l'unica parte non verificabile senza Discord).
- [ ] SIC-010 (#117) — commit 8895c79 — passi: server con almeno 5 membri inattivi da 7 giorni; `limits category:Ban/Kick max_actions:3 seconds:60`; come A: Impostazioni → Pulizia membri (prune). Risultato atteso: A punito, caso "pulizia (prune) di N membri"; senza prune, le uscite volontarie non contano.
- [ ] SIC-025 (#117) — commit 8895c79 — passi: `guardie aggiunta_bot:Sì`; come A invita un bot qualsiasi; poi come P (o un fidato) lo stesso. Risultato atteso: il bot di A viene espulso e c'è il caso; quello di P resta.
- [ ] SIC-003, SIC-004, SIC-022 (#117) — commit e684371 — passi: 1) `/admin-sicurezza-antiraid enable true` (deve segnalare se il ruolo del bot è troppo in basso: prova prima con il bot sotto un ruolo Amministratore); `join-rate max_joins:2 seconds:60`; 3 account nuovi entrano → "Quarantined". 2) `/admin-sicurezza-antiraid quarantine-hold true`; come A togli "Quarantined" a uno di loro da Discord: deve tornare e arrivare l'avviso; dai a uno di loro un altro ruolo: deve sparire. 3) Come A dai `Amministratore` al ruolo "Quarantined": torna senza permessi. 4) `/admin-sicurezza-antiraid rilascia member:<uno di loro>`: esce dalla quarantena. 5) `/admin-sicurezza-antiraid status` mostra canale allarmi, ruolo e blocco. Risultato atteso: come descritto; dopo `rilascia` il blocco non lo rimette.
- [ ] Punteggio e heatmap (#59, #117) — commit ccdc53b — passi: 1) In un server **senza** 2FA richiesta per lo staff: `/admin-sicurezza score` deve dire "Attiva l'autenticazione a due fattori…" (prima non lo diceva mai); attivala da Discord e riprova. 2) Metti un ruolo del bot troppo in basso o togli "Gestisci ruoli": il punteggio cala di 10 e il consiglio lo spiega. 3) Dai `Amministratore` a `@everyone`: `/admin-sicurezza heatmap` lo mostra per primo con ⚠️. 4) Dai a 8 utenti di fila un ruolo con `Gestisci ruoli`: il proprietario riceve 5 DM e poi uno solo "troppi ruoli…". Risultato atteso: come descritto.
- [ ] SIC-044, SIC-046 e revoca (#117) — commit ccdc53b, `012e083` — passi: tre server di test S1, S2, S3, tutti con il bot e `/admin-sicurezza globalban enable`. 1) S3: `enable invia:No ricevi:Sì`. 2) In S1 un account di prova scrive nel canale trappola: viene bannato in S1 e in S2, **non** in S3 se S3 ha `ricevi:No`, e viene bannato in S3 con `ricevi:Sì`. 3) In S2: `/admin-sicurezza globalban controlla utente:<account>` → "bannato … da 1 server" senza nomi. 4) In S1 l'account scrive in DM al bot, lo staff preme **Unban** nel thread dell'appello: l'account viene sbannato in S1 **e** negli altri server, tranne dove il ban è stato messo a mano. Risultato atteso: come descritto; `status` mostra le due direzioni.
- [ ] Spam-trap (#59) — commit `012e083` — passi: 1) `/admin-sicurezza spamtrap trap_channel:#a log_channel:#a` → rifiutato ("due canali diversi"). 2) Senza canali: `/admin-sicurezza spamtrap` crea trappola e log; il log è visibile al bot anche se il suo ruolo non ha permessi di canale; se manca Bannare membri/Crea thread privati la risposta lo dice. 3) Un account di prova incolla 5 messaggi in 1 secondo nella trappola: **un solo** DM, un solo caso, un solo messaggio nel log. 4) Un account con 100+ messaggi nei canali: il ban parte entro pochi secondi e il transcript dice "N older messages are not included". Risultato atteso: come descritto.
- [ ] Verify e inviti (#59, #60) — commit `012e083` — passi: 1) `/admin-sicurezza-verifica blacklist-add member:<id di un utente uscito dal server>` (prima non si poteva: serviva un membro). 2) Clic sul pannello dopo aver già il ruolo: risposta "You are already verified", nessuna nuova riga nel log. 3) Modalità reaction con il bot senza "Aggiungi reazioni": il pannello esce e un messaggio spiega di aggiungere la reazione a mano. 4) Spegni il modulo Verify (`/admin-bot setup`) e prova `/admin-sicurezza-verifica panel`: rifiutato. 5) Crea e cancella un invito con spam-trap attivo: nessun errore nei log del bot. Risultato atteso: come descritto.

### Dopo la revisione (cacciatore e revisore) — stesso ramo

- [ ] Solo chi gestisce (#117) — passi: come A (amministratore, non fidato, non extra owner): `/admin-sicurezza-antinuke limits category:Canali max_actions:1000 seconds:3600`, `/admin-sicurezza-antinuke punish-action`, `/admin-sicurezza-antinuke recovery enabled:No`, `/admin-sicurezza-antiraid quarantine-hold enabled:Sì`. Poi come P gli stessi. Risultato atteso: A rifiutato quattro volte ("Solo il proprietario e gli extra owner…") e le impostazioni non cambiano; P le cambia. Con il blocco acceso anche `/admin-sicurezza-antiraid rilascia member:<qualcuno>` è rifiutato ad A. Come P nomina A extra owner: ora A può farle; con un secondo extra owner B, A non può `trusted-add user_id:<B>` (né declassarlo né sostituirlo).
- [ ] Una punizione per attacco (#117) — passi: `punish-action Quarantena`, `limits category:Canali max_actions:2 seconds:60`; come A cancella 10 canali di fila. Risultato atteso: **un solo** caso, **un solo** DM al proprietario e **un solo** avviso nel canale degli allarmi, anche se A continua; `casi` elenca un caso. Se mentre l'attacco dura qualcuno ridà un ruolo ad A, l'evento dopo lo ferma di nuovo **senza** aprire un secondo caso (il caso elenca anche i ruoli ritolti).
- [ ] Rilascio per caso (#117) — passi: A subisce due attacchi distinti (caso 1 sui canali, caso 2 sui ruoli, a distanza di più di un'ora e senza rilasciare); `/admin-sicurezza-antinuke rilascia caso:1`. Risultato atteso: A riprende **solo** i ruoli del caso 1 e **resta in quarantena** ("ha altri casi attivi (#2)"); `rilascia caso:2` lo libera del tutto. `/admin-sicurezza-antiraid rilascia member:<A con un caso attivo>` risponde "resta in quarantena: ha casi anti-nuke attivi". Dopo il rilascio una sola azione sotto soglia non punisce (i contatori ripartono da zero).
- [ ] Quarantena che non toglie i poteri (#117) — passi: sposta il ruolo del bot **sotto** il ruolo Amministratore di A; `punish-action Quarantena`; come A cancella 4 canali. Risultato atteso: avviso e `casi numero:N` dicono "ha il ruolo di quarantena ma i suoi ruoli NON sono stati tolti: l'autore è ancora potente", non "messo in quarantena".
- [ ] Ruolo di quarantena all'attivazione (#117) — passi: server senza ruolo "Quarantined"; `/admin-sicurezza-antiraid enable true` e `/admin-sicurezza-antinuke enable true`. Risultato atteso: subito dopo c'è **un solo** ruolo "Quarantined", senza permessi, con scrittura, reazioni e voce negate su tutti i canali. Se ne crei uno a mano con `Amministratore` e rifai `enable`, il bot gli toglie i permessi.
- [ ] Recupero di un attacco lento (#117) — passi: `limits category:Canali max_actions:100 seconds:60 max_per_hour:3`; come A cancella 1 canale ogni 10 minuti. Risultato atteso: alla quarta cancellazione A è punito e **tutti e 4** i canali vengono ricreati (prima solo quelli dell'ultimo minuto).
- [ ] Ban globale: revoca e staff (#117) — passi: S1, S2, S3 in rete. 1) Un account di prova **amministratore in S3** scrive nella trappola di S1: bannato in S1 e S2, **non** in S3. 2) Togli al bot in S2 il permesso Bannare membri e premi **Unban** nell'appello: S1 sbannato, S2 resta bannato; ridai il permesso e rifai la revoca (rimetti il ban e premi di nuovo): S2 viene sbannato. 3) Fai bannare lo stesso account anche dalla trappola di S2: l'appello in S1 **non** lo toglie da dove S2 lo ha bannato. 4) `/mod-ban unban` in S1: oltre al messaggio normale arriva "Il ban era arrivato anche ad altri server della rete: tolto da N". Risultato atteso: come descritto.
- [ ] Verify con captcha (#59) — passi: `/admin-sicurezza-verifica setup` con captcha attivo; da verificato premi di nuovo il pannello. Risultato atteso: "You are already verified" **subito**, senza la finestra del captcha.

- [ ] Utilità: sticky, benvenuto, programmati, promemoria (#66, voci 10.2-10.6, migrazione 0027) — passi:
  1. Sticky: `/admin-messaggi fissi imposta` in un canale (con un ruolo che nomina `<@&ruolo>` nel testo); fai scrivere 10 messaggi veloci a due account: resta un solo sticky in fondo. Poi togli al bot "Invia messaggi" nel canale: nessun errore a ogni messaggio (solo un avviso nel log).
  2. Ping D12: da un account SENZA "Menziona tutti" imposta sticky/benvenuto/messaggio programmato con `<@&ruolo> @everyone`: il ruolo e @everyone non suonano. Rifai da un account CON il permesso: il ruolo suona, `@everyone` mai.
  3. Benvenuto: `/admin-benvenuto messaggio message:` con `{server}` e un testo lungo 1990 caratteri su un server dal nome lungo: rifiutato con il numero di caratteri. `/admin-benvenuto messaggio` senza `dm`: il DM già attivo resta attivo. `/admin-benvenuto anteprima` non va in errore.
  4. Un bot che entra o esce: nessun benvenuto né addio.
  5. `/admin-messaggi programmati crea` con canale che poi cancelli (o permesso tolto): all'ora fissata chi l'ha programmato riceve un DM che dice che non è partito. Elenco dei programmati con molti messaggi lunghi: non va in errore.
  6. Promemoria con DM chiusi e `@everyone` nel testo: nel canale di ripiego suona solo chi l'ha impostato.
  7. Un moderatore con solo "Gestisci server" cambia canale o stato del benvenuto senza riscrivere il testo: il ping di ruolo scelto da un admin non si spegne.
  8. Togli lo sticky mentre il canale è attivo: nessun messaggio dello sticky resta nel canale.
  Risultato atteso: nessun messaggio perso in silenzio, nessun ping non voluto.
- [ ] Menu dei ruoli (#66, voce 10.7) — passi:
  1. `/admin-ruoli-menu aggiungi` con emoji `ciao`: rifiutata. Con un'emoji personalizzata di un altro server dove il bot non c'è: rifiutata.
  2. Menu a bottoni con 25 ruoli e etichette di 80 caratteri: il messaggio si pubblica (l'elenco va su più campi).
  3. Cancella a mano il messaggio del menu e aggiungi un'opzione: il menu viene ripubblicato.
  4. Togli all'ultimo ruolo: il menu e il messaggio spariscono e il bot lo dice.
  5. Menu a reazioni: aggiungi un'opzione con un'emoji che Discord rifiuta: l'embed del menu non cambia. Due `/admin-ruoli-menu aggiungi` lanciati insieme: entrambe le opzioni nel menu, un solo messaggio.
  6. Menu a bottoni creato con `toggle: no`: cliccare di nuovo non toglie il ruolo.
  Risultato atteso: mai "Opzione aggiunta" se il messaggio non è cambiato.
- [ ] Suggerimenti e richieste (#66, voce 10.9) — passi:
  1. Due account dello staff cliccano insieme Approva e Rifiuta su un suggerimento: una sola decisione, l'altro legge "già deciso".
  2. `/utility suggest` con un testo da 2000 caratteri: pubblicato; con il canale senza permessi: "il suggerimento non è stato inviato" e nessuna riga resta in sospeso.
  3. Stessa prova a due clic su una richiesta di `/utility richiedi-comando`.
  Risultato atteso: un solo esito, un solo DM al richiedente.
- [ ] Pannello e liste dell'owner (#66, voce 10.12) — passi (serve `/owner`, server owner):
  1. `/owner premium list`, `/owner premium whitelist-list`, `/owner premium subscriptions`, `/owner premium status-all`, `/owner blacklist utente-list`, `/owner blacklist server-list` con tanti elementi: risposta a pagine con Indietro/Avanti.
  2. `/owner premium panel` con più di 25 moduli premium-capable: tendina da 25 e pagine.
  3. `/owner system eval` con un testo da 4001 caratteri: Discord lo rifiuta.
  Risultato atteso: mai un errore generico "L'applicazione non ha risposto".
- [ ] `modules_updated` (#66, voce 10.13) — passi:
  1. Con il log a livello debug, attiva un modulo dal wizard (`/admin-bot setup wizard`), da `/admin-bot-config import`, dopo un `/admin-bot-config reset` e dopo un `/admin-bot-config rollback`.
  Risultato atteso: per ogni modulo cambiato un evento `modules_updated` (un ascoltatore di prova, o `bot.dispatch` loggato); nessun evento per quelli invariati.
- [ ] Router dei canali e log su forum (#72, NF-01, M 5.5) — passi:
  1. `/admin-log crea-canali`: categoria `📜 Log` privata con 4 canali; `/admin-log stato` li elenca. Un utente normale non li vede.
  2. `/admin-log crea-forum` su un server Community: forum `log` privato. Fai un evento di ogni tipo (entra un membro, cancella un messaggio, entra in un vocale, crea un canale): compare un post per tipo, con più messaggi nello stesso post. Cancella un post a mano e rifai l'evento: ne nasce uno nuovo.
  3. `/admin-log canale tipo:messaggi` su un canale dove il bot non può scrivere: rifiutato con i permessi che mancano. Togli il permesso al bot dopo averlo impostato e fai 3 eventi: il proprietario del server riceve un solo DM; ridai il permesso, poi toglilo di nuovo: nuovo DM.
  4. Cancella il canale dei log a mano: un solo DM al proprietario, nessun errore a ogni evento.
  Risultato atteso: mai più di un avviso per problema, nessuna riga persa nel database.
- [ ] Log dei messaggi (#73, NF-02) — passi (serve `message_content` acceso nel Portal e il Logging Avanzato sbloccato):
  1. Scrivi, modifica e cancella un messaggio: due embed (prima/dopo e cancellato) con autore e canale. Un messaggio da 3000 caratteri: embed valido.
  2. `/clear` 20 messaggi: un solo riepilogo con il file `messaggi_cancellati.txt`.
  3. `/admin-log ignora azione:Aggiungi canale:…`, poi cancella lì: nessun log. Stessa prova con un utente e con il prefisso `!`.
  4. Cancella un messaggio vecchio (prima di un riavvio del bot): il log dice che il contenuto non c'è più.
  Risultato atteso: nessun messaggio di bot nel log, nessun testo nella tabella `event_log`.
- [ ] Log avanzati (#61, M 5.6, 5.7, 5.8) — passi:
  1. Trascina un canale sopra altri 5: un solo messaggio «Canali spostati» dopo circa 5 secondi.
  2. Entra in un vocale e muta il microfono tu: «Si è mutato da solo». Fatti mutare da un moderatore (muta server): «Mutato dal server».
  3. Aggiungi, rinomina ed elimina un suono soundboard: una riga per evento, subito (senza aspettare 5 minuti), anche il primo.
  4. Dal 16/11/2026: dai/togli al bot l'accesso a un canale: nessun log con `___hidden___`.
  Risultato atteso: nessun doppione, nessun evento saltato.
- [ ] Snipe, editsnipe e ghost ping (#74, NF-03; #61, M 5.9) — passi (serve `message_content` e il modulo `snipe` acceso):
  1. Scrivi e cancella un messaggio con un allegato: `/utility snipe messaggio` lo mostra (testo e nome del file). Dopo 5 minuti: «Nessun messaggio da mostrare».
  2. Modifica un messaggio: `/utility snipe modifica` mostra prima e dopo. Un messaggio da 3000 caratteri: embed valido.
  3. Spegni il modulo: i comandi dicono che non è attivo e il bot non ricorda niente.
  4. Ghost ping: menziona un utente e cancella tu il messaggio: avviso nel canale dei log. Ripeti facendo cancellare il messaggio a un moderatore: nessun avviso. Cancella tu un secondo messaggio con menzione subito dopo che un moderatore ne ha cancellato un altro tuo: l'avviso deve comparire (il registro di Discord può unire le cancellazioni dello stesso moderatore: annota cosa succede).
  Risultato atteso: nessun testo salvato su disco, nessun avviso per le cancellazioni dei moderatori.


## Livelli ed economia — passaggio `feat/giro-eco` (#65, #86)

- [ ] `M 9.18` (#65) — passi:
  1. Entra in un canale vocale con un secondo account (due persone, nessuno assordato, non AFK) e resta 3 minuti.
  2. Controlla `/level rank` di entrambi.
  Risultato atteso: entrambi hanno XP e coin (5 XP e 2 coin al minuto di base); l'account assordato o nel canale AFK no.
- [ ] `NF-15` (#86) — passi:
  1. `/admin-livelli annuncio modo:Messaggio privato`, poi scrivi finché sali di livello.
  2. `/admin-livelli escludi canale:#test`, scrivi in #test e in un altro canale.
  3. `/admin-livelli moltiplicatore fattore:2 ruolo:@vip` e scrivi con un account con quel ruolo.
  4. `/admin-livelli premi modo modo:Sostituisci`, con due ruoli-premio a livelli diversi, e supera il secondo.
  Risultato atteso: il level-up arriva in DM; in #test nessun XP; con @vip gli XP del messaggio sono doppi; al secondo ruolo il primo viene tolto. `/admin-livelli mostra` riassume tutto.
- [ ] `NF-12` (#83) — passi:
  1. `/level rank` per te e per un altro membro (con avatar normale e con avatar animato).
  2. `/level rank colore:#FF8800 tema:Notte`, poi di nuovo `/level rank`; poi `/level rank reimposta:True`.
  3. `/level rank member:@altro colore:#00FF00`.
  Risultato atteso: un'immagine PNG con avatar tondo, nome (tagliato se lungo), livello, barra XP, posizione e coin; colore e tema restano salvati; il passo 3 avvisa che si cambia solo la propria card e non salva nulla. Nessun "L'applicazione non ha risposto".
- [ ] `NF-15` bis (#86) — passi:
  1. `/admin-livelli escludi canale:<una categoria>`, poi scrivi in un canale dentro la categoria e in uno fuori.
  2. Con `premi modo:Sostituisci`, metti il ruolo-premio del livello alto sopra il ruolo del bot e fai salire un membro.
  Risultato atteso: nella categoria nessun XP (né per la gilda); il membro tiene il ruolo-premio vecchio perché il nuovo non è assegnabile.
- [ ] `NF-12` bis (#83) — `/level rank` con un nome pieno di emoji: la card mostra il nome senza quadrati vuoti.
- [ ] `NF-12` sfondo (#83) — passi:
  1. `/level rank sfondo:<una foto grande, anche 4000x3000>`: la card mostra la foto, ritagliata al centro, con il pannello velato sopra; il testo si legge.
  2. `/level rank sfondo:<un PDF>` e `sfondo:<un'immagine oltre 8 MB>`: messaggio d'errore privato, niente salvato.
  3. Da admin `/admin-livelli card sfondi:No`, poi `/level rank` e `/level profilo`: solo colore e tema. `sfondi:Sì` per tornare.
  4. `/level rank reimposta:True`: lo sfondo sparisce da card e profilo.
  Risultato atteso: risposta sempre entro pochi secondi, nessun errore nel log.
- [ ] **Scelta da confermare (owner)** — `NF-12` sfondo con immagine propria per **tutti**, non solo premium (SPEC 22.8 diceva premium).
  Motivo: un'immagine ridotta (≤ 256 KiB) costa poco; MEE6 la fa pagare. Freno: l'admin la spegne nel suo server con
  `/admin-livelli card sfondi:No` (al posto della segnalazione LIV-057). Da confermare: va bene per tutti con l'interruttore
  dell'admin, oppure la si lega al premium del server?


## Moderazione — passaggio `feat/giro-mod` (#138)

- [ ] `5.11` (#138) — passi:
  1. Con un secondo account: `/mod-ban tempban member:@prova duration:2m reason:prova modo:Fuori, con invito e ruoli al rientro`.
  2. Controlla il DM ricevuto (data di fine e invito) prima che l'account sparisca dal server.
  3. Aspetta 2 minuti, entra con l'invito.
  Risultato atteso: l'invito funziona anche dopo la scadenza; l'account rientra con i ruoli di prima (non quelli sopra il bot); riga nel log di moderazione «Tempban scaduto».
- [ ] `5.12` (#138) — passi:
  1. `/mod-ban tempban ... duration:3m modo:Isolamento` su un account con due ruoli.
  2. Controlla che veda solo #isolamento (con la data di fine), crea un canale nuovo e controlla che non lo veda.
  3. Fallo uscire e rientrare prima della fine: deve tornare isolato. Poi prova `/mod-ban unban` con l'ID.
  Risultato atteso: ruoli tolti durante l'isolamento e ridati alla fine (o all'unban); nessun ban vero.
- [ ] `NF-30` (#101) — passi:
  1. `/mod-ban appelli canale channel:#appelli`.
  2. Banna un secondo account con `/mod-ban ban`: nel DM deve esserci il bottone «Fai appello».
  3. Clicca il bottone dal DM (l'account è fuori dal server), scrivi il testo, invia. Riprova subito: deve dire di attendere 24 ore.
  4. Nel canale staff usa «Rifiuta» (nessun ban tolto) su un secondo appello, poi «Accetta» su un terzo; prova anche con un account senza «Bannare membri».
  Risultato atteso: il modulo si apre anche da un account bannato (se Discord lo impedisce, annotarlo); Accetta toglie il ban e scrive all'utente; il bottone dopo un riavvio del bot funziona ancora. `/mod-ban appelli elenco` mostra gli stati.
  5. (giro r7) Cancella il DM del ban, poi scrivi al bot in privato «ciao»: risponde con «Fai appello» per quel server; con ban in due server dà due bottoni «Appello: <nome>». Un account senza ban o con gli appelli spenti non riceve risposta.
  6. (giro r7) Togli il ban dall'interfaccia di Discord (Impostazioni server → Ban), non dal bot: un nuovo DM al bot non offre più l'appello e `/mod-ban appelli elenco` mostra chiuso l'appello aperto.
- [ ] `VER-014/015/016` (#118) — passi:
  1. `/admin-sicurezza-verifica opzioni non_verificato:@Nuovo extra_1:@Membro`, poi fai entrare un account di prova.
  2. L'account riceve @Nuovo; clicca il pannello di verifica.
  3. Con un altro account: `/admin-sicurezza-verifica manuale member:@prova`; poi `/admin-sicurezza-verifica tentativi` e `statistiche`.
  Risultato atteso: alla verifica l'account perde @Nuovo e prende il ruolo di verifica più @Membro; la verifica a mano appare nei tentativi come «Verificato a mano».
- [ ] `5.12` bis (#138, giro bug) — passi:
  1. Isola un account con due ruoli (`modo:Isolamento`, 5m), poi rilancia `/mod-ban tempban ... modo:Isolamento` sullo stesso account (3m).
  2. Aspetta la fine dei 3 minuti; poi prova lo stesso con `/mod-ban unban` durante il secondo isolamento e con un tempban con rientro sopra l'isolamento.
  Risultato atteso: alla fine l'account riprende i DUE ruoli veri e NON resta col ruolo «Isolamento»; la scadenza dei 5 minuti non libera il secondo isolamento; dopo `unban` nessuna scadenza scatta più. Con i DM chiusi nel tempban con rientro, il moderatore riceve l'invito in un messaggio solo suo.
- [ ] `NF-30` bis (#101, giro bug) — passi:
  1. Fai appello con un account bannato e accetta dal canale staff togliendo al bot il permesso «Bannare membri» (poi riprova con il permesso).
  2. Premi «Accetta» due volte di fila, e prova a fare appello 3 volte in pochi secondi.
  Risultato atteso: senza permesso il ban resta, l'appello resta aperto e lo staff vede il motivo; col permesso il ban cade e l'appello passa ad «accettato»; un solo appello ogni 24 ore anche con clic ripetuti.
- [ ] `clear` canale (#57, giro bug) — `/mod-canali clear amount:5 channel:#staff` da un account che non vede #staff o non ha «Gestire i messaggi» là. Risultato atteso: rifiutato, nessun messaggio cancellato.
- [ ] `VER-014` bis (#118, giro bug) — con il ruolo di verifica sopra il bot: il pannello dice di contattare lo staff e l'utente tiene @Nuovo. Con @Nuovo uguale al ruolo di verifica: l'utente resta verificato.
- [ ] `AMD-021` bis (#116, giro bug) — regola con sola azione «warn»: modifica più volte lo stesso messaggio che viola. Risultato atteso: un solo warn.
- [ ] Isolamento su server grande (#138) — su un server con molti canali, `modo:Isolamento` finisce senza «L'applicazione non ha risposto» e nasconde tutti i canali.
- [ ] Dati (NF-04, F5) — `rank_card_prefs` compare in esportazione e sparisce con la cancellazione: vedi «Core e privacy».


## Core e privacy — passaggio `feat/giro-core` (#70, #69, #145, #75, #19, #37, #46)

- [ ] `NF-04` esportazione (#75) — passi:
  1. Con un account di prova che ha XP, una rank card colorata e un `/level rank`, lancia `/utility privacy esporta`.
  2. Rilancialo subito: deve rispondere che c'è un'attesa di 60 secondi.
  Risultato atteso: un file JSON visibile solo a te, con `leveling_totals`, `rank_card_prefs`, `command_usage`; nessun token OAuth; il secondo lancio è rifiutato dal tempo di attesa.
- [ ] `NF-04` cancellazione (#37, #46) — passi:
  1. Con l'account di prova (che ha anche un avviso e un kick ricevuti): `/utility privacy cancella motivo:prova`. Ripeti: deve dire che c'è già una richiesta.
  2. Come owner: `/owner privacy richieste` (nel server dell'owner), poi `/owner privacy approva richiesta:<numero>`.
  3. Con l'account di prova: `/level rank` e `/utility privacy esporta`.
  Risultato atteso: l'owner vede la richiesta; dopo l'approvazione l'utente riceve un messaggio privato con righe cancellate, rese anonime e conservate; XP e rank card sono spariti; l'avviso è sparito; il kick resta (e il messaggio lo dice). Con i messaggi privati chiusi l'approvazione riesce lo stesso e lo dice. `/owner privacy rifiuta` con un motivo: l'utente lo legge e nulla si cancella.
- [ ] `NF-04` uscita dal server (#19, D6) — passi:
  1. Fai uscire il bot da un server di prova (o toglilo): controlla `guild_presence.left_at` valorizzato.
  2. Rientra entro pochi minuti: `left_at` torna vuoto e la configurazione del server è intatta.
  3. Per la cancellazione dopo 90 giorni: imposta a mano `left_at` a 91 giorni fa e riavvia il bot (o aspetta il giro giornaliero).
  Risultato atteso: i dati del server spariscono, restano solo ban e kick di sicurezza. Il bot non cancella mai un server in cui si trova.
- [ ] `M 13.2` blacklist (#69) — `/owner blacklist server-add` per un server dove sono presenti bot principale e almeno un worker musicale: escono tutti; il messaggio dice quanti. Reinvitare un worker in quel server: uscita all'ingresso del principale (il worker da solo non controlla ancora la blacklist: apri una issue se serve).
- [ ] `M 14.2` / `M 14.3` (#70) — passi:
  1. Con un account senza permesso lancia un comando di moderazione: messaggio chiaro, nessun «errore imprevisto» nel log del bot (solo una riga INFO).
  2. Prova un comando che fa `defer()` pubblico e poi fallisce (es. forzando un errore in sviluppo): il messaggio d'errore lo vede solo chi ha lanciato il comando e il «sta pensando» pubblico sparisce.
- [ ] `M 14.4` scheduler (#70) — pianifica un promemoria da 1 minuto e un tempban breve: eseguiti entro 30-60 secondi; con la tabella `scheduled_actions` controlla che `claimed_at` torni vuoto dopo l'esecuzione.
- [ ] `#145` premium (#145) — con il modulo Logging avanzato premium: aggiungi un server alla whitelist (`/owner premium whitelist-add`) e subito dopo genera un evento di log: il log arriva senza aspettare 60 secondi; rimuovilo dalla whitelist: smette subito.
- [ ] `#148` permessi dei gruppi per ruolo (OAuth2) — **provabile a metà**: l'indirizzo di ritorno c'è (stessa `/oauth/callback` del restore, `OAUTH2_REDIRECT_URI`) e il bottone-link sta sotto `/admin-bot setup attiva` senza categoria; manca ancora la scelta dei ruoli (nessuno chiama `imposta_ruolo`), quindi i passi 2-4 non sono ancora provabili. (1) autorizza il bot con il bottone di `/admin-bot setup attiva` con un admin vero e controlla la pagina «Autorizzazione salvata»; riaprire lo stesso link deve dare «già usato», e aprirlo con un altro account Discord «link per un altro account»; (2) scegli il ruolo admin: in Impostazioni → Integrazioni → iYokai → `/admin`, `/gestione`, `/admin-moduli`, `/admin-sicurezza`, `/admin-automod`, `/admin-log` compare quel ruolo; il ruolo mod su `/mod`, il ruolo ban su `/mod-ban`; (3) un membro senza permessi né ruolo non vede i gruppi; (4) cambia ruolo: il vecchio sparisce e le regole messe a mano dall'admin restano (una regola «nega» sul ruolo scelto diventa «consenti»); (5) revoca l'app dal profilo Discord: la scelta di un ruolo continua a funzionare e il bot dimentica il token (solo con la revoca vera, non con un errore temporaneo di Discord).
- [ ] `NF-04` bis esportazione (#75) — con un account di staff che ha scritto note, casi e preso in carico ticket di altri: `/utility privacy esporta` non contiene quelle righe né gli id dello staff; `event_log` senza `details`. Su un account con più di 5000 righe in una tabella il messaggio dice quale tabella è tagliata.
- [ ] `NF-04` bis DM di esportazione e cancellazione (#37) — l'approvazione manda un messaggio privato con il rapporto: prova con DM aperti e chiusi; titolare di un clan con altri membri (il clan passa al co-titolare o al più anziano e il messaggio lo dice) e titolare da solo (il clan sparisce; il canale/categoria Discord del clan resta da togliere a mano); due utenti con un ticket aperto nello stesso server chiedono la cancellazione: entrambe riescono.
- [ ] `NF-04` bis uscita e rientro (#19, #46) — (1) fai uscire il bot da un server con almeno un ban e un `/warn`; (2) a bot spento riaggiungilo (nessun `on_guild_join`) e riavvia: `guild_presence.left_at` e `purged_at` vuoti; (3) con `left_at` a 91 giorni fa e dati nel server, fai partire il giro e riaggiungi il bot nello stesso momento: i dati restano e `left_at` è vuoto; (4) dopo una cancellazione vera, rientra e lancia `/warn`: il numero del caso continua dopo il ban trattenuto, nessun errore; (5) un tempban in corso al momento della cancellazione conserva lo sban programmato.
- [ ] `M 14.10` impostazioni in memoria (#70) — cambia con un comando una impostazione letta spesso (es. il canale di un log con `/admin-log canale`) e subito dopo genera l'evento: arriva nel canale nuovo, non nel vecchio; due admin che cambiano la stessa impostazione insieme: l'ultimo vince e `/admin-bot-config history` mostra due voci coerenti.
- [ ] `M 14.12` chiavi esterne dei clan (#70) — sciogli un clan con membri, tesoreria e XP del mese: nessuna riga resta in `clan_members`, `clan_treasury_ledger`, `clan_monthly_xp` (controllo con una query a mano).
- [ ] Sincronizzazione comandi con i nuovi `/owner privacy` e `/utility privacy` (#75) — riavvia il bot e controlla nei log che la sync del server dell'owner riesca (nessun «max_value» rifiutato da Discord): `/owner privacy richieste|approva|rifiuta` compaiono, e `/utility privacy esporta|cancella` si vedono in un altro server. Rilancia `/utility privacy esporta` entro 60 secondi: risposta «Attendi N secondi…».
- [ ] `NF-04` ter cancellazione (#37) — l'utente ha un promemoria in coda e un tempban in corso: dopo l'approvazione il promemoria è sparito, lo sban programmato resta e il rapporto parla di «sban programmati».

**Note di rilascio (core):** la migrazione `0037` riscrive `event_log` (id a BIGINT): su una tabella con milioni di righe blocca la tabella all'avvio. Applicarla fuori orario o con il bot spento. La `0050` rifà la colonna calcolata `retain_for_security` di `moderation_cases` e l'indice dei ticket.

- [ ] `5.11` OAuth (#138) — con un account che ha autorizzato il ripristino utenti (`/admin-backup ripristino utenti`, token valido): `/mod-ban tempban ... duration:2m modo:Fuori, con invito e ruoli al rientro`. Risultato atteso: alla scadenza l'account rientra da solo (nessun invito usato) con i ruoli di prima; riga di log «Rientro: Automatico». Senza autorizzazione e senza «Creare invito» il comando si ferma prima del ban.
- [ ] `5.12` ter (#138) — `/mod-ban ban` su un account isolato, poi `/mod-ban unban`: l'account risulta sbannato davvero. Se Discord rifiuta di nascondere qualche canale, il moderatore legge quanti.
- [ ] Dati (NF-04, F5) — quando il registro esisterà: `rank_card_prefs` deve comparire in esportazione e cancellazione.
- [ ] `M 15.1` + `M 15.2` (#71) — passi (serve `PIXABAY_API_KEY` nel `.env`):
  1. `/immagini animal specie:Cane` e `/immagini search-image query:gatto`.
  2. Rifai `/immagini search-image query:gatto` subito: poi dopo 10 secondi, con le stesse parole.
  3. `/immagini search-image` con 101 caratteri nel testo.
  Risultato atteso: nessun "L'applicazione non ha risposto"; la ricerca arriva come immagine allegata (non collegata) con la riga "Immagine da Pixabay" che apre la pagina giusta; il passo 2 subito dopo dice di aspettare; la stessa ricerca ripetuta usa la cache (nel log una sola chiamata a Pixabay); Discord rifiuta il testo oltre 100 caratteri.

### Musica F2 (#64, D10) — ramo `feat/r3-mus`

Prima: Lavalink 4.2.0 o successivo raggiungibile (`deploy/lavalink/README.md`), `LAVALINK_NODES` nel `.env` con almeno un nodo pubblico (facoltativo), i 5 token musicali, un server con tutti e 5 i bot musicali invitati. Per ogni prova guarda anche i log (righe `iyokai.music`).

- [ ] `M 8.1` audio dai worker (#64) — in un canale vocale: `/music play` con un titolo. Poi, dallo stesso server ma da un SECONDO canale vocale, un altro utente fa `/music play`. Risultato atteso: si sente la musica da ENTRAMBI i bot musicali (due bot diversi, nomi diversi nel canale), non solo dal primo. Nei log, ogni nodo ha l'identificatore `…@w1`, `…@w2`, `…@main`. Se non si sente nulla dai worker, la D10 non è risolta: riapri #64.
- [ ] `M 8.6` / `M 8.7` due canali nello stesso server (#64) — mentre suonano i due canali: `/music coda mostra` da ciascun canale mostra la sua coda; `/music skip` dal canale A salta solo il brano di A. Un utente in un terzo canale vocale (o che sta in A ma comanda dal canale B) riceve «devi essere nel suo stesso canale» per skip, stop, pause, resume, disconnect.
- [ ] `M 8.2` nodo morto (#64) — metti in `LAVALINK_NODES` come PRIMO un indirizzo che non risponde e riavvia: il bot parte, gli altri nodi si collegano (log «non raggiungibile: scartato» solo per quello), `/music play` funziona. Spegnendo il bot, nei log non restano sessioni aperte.
- [ ] `M 8.11` versione (#64) — collega un Lavalink 4.1 (o un nodo pubblico vecchio): nei log «scartato: versione 4.1.x sotto la 4.2.0»; il bot usa gli altri nodi. `python3 scripts/check_lavalink_nodes.py` segnala lo stesso nodo.
- [ ] `M 8.4` brani locali (#64, #47) — con `deploy/lavalink/` avviato e un `.mp3` in `MAIN_RADIO_LOCAL_FOLDER`: `/owner-radio add-local filename:<file>`. Risultato atteso: la traccia viene aggiunta con titolo e durata giusti (non una ricerca su YouTube). `add-local filename:../x.mp3` e `add-local filename:sub/x.mp3` → «Nome file non valido». Con Lavalink spento: messaggio chiaro, nessuna riga salvata.
- [ ] `M 8.5` radio in canale vuoto (#64) — `/owner-radio start` in un canale, poi esci dal canale e aspetta oltre 5 minuti e oltre 3 brani: il bot principale resta e continua a suonare (nessun «scollegato per inattività»).
- [ ] `M 8.8` radio all'ingresso (#45) — con la playlist della radio non vuota, sposta/porta il bot principale in un canale vocale senza usare `/owner-radio start` (es. dopo un riavvio con il bot ancora nel canale): la radio parte da sola, nel punto in cui si trova l'orologio condiviso (stesso punto di un altro server che ascolta). Se il canale non è raggiungibile non succede nulla e nel log c'è l'errore.
- [ ] `M 8.14` canali particolari (#64) — `/music play` da un canale palco → messaggio «canale palco»; da un canale con limite utenti pieno (bot senza «Sposta membri») → messaggio «canale pieno»; con Discord lento/bloccato → messaggio sul tempo scaduto. In tutti i casi il worker torna libero (subito un altro `/music play` altrove funziona).
- [ ] `M 8.12` / `M 8.13` worker (#64) — nei log di avvio gli intent dei 5 worker sono solo `guilds` e `voice_states`. (Il passaggio a più shard si vede solo oltre 2.500 server: nessuna prova possibile ora.)
- [ ] `M 8.15` titoli lunghi (#64) — `/music play` con un video dal titolo molto lungo, poi `/music nowplaying` e `/music coda mostra`: nessun errore, titolo troncato con «…». `/owner-radio list-tracks` con più di 80 brani: l'elenco ha i bottoni Precedente/Successiva e ogni pagina si legge.
- [ ] Catalogo MUS (#126) — `/music join` (entra senza suonare), `/music play query:… in-cima:True` (il brano è il primo in coda), `/music coda salta-a numero:3`, `/music previous`, `/music history`, `/music coda mostra` e il campo «Chi ha messo cosa», `/music shuffle solo-miei:True`. Risultato atteso: ognuno fa quel che dice e la coda resta coerente.
- [ ] Impostazioni musicali (#126) — `/admin-musica impostazioni volume-massimo:80`, poi `/music volume set level:150` → 80. `durata-massima:5` e `/music play` di un megamix → rifiutato. `canale-vocale:#x` e `/music play` da un altro canale → rifiutato; `tutti-i-canali:True` toglie la restrizione. `resta-a-coda-finita:True`: a coda finita il bot resta oltre i 5 minuti. `/admin-musica riepilogo` mostra tutto.
- [ ] Sicurezza delle ricerche (#64) — `/music play query:/etc/passwd`, `query:local:x`, `query://audio/local/x.mp3`, `query:file:x` → «ricerca non valida», nessun worker assegnato (riprova subito `/music play` con un titolo: funziona). `query:http://127.0.0.1:2333/v4/info` e `query:http://169.254.169.254/` → «Nessun risultato», nei log «URL musicale rifiutato». Un link `https://` pubblico a un `.mp3` suona.
- [ ] Worker scollegato o spostato (#64) — mentre suona un worker: un admin lo trascina in un altro canale vocale. Risultato atteso: la sessione lo segue (`/music coda mostra` dal nuovo canale funziona). Poi lo disconnette a mano dal canale: lo slot si libera (un altro `/music play` può riusare lo stesso worker).
- [ ] Resta-a-coda-finita (#126) — `/admin-musica impostazioni resta-a-coda-finita:True`; fai finire la coda e lascia il canale VUOTO: il bot esce comunque dopo qualche minuto; con almeno una persona nel canale resta oltre i 5 minuti.
- [ ] Playlist oltre la durata massima (#126) — `durata-massima:5`, poi `/music play` con una playlist che ha anche brani lunghi: entrano solo quelli corti e il messaggio dice quanti sono stati scartati; con una playlist tutta di brani lunghi: nessuna entrata del bot, messaggio sulla durata.
- [ ] `/music join` fuori dal canale permesso (#126) — `canale-vocale:#x`, poi `/music join` da un altro canale: rifiutato, nessun bot entra; da `#x` entra.

**Domanda per l'owner:** vuoi `/music remove` (e la ricerca dentro `/music coda mostra`)? Oggi sono TOLTI perché SPEC §9.4 li dichiara permanentemente scoperti per tua richiesta esplicita. Se li vuoi, va cambiata la SPEC e il codice (rimessi in un solo commit: la logica era già scritta e provata).

**Note di rilascio (musica):** la migrazione `0060` cambia la chiave di `music_sessions` in (server, canale). Le righe vecchie si svuotano comunque all'avvio. Nodi pubblici: nel codice non ce ne sono più, vanno messi in `LAVALINK_NODES`. Variabile nuova: `LAVALINK_LOCAL_ROOT`.

### Musica — giro r6 (#90, #106, #64, #126) — ramo `feat/r6mus`

Prima: come sopra (Lavalink 4.2.0+, 5 bot musicali invitati **con il link nuovo**, che aggiunge «Usare la soundboard»), modulo musica attivo, `sources.http: true` nel Lavalink proprio. Migrazioni `0170` e `0171`.

- [ ] `M 8.16` defer (#64) — con un nodo lento (o un nodo pubblico lontano): `/music skip`, `stop`, `pause`, `resume`, `volume set|up|down`, `disconnect`. Risultato atteso: compare «sta pensando…» e poi la risposta; mai «L'applicazione non ha risposto».
- [ ] `MUS-056` bot sordo (#126) — dopo `/music play` il bot musicale nel canale ha l'icona delle cuffie barrate. La musica si sente normalmente.
- [ ] `MUS-009` allegato (#126) — `/music play allegato:<un .mp3>` → il file suona. Con un `.png` → «deve essere un file audio o video». Senza titolo né allegato → messaggio che lo chiede.
- [ ] `NF-19` canale richieste (#90) — `/admin-musica canale-richieste canale:#richieste`: nel canale compare il player con 5 bottoni. Da un canale vocale scrivi un titolo in `#richieste`: il tuo messaggio sparisce, compare «➕ Aggiunta…» che sparisce dopo 15 secondi, il player mostra il brano e la coda. Allega un `.mp3`: entra in coda. Fuori dal vocale: «Entra in un canale vocale». Prova i bottoni Pausa (due volte), Salta, Mescola, Ripeti (tre volte: brano, coda, spenta), Stop: ognuno risponde solo a te e il player si aggiorna entro 5 secondi. Da un altro canale vocale i bottoni dicono «devi essere nel suo stesso canale». Riavvia il bot: i bottoni del vecchio messaggio funzionano ancora. Cancella a mano il player: al prossimo brano ne compare uno nuovo. Senza il permesso «Gestisci messaggi» il comando avvisa che i messaggi non saranno cancellati. `disattiva:True` toglie canale e player.
- [ ] `NF-19` playlist (#90) — con 3 brani in coda: `/music-playlist salva nome:Prova` → «3 brani». `/music-playlist elenco` la mostra con durata. In un ALTRO server: `/music-playlist carica nome:Prova` (autocompletamento) → i 3 brani in coda e suonano. `esporta` → arriva un `.json`; un secondo account fa `importa file:<json> nome:Copia` e poi `carica` → suona. `elimina` la toglie. Con 25 playlist la ventiseiesima è rifiutata.
- [ ] `NF-35` effetti sonori (#106) — mentre suona la musica: `/music suono nome:` (autocompletamento con i suoni del server e di Discord). Risultato atteso: si sente il suono sopra la musica, la musica non si ferma, il bot torna «sordo» dopo qualche secondo. In un canale senza bot musicale: entra un bot libero, suona ed esce dopo circa 8 secondi (e lo slot si libera: subito dopo `/music play` funziona). Due suoni di fila → «Aspetta ancora…». Bot musicale senza «Usare la soundboard» nel canale → messaggio sul permesso.

**Note di rilascio (musica r6):** re-invitare i 5 bot musicali con il link di `/music play` (istanze esaurite) per dare «Usare la soundboard», oppure aggiungere il permesso a mano al loro ruolo. Il canale delle richieste usa l'intent «Message Content» del bot principale (già acceso).
## Backup e restore — passaggio `feat/r3-bak` (#68)

Servono: il server principale di prova, **iYokai**, **iYokai Creator** (con `YOKAI_CREATOR_TOKEN`), un secondo account admin e un account senza permessi. Un bot non può creare server: lo crea l'admin.

- [ ] `12.1` / `12.2` / `12.9` (#68) — collegamento e copia vera. Passi:
  1. Nel server principale: `/admin-backup main`, poi `/admin-backup crea modello:True`.
  2. Crea a mano un server nuovo (anche dal link modello). Invita iYokai e iYokai Creator con i due link. Controlla nel selettore dei permessi che compaia «Creare espressioni».
  3. Nel server nuovo: `/admin-backup collega codice:<codice>`. Prima prova un codice sbagliato, poi uno già usato, poi (dopo 24 ore o con la data cambiata nel database) uno scaduto.
  4. Aspetta il DM «Backup pronto» al proprietario del server principale.
  Risultato atteso: struttura, ruoli e permessi uguali; nessun doppione se si è partiti dal modello; il Creator **resta** nel server di backup; codice sbagliato/usato/scaduto rifiutati con un messaggio; un account senza «Amministratore» rifiutato; il Creator assente nel server nuovo dà il messaggio che spiega come invitarlo.
- [ ] `12.4` (#68) — gerarchia dei ruoli. Passi: confronta l'ordine dei ruoli nei due server (il ruolo del Creator deve stare **in alto**). Risultato atteso: ordine identico; se il Creator è in basso, il riepilogo dice «Ordine dei ruoli non impostato».
- [ ] `12.5` (#68) — server principale con boost e canale vocale a 384 kbps, backup senza boost. Risultato atteso: copia riuscita, bitrate ridotto al massimo del server di backup, nessun errore.
- [ ] `12.6` (#68) — un canale con 15 webhook. Risultato atteso: nel backup 14 webhook copiati + «iYokai Mirror»; il riepilogo cita 1 webhook oltre il limite; il mirror funziona in quel canale. Rilancia la copia: nessun secondo «iYokai Mirror».
- [ ] `12.7` (#68) — un account con nome «Discord Fan» scrive nel principale. Risultato atteso: il messaggio compare nel backup con il nome «disc0rd Fan».
- [ ] `12.8` (#68) — un canale chiamato `___hidden___` (o che il bot non vede). Risultato atteso: saltato; il riepilogo dice quanti e di dare al bot il permesso di vedere tutti i canali.
- [ ] `12.13` (#68, BUG-34) — nel server di backup collegato: `/admin-backup promuovi`, poi `/admin-backup ripristino utenti server_di_origine:<id del vecchio main>`. Risultato atteso: il restore parte (prima rifiutava); un terzo server resta rifiutato.
- [ ] `12.10` (#68) — token OAuth salvato con scadenza nel passato (database di prova, solo la data) e refresh token vero. `/admin-backup ripristino utenti`. Risultato atteso: l'utente viene aggiunto con il token rinnovato; con refresh token revocato riceve il DM di consenso.
- [ ] `12.11` (#68) — restore con molti utenti (30+ in snapshot, DM aperti). Risultato atteso: pausa visibile tra un DM e l'altro, nessun errore 429 non gestito, conteggi che contano solo gli esiti riusciti, un solo riepilogo finale (anche oltre i 15 minuti: finisce nel canale).
- [ ] `12.15` (#68) — metti in `OAUTH_ENCRYPTION_KEY` due chiavi separate da virgola (nuova, vecchia). Risultato atteso: i token vecchi si leggono ancora, i nuovi si scrivono con la prima; una riga rovinata a mano nel database non ferma il restore (avviso nel log, richiesta di nuovo consenso).
- [ ] `#46 D / #15` (#46) — da un terzo server: `/admin-backup ripristino utenti` con l'ID di un main che non ti ha come backup. Risultato atteso: rifiutato.

### Correzioni del cacciatore-bug — stesso ramo (#68)

- [ ] Permessi del Creator (#68) — nel server principale un ruolo «Mod» con «Espellere membri» e un ruolo sopra il Creator. Invita il Creator col link di `/admin-backup crea` (senza Amministratore) e collega. Risultato atteso: copia finita; il riepilogo dice «Ruoli con permessi che il Creator non ha» e «Ruoli sopra quello del Creator, non aggiornati»; con Amministratore al Creator, nessuna delle due righe e permessi identici. (Non provabile senza Discord: se Discord rifiuta ancora, annotare quale permesso.)
- [ ] Collegamento (#68) — un secondo admin prova a usare il codice di un altro: rifiutato. Un server già backup di un altro main, o un main che ha già un backup: rifiutato. Due codici insieme: il secondo rifiuta finché la copia è in corso.
- [ ] Restore (#68) — lancia `/admin-backup ripristino utenti` due volte insieme: il secondo dice «ripristino in corso». Rilancialo dopo la fine: chi ha già ricevuto il DM (ultimi 7 giorni) è contato in «Già contattati di recente», nessun DM doppio. Un utente bannato con riga rovinata a mano non riceve nulla.
- [ ] Ingresso (#68) — fai rientrare iYokai in un server di backup in blacklist: esce. Rientro in un backup normale: nessun benvenuto, ma `left_at` azzerato.

## Backup — giro r7 (`feat/r7bak`: #68, #121, #110, #46)

Servono: due server di prova dello **stesso owner** (A e B), iYokai in entrambi, un account admin non owner, un account membro con DM aperti.

- [ ] D25 — Il gruppo `/admin-backup` compare nel menu (`/admin-bot backup` non c'è). Risultato atteso: un account senza «Amministratore» non lo vede.
- [ ] `12.12` / `12.14` (#68) — in A (con `/admin-backup main`): `/admin-sicurezza-verifica setup`, verifica col membro. Risultato atteso: dopo l'esito, il messaggio «Questo server ha un backup…» con «Sì, avvisami / No, grazie». Con `/admin-backup ripristino modo modalita:OAuth al momento della verifica` compare anche il link OAuth; aprirlo salva il consenso («Autorizzazione salvata»). In modalità reazione la proposta arriva in DM. Poi `/admin-backup ripristino utenti` dal backup: chi ha detto «No» o non ha risposto non riceve DM e il riepilogo lo conta in «Non contattati (nessun consenso ai DM)».
- [ ] `12.12` persistenza — ricevi la proposta (anche in DM, modalità reazione), riavvia il bot, poi clicca «Sì, avvisami». Risultato atteso: il clic funziona e il messaggio diventa «✅ Se il server dovrà essere ripristinato…».
- [ ] `12.16` (#68) — modalità «solo invito classico» in un canale dove il bot non può creare inviti. Risultato atteso: nessun DM, riepilogo con «Invito non creato».
- [ ] `12.17` / BKP-014/015 — in A: `/admin-backup salva nome:prova ban:True membri:True messaggi:20`, poi `/admin-backup lista`. Risultato atteso: copia con data; al massimo 10 copie (l'undicesima rifiutata).
- [ ] BKP-018 — come admin non owner: `/admin-backup carica copia:<n>`. Risultato atteso: rifiutato («solo l'owner carica»). Da owner: `/founder backup permessi livello:Gli admin creano e caricano`, poi l'admin riprova: menu delle parti.
- [ ] BKP-018 gerarchia — livello «Gli admin creano e caricano»; l'admin non owner ha come ruolo più alto «Mod». Carica una copia con ruoli e membri che comprende «Mod» e un ruolo sopra «Mod». Risultato atteso: quei ruoli non cambiano permessi né posizione e non vengono dati a nessuno; nessun ruolo nuovo finisce sopra «Mod»; il riepilogo lo dice. Lo stesso caricamento fatto dall'owner li tocca.
- [ ] BKP-009/010/037 — in B (server vuoto, copia esportata da A con `/admin-backup esporta cosa:Struttura del server`): `/admin-backup importa file:<json>`, scegli ruoli + canali + messaggi, «Carica»; subito `/admin-backup stato`, poi `/admin-backup annulla`. Risultato atteso: percentuale che sale, poi «annullato» e ciò che era fatto resta; ricaricando, nessun doppione (stesso nome = riusato) e messaggi solo nei canali ancora vuoti; un file modificato a mano con `"versione": 9` rifiutato senza toccare il server.
- [ ] BKP-033/034/036 — `/admin-backup esporta` con «Tutti i canali» in CSV, «Un ruolo», «Ban con i motivi», «Reazioni a un messaggio» (link). Risultato atteso: file corretti, apribili in un foglio di calcolo.
- [ ] NF-39 modelli — in A: `/admin-backup modello azione:Pubblica copia:<n>`; in B: `/admin-backup modello azione:Usa codice:<codice>`. Risultato atteso: nel menu non ci sono ban, membri e messaggi; `ritira` rende il codice inutilizzabile.
- [ ] NF-39 sincronia — owner di A e B: in A `/founder backup sincronia azione:Attiva server:<id di B>`. Banna un account di prova in A: bannato anche in B, una sola volta. Sbannalo in B: sbannato in A. Dai un ruolo «Vip» (esiste con lo stesso nome in B) a un membro presente in entrambi: lo riceve anche in B. Risultato atteso: nessun ciclo di ban/sban; con un admin non owner il comando è rifiutato.
- [ ] BKP-024/025 — `/admin-backup copia canale` su una categoria con 3 canali; `/admin-backup copia ruolo permessi_canali:True`. Risultato atteso: categoria e canali copiati con i permessi; ruolo nuovo con gli stessi permessi nei canali.
- [ ] BKP-026/027/013/016 — `/admin-backup chat salva quanti:30` in un canale con un'immagine e un messaggio fissato; `/admin-backup chat carica` in un altro canale entro un giorno e poi dopo qualche giorno. Risultato atteso: messaggi in ordine con nome e avatar, immagine come file (il primo giorno) o come link (dopo), il fissato di nuovo fissato. Lo stesso nella copia iniziale del server di backup (`/admin-backup collega`).
- [ ] BKP-019 — `/admin-backup registro`. Risultato atteso: tutte le azioni sopra, con chi e quando.

## Utilità — passaggio `feat/r4-uti` (#66, #78–#82, #85, #87, #88, #97, #98, #105)

Servono: un server di prova con iYokai, un account admin, due account senza permessi, un secondo account per entrare e uscire.

- [ ] NF-07 (#78) — ruoli automatici. Passi: `/admin-bot setup attiva` per «Ruoli automatici»; `/admin-ruoli auto aggiungi ruolo:@A`, poi `... ruolo:@B ritardo_minuti:2`. Fai entrare un account nuovo. Risultato atteso: @A subito, @B dopo 2 minuti; `auto-elenco` mostra le due righe. Con un ruolo gestito da integrazione o sopra quello del bot: rifiutato con il motivo. Un bot aggiunto al server non riceve nulla.
- [ ] NF-07 (#78) — rientro. `/admin-ruoli auto ricorda attivo:True giorni:7`. Dai due ruoli a un account, fallo uscire e rientrare. Risultato atteso: riprende i ruoli (una volta sola; un secondo rientro non li ridà). Un ruolo tolto dal server nel frattempo o salito sopra il bot viene saltato senza errore.
- [ ] NF-07 (#78) — attesa. Con le regole di Discord (Membership Screening) attive: il ruolo arriva solo dopo l'accettazione. Con `Verify` attivo: arriva solo dopo il ruolo di verificato. Durante un raid (anti-raid in allarme) i ruoli slittano di 15 minuti.
- [ ] NF-08 (#79) — starboard. Passi: attiva «Starboard» in `/admin-bot setup attiva`; `/admin-moduli starboard imposta canale:#bacheca soglia:2`. Con due account metti ⭐ a un messaggio di un terzo. Risultato atteso: copia in #bacheca (testo, autore, link, prima immagine); un terzo ⭐ aggiorna il numero senza duplicare; il voto dell'autore e dei bot non conta. In un canale vietato ai minori nulla, finché non si cambia. Se tolgo al bot «Incorporare link» in #bacheca, `imposta` lo dice. Il post cancellato a mano non riappare.
- [ ] NF-09 (#80) / M 10.15 — comandi personalizzati. Passi: attiva «Comandi personalizzati»; `/admin-messaggi tag crea nome:regole testo:"Ciao {user}, {args}"`, `... crea nome:gioco testo:ok ruolo:@Giocatore azione:alterna pausa_secondi:30`; `/admin-messaggi tag prefisso simbolo:!`. Prova `/utility tag regole argomenti:"@everyone"`, `/utility tag gioco` due volte, e scrivere `!regole ciao` nel canale. Risultato atteso: risposta con la menzione dell'autore e senza ping a @everyone; il ruolo si dà e si toglie alternando; il secondo uso entro 30 secondi dice di aspettare (col prefisso tace); l'autocompletamento di `nome` mostra al massimo 25 voci. Con un ruolo sopra quello del bot `crea` rifiuta. `prefisso` senza simbolo lo spegne. Con `message_content` spento nel portale il prefisso non parte, lo slash sì.
- [ ] NF-10 (#81) — risposte automatiche. Passi: attiva «Risposte automatiche»; `/admin-messaggi risposte crea parola:ciao risposta:"Ciao {user}!"`, poi `... parola:regole risposta:x modalita:esatta canale:#generale`. Un secondo account scrive «ciao a tutti», «ciaone», «regole» in #generale e altrove. Risultato atteso: risponde (come risposta al messaggio, senza ping) solo a «ciao» come parola intera; «regole» solo se il messaggio è esattamente quello e nel canale scelto; una seconda frase entro 10 secondi nello stesso canale non fa rispondere; un bot non fa scattare nulla. `/admin-messaggi risposte elenco` elenca i numeri, `risposta-elimina` li toglie (entro 30 secondi la cache si aggiorna; subito dopo il comando sì).
- [ ] NF-11 (#82) + RUO-018..021 (#123) — immagine di benvenuto. Passi: `/admin-benvenuto messaggio` con testo `Ciao {user}, sei il {ordinal} (id {userid}, {displayname}, server {serverid})`; `/admin-benvenuto immagine attiva:True modello:viola titolo:"Benvenuto!"`; `anteprima welcome`; poi un secondo account entra. Prova anche `sfondo:` con un PNG da 2 MB, uno da 5 MB (rifiutato), un PDF (rifiutato), `forma_avatar:quadrato`, `colore_testo:#FF8800`, `togli_sfondo:True`. Risultato atteso: nel canale il testo con i segnaposto sostituiti e `benvenuto.png` (avatar, nome, «Membro n. …»), leggibile su ogni modello e sullo sfondo; nome con emoji senza quadrati vuoti; durante un raid (anti-raid in allarme) solo testo; con DM di benvenuto attivo il DM resta solo testo.
- [ ] NF-14 / M 10.8 (#85, #66) + RUO-050/051 (#123) — modalità dei menu di ruoli. Passi: `/admin-ruoli-menu crea` una volta per comportamento (`unique`, `verify`, `drop`, `binding`, `temp` con `durata_minuti:2`, `lock`; `reversed` solo con la modalità reazione) e `menu-aggiungi` tre ruoli; `/admin-ruoli-menu elenco` mostra gli ID. Con un account: unique = prendere un secondo ruolo toglie il primo; verify = cliccare di nuovo non toglie; drop = il bottone toglie e non dà; binding = dopo la prima scelta le altre sono rifiutate; temp = dopo 2 minuti il ruolo sparisce (controlla anche dopo un riavvio del bot); lock = tutto rifiutato; reversed = mettere la reazione toglie il ruolo, toglierla lo dà. `menu-accesso` con un ruolo ammesso e uno escluso: chi non ha l'ammesso, o ha l'escluso, riceve il rifiuto. `menu-modifica` cambia titolo/descrizione/comportamento del messaggio già pubblicato senza ripubblicarlo; se tolgo al bot il permesso di scrivere nel canale il menu resta com'era. Nota: con unique in reazione la reazione precedente resta sul messaggio (il ruolo si toglie, la reazione no).
- [ ] NF-17 (#88) — costruttore di embed. Passi: attiva «Costruttore di embed»; `/admin-messaggi embed crea nome:annuncio titolo:"Novità" descrizione:"Testo" colore:#FF8800 immagine:<https a un'immagine vera>`; `/admin-messaggi embed modifica nome:annuncio campo_nome:Quando campo_valore:Sabato campo_inline:True`; `/admin-messaggi embed pubblica nome:annuncio canale:#annunci`; poi `/admin-messaggi embed modifica nome:annuncio titolo:"Novità 2"`. Prova anche un titolo da 300 caratteri, un colore «rosso», un indirizzo `http://127.0.0.1/a.png` e `ftp://…`, 26 campi, `titolo:-` per toglierlo. Risultato atteso: anteprima privata uguale al messaggio pubblicato (immagine compresa); la modifica aggiorna il messaggio già pubblicato; i casi sbagliati sono rifiutati con il numero del limite senza salvare nulla; se cancello a mano il messaggio pubblicato, `/admin-messaggi embed modifica` lo dice e propone `/admin-messaggi embed pubblica`; nessun ping anche con @everyone nel testo.
- [ ] NF-16 (#87) — canali contatore. Passi: attiva «Contatori»; `/admin-moduli contatori crea tipo:membri` (senza canale: il bot ne crea uno vocale chiuso a tutti), poi `tipo:boost`, `tipo:online` e `tipo:obiettivo obiettivo:100 etichetta:"🎯 {n}/{target}"`; fai entrare/uscire un account. Risultato atteso: i nomi si aggiornano entro 10 minuti dal cambio e non più spesso (nessun errore 429 nel log; due rinomine a mano in 10 minuti rendono il giro seguente «in attesa» senza bloccare il bot); `online` usa una sola richiesta per server; con «Gestire i canali» tolto al bot su un canale scelto `crea` lo dice; cancellando il canale a mano il contatore sparisce dall'elenco al giro dopo; `elimina` lascia il canale. Con più di 5 contatori `crea` rifiuta.
- [ ] NF-26 (#97) — compleanni. Passi: attiva «Compleanni»; `/admin-moduli compleanni canale canale:#auguri` e `/admin-moduli compleanni ruolo ruolo:@Compleanno`; due account registrano la data di oggi (UTC) con `/utility-server compleanno imposta`; prova anche `30 2` (rifiutato) e `29 2`. Risultato atteso: entro 30 minuti un solo messaggio con entrambi i festeggiati, il ruolo a entrambi, tolto dopo 24 ore (anche dopo un riavvio del bot); nessun secondo messaggio all'avvio successivo dello stesso giorno; chi ha lasciato il server non compare; `rimuovi` cancella il dato (e `/utility privacy esporta` lo mostra prima). Il 29 febbraio in un anno non bisestile arriva il 28. Con il canale senza permessi `canale` rifiuta; se il canale diventa muto durante la giornata gli auguri si riprovano al giro dopo.
- [ ] NF-27 Inviti (#98): con il modulo `invites` attivo, entrare con un invito creato da A e controllare `/utility-server inviti utente` di A (+1 presenti); uscire e rientrare con l'invito di B sposta il conteggio su B; `/utility-server inviti classifica` mostra al massimo 10 righe e l'avviso sull'attribuzione. Provare 2 ingressi insieme da due inviti diversi: nessuno dei due deve essere attribuito (giusto o sconosciuto). Il bot ha bisogno di "Gestisci server".
- [ ] NF-34 (#105) — moduli e candidature. Passi: attiva «Moduli e candidature»; `/admin-moduli candidature crea nome:staff titolo:"Candidatura staff" canale:#candidature domande:"Nome|+Perché vuoi entrare?" ruolo:@Staff`; con un secondo account `/utility modulo nome:staff` (l'autocompletamento propone `staff`), compila, invia; riprova subito. Con un account staff clicca Accetta; riavvia il bot e ripeti con una seconda candidatura cliccando Rifiuta. Risultato atteso: la finestra ha 2 campi (il secondo lungo); in #candidature arriva un embed con le risposte e i bottoni, senza ping; la seconda candidatura in attesa è rifiutata; Accetta dà @Staff, scrive in privato al candidato (se ha i DM chiusi nessun errore) e toglie i bottoni; un secondo clic dice «già decisa»; i bottoni funzionano anche dopo il riavvio; chi non ha «Gestire il server» riceve il rifiuto. Con 6 domande, o una da 46 caratteri, `crea` rifiuta; dopo 10 moduli rifiuta. Togliendo al bot il permesso di scrivere in #candidature l'utente vede l'errore e può riprovare. `elimina` toglie anche le risposte.
- [ ] Utilità, correzioni del giro bug (`feat/r4-uti`): (1) starboard: un messaggio in un canale che @everyone non vede (staff, ticket) non va in bacheca; (2) menu di ruoli `unique`/`binding`: due clic rapidissimi su due bottoni danno un solo ruolo; ruolo `temp` ripreso prima della scadenza dura per tutta la nuova durata; (3) `/utility tag` con ruolo: la risposta compare anche se Discord è lento (defer); (4) `/admin-moduli contatori crea` su un canale che l'admin non può gestire è rifiutato; (5) un ruolo a tempo (menu o compleanno) non torna permanente dopo uscita e rientro con «ricorda ruoli»; un rientro con schermata di verifica ancora da accettare, o durante un raid, riceve i ruoli solo dopo; (6) chi esce e rientra con un altro invito è contato sul nuovo invito in `/utility-server inviti`.
- [ ] Utilità, correzioni della revisione capo (`feat/r4-uti`): (1) starboard: un messaggio in un thread privato non va in bacheca; `/admin-moduli starboard imposta` ha ora `nsfw` e `voto_autore`; (2) immagine di benvenuto: senza «Allega file» il testo esce lo stesso; (3) clic su un menu di ruoli con Discord lento risponde (defer); (4) `/utility tag` e risposte automatiche rifiutano parola o risposta fatte di soli spazi; (5) chi lascia il server perde il compleanno registrato.
## Livelli, economia e giochi — passaggio `feat/r4-liv` (#65, #86, #99, #111, #124, #125)

- [ ] `NF-15` ter (#86, LIV-005) — passi:
  1. `/admin-livelli xp daily:300 lavoro_min:10 lavoro_max:20 livello_massimo:3`.
  2. `/monete daily` e `/monete work`; poi fai salire un membro oltre il livello 3.
  3. `/level rank` di quel membro.
  Risultato atteso: daily dà 300 coin, work da 10 a 20; il membro si ferma al livello 3 senza altri annunci e la card dice «Livello massimo».
- [ ] `LIV-064..067 / LIV-041` (#124) — con due ruoli-premio (livello 5 e livello 10) e un membro al livello 10 con entrambi i ruoli:
  1. `/admin-livelli membro azione:Imposta il livello membro:@x valore:6`.
  2. `/admin-livelli membro azione:Azzera XP e livello membro:@x`.
  Risultato atteso: al passo 1 perde il ruolo del livello 10 e tiene quello del 5; al passo 2 li perde tutti. La risposta dice livello e XP prima e dopo, senza menzioni che notificano.
- [ ] `ECO-009 / ECO-011` (#125) — `/admin-economia monete azione:Togli coin membro:@x importo:99999` su un membro con pochi coin, poi `azione:Azzera il saldo`. Risultato atteso: il saldo arriva a 0, mai negativo; `/monete balance` di @x lo conferma.
- [ ] `NF-28` (#99) — passi:
  1. `/admin-giveaway avvia prize:Test duration_minutes:3 min_messaggi:3 ruolo_extra:@vip ingressi_extra:2 ruolo_bypass:@staff`.
  2. Con un account senza ruoli premi «Partecipa» subito: rifiutato (mancano i messaggi). Scrivi 3 messaggi in qualunque canale e riprova: entra.
  3. Con un account @vip: entra e il bot dice «Hai 3 ingressi». Con un account @staff: entra senza messaggi.
  4. `/admin-giveaway modello azione:Salva nome:prova premio:Test durata_minuti:2`, poi `azione:Avvia nome:prova inizia_tra:1`.
  Risultato atteso: l'annuncio elenca requisiti, ruolo che salta e ingressi extra; il programmato appare da solo dopo circa 1 minuto (al massimo 30 secondi di ritardo) con il bottone che funziona; alla fine i vincitori sono avvisati nello stesso canale (anche se è un thread o un post di forum).
- [ ] `NF-40` giochi (#111) — passi:
  1. `/giochi gioca gioco:Monetina puntata:50 scelta:Testa` più volte (aspetta 5 secondi tra una e l'altra), poi `gioco:Slot puntata:10` e `gioco:Dadi`.
  2. Con meno coin della puntata; poi due volte di fila senza aspettare.
  3. `/fun misura tema:coraggio`, ripetilo (stesso numero); `/fun misura tema:<un tema sulla religione>`.
  Risultato atteso: il saldo mostrato dopo ogni partita coincide con `/monete balance`; con coin insufficienti rifiuta senza togliere nulla; la seconda partita immediata dice di aspettare; la misura è stabile nel giorno; il tema vietato è rifiutato in privato.
- [ ] `NF-40` conteggio (#111) — passi:
  1. `/admin-moduli conteggio azione:Scegli il canale canale:#conta`.
  2. Con due account scrivete a turno 1, 2, 3; poi lo stesso account scrive due numeri di fila; poi un numero sbagliato; poi una frase qualsiasi.
  Risultato atteso: ✅ sui numeri giusti; ❌ e messaggio «ha rovinato tutto» sul doppio turno e sul numero sbagliato, con ripartenza da 1; le frasi non fanno nulla. `/admin-moduli conteggio azione:Stato` mostra ultimo numero e record. Dopo `Spegni` i numeri non contano più (fino a 60 secondi).
- [ ] `LIV-048/027/039`, `ECO-020` (#124, #125) — passi:
  1. Con due ruoli-premio e un moltiplicatore di canale, un membro normale usa `/level premi`: vede livelli, ruoli e moltiplicatori senza che nessuno venga menzionato.
  2. Fai salire di livello due account (anche con l'annuncio spento), poi `/level livelli-recenti`: compaiono, il più recente in alto.
  3. `/monete daily`, poi `/monete attese`: daily con l'ora in cui torna disponibile, work «disponibile ora».
  Risultato atteso: nessun errore nel log, nessuna menzione che suona.
- [ ] `NF-40` profilo come immagine (#111) — `/level profilo` con e senza presentazione lunga, con uno sfondo comprato equipaggiato e con lo sfondo con immagine di `/level rank`: esce un'immagine 800x360 leggibile, i badge stanno nel testo sopra l'immagine.
- [ ] `NF-40` profilo (#111) — passi:
  1. `/level collezione negozio`, poi `/level collezione compra oggetto:Stella` con coin sufficienti e con coin insufficienti.
  2. `/level collezione equipaggia tipo:Badge oggetto:Stella`, poi uno sfondo comprato.
  3. `/level profilo presentazione:Ciao a tutti`, poi `/level profilo membro:@altro`.
  Risultato atteso: le coin scendono del prezzo una sola volta (doppio clic rapido sul comando non paga due volte); il profilo mostra badge nel titolo, colore dello sfondo, presentazione, livello, posizione, coin e collezione; la presentazione di un altro non si può cambiare.
- [ ] `ECO-062 / ECO-064 / ECO-061 / ECO-069` (#125) — passi:
  1. `/admin-economia shop-add name:Raro price:50 scorte:2 ruolo_richiesto:@vip`, poi `/monete shop list`.
  2. Con un account senza @vip: `/monete shop buy`. Con due account @vip: compra il primo, il secondo; un terzo account @vip prova dopo.
  3. `/admin-economia shop-edit item_id:<id> price:80 scorte_illimitate:True`, poi un nuovo acquisto.
  4. `/admin-livelli negozio conferma:True`, poi `/monete shop buy`: premi «Annulla», ripeti e premi «Conferma» (anche due volte di fila).
  Risultato atteso: la lista mostra «rimasti 2» e il ruolo richiesto; senza @vip rifiuta senza togliere coin; dopo due acquisti dice «esaurito» senza addebito; dopo l'edit il prezzo nuovo vale solo per gli acquisti successivi; con la conferma attiva non si paga finché non premi «Conferma», e il secondo clic dice «Già fatto». Se il ruolo-premio non si può dare, scorte e coin tornano indietro.
- [ ] `LIV-063 / LIV-074 / ECO-016` (#124, #125) — passi:
  1. `/level leaderboard metric:XP period:Di sempre posizioni:50` in un server con più di 10 membri con XP.
  2. `/level calcola livello:10`, poi `/level calcola livello:10 member:@altro`.
  3. `/monete balance`.
  Risultato atteso: la classifica ha le pagine con ◀ ▶ (10 per pagina) e solo chi l'ha aperta le sfoglia; il calcolo dà XP, messaggi e minuti in vocale coerenti con `/admin-livelli mostra`; il saldo dice anche la posizione («#N in classifica»).
- [ ] `giro correzioni feat/r4-liv` (14/10) — passi:
  1. `/admin-livelli membro azione:Imposta il livello membro:@x valore:5000`: deve rifiutare (massimo 1000). Con `valore:1000` il bot risponde subito.
  2. Con un account staff che ha Gestisci server ma un ruolo basso: `/admin-livelli membro azione:Imposta il livello membro:@x valore:10` con un ruolo-premio più alto del suo: il ruolo NON arriva a @x.
  3. `/admin-giveaway avvia prize:Test duration_minutes:3 inizia_tra:1` in un canale dove il bot non può scrivere (o che poi elimini): dopo circa 1 minuto `/admin-giveaway programmati azione:Elenca` lo mostra con ⚠️ e il motivo; `azione:Annulla numero:<n>` lo toglie.
  4. `/admin-giveaway modello azione:Elenca` con molti modelli salvati: una sola risposta, mai un errore.
  5. `/giochi gioca` premuto due volte in fretta: una sola partita, l'altra dice di aspettare. Con il modulo Livelli spento: rifiuta.
  6. `/admin-livelli negozio conferma:True`, `/monete shop buy`, poi (altro account staff) `/admin-economia shop-edit item_id:<id> price:<altro>`, poi «Conferma»: «Il prezzo è cambiato», nessun addebito.
  Risultato atteso: come descritto in ogni passo; nessun errore imprevisto nei log.
## Ticket, ModMail, log e vocali — passaggio `feat/r4-tkt` (#84, #104)

Servono: un server di prova con il modulo `tickets` acceso, un account staff (Manage Server), un account normale con i DM aperti e uno con i DM chiusi.

- [ ] `NF-13` (#84) — pannelli e modulo. Passi: `/admin-ticket-pannelli crea nome:Supporto categoria:<cat>`, `modulo-aggiungi` due volte (una lunga, una facoltativa), `pannello-crea nome:Candidature`, `pannello-pubblica pannelli:Supporto, Candidature`. Con l'account normale premi «Supporto». Risultato atteso: si apre la finestra con le domande; lasciando vuota l'obbligatoria Discord/il bot rifiuta; inviando, nasce `ticket-NNNN` con le risposte nell'embed. «Candidature» (senza domande) apre subito il ticket (ma solo uno alla volta per utente).
- [ ] `NF-13` (#84) — bottoni dopo un riavvio. Passi: riavvia il bot e premi di nuovo un bottone del messaggio già pubblicato. Risultato atteso: risponde come prima (DynamicItem).
- [ ] `NF-13` (#84) — chiusura automatica. Passi: `/admin-ticket chiusura-auto pannello:Supporto minuti:5`, apri un ticket da quel pannello, scrivi un messaggio dopo 3 minuti, poi non scrivere più. Risultato atteso: dopo circa 5 minuti dal messaggio (non dall'apertura) il ticket si chiude da solo, arriva il transcript nel canale log e il canale sparisce. Il bot non tiene vivo il ticket con i propri messaggi. Riavvia il bot durante l'attesa: la chiusura avviene comunque.
- [ ] `NF-13` (#84) — voto. Passi: `/admin-ticket voto pannello:Supporto attivo:True`, chiudi un ticket con `/ticket close`. Risultato atteso: DM con 5 bottoni; premendo se ne usa uno solo (un secondo clic dice «già votato»); `/admin-ticket stats` mostra il voto medio. Con i DM chiusi il ticket si chiude lo stesso, senza errori.
- [ ] `NF-13` (#84) — utente che esce. Passi: l'account normale apre un ticket da un pannello ed esce dal server. Risultato atteso: il ticket si chiude e il canale viene eliminato.
- [ ] `NF-33` (#104) — ModMail. Passi: `/admin-ticket modmail attiva attivo:True categoria:<cat>`; con l'account normale (membro del server) scrivi in privato al bot. Risultato atteso: reazione ✅ al DM, risposta «Messaggio ricevuto», nuovo canale `modmail-<nome>` visibile solo allo staff con il tuo messaggio. Scrivi altri DM: vanno nello stesso canale. Un testo con `@everyone` non menziona nessuno.
- [ ] `NF-33` (#104) — risposta e chiusura. Passi: nel canale `/ticket rispondi testo:... anonimo:True`, poi `anonimo:False`; poi un messaggio normale scritto nel canale; poi `/ticket dm-chiudi motivo:risolto`. Risultato atteso: l'utente riceve «Staff di <server>» nel primo caso e il nome dello staff nel secondo; il messaggio normale NON arriva all'utente; alla chiusura l'utente riceve il motivo, il canale log riceve il transcript (con le note interne), l'utente non riceve nessun file; il canale viene eliminato dopo pochi secondi.
- [ ] `NF-33` (#104) — più server e blocco. Passi: con il bot in due server col ModMail acceso e l'account normale in entrambi, scrivi in privato. Risultato atteso: menu «In quale server vuoi scrivere?»; dopo la scelta si apre il canale in quello. `/admin-ticket modmail blocca utente:<lui>`: la conversazione aperta si chiude e nuovi DM non aprono nulla. Cancella a mano un canale ModMail: l'utente può riscrivere e ne nasce uno nuovo.
- [ ] `NF-33` (#104) — convivenza con l'appello dello spam-trap. Passi: un account bannato dallo spam-trap in un server A ed ancora membro di un server B col ModMail acceso scrive in DM. Risultato atteso: non si rompe nulla; segnala se arrivano due risposte (appello e ModMail) allo stesso DM.
- [ ] `#139` (parte senza AI) — risposte standard. Passi: `/admin-ticket risposte standard pannello:Supporto attive:True`; apri un ticket da quel pannello, scrivi una richiesta lunga (es. requisiti per l'affiliazione Twitch), da staff rispondi con testo e un file allegato, poi `/ticket close`. Risultato atteso: nel canale dei log arriva «Risposta standard #N (proposta)» con testo, parole chiave, allegato ricaricato e i bottoni Approva / Modifica / Scarta. Premi Modifica, cambia le parole chiave, poi Approva. Con un altro account apri un nuovo ticket dallo stesso pannello e scrivi la stessa richiesta con parole diverse ma lo stesso tema: il bot risponde subito con la risposta e l'allegato. Prima dell'approvazione la risposta non deve mai uscire. Riavvia il bot e premi i bottoni di una proposta vecchia: funzionano.
- [ ] `#139` (parte senza AI) — sollecito. Passi: `/admin-ticket sollecito pannello:Supporto minuti:2 ruolo:<ruolo>`; apri un ticket e non scrivere: dopo 2 minuti il bot chiede «Di cosa hai bisogno?». Rispondi con qualcosa che non ha risposta pronta: il bot chiama il ruolo (una volta sola). Prova anche scrivendo PRIMA del timer: allo scadere chiama subito il ruolo. Se lo staff risponde prima dei 2 minuti non deve scrivere nulla. Il timer deve funzionare dopo un riavvio.
- [ ] `LOG-009` / `LOG-007` / `LOG-008` / `LOG-013` (#119) — log di base e avanzati. Passi: con il modulo log acceso e un canale log scelto: (1) dal menu di Discord dai un timeout a un membro e poi toglilo; (2) con un account di prova cambia avatar, poi nome visualizzato, poi nome utente (Discord limita i cambi: usa un account di prova); (3) con il Logging Avanzato (premium) acceso apri un palco in un canale Stage, cambia l'argomento, chiudilo. Risultato atteso: righe «Timeout dato/tolto», «Avatar/Nome utente/Nome visualizzato cambiato» (una per server in comune col bot) e «Palco aperto/modificato/chiuso» nel canale dei log (tipo voce). Annota se `on_user_update` arriva davvero (serve l'intent dei membri) e se il cambio di avatar arriva con ritardo.
- [ ] `LOG-022` / `LOG-024` (#119) — `/admin-log ignora ruolo:@Bot-amici` poi scrivi con un utente con quel ruolo: il messaggio cancellato non compare nel log. `/admin-log ignora espressione:^!\w+` poi scrivi e cancella `!ping`: non compare; con `(a+)+$` il comando rifiuta e spiega perché.
- [ ] `TKT-047/048/049/056/058/069` (#120) — catalogo ticket. Passi: in un ticket `/ticket add ruolo:<ruolo>` (il ruolo vede il canale), `/ticket remove ruolo:<ruolo>`, `/ticket claim` poi `/ticket rilascia` e `/ticket passa collega:<staff>`, `/ticket transcript` (il file arriva solo a te, il ticket resta aperto), `/ticket close motivo:Risolto`. Risultato atteso: il motivo compare nel messaggio di chiusura e nel transcript; `/admin-ticket chiudi-tutti` con più di 25 ticket aperti ne chiude 25 e dice quanti restano.
- [ ] `VOC-001/002/003/004/005` (#127) — vocali temporanei. Passi: A crea il vocale, B entra, A esce: B esegue `/vocali claim` (diventa proprietario); `/vocali lock` poi `/vocali permit` a un terzo (entra comunque); `/vocali deny` su chi è dentro (viene espulso e non rientra); `/vocali nascondi nascosto:True` (un non presente non vede il canale); `/vocali bitrate kbps:384` su un server di livello basso (rifiuto col massimo consentito).
- [ ] `ModMail` (#104) — un solo gestore per DM. Passi: un account bandito dallo Spam Trap in un server A (con bot in B col ModMail acceso, account membro di B) scrive in privato al bot. Risultato atteso: risponde solo l'appello dello Spam Trap; in B non nasce nessun canale `modmail-*`. Poi un account senza ban scrive due messaggi di fila: arrivano tutti e due, in ordine, nello stesso canale. Con un account in blacklist del bot: nessun canale.
- [ ] `ModMail` (#104) — menu e chiusura. Passi: con due server col ModMail, due DM prima di scegliere dal menu (il secondo riceve un avviso, nessuna seconda tendina); blocca l'utente nel server scelto prima del clic (nessun canale); chiudi con `/ticket dm-chiudi` su un canale con molta storia: il transcript arriva intero (nomi veri di utente e staff) e il canale sparisce dopo. Senza canale log, il comando avvisa che il transcript non è stato salvato.
- [ ] `#139` (parte senza AI) — dati personali. Passi: chiudi un ticket dove l'utente ha scritto nome, e-mail e menzioni e lo staff ha risposto con `@utente`; nella proposta nel canale dei log non devono comparire; approva e apri un altro ticket con lo stesso tema: la risposta menziona il nuovo utente. Un secondo messaggio dopo la risposta pronta (staff assente) chiama lo staff. `/privacy` (esportazione e cancellazione) tocca la riga.
- [ ] `VOC-004` (#127) — `/vocali nascondi nascosto:True`: il proprietario e chi è già dentro restano nel canale e lo vedono; un altro utente non lo vede; il bot può ancora eliminarlo quando si svuota. `/vocali claim` fatto da due persone insieme: una sola diventa proprietaria.
- [ ] `LOG-024` (#119) — un filtro costoso (`a?a?a?a?a?aaaaa`) viene rifiutato; una modifica da `password: x` a `ok` con `/admin-log ignora espressione:password` non finisce nel log.
- [ ] `TKT` (#120) — due `/ticket close` insieme (due staff): un solo transcript, un solo voto in DM; un ticket classico (senza pannello) si chiude quando l'utente esce dal server; `/admin-ticket chiudi-tutti` manda un avviso ogni 5 ticket e nessuna menzione.
- [ ] `NF-13` (#84) — limite per utente. Passi: `/admin-ticket limite massimo:2`; con l'account normale apri due ticket, poi tenta il terzo; poi `limite massimo:1`. Risultato atteso: il terzo è rifiutato con «Hai già 2 ticket aperti»; con 1 il messaggio è quello del singolo ticket.
- [ ] `NF-33` (#104) — conferma del primo DM e scadenza. Passi: con il ModMail acceso in un solo server scrivi al bot in privato. Risultato atteso: nessun canale finché non premi «Invia»; «Annulla» scarta il messaggio. Con due server lascia scadere il menu (10 minuti) e riscrivi: compare un menu nuovo.
- [ ] `#139` — sicurezza. Nel DM/ticket scrivi un telefono con spazi o trattini e un IBAN: non compaiono nella proposta di risposta standard. Un sollecito con ruolo `@everyone` è rifiutato e nel ticket nessuno riceve un `@everyone`.
- [ ] `NF-29` (#100) — blocco totale. Passi: in un server di prova con canali testo, voce e una categoria esclusa (`/admin-sicurezza panico configura escludi_categoria:...`), `/mod-canali blocco attiva`; con un account normale prova a scrivere e a entrare in voce; poi `/mod-canali blocco togli`. Risultato atteso: scrivere e parlare bloccati, la categoria esclusa libera, livello di verifica al massimo e inviti chiusi; dopo `togli` tutto com'era (anche un canale che prima negava già Invia messaggi).
- [ ] `NF-29` (#100) — panico. Passi: `/admin-sicurezza panico configura aggiungi_ruolo:@Staff sblocco_minuti:5 automatico:True`; `/admin-sicurezza panico attiva`; un moderatore non fidato prova `/mod-sanzioni warn`; poi aspetta 5 minuti. Risultato atteso: ping a @Staff, `/mod` rifiutato al non fidato, riapertura da sola dopo 5 minuti. Poi forza un allarme anti-nuke (cancella canali sopra soglia con un account di prova): il panico parte da solo.
- [ ] `NF-29` (#100) — riavvio a metà. Passi: `/mod-canali blocco attiva` e riavvia il bot subito; poi `/mod-canali blocco togli`. Risultato atteso: i canali già toccati vengono riaperti.
- [ ] `NF-31` (#102) — phishing. Passi: `/admin-automod-filtri phishing enabled:True`; con un account normale scrivi `https://discord-nitro.xyz/ritira` e poi `https://discord.com/channels/1/2`. Risultato atteso: il primo è cancellato e l'autore va in timeout; il secondo resta. Con `PHISHING_LIST_URL` impostato (https) controlla nel log che il download non dia errori.
- [ ] `NF-18` (#89) — captcha a immagine. Passi: `/admin-sicurezza-verifica setup method:Button verified_role:@Verificato captcha_tipo:Immagine`, pubblica il pannello, premi «Verify» con un account di prova. Risultato atteso: messaggio privato al clic con l'immagine e il bottone «Scrivi il codice»; modulo con il campo; codice giusto = ruolo; tre errori o 3 minuti = nessun ruolo e nuovo clic per un codice nuovo. Controlla che le lettere si leggano su telefono.
- [ ] `AMD-002/003/005` (#116) — `/admin-automod-filtri forma-testo max_a_capo:3 max_lunghezza:200 max_spoiler:1`: un messaggio con 6 righe, uno da 300 caratteri e uno con due `||spoiler||` vengono cancellati; `0` spegne il limite.
- [ ] `VER-029` (#118) — `/admin-sicurezza-verifica opzioni log_compatto:True`: nel canale log ogni tentativo è una riga sola.

- [ ] `SIC-043` (#102) — log del phishing. Passi: `/admin-automod-filtri phishing enabled:True canale_log:#phishing`, scrivi `https://discord-nitro.xyz/ritira` con un account di prova. Risultato atteso: il messaggio sparisce e nel canale scelto compare la scheda con il link dentro il codice (non cliccabile); con un forum come canale nasce un post.
- [ ] `NF-29` (#100) — sblocco automatico a metà. Passi: `/admin-sicurezza panico configura sblocco_minuti:1`, `/admin-sicurezza panico attiva`; togli al bot il permesso «Gestire i canali» su un canale prima dello scadere. Risultato atteso: un solo avviso di fallimento negli allarmi; dopo aver ridato il permesso, entro un minuto il blocco si chiude da solo con un avviso di riuscita.
## Alert Kick, ruolo «in diretta» e opzioni — passaggio `feat/r5-fun` (#103, #129)

Servono: modulo avvisi acceso, `KICK_CLIENT_ID` e `KICK_CLIENT_SECRET` (e per Twitch le chiavi Twitch), un canale Kick o Twitch di prova che si può mettere in diretta, un canale di annunci, un ruolo di prova sotto il ruolo del bot.

- [ ] `NF-32` (#103) — Kick. Passi: `/admin-alert piattaforme kick kick:<canale> channel:#avvisi label:Prova`; vai in diretta e poi termina. Risultato atteso: entro circa 2 minuti arriva l'avviso con il bottone «Guarda» (link a kick.com), a fine diretta arriva il messaggio di chiusura. Senza le due variabili sul bot il comando avvisa che l'avviso resta inattivo. `/admin-alert piattaforme elenco` mostra `KK-N` (con «in diretta» mentre è attivo) e `/admin-alert piattaforme rimuovi id:KK-N` lo toglie.
- [ ] `NF-32` (#103) — ruolo «in diretta». Passi: `/admin-alert piattaforme ruolo-live ruolo:<ruolo>` (un ruolo sopra quello del bot deve essere rifiutato), poi `/admin-alert piattaforme opzioni id_avviso:KK-N membro:<tu>`. Vai in diretta. Risultato atteso: ricevi il ruolo; a fine diretta lo perdi. Senza «Gestire i ruoli» il bot non fa nulla e l'avviso parte lo stesso.
- [ ] `ALR-021/025/026/027/028` (#129) — opzioni. Passi: `/admin-alert piattaforme opzioni id_avviso:TW-N ruolo:<ruolo menzionabile> elimina:True fine:True annunci:True` con l'avviso in un canale di annunci. Risultato atteso: l'avviso menziona il ruolo (mai @everyone), ha il bottone «Guarda», è pubblicato nei server che seguono il canale; a fine diretta l'avviso sparisce e arriva il messaggio di chiusura senza menzione. Con un ruolo non menzionabile e un account senza «Menzionare @everyone» il riepilogo dice «non avvisato» e nessuno riceve la notifica. `azzera:True` riporta tutto ai valori di base.
- [ ] `NF-32` (#103) — `/admin-alert piattaforme guida-social` mostra la guida per TikTok, Instagram e X (nessun errore, solo chi lo usa la vede).

## Core — giro r5 (#122, #77, #93, #109, #141, #69)

- [ ] `CFG-004/005` storico (#122) — passi: cambia due impostazioni con due admin diversi (es. `/admin-log canale`), poi `/admin-bot-config history chi:@admin1`, `tipo:setting`, `dal:2026-10-01 al:2026-10-31`, `voce:<id>`, `come_csv:Sì`. Risultato atteso: l'elenco si restringe; `voce` mostra due blocchi «Prima» e «Dopo» solo a te; il CSV si apre in Excel (accenti giusti) e una voce che inizia con `=` esce con un apice davanti. Una data scritta male (`ieri`) dà un messaggio, non un errore.
- [ ] `CFG-008/009/010/018` politica dei comandi (#122) — passi (con un account senza «Gestisci server»): (1) `/admin-bot politica comando comando:fun meme` poi prova `/immagini meme`: risposta privata «spento»; rilancia con `acceso:Sì`: torna. (2) `/admin-bot politica canali regola:solo in questo canale:#bot`: fuori da #bot i comandi sono rifiutati, dentro funzionano; un admin del server non è bloccato. (3) `/admin-bot politica ignora utente:@prova`: il bot non risponde a @prova. (4) Prova a spegnere `admin setup`: rifiutato. (5) `/admin-bot politica diagnosi comando:fun meme` con il modulo spento: dice il modulo da accendere. (6) `/admin-bot politica elenco azzera:…` svuota. Controlla anche che le regole compaiano in `/admin-bot-config export` e tornino con `import`.
- [ ] `CFG-019` pulizia (#122) — cancella un canale usato come canale dei log, poi `/admin-bot-config pulisci` (anteprima: lista la chiave con la data di pulizia a 7 giorni), poi `subito:sì` con l'account proprietario (un admin è respinto) e il bottone; `/admin-bot-config history` mostra la modifica e `rollback` la annulla.
- [ ] `CFG-020` sincronizza (#122) — su un server che ha autorizzato i permessi dei comandi (link di `/admin-bot setup attiva`): togli a mano un permesso di un gruppo dalle impostazioni di Discord, `/admin-bot-config sincronizza`: torna com'era. Subito dopo un secondo lancio: attesa di 5 minuti. Senza autorizzazione: il messaggio dice di usare il link.
- [ ] `CFG-021` nickname (#122) — `/admin-bot-config nickname-bot nome:Prova`: il bot cambia nome nel server; senza argomento torna normale; senza il permesso «Cambia nickname» il messaggio lo dice.
- [ ] `CFG-046` info (#122) — `/utility info`: versione (commit), latenza, numero di server, link di invito che apre la pagina giusta; con `SUPPORT_SERVER_URL` nel `.env` compare anche il link al supporto.
- [ ] `NF-22` abbonamento Discord (#93) — **serve l'app verificata e uno SKU di prova**: crea l'abbonamento di server nel Developer Portal e acquistalo (modalità test) su un server di prova; metti lo SKU in `PREMIUM_SKU_ID`. Passi: (1) con `PREMIUM_ALPHA_UNLOCK_ALL=0` e un modulo premium, il comando è bloccato; (2) dopo l'acquisto `/admin-bot premium stato` dice «Abbonamento Discord attivo» e il comando funziona subito (evento `entitlement_create`); (3) elimina l'abbonamento: il comando si blocca di nuovo; (4) acquista mentre il bot è spento: all'avvio il log dice «Abbonamenti Discord allineati».
- [ ] `CFG-038` codici (#122) — `/owner premium grant module_name:tutti duration:Permanente` senza server: risponde con un codice `YOKAI-XXXX-XXXX-XXXX`; su un altro server `/admin-bot premium riscatta codice:…` sblocca i moduli; il secondo uso dello stesso codice è rifiutato; 5 codici sbagliati di fila bloccano per 10 minuti. Con `module_name:<un modulo>` e `guild_id` il comando concede direttamente.
- [ ] `NF-38` marchio (#109) — **serve un'applicazione Discord di prova**: crea l'app, copia il token del bot, imposta `OAUTH_ENCRYPTION_KEY`. Passi: `/admin-bot premium marchio azione:collega bot` → incolla il token nella finestra: il messaggio dà il link d'invito (mai il token); invita il bot; `azione:stato` dice «online»; `azione:testo di stato` cambia lo stato del bot; invitalo in un secondo server: esce da solo; `azione:spegni` lo porta offline, `accendi` lo riaccende; riavvia il bot principale: il bot del marchio torna online; con premium finito (togli la whitelist) dopo al massimo 30 minuti si ferma. **Limite noto:** i comandi rispondono ancora solo con iYokai.
- [ ] `#141` aggiornamento a caldo — con `ENABLE_HOT_PATCH=1`: (1) `/owner cog reload extension:cogs.utility.ping file:<ping.py con una riga cambiata>` → «Aggiornati 1 file», il comando cambia senza riavvio; (2) un file con errore di sintassi → «non compila», nulla cambia; (3) un cog che solleva errore all'avvio → «i file di prima sono stati rimessi» e il cog di prima funziona; (4) `commit:main` dopo aver unito un commit su `main`: aggiorna solo i file `.py` cambiati; un file di `core/` → «Serve il riavvio»; un commit non di `main` → rifiutato; (5) senza la variabile: «spento»; con un altro utente: rifiutato; (6) `registro:Sì` mostra chi, quando, file e commit. Le copie sono in `data/hot_patch/`.
- [ ] `NF-06` lingue (#77) — con Discord impostato in inglese i nomi dei comandi sono in inglese (`/admin-bot-config history`, `/utility policy`); `/utility lingua` e `/admin-bot lingua set` cambiano la lingua delle risposte; i messaggi nuovi di questo giro (politica, premium, marchio, info) escono nella lingua scelta.
- [ ] `D58` lingue in cartelle (#77) — `/utility lingua`: sotto la risposta c'è il bottone «Chiedi una lingua»; si apre un modulo (nome max 50, nota max 300); inviato, all'owner arriva un DM con lingua, utente e server; una seconda richiesta lo stesso giorno risponde «hai già chiesto»; con i DM dell'owner chiusi l'utente vede «non sono riuscito» e nel log c'è un avviso. Con Discord in inglese i nomi dei comandi restano inglesi (le altre lingue sono vuote: nessuna localizzazione nuova). Dopo il deploy `/owner` mostra i comandi senza errori di sincronizzazione.

## Motore AI — giro r6 (#95, #50, #132)

Prima di tutto: nel `.env` almeno un fornitore compatibile OpenAI (`AI_FORNITORI`, `AI_URL_<NOME>`, `AI_KEY_<NOME>`, `AI_MODELLO_<NOME>`, `AI_TIPI_<NOME>`, `AI_ADDESTRA_<NOME>=no`). Per le immagini un fornitore con il tipo `immagine` e `AI_MODELLO_IMMAGINI_<NOME>`.

- [ ] Senza fornitori — togli `AI_FORNITORI`, riavvia: il bot parte; `/ai traduci` risponde che l'AI non è configurata; `chiedi come si banna` dà la ricerca per parole; `/admin-ai stato` dice «Nessuno».
- [ ] Fornitore che addestra — metti `AI_ADDESTRA_<NOME>=si`: all'avvio il log dice «Fornitore AI scartato … D19» (mai la chiave).
- [ ] Consenso — `/admin-ai attiva acceso:Sì`: compare il testo del consenso; un altro admin non può premere il bottone; dopo «Acconsento» `/admin-ai stato` dice «accesa». `/admin-ai attiva acceso:No` spegne.
- [ ] `chiedi metti in timeout Mario per 10 minuti` — risposta «Assistente» con al massimo 3 comandi cliccabili (`/mod-sanzioni timeout`) e i valori da mettere. Con l'AI spenta torna la ricerca per parole.
- [ ] Menzione — `/admin-ai funzioni funzione:menzione acceso:Sì`, poi scrivi `@iYokai mi chiamo Luca`, poi `@iYokai come mi chiamo?`: risponde Luca (memoria corta); con `/admin-ai privacy memoria_minuti:0` non lo ricorda più. Nessun @everyone nella risposta anche se lo chiedi.
- [ ] Riassunto, spiegazione, stile — `/ai riassumi messaggi:50` (privato); `/ai spiega link:<link>`; `/ai stile argomento:la pizza`. Con `/admin-ai privacy livello:senza_messaggi` riassumi risponde che il server non manda messaggi all'AI e mostra i numeri del canale.
- [ ] Traduzioni — `/ai traduci testo:ciao lingua:en`; `/admin-ai traduzione canale:#int lingua:en`: un messaggio in italiano riceve la risposta 🌐, uno già in inglese no; `/admin-ai funzioni bandiere Sì` e reazione 🇫🇷 a un messaggio: traduzione che sparisce dopo 2 minuti; una seconda 🇫🇷 sullo stesso messaggio non la ripete.
- [ ] Immagini — `/ai immagina descrizione:un gatto samurai`: immagine con i bottoni; «Variazione» ne fa un'altra; «Ingrandisci» manda il doppio della risoluzione; un altro utente non può premere i bottoni. `/admin-ai limiti immagini_settimana:1`: la seconda immagine è rifiutata; `/admin-ai limiti prezzo_pacchetto:100` e `/ai pacchetto` scala le monete e permette altre immagini. `/ai ingrandisci immagine:<png>` funziona anche con l'AI spenta; un PDF è rifiutato.
- [ ] Lore e personaggi — `/admin-ai lore tema:yokai testo:Il santuario di Kitsune`; `/ai lore argomento:Kitsune` usa l'ambientazione. `/ai crea-personaggio`, poi `/admin-ai personaggio azione:installa nome:…`, poi `/ai personaggio nome:… messaggio:ciao`: risponde nel personaggio. Prima dell'installazione il personaggio non è disponibile.
- [ ] Base di conoscenza — `/admin-ai conoscenza aggiungi` (finestra), `elenco`, `togli numero:…`; `chiedi` usa le voci del server.
- [ ] Ticket — in un ticket aperto: l'utente usa `/ticket assistente` → risposta pubblica segnata come automatica; lo staff → bozza e smistamento visibili solo a lui. Fuori da un ticket: messaggio d'errore.
- [ ] Moderazione — `/admin-ai moderazione canale:#generale acceso:Sì avvisi:#staff`: un insulto pesante produce una segnalazione in #staff (gravità, motivo, link); nessuna azione automatica.
- [ ] Costruisci — `/admin-ai costruisci descrizione:community di un gioco con tornei`: anteprima di ruoli e canali; «Annulla» non crea niente; «Crea tutto» crea (togli al bot «Gestisci canali» e verifica il conteggio dei non riusciti).
- [ ] Limiti e conti — `/admin-ai limiti utente_giorno:1`: la seconda richiesta del giorno è rifiutata; `/admin-ai stato` mostra richieste e token del mese; l'owner vede anche tutti i server e le quote di oggi. Con `tetto_euro_cent:0` un fornitore con `AI_COSTO_<NOME>` > 0 non viene usato.
- [ ] Chiavi — metti una chiave sbagliata: entro un'ora arriva un messaggio privato all'owner con il nome del fornitore (mai la chiave); non si ripete finché non cambia qualcosa.
## Pannello web — giro r6 (#91, #93)

Servono: dominio con https e reverse proxy verso `WEB_BIND_HOST:WEB_PANEL_PORT`; nel `.env` `OAUTH2_CLIENT_ID`, `OAUTH2_CLIENT_SECRET`, `WEB_PANEL_SECRET_KEY` (32+ caratteri), `WEB_PANEL_PUBLIC_URL`; nel Developer Portal il redirect `WEB_PANEL_PUBLIC_URL/callback`. Un secondo account senza «Gestisci server».

- [ ] `24.1` accesso — senza le variabili il log dice «Pannello web spento». Con le variabili apri il sito, «Accedi con Discord»: Discord chiede solo «sapere chi sei». Tornato al sito vedi i server dove hai «Gestisci server» (o il ruolo admin del bot). Nel browser il cookie `__Host-iyokai_sessione` è HttpOnly, Secure, SameSite=Lax. Il secondo account non vede il server e `…/server/<id>` dà «Accesso negato».
- [ ] `24.1` permessi a ogni richiesta — con la pagina del server aperta togli all'account «Gestisci server»: al primo clic su «Accendi» la risposta è «Accesso negato» e niente cambia. Ridai il permesso: torna a funzionare.
- [ ] `24.3/24.4` stesse impostazioni — accendi un modulo dal pannello e usa subito un suo comando su Discord (funziona senza riavvio); `/admin-bot-config history` mostra la modifica con il tuo nome; cambia la lingua dal pannello: le risposte pubbliche cambiano lingua; scegli il ruolo admin del bot dal pannello e controlla `/admin-bot setup attiva` (stesso ruolo).
- [ ] `D28` ruolo admin del bot — con un account che ha «Gestisci server» ma non «Amministratore»: dal pannello scegli il ruolo admin → «serve il permesso Amministratore», niente cambia; lo stesso con `/admin-bot-config import` di un file con un `admin_role_id` diverso e con `/admin-bot-config rollback` di una voce che lo rimette. Ruolo mod e ban si scelgono lo stesso. Con «Amministratore» (o da proprietario) tutto passa.
- [ ] limite per IP dietro proxy — con `WEB_PANEL_TRUSTED_PROXY=127.0.0.1` (nginx sulla stessa macchina) 11 «Accedi» in un minuto da un telefono danno «Troppi tentativi», ma un altro dispositivo entra ancora; senza la variabile il limite è uno solo per tutti (lo dice `.env.example`).
- [ ] `24.7` premium (#93) — la pagina «Premium» del server mostra le stesse righe di `/admin-bot premium stato` e il link al negozio.
- [ ] wiki — `…/wiki` elenca i comandi, `?q=banna` trova i comandi di ban (`/mod-ban …`); con `WIKI_BASE_URL=<WEB_PANEL_PUBLIC_URL>/wiki` il bottone «Apri nella wiki» della ricerca comandi apre la pagina del comando.
- [ ] sicurezza — `curl -I` sulla home: ci sono `Content-Security-Policy`, `Strict-Transport-Security`, `X-Frame-Options: DENY`; nei log del bot non compaiono `code` né `state` del callback; 11 «Accedi» in un minuto danno «Troppi tentativi».

## Moderazione e sicurezza — giro r6 (#115, #116, #117, #118)

- [ ] `SIC-042` phishing — `/admin-automod-filtri phishing enabled:Sì accorciatori:Sì inviti_adulti:Sì`. Un messaggio con `https://bit.ly/…` viene cancellato; con `bit.ly` nella whitelist (`anti-link-domain`) passa. Un invito a un server con livello NSFW «esplicito» o nome con «NSFW» viene cancellato; l'invito del proprio server e un invito scaduto passano. Il log va nel canale del phishing con il link non cliccabile.
- [ ] `SIC-023…028` filtri all'ingresso — `/admin-sicurezza-antiraid filtro-ingresso filtro:Account troppo giovane azione:Kick messaggio_dm:"Servono 3 giorni"` con `account-age` alto: un account nuovo riceve il DM PRIMA del kick. `nomi-vietati operazione:Aggiungi schema:*free*nitro*` + filtro «Nome vietato» → timeout; un nome con `discord.gg/x` e il filtro pubblicitario → azione scelta. Invita un bot non verificato con il filtro dei bot a «Ban»: viene bannato. Nel canale degli allarmi compare «filtro all'ingresso».
- [ ] `SIC-029…035` raid — `/admin-sicurezza-antiraid join-rate max_joins:2 seconds:60 conta:Solo gli account sospetti`: tre ingressi normali non fanno scattare, tre senza avatar sì. `segnali account_vicini:3 margine_minuti:10` con tre alt creati insieme (o `nomi_simili:3` con «spam1/2/3»): raid. `lockdown-action:Ban degli account del raid` + `segnali retroattivo:Sì`: bannati anche i due entrati prima. `ping-ruoli ruolo_1:@Staff`: il primo allarme pinga, gli aggiornamenti no. `/admin-sicurezza-antiraid elenco ore:1` manda il file con tutti gli account.
- [ ] `SIC-037/038` — lo stesso account che entra in 4 server con iYokai in 10 minuti fa comparire «ingresso in molti server» nel canale degli allarmi (solo avviso). `/admin-sicurezza-antiraid segnala nota:prova` manda un DM all'owner del bot con il file degli ultimi ingressi.
- [ ] `MOD-001…006` massa — `/mod-ban massa ban utenti:"<@a> 123… 456…" reason:prova`: banna anche l'ID di chi non è nel server, salta chi è sopra di te con il motivo; un solo riepilogo nel mod-log, un caso per utente. `massa unban` dice «non è bannato» per chi non lo è. `/mod-ban massa kick`, `/mod-sanzioni massa timeout duration:10m`, `/mod-sanzioni massa warn`: DM a ciascuno, caso per ciascuno.
- [ ] `VER-008…013` — `/admin-sicurezza-verifica tempi promemoria_minuti:1 scadenza_minuti:3 azione_scadenza:Kick azione_fallita:Kick solo_sospetti:Sì`. Un alt nuovo entra e non si verifica: dopo 1 minuto DM di promemoria (con DM chiusi: avviso nel canale del pannello che sparisce in 15 s); dopo 3 minuti kick. Tre captcha sbagliati di fila: kick. Un account vecchio con avatar riceve subito i ruoli.
- [ ] `VER-010` — da membro non verificato `/utility verifica`: stesso percorso del bottone (modulo del captcha o ruoli subito); funziona anche con il panico attivo.
- [ ] `AMD-001…041` — `/admin-automod-filtri messaggi max_ripetuti:2 min_caratteri:3 max_link:3 finestra_link:30 max_menzioni:5 finestra_menzioni:30`: il terzo messaggio uguale, un «ok», il quarto link in 30 s e la sesta menzione su più messaggi vengono cancellati. `contenuto embed:Sì inoltrati:Sì estensioni_vietate:"exe bat"`: un inoltro con un link di phishing e un allegato `.exe` cancellati. `canale-media canale:#foto modo:Solo media`: un messaggio di solo testo sparisce. `actions-set violation:Messaggio troppo corto kick:Sì`: DM e kick.


### Dopo la revisione (cacciatore e revisore) — stesso ramo (r6)

- [ ] Tetto delle azioni in massa — **limite noto**: `/mod-ban massa ban` e `massa kick` si possono usare 2 volte all'ora per server (l'owner del server è esente). Il conteggio vive **in memoria**: un riavvio del bot lo azzera. Passi: come moderatore (non owner) tre `massa ban` di fila: il terzo è rifiutato; come owner passa.
- [ ] `AMD-019` anteprima — `contenuto embed:Sì` e `anti-link-domain` in lista nera con un sito che ha l'anteprima: scrivi solo il link coperto (`<https://…>` no, va lasciato visibile) di un sito permesso la cui anteprima contiene il dominio vietato; l'anteprima arriva un attimo dopo e il messaggio viene cancellato. Con anti-caps e `max_lunghezza:20` attivi, un link a una pagina con titolo lungo e in maiuscolo **resta**.
- [ ] `AMD-023` solo media — in un canale `canale-media modo:Solo media` uno sticker e l'inoltro di un messaggio con un'immagine restano; un testo semplice viene cancellato.
- [ ] `VER-012` finestra — `azione_fallita:Kick`: due captcha sbagliati, poi aspetta 24 ore (o sposta l'orologio del DB di prova) e sbagliane uno: **nessun** kick. Tre errori nella stessa giornata: kick.
- [ ] Massa e gerarchia — riavvia il bot senza scaricare i membri (o usa un membro mai visto dal bot): `/mod-ban massa ban` su un membro con un ruolo sopra il tuo viene **saltato** («sopra di te»), non bannato.

## iYokai Mod — giro r7 (#113, D15)

Serve: l'applicazione «iYokai Mod» nel Developer Portal (nessun intent privilegiato), il token in `YOKAI_MOD_TOKEN`, un riavvio. Un server di prova con un canale log, AutoMod e anti-raid accesi.

- [ ] senza token — `YOKAI_MOD_TOKEN` vuoto: il bot parte come prima; `/utility info` dice «iYokai Mod: Non configurato»; log, AutoMod, anti-raid e fine dei tempban li fa il principale.
- [ ] invito — con il token, `/utility info` in un server senza Mod mostra «Invita iYokai Mod» con il server già scelto e i soli permessi elencati (niente Amministratore, niente comandi). Dopo l'invito `/utility info` dice «Attivo in questo server».
- [ ] un log solo — con entrambi i bot nel server: entra ed esci con un account, cancella un messaggio, cambia un ruolo. Ogni log compare **una volta**, scritto da iYokai Mod. Un log con bottoni (avviso del raid) lo scrive il principale e i bottoni rispondono.
- [ ] azioni — una parola vietata dall'AutoMod (azioni delete + mute): il messaggio sparisce e il timeout nel registro di controllo è firmato da iYokai Mod. Un `/mod-ban tempban duration:1m`: alla scadenza lo sban lo firma Mod. Lo spam-trap banna con Mod. Un ban dell'anti-raid lo fa Mod. Un tempban in modo isolamento: alla scadenza ruolo tolto e ruoli ridati li firma Mod.
- [ ] riserva — togli a iYokai Mod il permesso «Bannare membri» (o mettilo sotto il ruolo del bersaglio): il ban dell'AutoMod lo fa il principale, una volta sola. Spegni Mod (kick dal server): tutto torna al principale senza riavvio. Togli a Mod «Inviare messaggi» nel canale log: i log li scrive il principale.
- [ ] anti-nuke — Mod non viene espulso quando entra (guardia «bot aggiunti» accesa) e i ban fatti da Mod non contano come attacco.
- [ ] `guild.me` di Mod con il solo intent «server»: nei log di avvio nessun errore e `/utility info` dice «Attivo» (se non lo dice, Mod non vede se stesso nel server: segnalarlo).

## Catalogo log — giro r7 (#119)

Serve: Logging Avanzato acceso, un canale log, il bot con «Visualizzare il registro» e «Leggere la cronologia».

- [ ] `LOG-005` — scrivi `discord.gg/qualcosa` in un canale: nel log «messaggi» compare «Invito scritto in un messaggio» con autore, canale e link al messaggio. Un canale in `/admin-log ignora` non lo registra.
- [ ] `LOG-006` — fissa e togli dai fissati un messaggio: due righe con chi l'ha fatto, il canale e l'autore del messaggio.
- [ ] `LOG-012` — da moderatore scollega un membro da un vocale e spostane un altro: «Scollegato da un moderatore» e «Spostato da un moderatore» con il tuo nome. Un secondo spostamento subito dopo non fa una riga nuova (Discord unisce le voci): limite noto.
- [ ] `LOG-017` — `/admin-log eventi`: il menu mostra 24 eventi tutti accesi. Togli «Ingressi nel server» e conferma: un ingresso non compare più nel canale (ma resta in `/admin-log cerca utente`). «Predefinito» spegne solo «Microfono e audio spenti da soli»; «Niente» spegne tutto; «Tutto» riaccende. Un altro moderatore non può usare il menu aperto da te.
- [ ] `LOG-027/030` — cancella due messaggi in #generale, poi `/admin-log archivio-canale canale:#generale messaggi:500`: arriva un file `.txt` con i messaggi in ordine di tempo e i due cancellati segnati `[cancellato]`. Con un account che non vede #generale il comando dice «Non puoi leggere la cronologia». Con 20.000 messaggi arrivano più file, ognuno sotto i 10 MiB.
- [ ] `§18.1` — `/admin-log canale` non cambia il mod-log: un warn scrive il caso nel mod-log di sempre; cancella il canale del mod-log e dai un altro warn: il proprietario riceve **un** DM di avviso, non uno per caso. Stesso per il canale dei log dell'AutoMod.

## Catalogo ticket e AI dei ticket — giro r8 (#120, #139)

Serve: un pannello (`/admin-ticket-pannelli crea`), una categoria di riserva, un ruolo «squadra», un ruolo «osservatori», due account staff e un account utente. Per la parte AI: `/admin-ai attiva` e un fornitore nel `.env`.

- [ ] `TKT-007/008` — `/ticket apri pannello:Supporto motivo:prova`: si apre il ticket col campo «Motivo» (se il pannello ha il modulo, prima compare la finestra). Da staff `/ticket apri utente:@utente`: il ticket è dell'utente, con «Aperto dallo staff». Da utente normale con `utente:` il bot rifiuta.
- [ ] `TKT-009` — «Copia link del messaggio» su un messaggio, poi `/ticket apri messaggio:<link> aggiungi_autore:True` da staff: il messaggio è citato nel benvenuto e l'autore vede il ticket. Un link di un altro server viene rifiutato.
- [ ] `TKT-017…024` — `/admin-ticket-opzioni limiti massimo:1 pausa_minuti:5`: un secondo utente non apre finché il primo ticket è aperto; chiuso il primo, lo stesso utente aspetta 5 minuti; `/ticket azzera-pausa` lo sblocca. `/admin-ticket-opzioni accesso` con «nega» su un ruolo: chi l'ha non apre. `/admin-ticket lista-nera azione:aggiungi utente:<ID>`: rifiutato anche se uscito e rientrato. `/admin-ticket-opzioni orari orari:"lun 00:00-00:01"`: fuori orario il messaggio scelto; con `apri_lo_stesso:True` il ticket nasce col campo «Fuori orario». `/admin-ticket sospendi motivo:Manutenzione ore:1`: il motivo compare a chi prova; staff e ruoli esenti aprono.
- [ ] `TKT-025/030` — `/admin-ticket-opzioni canale nome:aiuto-{utente}-{num}`: il canale nasce con quel nome (nessuna rinomina nel registro). Con la categoria principale a 50 canali e una riserva impostata, il ticket nasce nella riserva.
- [ ] `TKT-033/037/038/039` — `/ticket reperibile` da staff, poi un ticket nuovo: lo staff reperibile vede il canale ed è menzionato (chi ha perso il ruolo dello staff no); con `avvisi ruoli:@squadra cancella:True fissa:True` il ping sparisce subito e il primo messaggio è fissato. DM di apertura e di chiusura con il testo scelto.
- [ ] `TKT-041…044` — `/admin-ticket-opzioni permessi togli:allegati osservatori:@osservatori durante:@vip squadra:@squadra`: l'utente non allega file; gli osservatori leggono ma non scrivono; l'utente ha @vip finché il ticket è aperto e lo perde alla chiusura; un membro della squadra (senza ruolo di supporto) usa `/ticket claim`, uno del supporto no.
- [ ] `TKT-028/050/052/053/040` — `/admin-ticket-opzioni presa categoria:#presi esclusiva:"vedono ma non scrivono" automatica:True` e un testo di presa: il primo dello staff che scrive prende il ticket, il canale va in #presi, gli altri della squadra non scrivono più; un secondo dello staff con `/ticket claim` viene rifiutato (chi ha Manage Server invece lo prende, e il precedente non scrive più); `/ticket rilascia` li rimette. Il bottone «Torna all'inizio» porta al primo messaggio.
- [ ] `TKT-034` — `/ticket note`: nasce un thread privato che l'utente non vede; una seconda volta riporta allo stesso thread, anche dopo che Discord l'ha archiviato (si riapre).
- [ ] `TKT-054/057/075` — `/admin-ticket-opzioni chiusura conferma:True utente_chiude:False`: l'utente non chiude; lo staff vede il bottone di conferma (sparisce dopo un minuto). Con `messaggi transcript_dm:False` il transcript va solo nel log.
- [ ] `TKT-055` — `/ticket chiedi-chiusura ore:1`: l'utente vede «Sì, chiudi» / «No, ho ancora bisogno» (un altro account riceve «Risponde solo chi ha aperto»). «No» lascia aperto; senza risposta dopo un'ora il ticket si chiude da solo, anche dopo un riavvio del bot.
- [ ] `#139 AI` — pannello con sollecito a 1 minuto e risposte standard approvate; apri un ticket scrivendo in spagnolo: il sollecito arriva in spagnolo. Una richiesta con parole diverse da quelle salvate ma stesso tema riceve la risposta approvata giusta. Senza ruolo di escalation, una richiesta su una collaborazione chiama il ruolo amministratore del bot. Con `/admin-ai attiva` spento: sollecito in italiano e inglese, ricerca solo per parole, chiamati i ruoli di supporto.

## Pannello web e verifica — giro r8 (#92, #148, #109, #122)
Servono il pannello acceso (vedi giro r6) e due account Discord sulla stessa rete di casa.

- [ ] `NF-21` verifica web — `/admin-sicurezza-verifica setup method:Pagina web verified_role:@Verificato log_channel:#log`; con il pannello spento il comando dice che serve il pannello. `/admin-sicurezza-verifica panel`, poi da un account nuovo «Verify»: arriva un messaggio effimero con «Verificami sul sito». Il link apre la pagina con il nome del server e la nota sulla privacy; «Verificami» dà «Verifica riuscita» e il ruolo. Dopo 15 minuti lo stesso link dice «Link scaduto».
- [ ] `NF-21` doppi — ripeti con il secondo account dallo stesso browser: in #log arriva «Possibile account doppio» con i due id, livello **alto**, senza ping; nessuno viene bannato. `/admin-sicurezza alt elenco` mostra la coppia. Da un telefono su rete mobile nessun avviso.
- [ ] `NF-21` livello basso (scelta r8, da confermare con l'owner) — due account sullo stesso IPv4 con browser diversi (es. Firefox e Chrome sullo stesso Wi-Fi): l'avviso arriva con livello **basso**, mai medio o alto. Motivo: un IPv4 è spesso di molte persone (CGNAT dei telefoni, scuole, famiglie). Con IPv6 lo stesso /64 da solo dà **medio**. Venti verifiche dallo stesso IP in un minuto non bloccano «Accedi» al pannello (limiti separati).
- [ ] `NF-21` privacy — in `verify_impronte` ci sono solo impronte esadecimali, nessun IP; `/utility privacy cancella` toglie anche queste righe.
- [ ] `#148` dal pannello — nella pagina del server, sezione «Comandi nascosti»: «Non autorizzato» e il bottone «Autorizza con Discord»; dopo l'autorizzazione la pagina dice da chi e fino a quando (mai il token). Scegli il ruolo mod dal pannello: un account senza quel ruolo non vede più `/mod` nella lista. «Riscrivi adesso» due volte di fila: la seconda dice di aspettare un minuto. «Togli l'autorizzazione»: la pagina torna «Non autorizzato».
- [ ] `NF-38` dal pannello (#109) — serve l'app Discord di prova del giro r5. Pagina del server → «Bot con marchio»: «Nessun bot con marchio collegato». Incolla il token e «Collega»: torna «Bot collegato», il nome del bot e «Invita il bot nel server» (il token non compare mai, nemmeno nel sorgente della pagina). Invita il bot; ricarica: stato «online». Scrivi un testo di stato e «Salva»: il bot lo mostra su Discord. «Spegni»: il bot va offline; «Accendi»: torna online. Quattro «Collega» in un minuto: il quarto dice di aspettare. «Scollega e cancella il token»: la pagina dice di rigenerare il token nel Developer Portal (Discord non lo revoca via API), torna vuota e `/admin-bot premium marchio azione:stato` dice che non c'è nessun bot.
- [ ] `CFG-030` aspetto per server (#122) — `/admin-bot premium aspetto avatar:<png> descrizione:Prova`: nel server il profilo del bot ha l'avatar e la descrizione nuovi (in un altro server resta quello normale). `banner:<gif>`: banner nuovo. Un file .txt rinominato .png: «non va bene». Cinque immagini in dieci minuti: la quinta dice di aspettare. `togli:tutto`: torna l'aspetto normale. `/admin-bot-config nickname-bot` funziona come prima.
- [ ] `CFG-030` dal pannello (#122) — pagina del server → «Aspetto del bot»: si vede il nome attuale. Cambia il nome e «Salva»: su Discord il bot ha il nome nuovo nel server. Carica un avatar PNG: compare nella pagina e su Discord; «Togli» lo riporta normale. Carica un file di più di 8 MB: «File troppo grande». Scrivi una descrizione: il profilo del bot nel server la mostra.
- [ ] `#46` dal pannello — entra nel pannello: in alto c'è «I miei dati». «Scarica» dà un file JSON con i tuoi dati (uguale a `/utility privacy esporta`); un secondo «Scarica» entro un minuto dice di aspettare. «Chiedi la cancellazione» con un motivo: la pagina dice il numero e cosa resta; `/owner privacy richieste` la mostra con il motivo. Una seconda richiesta dà lo stesso numero.
## Ruoli e utility — giro r8 (#123, #128)

Serve: un server di prova con il bot sopra i ruoli di prova, un secondo account, i moduli `autoroles`, `suggestions`, `poll` e `reminder` accesi.

- [ ] `/admin-ruoli dai|togli` — `/admin-ruoli dai membro:@B ruolo:@Prova durata:2m motivo:test`: il ruolo arriva, nel registro di controllo c'è il motivo; dopo 2 minuti il ruolo sparisce da solo, anche con un riavvio in mezzo. `togli` con `durata:` lo ridà alla fine. Un ruolo sopra il tuo o sopra il bot: rifiutato con il motivo.
- [ ] `/admin-ruoli azzera` — chiede conferma; dopo la conferma B resta senza ruoli (tranne quelli gestiti, come booster e integrazioni, e quelli sopra il bot).
- [ ] `/admin-ruoli massa` — `azione:dai ruolo:@Prova chi:umani`: prima la stima, poi l'avanzamento; `/admin-ruoli massa-ferma` la ferma; una seconda massa mentre la prima gira è rifiutata; alla fine un avviso in `canale_avviso`. Con i filtri `con_ruolo`, `entrati_dopo:` (AAAA-MM-GG) tocca solo chi corrisponde.
- [ ] `/admin-ruoli crea|modifica|diagnosi` — crea un ruolo con `colore:#FF8800`, cambialo; `diagnosi` su un ruolo sopra il bot spiega che il bot è troppo in basso.
- [ ] `/admin-ruoli scelta` + `/utility ruolo` — aggiungi due ruoli alla scelta; B con `/utility ruolo` vede la tendina, prende e lascia; un ruolo non in scelta è rifiutato. Con 25 ruoli in scelta il 26° è rifiutato.
- [ ] ruoli automatici (RUO-034…038) — `/admin-ruoli auto aggiungi ruolo:@Nuovo solo_con:@Verificato`: chi entra senza @Verificato non lo riceve; con `non_con:` chi ha quel ruolo è escluso; `ridai_se_tolto:True`: togli @Nuovo a mano a B, il bot lo ridà. `/admin-ruoli auto sincronizza` lo dà ai membri già presenti che ne hanno diritto.
- [ ] `/utility scheda` — utente, server, canale, ruolo, ruoli, membri (di un ruolo con molti membri: a pagine), anzianità, permessi (di B in un canale privato). Nessun campo oltre 1024 caratteri, nessun ping.
- [ ] suggerimenti (UTL-135…138) — `/admin-bot-config canale-suggerimenti channel:#idee decisi:#decisi`; `/utility suggest` da B; lo staff preme «In valutazione», poi «Approva»: ogni bottone apre una finestra con il motivo; B riceve un DM con l'esito e il motivo; il suggerimento è copiato in #decisi. Due staff che premono insieme: una sola decisione.
- [ ] promemoria (UTL-098…103) — `/utility reminder set duration:30m message:acqua ripeti:1d nel_canale:True`: arriva nel canale e si ripete; `ripeti:10m` rifiutato (minimo 30m). `/utility reminder cancel tutti:True` li toglie tutti. Da admin `/admin-messaggi promemoria` mostra quelli del server e ne annulla uno di B.
- [ ] sondaggio (UTL-087, 095) — `/utility-server sondaggi crea question:Pizza?` senza opzioni: sondaggio nativo con «Sì» e «No». Con una sola opzione: rifiutato. `discussione:True`: sotto il sondaggio si apre un thread con il nome della domanda; senza il permesso «Creare thread pubblici» il sondaggio esce lo stesso e arriva un avviso privato.

## Istanza NSFW e iYokai App — giro r9 (#94, #107)

Serve: due applicazioni nuove nel Developer Portal (iYokai NSFW e iYokai App), i token in `NSFW_TOKEN` e
`YOKAI_APP_TOKEN`, un server di prova con un canale **vietato ai minori** e uno normale, un account maggiorenne.

- [ ] `NF-23` avvio — senza `NSFW_TOKEN` il bot parte come prima (nessun log «iYokai NSFW»). Con il token: nel log
  «Sync comandi [nsfw:global]». Nel Portal dell'app NSFW «App Discovery» resta **spento**.
- [ ] `NF-23` canali — nel canale normale `/nsfw` non compare (segno nsfw di Discord). Nel canale vietato ai minori
  `/nsfw cerca tag:amateur` dice che l'istanza non è attiva.
- [ ] `NF-23` attiva — `/nsfw-admin attiva accesa:True` senza conferma mostra l'avviso; con `conferma:True` si
  accende. Un membro senza «Gestisci server» riceve il rifiuto.
- [ ] `NF-23` liste — `/nsfw-admin tag-aggiungi tag:teen` (o `loli`, `hentai`, `16yo`): rifiutato con la categoria
  vietata. `tag:amateur`: aggiunto. `/nsfw-admin stato` mostra la lista (x/25).
- [ ] `NF-23` cerca — `/nsfw cerca tag:amateur` pubblica un messaggio con anteprima sotto spoiler, link «Apri su
  RedGifs» e il bottone «Segnala». `tag:redhead` (non in lista): rifiutato. Controlla `nsfw_registro`: c'è l'impronta.
- [ ] `NF-23` segnala — «Segnala» toglie il messaggio, risponde in privato con il link per segnalare a Discord e
  l'owner riceve un DM (se possibile). In un secondo server lo stesso contenuto non esce più (`nsfw_bloccati`).
- [ ] `NF-23` autopost — `/nsfw-admin autopost canale:#vietato minuti:30` (senza tag: a caso). Entro 5 minuti esce il
  primo contenuto. Togli il segno «vietato ai minori» dal canale: non esce più niente e dopo 5 giri la
  pubblicazione sparisce da `/nsfw-admin stato`. `/nsfw-admin attiva accesa:False` ferma tutto.
- [ ] `NF-23` fonte — la risposta di RedGifs ha ancora `verified`, `tags`, `niches`, `urls.poster` (scritta a memoria,
  rete del giro senza accesso). Se manca `verified` non esce niente: è voluto.
- [ ] `NF-36` installazione — nel Portal di iYokai App, «Installation»: solo «User Install». Installa l'app sul tuo
  account. In un server **senza** iYokai: `/promemoria crea durata:2m testo:acqua` risponde in privato; dopo 2
  minuti arriva il DM dall'app (se non arriva: annotare, il codice ripiega sul bot principale se condividete un server).
- [ ] `NF-36` menu — tasto destro su un utente → App → «Profilo»: scheda privata con avatar e banner. Su un messaggio
  con grassetto e un link con `?utm_source=…` → «Testo pulito»: testo senza formattazione e senza `utm_`.
- [ ] `NF-36` principale — nel Portal del bot principale attiva anche «User Install». Installa iYokai sul tuo account;
  in un server senza il bot `cerca-comando` e `chiedi` funzionano come in DM (solo comandi per tutti).
- [ ] `NF-36` politica — in un server con il bot principale ma senza iYokai App, `/admin-bot politica` limita i comandi a un altro canale: `/promemoria elenco` dell'app installata sull'utente risponde lo stesso.
- [ ] `NF-36` inglese — con Discord in inglese il menu «App» mostra «Profile» e «Clean text».
- [ ] `NF-36` risposte pubbliche — in un server dove non hai «Usa app esterne» le risposte restano private.
## Moderazione e sicurezza — giro r9 (#57, #59, #115–#118)

Serve: un server di prova, un secondo account A con un ruolo Amministratore, il bot che si può spostare sopra o sotto quel ruolo.

- [ ] Ripiego della quarantena (#59) — passi: ruolo del bot **sotto** quello di A; `/admin-sicurezza-antinuke punish-action action:Quarantena ripiego:Espelli`; come A cancella 4 canali. Risultato atteso: il bot non toglie i ruoli e quindi **espelle** A; caso e avviso dicono «ruoli NON tolti … ripiego: espulso». Con il ruolo del bot sotto anche per l'espulsione: «ripiego (kick) fallito anche lui». `punish-action action:Rimuovi ruoli` senza `ripiego:` tiene il ripiego scelto prima.
- [ ] Warn manuali nella scala (M 1.10) — passi: `/admin-sicurezza escalation enable warn_manuali:True`; tre volte `/mod-sanzioni warn member:@A reason:prova`. Risultato atteso: al primo solo il warn; al secondo A va in timeout 10 minuti, al terzo 1 ora; ogni volta il moderatore riceve un messaggio privato «La scala ha applicato …». `/admin-sicurezza escalation status` dice «Warn dati a mano: contano». Senza `warn_manuali` (o con False) i warn non toccano la scala. D29: A in timeout di 7 giorni, poi due warn: la scala dice «c'è già un timeout più lungo» e il timeout resta 7 giorni. Con `/admin-sicurezza escalation set-step level:2 action:kick` e un moderatore senza «Espelli»: il warn parte, la scala risponde «non l'ho applicato: non hai il permesso…». `/mod-sanzioni massa warn` su due utenti con un gradino kick o ban: nessuno è espulso, il riepilogo dice «dai warn in massa kick e ban non partono».
- [ ] Opzioni di moderazione (MOD-010, 017, 057, 068) — passi: `/mod-sanzioni opzioni imposta giorni_ban:2 durata_timeout:15m`; `/mod-ban ban member:@A reason:prova` senza giorni: nel canale spariscono i messaggi di A degli ultimi 2 giorni. `/mod-sanzioni timeout member:@A reason:prova` senza durata: 15 minuti; con `durata_timeout:no` lo stesso comando chiede la durata. `/mod-sanzioni opzioni dm azione:Warn attivo:False`: `/mod-sanzioni warn` non manda il DM ad A. `/founder moderazione immuni azione:Aggiungi ruolo:@Staff` da admin: rifiutato; dal proprietario: accettato; poi un moderatore che prova `/mod-sanzioni warn` su chi ha @Staff riceve «Ha un ruolo immune…», il proprietario invece può. `/mod-sanzioni opzioni imposta` senza valori mostra il riepilogo, senza ping.
- [ ] Lock a tempo e sanzioni attive (MOD-090, MOD-013) — passi: `/mod-canali lock durata:2m reason:prova` in un canale; B non scrive. Riavvia il bot prima dei 2 minuti. Risultato atteso: alla scadenza il canale si riapre da solo (riga «è finito il lock a tempo» nel log di moderazione). `/mod-canali lock durata:1h` poi `/mod-canali unlock`: nessuno sblocco tardivo dopo un'ora. `/mod-canali lock` senza durata, poi `/mod-canali lock durata:2m`: dopo 2 minuti il canale si riapre davvero. `/mod-casi caso attive` mostra lock a tempo, timeout e tempban in corso con la scadenza relativa, senza ping.
- [ ] Punizione della trappola (SIC-040) — passi: `/admin-sicurezza spamtrap punizione:Kick`; B scrive nella trappola. Risultato atteso: messaggio cancellato, B riceve il DM ed è espulso, nei log «Action: kick» e il caso. Con `Timeout di un giorno`: B in timeout 24 ore. Con `Solo cancellare`: il messaggio sparisce ogni volta, un solo avviso nei log. Con `Decide lo staff`: nei log i bottoni Ban e Kick; un membro senza «Bannare» è rifiutato; un moderatore li preme, l'azione parte, i bottoni si spengono con «Deciso da …»; dopo un riavvio i bottoni rispondono ancora. Lo staff esentato che scrive nella trappola non subisce nulla.

## AutoMod — giro r10 (#58, #116)

Serve: un server di prova, un secondo account A senza permessi di gestione, ruolo del bot con «Gestire server».

- [ ] Parole con modo (AMD-013) — passi: `/admin-automod parole add word:spam modo:Anche dentro altre parole`; A scrive «antispammer». Risultato atteso: il messaggio è bloccato da Discord; nel pannello AutoMod la regola «iYokai — Parole Vietate» ha `*spam*`. Con `modo:A inizio parola` la voce è `spam*`; con una parola di 59 caratteri e `modo:Anche dentro…` il comando risponde che supera i 60. `/admin-automod parole remove word:spam` toglie tutte le forme.
- [ ] Inviti permessi (AMD-026) — passi: `/admin-automod-filtri invites enabled:True permetti:https://discord.gg/<codice di un altro server>`; A scrive quel link, poi un altro invito. Risultato atteso: il primo passa, il secondo è bloccato. Nel pannello AutoMod aggiungi a mano un'eccezione, poi `/admin-automod-filtri invites togli:<codice>`: l'eccezione a mano resta, quelle del codice spariscono. Più di 8 inviti: rifiutato con il messaggio del tetto.
- [ ] Inviti del proprio server (AMD-027) — passi: `/admin-automod-filtri invites propri:True`; A scrive un invito del tuo server: passa. Crea un nuovo invito dal server: entro pochi secondi passa anche quello; eliminalo: dopo pochi secondi torna bloccato.
- [ ] Violazioni di un utente (AMD-062/065) — passi: fai scattare 11 volte un filtro su A; `/admin-automod violazioni utente:A`, poi `pagina:2`; `/admin-automod violazione-togli numero:<uno della lista>`. Risultato atteso: 10 righe in pagina 1 (nome del filtro, canale, azioni), 1 in pagina 2; dopo il togli il totale scende di uno; un numero di un altro server risponde «Non c'è».
- [ ] Invito personalizzato (AMD-027) — passi: in un server con URL personalizzato, `propri:True`; A scrive `discord.gg/<nome>`. Risultato atteso: passa.
- [ ] Timeout che cresce (AMD-070) — passi: `/admin-sicurezza escalation enable moltiplicatore:2 tetto_strike:3`; con la scala di partenza (warn, 10 minuti, 1 ora) fai scattare l'AutoMod 5 volte su A. Risultato atteso: infrazione 3 = 1 ora, 4 = 2 ore, 5 = 4 ore; `/admin-sicurezza escalation status` mostra «Timeout che cresce». Mai oltre 28 giorni.
## Backup — giro r10 (#68, #121)

Serve: un server principale con emoji, sticker, suoni, un forum con etichette, un canale stage, un webhook con immagine; un server di backup creato a mano con iYokai Creator dentro; un secondo account A.

- [ ] Espressioni (11.5–11.7) — passi: collega il backup (`/admin-backup crea`, `/admin-backup collega`), poi rilancia la copia. Risultato atteso: nessuna emoji, sticker o suono doppio; senza il permesso «Creare espressioni» al Creator il riepilogo lo dice e non prova; nel backup senza boost al massimo 8 suoni.
- [ ] Forum e stage (11.4) — passi: dopo la copia guarda il backup. Risultato atteso: il forum ha le stesse etichette, lo stage c'è. Sposta un canale di categoria nel principale e attendi l'aggiornamento: nel backup si sposta, non compare un doppione.
- [ ] Aggiornamento continuo (11.17) — passi: nel principale cambia colore a un ruolo, crea un canale, togli un permesso a un canale; attendi 6 ore (o azzera `ultimo_allineamento` in `backup_pairs`). Risultato atteso: il backup si allinea; un ruolo cancellato nel principale **resta** nel backup; un permesso aggiunto a mano solo nel backup e un'etichetta solo del forum di backup restano (i post la tengono); con il ruolo del Creator in basso il riepilogo dice di alzarlo e i ruoli sopra non si spostano; i messaggi non si ricopiano; `/admin-backup stato` mostra ora ed esito; nel canale nuovo il mirror funziona.
- [ ] Mirror (11.9) — passi: scrivi 12 messaggi di fila in un canale, uno con un file piccolo e uno con un file da 12 MiB; entra un nuovo membro. Risultato atteso: nel backup arrivano tutti i 12, nello stesso ordine, a gruppi di 5 ogni 5 secondi; il file piccolo come file, quello grande come link; il messaggio di ingresso non compare.
- [ ] Promozione (11.13) — passi: nel server di backup, come amministratore non proprietario, `/admin-backup promuovi`. Risultato atteso: rifiutato (livello di `/founder backup permessi`). Come proprietario, mentre nel vecchio main arrivano molti messaggi: promosso; i messaggi in attesa e quelli nuovi del vecchio main non arrivano più qui, neanche dopo il giro di aggiornamento.
- [ ] Webhook con immagine (11.8) — passi: dopo la copia guarda le integrazioni del backup. Risultato atteso: il webhook ha nome e immagine dell'originale.
## Utility — giro r10 (#123, #128, #130)

Serve: un server di prova con i moduli Benvenuto e Contatori attivi, un secondo account A.

- [ ] Benvenuto extra (RUO-013, 016, 017, 023, 025) — passi: `/admin-benvenuto messaggio enabled:True channel:#benvenuto dm:True`; `/admin-benvenuto extra`: DM «Solo per te {username}», varianti due righe, reazioni `🎉 👋`, ban «{username} è stato bannato»; `/admin-benvenuto addio enabled:True channel:#addii`. A entra: nel canale testo a caso tra principale e varianti con le due reazioni, A riceve il DM con il testo suo. Banna A: il messaggio compare in #addii (compare anche l'addio: Discord manda l'uscita e il ban come due eventi; dire all'owner se va bene). Durante un raid (`/admin-sicurezza-antiraid` attivo) niente reazioni e niente messaggi di ban. Con un account senza «Menziona tutti» una variante con `<@&ruolo>` è rifiutata.
- [ ] Contatori (STA-039, 042, 047) — passi: `/admin-moduli contatori crea tipo:ticket aperti`; `/admin-moduli contatori crea tipo:membri etichetta:Membri {breve}`; apri un ticket. Risultato atteso: entro 10 minuti il nome mostra il numero giusto e «1,2K» con più di mille membri.
## Musica e alert — giro r10 (#126, #129, #67)

Serve: un server con almeno 2 bot musicali invitati, Lavalink acceso, un canale di avvisi e un canale Twitch o Kick di prova.

- [ ] 9.2/9.3 due canali vocali — A entra nel canale 1 e fa `/music play`, B nel canale 2 dello stesso server: suonano due bot diversi con code separate; `/music skip` in uno non tocca l'altro.
- [ ] `/music nonstop on` (9.10, D30) — in un server con premium: metti un brano, attiva il loop, esci dal canale: dopo più di 5 minuti il bot è ancora lì e suona. `nonstop off`, esci di nuovo: dopo un po' il bot esce. In un server senza premium il messaggio dice «premium» e a canale vuoto il bot esce.
- [ ] `/admin-musica impostazioni attesa-uscita:1` — a coda finita il bot esce dopo circa 1 minuto invece di 5.
- [ ] `parole-vietate:xyz` — `/music play` di un brano con «xyz» nel titolo: rifiutato; una playlist con un brano così lo salta e lo dice.
- [ ] `solo-siti-conosciuti:True` — un link di un sito qualunque è rifiutato; un link YouTube e una ricerca per titolo funzionano.
- [ ] `/admin-alert piattaforme opzioni pausa:True` su un avviso Twitch/Kick: la diretta non viene annunciata; `pausa:False` durante la diretta: l'avviso parte al giro dopo. Un avviso RSS in pausa non pubblica ma alla ripresa non arriva la raffica.
- [ ] `parole:torneo, -replica` — una diretta senza «torneo» nel titolo non viene annunciata; con «replica» nemmeno. `gioco:Valorant` — solo quel gioco. `attesa:30` — due dirette a meno di 30 minuti: un solo avviso.


## Musica — fonti (#126 B1, D73)

Serve: Lavalink 4.2.0+ con LavaSrc, un account Spotify Premium per creare l'app (Client ID e Secret), un canale vocale.

- [ ] Chiavi (da attivare dall'owner) — metti `SPOTIFY_CLIENT_ID` e `SPOTIFY_CLIENT_SECRET` nell'`.env` di Lavalink (e gli stessi nomi nel `.env` del bot, solo perché sappia che ci sono); per Apple Music `APPLE_MUSIC_TOKEN` (account Apple Developer). Poi `python3 scripts/genera_lavalink_yml.py` e riavvia Lavalink. Risultato atteso: nel file `spotify: true` e solo `${SPOTIFY_CLIENT_ID}`, mai il valore; Lavalink parte.
- [ ] `/owner-radio fonti` — risposta nascosta, una riga per fonte: Spotify «ok, chiavi sì»; senza chiavi «senza chiavi, chiavi no». Nessun valore di chiave.
- [ ] Link Spotify — `/music play` con un brano, un album, una playlist e un artista (link `open.spotify.com`). Risultato atteso: suona da YouTube/SoundCloud (cerca per ISRC poi titolo); album e playlist entrano a pezzi fino a 750. Con l'app in Development Mode (5 utenti, Premium): se arriva un errore 403/429, la fonte va in pausa e il bot lo dice.
- [ ] Link Apple Music — brano, album, playlist, artista di `music.apple.com`. Stesso risultato.
- [ ] Fonte senza chiavi — togli le chiavi di Spotify e riavvia: togli anche `spotify` da `MUSIC_SOURCES_ENABLED`: un link Spotify risponde «Spotify non è attiva su questo bot…», senza errore tecnico; con la fonte accesa ma senza chiavi nel `.env` del bot, il bot prova lo stesso e risponde Lavalink. Con lingua inglese i messaggi sono in inglese.
- [ ] Pausa — fai fallire una fonte 3 volte (ferma Lavalink o chiave sbagliata): il messaggio diventa «… non risponde», i titoli passano a SoundCloud; dopo 10 minuti una sola richiesta di prova.
- [ ] YouTube spento — togli `youtube` da `MUSIC_SOURCES_ENABLED`, rigenera il file e riavvia: i titoli si cercano su SoundCloud, i link YouTube dicono che la fonte non è attiva.
- [ ] Log — cerca nei log del bot e di Lavalink il valore delle chiavi: non deve comparire.

## Musica — altre fonti e fonte per server (#126 B2, D73)

- [ ] `/owner-radio fonti` — Spotify e Apple Music senza chiavi nel `.env` del bot dicono «le chiavi stanno su Lavalink», non «senza chiavi». Con lingua inglese la riga è in inglese.
- [ ] `/music play fonte:SoundCloud` con un titolo — il brano arriva da SoundCloud. Con `fonte:Spotify` (chiavi su Lavalink) il titolo si cerca con Spotify e suona da YouTube/SoundCloud. Con un link SoundCloud e `fonte:Spotify`: vince il link.
- [ ] Fonte spenta — `fonte:Tidal` senza `TIDAL_TOKEN` e senza `tidal` in `MUSIC_SOURCES_ENABLED`: messaggio nascosto «Tidal non è attiva…», niente defer.
- [ ] Fonte del server — `/admin-musica impostazioni ricerca-predefinita:SoundCloud`, poi `/music play` di un titolo senza `fonte`: cerca su SoundCloud; `fonte:YouTube` nel comando vince; `ricerca-predefinita:Automatica` torna YouTube e poi SoundCloud. `/admin-musica riepilogo` mostra la riga.
- [ ] Deezer — link `deezer.com` a brano (suona dall'ISRC, se no per titolo e artista), album e playlist (fino a 10 brani, come playlist), artista (i 10 più ascoltati). Con `fonte:Deezer` e un titolo: legge Deezer e suona da un'altra fonte. Se l'API di Deezer non risponde: ripiego sul titolo. Nei log e in Lavalink non compaiono cookie né chiavi di Deezer.
- [ ] Tidal e Yandex — con `TIDAL_TOKEN` (e `tidal` in `MUSIC_SOURCES_ENABLED`) rigenera il file e riavvia Lavalink: nel file `tidal: true` e solo `${TIDAL_TOKEN}`; un link `tidal.com` suona da un'altra fonte. Yandex resta `false` finché non la accendi con `YANDEX_MUSIC_TOKEN` e `yandex` in `MUSIC_SOURCES_ENABLED` (funziona solo da certe regioni).

## Livelli, economia e gilde — giro r10 (#124, #125, SPEC §15)

Serve: un server di prova con il modulo livelli attivo, un account A (Amministratore) e un account B (membro normale), il bot con un ruolo sopra quello di prova.

- [ ] Shop: oggetti a elenco (ECO-067) — passi: come A prepara un file `codici.txt` con 3 righe; `/admin-economia shop-add name:Chiave price:10 righe:<file>`; come B `/monete shop buy`. Risultato atteso: la risposta è privata e mostra una riga, la stessa riga arriva a B in DM; la lista dice «rimasti 2»; dopo tre acquisti dice «esaurito».
- [ ] Shop: ruolo a tempo (ECO-063) — passi: `/admin-economia shop-add name:Vip price:10 role:@Prova durata_ruolo_ore:1`; B compra. Risultato atteso: B prende il ruolo e il messaggio dice fino a quando dura; con la scadenza portata a un minuto fa nel database, entro 5 minuti il ruolo sparisce e B può ricomprare.
- [ ] Shop: categorie, ordine e risposta (ECO-065, 066, 068) — passi: due oggetti con `categoria:Armi` e `posizione:2`/`1`, uno senza categoria; `/monete shop list` e `/monete shop list categoria:armi`; un oggetto con `risposta:Ciao {utente}!`. Risultato atteso: lista raggruppata e ordinata, filtro per categoria, la frase compare dopo l'acquisto.
- [ ] Classifica della settimana (LIV-058) — passi: scrivi qualche messaggio; `/level leaderboard metric:XP period:Questa settimana`. Risultato atteso: compare chi ha scritto questa settimana.
- [ ] Nome della moneta, tassa e tetto (ECO-001, ECO-015) — passi: `/admin-livelli xp nome_moneta:gemme tassa_pay:10 massimo_pay:300`; `/monete balance`, `/monete daily`; B paga 200 ad A con `/monete pay`. Risultato atteso: i messaggi parlano di «gemme»; A riceve 180 e `/monete cassa` mostra +20 («pay_tax»); un pagamento da 301 è rifiutato. Poi `/admin-livelli xp minimo_pay:50`: un pagamento da 49 è rifiutato; con la tassa al 10% un pagamento da 9 lascia 1 alla cassa.

## Sicurezza e verifica — giro r10 (#117, #118)

Serve: un server di prova, un secondo account A (nuovo o con pochi giorni) e un account B qualsiasi.

- [ ] Invito a mano (VER-017) — passi: configura `/admin-sicurezza-verifica setup`; `/admin-sicurezza-verifica invia membro:@A`. Risultato atteso: A riceve il DM con il canale del pannello; se A ha i DM chiusi la risposta lo dice; se A è già verificato non parte niente.
- [ ] Account giovane (VER-019) — passi: `/admin-sicurezza-verifica setup min_account_age_days:` più alto dell'età di A; `/admin-sicurezza-verifica tempi azione_eta:Attendi`; A entra. Risultato atteso: A ha il ruolo «non verificato» e, premendo il bottone, il messaggio dice da quando può verificarsi; arrivato il giorno riceve un DM. Con `azione_eta:Kick` A riceve il DM ed è espulso all'ingresso.
- [ ] Modalità cieca (VER-020) — passi: `/admin-sicurezza-verifica tempi sospendi_ore:1`; B entra. Risultato atteso: B ha subito il ruolo di verifica, il log dice «Modalità cieca». `sospendi_ore:0` la spegne.
- [ ] Statistiche e CSV (VER-030, 031) — passi: qualche ingresso, uscita e captcha; `/admin-sicurezza-verifica statistiche`; `/admin-sicurezza-verifica tentativi csv:True` (tutto il server) e di nuovo (rifiuta, una volta all'ora); `tentativi member:@A csv:True`. Risultato atteso: conteggi giusti; il file si apre in un foglio di calcolo senza formule attive.
- [ ] Livelli di allerta (SIC-036) — passi: `/admin-sicurezza-antiraid join-rate max_joins:20 seconds:60`; `/admin-sicurezza-antiraid livello nome:Alto ore:1`; far entrare 6 account in un minuto. Risultato atteso: il raid scatta al sesto ingresso (a livello normale no). `/admin-sicurezza-antiraid livello al_raid:Allerta`: al primo raid il livello sale da solo per 6 ore. Un amministratore che non è proprietario né extra owner viene rifiutato.
- [ ] Più trappole (SIC-039) — passi: `/admin-sicurezza spamtrap canale_extra_aggiungi:#trappola-2`; B scrive in #trappola-2. Risultato atteso: stessa sequenza del canale principale; il canale dei log non si accetta; al sesto canale rifiuta. Da provare qui anche la sequenza del ban e il transcript con l'intent dei messaggi acceso (BUG-5).
## giro r10 — parole vietate (AMD-014, #116)

Serve: un server di prova con AutoMod acceso, un secondo account A senza permessi, il bot con «Gestisci messaggi» e «Gestisci nickname» sopra il ruolo di A.

- [ ] Insulto camuffato — passi: A scrive una voce della lista di base in più forme (con cifre al posto delle lettere, con lettere staccate da spazi o punti, in grassetto/spoiler). Risultato atteso: ogni messaggio sparisce e nel canale log dell'AutoMod compare «Parole vietate».
- [ ] Modifica — passi: A scrive «ciao», poi modifica il messaggio in una forma vietata. Risultato atteso: il messaggio sparisce.
- [ ] Falsi positivi — passi: A scrive «il Niger è uno Stato», «cocoon», «Montenegro». Risultato atteso: nessun messaggio cancellato.
- [ ] Lettere censurate e testo girato — passi: A scrive una voce con un `*` o un `█` al posto di una lettera, poi la stessa voce scritta al contrario dopo il carattere U+202E (si vede dritta). Risultato atteso: entrambi spariscono.
- [ ] Parola divisa in più messaggi — passi: A manda, uno dopo l'altro in meno di 30 secondi, tre messaggi brevi che uniti formano una voce («nig», «g», «er»). Risultato atteso: spariscono tutti e tre; un log solo. Con un messaggio lungo in mezzo non scatta.
- [ ] Scala — passi: `/admin-sicurezza escalation enable`; A manda tre messaggi vietati. Risultato atteso: infrazione 1 solo conteggio o warn, poi i gradini della scala. Un admin con «Gestisci server» che scrive una voce: messaggio cancellato, nessuna infrazione contata.
- [ ] Liste del server — passi: `/admin-automod odio parola lista:parole proprie azione:aggiungi testo:scemo`; A scrive «sc3m0». Poi `lista:parole lecite` con una parola che contiene una voce della base: A la scrive. Poi `lista:parole lecite` con una voce della base stessa. Risultato atteso: la prima sparisce, la seconda resta, la terza è rifiutata. `/admin-automod odio prova` mostra il testo letto dal filtro.
- [ ] Spegnere la base — passi: `/admin-automod odio base attiva:False` senza conferma, poi con `conferma:True`. Risultato atteso: il primo è rifiutato, il secondo spegne (e `/admin-automod odio stato` lo dice).
- [ ] Nomi — passi: A cambia il suo nickname in una voce vietata; poi A rientra nel server con un nome utente vietato. Risultato atteso: il nickname viene azzerato (o diventa «Nome rimosso» se anche il nome di base è vietato) e il log AutoMod lo scrive; `/admin-automod odio nomi attiva:False` spegne il controllo. Il nome cambiato dal bot non fa partire un altro cambio (un log solo).
## Inviti e link personali — giro r10 (NF-27, D32)

Serve: pannello web acceso (`WEB_PANEL_PUBLIC_URL`), il bot con «Gestisci server» e «Crea invito», un account A (membro) e un account B nuovo per entrare.

- [ ] Link personale — passi: come A `/utility-server inviti link`. Risultato atteso: un indirizzo `…/invito/<server>-<nome>`; richiesto di nuovo, è lo stesso; A cambia nome utente e lo stesso indirizzo vale ancora.
- [ ] Redirect e ingresso — passi: B apre l'indirizzo, accetta l'invito. Risultato atteso: B entra; `/utility-server inviti storico utente:@B` dice «invitato da A, link personale dal sito»; `/utility-server inviti utente` di A conta 1.
- [ ] Invito ricreato — passi: cancella a mano l'invito del bot creato per A (Impostazioni server → Inviti); B2 riapre l'indirizzo (subito se il bot ha «Gestisci canali», se no dopo 5 minuti). Risultato atteso: ne nasce uno nuovo e l'ingresso va ad A.
- [ ] Permesso del membro — passi: togli «Crea invito» ad A (o a @everyone) in tutti i canali; B apre il link di A. Risultato atteso: «Link non attivo», nessun invito nuovo; A con `/utility-server inviti link` legge che non ha il permesso. Server con canale degli aggiornamenti della community: l'invito punta a un canale pubblico, non a quello.
- [ ] Uscita — passi: B esce. Risultato atteso: lo storico di A mostra B come uscito; se esce A, il suo indirizzo non funziona più.
- [ ] Server senza permesso o con inviti in pausa — passi: togli «Crea invito» al bot (poi, in un altro giro, metti in pausa gli inviti). Risultato atteso: la pagina dice perché non funziona, senza nomi.
- [ ] Opzioni — passi: `/admin-moduli inviti canale:#registro ruolo:@Membri`; poi la stessa cosa dalla pagina «Inviti» del pannello. Risultato atteso: stesse impostazioni in entrambi; chi non ha il ruolo non ottiene il link; il registro scrive chi entra e con quale link.
- [ ] Altri tipi — passi: entra con un invito normale e (se il server ha il vanity) con l'indirizzo personalizzato. Risultato atteso: tipo «invito normale» e «indirizzo personalizzato»; senza «Gestisci server» il tipo è «sconosciuto».


## Core — giro r10 (#66, #93, #109, #113)

1. `/admin-bot setup wizard`: passo Ruoli (scegli un ruolo mod: si salva subito; ruolo admin senza «Amministratore»: rifiutato), poi un passo per categoria; nel passo Log il bottone crea i canali; «Salva» all'ultimo passo.
2. `/admin-bot setup attiva` senza categoria: sotto l'elenco compare «Gli altri bot di iYokai» con i link per Mod e bot musicali mancanti.
3. `/admin-bot premium sblocca modulo:` con cassa da 1.000.000 coin: conferma, poi il modulo è sbloccato per 30 giorni (`/admin-bot premium stato`); con cassa vuota: messaggio chiaro.
4. Bot con marchio (server premium): reinvita il bot con il link (serve il permesso dei comandi); i comandi compaiono nell'applicazione del marchio e rispondono con il suo nome e avatar; bottoni e menu funzionano.
5. App utente: menu sull'utente «Profilo iYokai» mostra livello e clan; «Stato nella rete» risponde solo a chi lo chiede. Comandi calcolatrice, conversioni, fusi, colori, QR, note e liste rispondono in privato.
6. `/admin-log webhook attivo:True` (serve «Gestisci webhook» e la chiave di cifratura): nel canale di log compare il webhook; un raid di prova scrive pochi messaggi con più embed. Cancella il webhook a mano: i log tornano al canale. `attivo:False` cancella i webhook.

## giro r11 — parole d'odio a livelli (D35)

Serve: server di prova con AutoMod e AI accesi (`/admin-ai attiva`), account A senza permessi, bot con «Gestisci messaggi» e «Moderare i membri», «Gestisci server» per il blocco nativo. Il proprietario del bot per la libreria.

- [ ] Blocco preventivo — passi: `/admin-automod odio blocco attivo:True`; in Impostazioni server > AutoMod compare «iYokai — Odio»; A scrive una voce di base seguita da una minaccia («… vi ammazzo»). Risultato atteso: Discord ferma il messaggio col banner con il testo predefinito; `messaggio:` cambia il testo; `attivo:False` toglie la regola; con 6 regole a parole già presenti il comando dice «NON acceso» e `/admin-automod odio stato` mostra il blocco spento. Discord deve accettare le 10 regex (sintassi Rust, ognuna ≤260): se rifiuta, il messaggio d'errore va riportato. Prova anche «n1gger vi ammazzo» e «terr0ni vi bruciamo» (bloccati) e «spicy chicken, I'll kill it» (passa).
- [ ] Cognome — passi: A scrive «Simone Negri lavora al supermercato». Risultato atteso: il messaggio resta.
- [ ] Insulto con parola sospetta — passi: A scrive «questa banda di negri rovina tutto». Risultato atteso: il messaggio sparisce, compare un richiamo («Richiamo 1 di 3…») che si cancella dopo circa 10 secondi; riga nel log AutoMod.
- [ ] Timeout — passi: A ripete l'insulto (frasi diverse) 3 volte entro un'ora. Risultato atteso: al terzo timeout di 60 minuti; `/admin-automod odio richiami richiami:2 timeout:5` cambia soglia e durata. Un admin non riceve il timeout.
- [ ] AI ferma — passi: `/admin-ai` spenta nel server (o fornitori fermi); A scrive «Simone Negri lavora al supermercato». Risultato atteso: il messaggio sparisce con l'avviso «non ho potuto controllare il contesto».
- [ ] Libreria — passi: il proprietario usa `/owner parole-odio azione:elenca`, poi `aggiungi` con una voce di prova e `approva`/`rifiuta` su una candidata. Risultato atteso: la voce aggiunta o approvata vale in un secondo server entro 5 minuti; un altro utente riceve «Solo il proprietario del bot».

## giro r10 — moderazione
- `/mod-sanzioni mute durata:2m`: il ruolo Muted sparisce da solo; `/mod-casi caso attive` lo elenca prima.
- `/mod-sanzioni mute hardmute:True`: spariscono gli altri ruoli (non Booster); `/mod-sanzioni unmute` li ridà.
- Utente silenziato che esce e rientra: ha ancora il ruolo Muted.
- `/mod-sanzioni opzioni imposta casi_esterni:True`, poi ban/kick/timeout dal menu di Discord: compare un caso e la riga nel log.
- `/mod-sanzioni opzioni imposta avviso_warn:2`: al terzo warn avviso nel log; `avviso_rientro:True`: rientra un utente con casi, avviso nel log.
- `/mod-casi caso registra`: caso nello storico, nessuna azione sul server.
- `/mod-canali clear attachments_only:True` (intent message_content acceso).
## giro r10 — log, ticket, vocali
- `/admin-log cerca ruolo ruolo:@X giorni:3`: solo eventi di quel ruolo, ultimi 3 giorni.
- Cambia i permessi di un canale (nega un permesso a un ruolo): il log dei canali elenca il ruolo tra «Permessi modificati».
- `/admin-log ignora` un canale vocale e un utente: entrare e uscire da quel canale non scrive nel log voce; il suo cambio di soprannome non va nel log; ruoli dati, timeout, permessi del canale, canale cancellato e mute del server ci vanno lo stesso (D34).
- `/admin-vocali opzioni copia_generatore:sì`: un nuovo vocale ha limite, qualità e permessi del generatore. Con titolo, testo e colore del pannello, `/admin-vocali panel` li usa.
- `/admin-vocali generatore aggiungi`: entrando nel secondo generatore nasce un vocale nella sua categoria, con il suo nome e limite.
- `/admin-ticket-opzioni chiusura due_passi:sì elimina_dopo_ore:1 categoria_chiusi:… nome_chiuso:chiuso`: chiudendo, il canale resta, l'utente non lo vede, va nella categoria dei chiusi e cambia nome. Riapri (bottone e `/ticket riapri`) lo rimette a posto; Elimina lo toglie; senza azioni sparisce dopo 1 ora. Un utente aggiunto con `/ticket add` non vede il ticket chiuso (dopo la riapertura va riaggiunto). Presa, chiusura e riapertura in 10 minuti: la terza rinomina può non avvenire (limite di Discord).

## AI e pannello web — giro r10 (#95, #91)

- [ ] Manutenzione AI (25.20) — passi: da owner `/owner ai manutenzione acceso:True messaggio:prova`; `chiedi` e `/ai spiega` rispondono con il messaggio di manutenzione, il resto del bot funziona. `acceso:False`: torna tutto. Da un altro account il comando risponde «solo del proprietario».
- [ ] Prova gratuita (25.23) — passi: `/owner premium toggle module_name:ai active:True`; in un server non sbloccato `/admin-ai attiva` e conferma. Risultato atteso: messaggio «prova gratuita di 7 giorni», `/admin-ai stato` mostra «Prova gratuita», l'AI risponde. Dopo 7 giorni (o `prova_inizio` portato indietro nel database): «prova finita».
- [ ] Bottone del pannello (25.27) — con `WEB_PANEL_PUBLIC_URL` impostato: `chiedi come accendo l'AI` mostra «Apri nel pannello» che apre `/server/<id>/admin-ai`; una domanda su un comando di moderazione non lo mostra.
- [ ] Pagine legali (24.6, C.5) — `/privacy` e `/termini` si aprono senza accedere; l'elenco dei dati e i fornitori AI sono giusti. Da rileggere come testo legale.
- [ ] Pagina del proprietario (C.4) — `/proprietario` si apre solo con l'account `OWNER_ID` (altri: «Accesso negato»); «Rendi premium/gratuito» cambia `/owner premium list`; manutenzione AI dal sito come dal comando.
- [ ] Pagina AI del server (24.2) — `/server/<id>/admin-ai`: senza la casella di consenso non si accende; poi privacy, lunghezza e memoria cambiano `/admin-ai stato`.

## giro r11 — utility (D36, D37)

- [ ] Link personale (D36) — passi: `/admin-moduli inviti chi:chi può creare inviti`; un membro senza «Crea invito» chiede `/utility-server inviti link`: rifiutato. Poi `chi:tutti`: riceve il link e funziona. `chi:solo un ruolo ruolo:@X`: solo chi ha @X. `chi:nessuno`: nessun link. Stessa scelta nella pagina del sito `/server/<id>/inviti`.
- [ ] Ban e addio (D37) — passi: `/admin-benvenuto addio enabled:True channel:#addii`; bandisci A (account di prova): escono prima il martello e poi «Ciao, è stato bello vederti». `/admin-benvenuto extra` → «Ban e addio»: scegli «solo l'addio», carica una gif per l'addio e un link https per il ban; prova ban e uscita normale; «nessuno» non scrive niente. Con raid attivo: nessun messaggio al bannato.
## Livelli, economia e musica — giro r11 (D38, D30)
1. `/admin-livelli xp nome_moneta:gemme` con un'emoji nel nome: rifiutato. Con nome valido e senza immagine: la risposta propone `immagine_moneta`.
2. `/admin-livelli xp immagine_moneta:` con un PNG grande: salvato; `/monete balance`, `/monete cassa`, una partita di `/fun` e `/monete-clan info` mostrano la stessa miniatura accanto al saldo.
3. `senza_immagine: Sì`: torna la moneta gialla di iYokai.
4. Aggiungi `MUSIC_TOKEN_6` nel `.env` e riavvia: parte «Music worker 6»; `/music play` lo assegna quando i primi 5 sono occupati. Un `/music stop` su un server non ferma la radio del bot principale.

## AI giro r12 (r12ai)
1. Assistente: `chiedi cosa posso fare qui` elenca eventi e comandi; `chiedi attiva la musica` con modulo spento mostra il bottone per l'admin; «Configura tutto» accende i moduli.
2. `/admin-ai boss imposta` poi `/admin-ai boss avvia`: annuncio con immagine, bottoni di azione, premi a fine evento; con AI spenta il mostro è quello pronto.
3. `/admin-ai dungeon avvia`: classi, voto a bottoni, finale; `/admin-ai dungeon storie` conta la libreria.
4. `/admin-ai mistero crea` e `/ai mistero` con il codice: premio al server o canale segreto che si richiude.
5. `/ai spirito` e `/ai frammenti`; `/ai preferenza acceso:No` e poi `chiedi`: non risponde.
6. Wizard `/admin-bot setup wizard`: alla fine compare la scelta del tema; `/admin-ai lore tema:pirati nomi_a_tema:Sì` cambia moneta, punti e titoli (`/level` senza immagine).
7. `/utility report` con e senza `categoria`: il messaggio allo staff ha «Etichetta»; il menu cambia la categoria solo allo staff.
8. `/admin-ai staff incidente`, `/admin-ai staff regola testo:niente link` (poi Attiva e controlla `/admin-automod status`), `/admin-ai staff cerca-log`.
9. **Da attivare dall'owner:** ricerca sul web (`RICERCA_WEB_URL`, `RICERCA_WEB_CHIAVE`): poi `chiedi domanda cerca:Sì`.
10. `/admin-ai riepilogo imposta` con canale e orario, poi `/admin-ai riepilogo anteprima`: totali veri dei messaggi, canale più vivace; `/ai avviso parola:...` avvisa in DM alla parola chiave.
11. Ticket: bottone «Assistente» nel ticket aperto; prima risposta automatica solo se accesa nel pannello (`/admin-ai staff prima-risposta`); risposte standard con allegato ancora disponibili dopo un riavvio.
12. **Voce (da attivare dall'owner):** installare `sherpa-onnx`, mettere il modello Piper «paola» in `VOCE_MODELLO_DIR`, riavviare. Poi `/admin-ai voce imposta attiva:Sì tono:scherzosa`, `/admin-ai voce parla testo:Ciao`: arriva un vero vocale con sotto «Trascrivi» e «Nella mia lingua» (risposta privata, lingua del client). `/ai parla`. Tono piccante: solo nei canali NSFW. `/admin-ai voce imposta saluti_canale:#generale` e scrivi «buongiorno» in due: un solo saluto a voce con i nomi.
    - **Voce, passo 1 (VO1, #142):** con `pip install -r requirements-voce.txt` (Kokoro, facoltativo) `/ai parla testo:Bonjour à tous lingua:francese`: arriva un vocale; con `lingua` senza voce (es. tedesco) arriva solo il testo. `privato:Sì`: il vocale arriva nei messaggi privati; con i DM chiusi risposta privata chiara, nessun errore. Un testo con parola vietata del server si ferma prima della voce; dopo 20 vocali al giorno o entro 30 secondi dal precedente, si ferma. Sotto il vocale: «Nella mia lingua» due volte con lo stesso client: la seconda volta è immediata (traduzione salvata). `piccante` solo in un canale NSFW del bot NSFW: altrove suona `provocante`.
13. **Trascrizione (da attivare dall'owner):** `VOCE_TRASCRIZIONE_URL` https e `VOCE_TRASCRIZIONE_ADDESTRA=no`; in iYokai App tasto destro su un vocale, «Trascrivi vocale».
14. **Bozze di codice (da attivare dall'owner con `GITHUB_BOZZE_TOKEN` e `GITHUB_BOZZE_REPO`):** da un altro server `/utility ...` richiesta di un comando, l'owner approva; entro 10 minuti arriva in DM il link della pull request in bozza (o la bozza come file se il token manca). La pull request resta in bozza.
15. `/admin-ai privacy`-come-owner: `/owner privacy richieste` mostra per ogni richiesta una riga di riassunto con l'azione proposta dall'AI (o «proposta fissa» se l'AI è ferma); `approva` e `rifiuta` restano a mano.
16. `/owner ai modello` (solo owner): senza opzioni elenca i fornitori; `fornitore:x fascia:alta` e `tetto_token:300` valgono subito; `togli_tetto:Sì` lo toglie.
17. Canale con `/admin-ai traduzione`: tre messaggi di fila della stessa persona danno una sola traduzione.
18. iYokai App: `/trova cosa:promemoria` elenca comandi e menu; `/ai domanda:...` risponde con l'AI e, con l'AI ferma o spenta da `/ai preferenza`, ripiega sulla ricerca.
19. Pannello: `/server/<id>/admin-ai` ha i link a «Altre scelte» (lore, quote, parole vietate, canali spenti: si ritrovano poi in `/admin-ai stato`), «Riepilogo» (ultimo riepilogo) e «Uso dell'AI».
20. `/ai preferenza stile:Sì` da una persona; un'altra usa `/ai stile argomento:... di:@persona`: arriva un testo nello stile con la nota «non l'ha scritto lui». Senza il permesso: rifiutato e l'AI non parte.

## giro r12 — resto (D48, D49, D50)

- [ ] Risposta con jolly (14.7) — passi: `/admin-messaggi risposte crea parola:ciao* risposta:Ciao!`; scrivi «ciaooo a tutti» e «ciao». Risultato atteso: risponde a tutti e due; `parola:***` è rifiutata.
- [ ] Benvenuto in un forum (18.1) — passi: `/admin-benvenuto messaggio enabled:Sì channel:#un-forum`; entra un account di prova. Risultato atteso: un post «Benvenuti» nel forum col testo (senza immagine); cancella il forum ed entra un altro account: il proprietario riceve un solo avviso.
- [ ] Log della scala (18.7) — passi: `/admin-sicurezza escalation enable warn_manuali:Sì`, tre `/mod-sanzioni warn` allo stesso membro. Risultato atteso: nel canale del mod-log compare la riga «Scala di escalation» con l'azione e il caso.
- [ ] Wizard con i canali (22.16) — passi: `/admin-bot setup wizard`; nei passi Moderazione, Sicurezza, Community premi «Crea il canale …». Risultato atteso: nasce il canale (riservato i primi due), il mod-log e gli allarmi lo usano, il benvenuto lo ha come canale (si accende dal passo e «Salva»).
- [ ] Profilo social nei feed (10.5, 10.6, 10.13) — passi: `/admin-alert piattaforme feed feed_url:https://www.tiktok.com/@qualcuno`. Risultato atteso: rifiutato con il rimando a `/admin-alert piattaforme guida-social`; un feed vero (anche di RSSHub) passa.
- [ ] Vista dei log su forum (8.17, D48) — passi: `/admin-log vista-forum dimensione:Un post per canale forum:#log-forum` e `dimensione:Un post per caso`; cambia un permesso di un canale e dai un warn. Risultato atteso: un post «#nome-canale» e un post «Caso #N» con le righe; senza forum il comando spegne la vista.
- [ ] Missioni e stagione (23.17, D49; superata dalla finestra di D51) — passi: `/admin-livelli progressi attivo:Sì`; scrivi qualche messaggio, `/monete daily`, poi `/level progressi`. Risultato atteso: la missione «ricompensa giornaliera» è 🎁; «Riscuoti» paga una sola volta; `sezione:Serie di giorni` mostra la serie; `sezione:Stagione del mese` mostra i gradini. Spenti, il comando lo dice e le monete non cambiano.
- [ ] Finestra dei progressi (23.17, D51) — passi: `/admin-livelli progressi attivo:Sì obiettivo_server:50`; scrivi messaggi e `/monete daily`; `/level progressi`, poi cambia sezione dal menu. Risultato atteso: tre gruppi di missioni (oggi, settimana, server), «Riscuoti» paga una volta sola; Traguardi con i segreti nascosti.
- [ ] Serie e scudo (23.17, D51) — in «Serie di giorni»: «Compra uno scudo», «Accendi il promemoria». Risultato atteso: scudo sul saldo; dopo 20 ore dall'ultimo `/monete daily` arriva un messaggio privato; a 7 giorni compare il badge Scintilla in `/level collezione equipaggia`.
- [ ] Pass di 90 giorni (23.17, D51) — in «Pass di 90 giorni»: «Riscuoti» e «Apri la traccia premium» (con un account booster, o con 500.000 coin). Risultato atteso: coin per livello, traccia premium doppia, badge ai livelli 10, 25, 50.
- [ ] Carico solo admin (23.17, D51) — `/mod-casi carico` con un moderatore non admin: rifiutato; con un admin: elenco con tempi di risposta, riaperti, annullate in appello, voto, e il campo «Turni».
- [ ] Forum con post bloccato (8.17) — blocca o archivia un post della vista e genera un evento; metti «tag obbligatori» al forum. Risultato atteso: il post si riapre (o ne nasce uno con un tag), nessun errore ripetuto nei log.
- [ ] Rischio (23.17, D50) — passi: `/mod-casi rischio member:@account-con-warn`. Risultato atteso: punteggio con i motivi, in un messaggio privato.
- [ ] Transcript alla chiusura (13.10) — con l'intent Message Content acceso: apri un ticket, scrivi due messaggi con un allegato, chiudilo. Risultato atteso: il transcript nel canale log ha il testo e l'allegato.
- [ ] NSFW (16.10) — da attivare: app «iYokai NSFW» nel Developer Portal e `NSFW_TOKEN` nel `.env`; poi `/nsfw-admin attiva` e `/nsfw cerca` in un canale con il flag età.
- [ ] Kick (23.11) — da attivare: `KICK_CLIENT_ID` e `KICK_CLIENT_SECRET` nel `.env`; poi `/admin-alert piattaforme kick` e `/admin-alert piattaforme ruolo-live`.
## giro r12 — piattaforme (iYokai App, Desktop, pannello)

- [ ] Menu del messaggio (B.2) — installa l'app sul tuo account; col tasto destro su un messaggio compaiono 12 voci in «App» (Discord ne ammette 15). Traduci e Spiega rispondono solo a te.
- [ ] Risposte salvate (B.5) — `/risposta salva nome:ciao testo:...`, poi `/risposta usa` in un server dove il bot non c'è: esce come messaggio dell'app (serve «Usa app esterne»).
- [ ] Profilo globale (B.6) — `/profilo carta:sì` mostra livello, clan e medaglie; un altro utente vede i tuoi dati solo se in `/impostazioni` hai acceso il profilo pubblico.
- [ ] Playlist e radio (B.8) — `/playlist crea`, `aggiungi`, `mostra`, `togli`, `elimina`; `/radio ora` mostra il brano e il bottone «Cerca il testo».
- [ ] Activity radio (B.8, **da attivare**) — nel Developer Portal: Activities acceso, mappa URL `/` sul dominio del pannello, `RADIO_STREAM_URL` facoltativo. Poi dal selettore delle Activity «radio iYokai» si apre e mostra il brano; fuori da Discord `/attivita/radio` si apre in una scheda.
- [ ] Assistenza (B.9, **da attivare** `SUPPORT_CHANNEL_ID`) — `/supporto` apre un thread nel canale dello staff; una risposta nel thread arriva in DM; archiviare il thread chiude la richiesta.
- [ ] Storico (B.10) — `/impostazioni` acceso lo storico: `/storico` elenca gli ultimi comandi; spento lo cancella.
- [ ] Desktop: collegamento (D.1) — `/desktop collega` mostra il codice una volta; `python -m iyokai_desktop configura --servizio https://… --app-id …`, poi `collega`: «Fatto». `/desktop scollega` e il programma risponde «Codice non valido o revocato».
- [ ] Desktop: stato (D.2-D.4, **da attivare** ID applicazione e immagini in Art Assets) — `presenza --details "Ciao" --state "Prova"` compare nel profilo Discord; `rotazione a b --ogni 30` cambia da solo; `presenza --ferma` lo toglie. Da provare su Windows, macOS e Linux (socket e pipe diversi).
- [ ] Desktop: avvisi (D.5, D.6) — `/desktop avvisi acceso:sì` e `/desktop parole`; un amico ti menziona, ti risponde o scrive la parola: `avvisi` mostra la notifica di sistema (Windows e macOS da provare: usano PowerShell e osascript), `menzioni --apri 1` apre il messaggio. In un canale che non vedi non arriva nulla.
- [ ] Desktop: storico, traduzione, risposte (D.7, D.8) — `storico`; copia un testo e `traduci-appunti --lingua en` lo sostituisce con la traduzione; `incolla ciao` mette la risposta negli appunti. Assegna una scorciatoia del sistema a `traduci-appunti`.
- [ ] Desktop: server e staff (D.9, D.10) — `server` elenca i server con iYokai e dove sei staff; `staff blocca <server> <canale>` blocca il canale per @everyone, `sblocca` lo riapre, `timeout <server> <utente> 5`, `annuncio`. Da un account senza il permesso: «Non hai il permesso». `staff azioni <server>` elenca cosa è stato fatto.
- [ ] Desktop: funzioni di Discord (D.11) — `avanzate` elenca notifiche del client e voce come «Da attivare».
- [ ] Pagina del modulo (24.2) — `/server/<id>` mostra «Impostazioni» sui moduli verify, music, tickets, moderazione, suggerimenti, automod, inviti, spam-trap; cambiare un valore lo scrive come il comando e compare nello storico.
- [ ] Editor (24.5) — `/server/<id>/editor/embed`: anteprima e salva; `/embed` del bot lo vede tra i salvati. `/server/<id>/editor/benvenuto`: salva e prova con un nuovo ingresso.
- [ ] Wiki statica (#147) — `python3 scripts/genera_wiki.py cartella` e apri `cartella/wiki/index.html` servita dalla radice.
- [ ] Lingue (21.6) — con la lingua del server in inglese, il benvenuto di base, i messaggi di role menu, verifica e appello dello spam-trap escono in inglese; in italiano escono in italiano.
- [ ] Lingue (21.1, r12) — server in inglese (`/admin-bot lingua set en`): `/level rank`, `/music coda mostra`, `/mod case view`, `/ticket` (benvenuto del ticket), `/report` (embed nel canale delle segnalazioni) e il pannello di verifica escono in inglese. Poi `/utility lingua it` per te sola: le risposte effimere passano in italiano, i messaggi pubblici e i log dello staff restano in inglese. Server di nuovo in italiano: tutto torna in italiano, con le stesse frasi di prima.
- [ ] Riordino dei gruppi (D56, r13gruppi) — dopo la sincronizzazione (annuncia prima con `/owner system announce`: i vecchi percorsi spariscono). (1) In un server dove prima avevi spento un comando con `/admin-bot politica comando` (es. `fun meme`): `/immagini meme` resta spento e risponde «comando spento»; riaccendilo col nome nuovo. (2) `/owner` è invisibile in ogni server tranne quello dell'owner; da un account diverso da OWNER_ID, anche nel server dell'owner, `/owner ai manutenzione`, `/owner ai modello`, `/owner ai boss-rete` e `/owner parole-odio` rispondono «riservato al proprietario» e l'autocompletamento di `fornitore` non suggerisce nulla. (3) Con un account senza permessi non vedi i gruppi staff (`/admin-messaggi`, `/admin-giveaway`, `/admin-ticket`, `/ticket-pannelli`, `/admin-automod-filtri`, `/admin`, `/economia`, `/admin-ruoli`); vedi `/immagini`, `/giochi`, `/utility-server sondaggi`, `/ai`, `/monete`, `/fun`, `/utility`, `/level`. (4) Le eccezioni messe in Integrazioni sui gruppi vecchi non passano ai nuovi: da rifare. (5) Lo staff con il ruolo admin del bot ma senza «Gestisci server» non vede i gruppi staff: si risolve col pannello (permessi dei comandi per ruolo, `applications.commands.permissions.update`), non ancora attivo. (6) `/admin-ticket-opzioni limiti`, `/admin-ticket modmail attiva`, `/admin-messaggi tag crea`, `/admin-ruoli-menu crea`, `/admin-livelli xp`, `/admin-automod-filtri invites` funzionano come i vecchi.
- [ ] Livelli di abbonamento (D57) — con tutto gratuito `/premium` e `/vip` non compaiono. Dal database: `INSERT INTO livelli_funzione VALUES ('ai_voce','premium')` e riavvia (il pannello li cambierà senza riavvio): compare `/premium` con `elenco` e `info`; `/premium elenco` mostra la funzione, `area` completa con i gruppi; `/ai parla` da un account non owner dice che serve il livello Premium. Rimetti la riga a gratuito (cancellala): al riavvio `/premium` sparisce.
- [ ] Comandi dello staff sotto il ruolo (D60, r13ruoli) — dopo la sincronizzazione (annuncia prima con `/owner system announce`: le eccezioni messe in Impostazioni → Integrazioni si perdono perché i gruppi hanno ID nuovi e vanno rimesse). (1) Con un account amministratore scrivi `/admin`: compaiono tutti i gruppi `admin-…` (20), poi `/admin-ti` restringe a `admin-ticket` e `admin-ticket-opzioni`; ripeti su desktop, sul web e sul telefono e annota se il selettore mostra solo i gruppi che iniziano con `admin` o anche quelli che lo contengono. (2) Scrivi `/mod`: compaiono solo `mod-sanzioni`, `mod-casi`, `mod-canali`, `mod-ban`; scrivi `/founder`: compare `/founder`. (3) Con un account senza permessi non compare nessun gruppo `admin-`, `mod-` o `founder`; un moderatore con solo «Metti in timeout i membri» vede i `mod-…` ma non `mod-ban`. (4) Un amministratore che non è il proprietario del server vede `/founder`, lo lancia (`/founder backup sincronia`) e riceve «Questo comando è riservato al proprietario del server.»; il proprietario lo usa. (5) In un server dove avevi spento un comando prima della sincronizzazione (es. `/mod warn`): `/mod-sanzioni warn` resta spento («comando spento»). `/admin-bot politica elenco` mostra i nomi nuovi; `/admin-bot politica comando` non permette di spegnere `admin-bot`. (6) `/admin-automod-filtri invites` si può spegnere. (7) Cambia la lingua del server in inglese: i nomi dei gruppi mostrano `admin-tickets`, `mod-sanctions`, `founder` (il prefisso resta uguale) e `/admin` trova ancora tutti i gruppi. Risultato atteso: tutto come descritto.
- [ ] Paese nella verifica web (D53, r14paese) — `python3 scripts/aggiorna_geoip.py`, `GEOIP_PAESI_MMDB` nel `.env`, riavvia. Server con verifica «Pagina web»: imposta `verify_paesi` = `IT`, `verify_paesi_soglia` = 2, `verify_paesi_minuti` = 10 e un canale staff (dal pannello, pagina Verifica). Verificati da IP italiano: passano. Due verificati da fuori paese (VPN): il secondo vede «in attesa dello staff» e nel canale staff compare l'avviso con paese e lingua e i bottoni Approva/Rifiuta; riavvia il bot e i bottoni funzionano ancora. Un non admin che preme: «Solo gli admin…». Approva: ruolo dato; Rifiuta: resta senza ruolo. Nel database `verify_paese` ha solo codice, lingua e stato (nessun IP). `/utility privacy cancella` toglie la riga. Senza file MMDB nessun errore e nessuno è fermato.


## AutoMod: regole, azioni e contatori (r15automod, D63, Refs #116)
- [ ] `/admin-automod actions-set` su `anti_caps` con cancella+mute, poi scrivi in MAIUSCOLO: il messaggio sparisce e arriva il timeout della durata di `mute-duration`.
- [ ] Un ban automatico: il DM arriva PRIMA del ban; se il bot non può bannare (ruolo sotto), il DM si cancella e lo staff riceve un solo avviso (azione sospesa 10 minuti).
- [ ] `/admin-automod riepilogo vista:violazioni` e `vista:ultime` mostrano righe e pagine; `/admin-automod azzera` chiede conferma e poi azzera.
- [ ] Un bot o un webhook non esentato non viene giudicato, salvo una regola che include «bot»/«webhook»; il bot stesso mai.
- [ ] `/admin-automod regole`: scegli categoria e regola, cambia canali/ruoli dai menu nativi, apri le finestre (Chi e quando, Sanzioni, Messaggi, Canale e ruoli, Contatore, Gruppo e calore) su PC e su telefono; «Salva» avvisa se al bot mancano permessi; «Prova» dice se la regola vale per una persona e se l'innesco scatta su un testo scritto.
- [ ] `/admin-automod gruppo nome: attivo:` accende/spegne le regole del gruppo; `/admin-automod immagini` senza opzioni mostra lo stato del filtro, con le opzioni lo cambia.
- [ ] `/admin-automod regole` → «Da modello» → «Solo link di YouTube»: salva, poi un link YouTube passa e uno Vimeo viene cancellato. Prova anche «Parolacce» e «Siti-vetrina degli inviti».
- [ ] `/admin-automod liste`: crea una lista, aggiungi e togli voci (finestra con paragrafo), le liste `@…` sono in sola lettura.
- [ ] Regola con azione «Decide lo staff» e una sanzione: nel log arriva il riquadro con Applica/Ignora; dopo un riavvio del bot i bottoni funzionano ancora; il secondo che preme riceve «già deciso»; un moderatore con il solo timeout non può applicare un ban.
- [ ] Un membro con un ruolo sopra quello del bot viola un filtro con timeout: il messaggio sparisce, nessun timeout, e i timeout degli altri membri continuano (nessun avviso «azione sospesa»).
- [ ] VPN e proxy nella verifica web (D64/D65, r15vpn) — `python3 scripts/aggiorna_geoip.py` e `python3 scripts/aggiorna_vpn.py`, metti `GEOIP_ASN_MMDB` (e `GEOIP_PAESI_MMDB`) nel `.env`, riavvia. Server con verifica «Pagina web», canale del registro della verifica impostato e ModMail acceso. Da una VPN commerciale (o Tor): la pagina dice «Spegni VPN o proxy e riprova» con il link per riprovare e il motivo di blocco invita a scrivere in privato; nel registro compare l'avviso «ha provato a verificarsi con VPN/proxy rilevato (metodo) ed è stato bloccato» con «Lascia passare»; un non admin che preme: «Solo gli admin…». Scrivi in privato al bot: si apre il ticket ModMail con il blocco allegato. «Lascia passare» (riavvia il bot: il bottone funziona ancora) e rifai la verifica con la stessa VPN: passa. Da una rete di casa: passa. Spegni `verify_blocca_vpn` dal pannello (pagina Verifica, di base acceso): nessun blocco. Secondo server di prova con l'utente già accettato: passa e gli admin vedono «già accettato da 1 server» senza il nome; accendi `verify_condividi_nome` nell'altro server: compare il nome. `/owner system storico-vpn` e il pannello (pagina del proprietario, «Storico VPN/proxy» con l'ID) mostrano i nomi. Con `VPN_PROXYCHECK_KEY`: una VPN non nei dati locali viene fermata (metodo servizio). Nel database nessun IP (`verify_vpn`, `verify_blocchi`, `verify_vpn_storico`); `/utility privacy cancella` toglie le righe. Con iCloud Private Relay: controlla l'esito e usa «Lascia passare».
- [ ] Storico più severo, IP cifrati e invito ovunque (D67, r16verifica) — metti `VERIFY_IP_ENCRYPTION_KEY` nel `.env` (`python3 -c "import secrets, base64; print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())"`), riavvia. (1) Soglia: con la stessa persona fai premere «Lascia passare» in 2 server: in un terzo server la VPN la blocca ancora; al terzo server (founder diversi, admin diversi, a più di un'ora di distanza) passa con l'avviso «già accettato da 3 server»; stesso admin o stesso founder o tre clic nella stessa ora: ancora bloccata. (2) IP: dopo una verifica web `/owner system storico-vpn utente:<id>` mostra l'IP con server ed esito, e la pagina `/proprietario/storico-vpn?utente=<id>` pure; un admin non lo vede né nell'avviso né nei log; nel database `verify_ip.ip_cifrato` non è leggibile. Senza chiave nel `.env`: nessuna riga. Esci dal server di prova: `scade_il` = 30 giorni; rientra: vuoto; espelli (kick): 180 giorni; banna: vuoto, sbanna: 30 giorni; `/utility privacy cancella` toglie le righe normali ma non quelle di un ban o kick. (3) Invito: con ModMail pronto, sbaglia il captcha (testo e immagine), blocca con l'età minima dell'account, premi il bottone senza captcha: ogni risposta dice di scrivere in privato; scrivi al bot: si apre il ticket col motivo; chi poi si verifica non apre più ticket col motivo vecchio.
- [ ] Filtro immagini sospette (D62, r15immagini) — sul server dell'owner: `sudo bash` con i passi di `docs/immagini-sandbox.md` (utente `iyokai-sbx`, cartella `/var/lib/iyokai/quarantena`, `iyokai-sandbox.service`), poi `systemctl status iyokai-sandbox` attivo. Accendi il filtro dal pannello (`immagini_filtro_attivo`) con un canale di log. (1) Manda una foto normale, un GIF animato e un WEBP: nessuna azione. (2) Manda una foto in movimento di Google o Samsung (JPEG con video): nessuna azione (non deve essere un falso positivo). (3) Con un account non staff manda un PNG con in coda un file ZIP (`cat foto.png a.zip > falsa.png`): messaggio cancellato, DM all'autore, nel log autore, canale, impronta e motivo, senza il file; l'autore va in timeout. (4) Manda un `.jpg` che in realtà è un PNG: sospetto. (5) Manda un'immagine con un QR verso `https://discord.com/ra/prova` e una con un QR verso un accorciatore: bloccate; una con un QR verso YouTube: passa. (6) `/owner immagini-trappola aggiungi immagine:<file>` poi manda una versione ridotta e ricompressa dello stesso file da un altro account: bloccata. Da un account non owner il comando risponde «solo il proprietario». (7) `systemctl stop iyokai-sandbox`, manda una foto: funziona lo stesso e il log del bot dice «sandbox ridotta» una volta sola. (8) Manda 30 immagini insieme dallo stesso account: nessun blocco del bot; con la coda piena il messaggio resta e il log dice «non analizzata (coda piena)»; l'owner riceve un solo DM ogni 10 minuti. (9) Dopo 72 ore (o abbassando `scade_il` nel database) la pulizia toglie il file sospetto dalla quarantena. (10) Ripeti il punto 3 con un account staff con «Gestisci server» e in un canale esente dell'AutoMod: stesso blocco, timeout se il bot può (D63).
## giro r16mod — blocco Moderazione (#115)
- `/mod-canali clear amount:50 tipo:solo-testo`, poi `tipo:emoji`, `tipo:webhook`, `tipo:iyokai`, `tipo:sospetti`: si cancellano solo i messaggi di quel tipo (solo emoji = nessuna lettera; sospetti = senza avatar, solo @everyone o account sotto i 7 giorni). La riga nel log dice il tipo.
- `/mod-canali clear amount:50 contains:ciao modo:inizia` (poi `finisce`, `uguale`): conta il punto del testo.
- `/mod-canali clear amount:300 contains:^\d+$ modo:regex`: cancella i messaggi fatti solo di numeri; una regex sbagliata (`(a)\1`) è rifiutata senza cancellare.
- `/mod-canali clear amount:50 dopo:<ID> prima:<link di un messaggio>`: solo quelli in mezzo; un link di un altro canale è rifiutato.
- `/mod-canali clear amount:50 piu_vecchi_di:2h` e `piu_nuovi_di:30m`: solo i messaggi di quell'età.
- `/mod-canali clear amount:1000` in un canale con oltre 100 messaggi più vecchi di 14 giorni: se ne cancellano 100 e la risposta dice quanti restano.
- `/mod-canali reazioni quanti:20` (poi con `emoji:👍`): le reazioni spariscono, i messaggi restano; riga nel log di moderazione.
- `/mod-casi caso durata case_number:<tempban|timeout|mute> durata:2h`: la fine cambia davvero (timeout sul membro, tempban/mute nello scheduler); su un warn è rifiutato.
- `/mod-casi caso nascondi case_number:N`: il warn non compare più in `/mod-casi avvisi classifica`; `nascosto:False` lo riporta.
- `/mod-casi caso esporta utente:@X`: arriva un file .txt con casi e note.
- `/mod-casi avvisi elenco` (pagine) e `azzera-tutti conferma:<numero giusto>`; con un numero sbagliato non toglie niente.
- `/mod-sanzioni opzioni imposta scadenza_automod:1`: un warn dell'AutoMod passa a non attivo dopo un giorno; un tempban o un timeout dell'AutoMod restano attivi.
- `/mod-canali clear amount:200 dopo:<ID di un messaggio di 20 giorni fa>`: i recenti spariscono subito (in blocco), solo i vecchi uno per uno.
- `/mod-casi caso durata` su un tempban da chi ha solo «Metti in timeout»: rifiutato; su un timeout di chi ha un ruolo più alto: rifiutato.
- [ ] Account rubato (D67, r17automod, #153) — con un account di prova (non staff) in 3 canali del server: (1) scrivi lo stesso messaggio con un link (es. «Nitro gratis qui https://example.com») in 3 canali diversi in meno di 2 minuti: al terzo i messaggi spariscono, l'account è in timeout (1 ora) e nel log AutoMod c'è UN solo messaggio «Account probabilmente compromesso, N invii in M canali», senza file. (2) Scrivi un quarto messaggio uguale (se il timeout lo permette, da un altro canale prima del timeout): l'avviso si aggiorna, non ne nasce un altro. (3) L'account di prova riceve in privato «Sei stato limitato da iYokai per una presunta violazione del tuo account…» una sola volta. (4) Con ModMail acceso e una categoria scelta, il suo messaggio in privato apre il ticket con il motivo «Account probabilmente compromesso». (5) Manda un'immagine malevola (es. PNG con un ZIP in coda): timeout di 24 ore, un solo avviso, nessun log per immagine. (6) Ripeti con un account con «Gestisci messaggi»: con 3 canali nulla, con 5 canali stesso blocco; un annuncio in un canale annunci non conta mai; «Buongiorno a tutti!» (senza link) in 3 canali non fa nulla. (7) `/admin-automod immagini account_rubato:False` e ripeti (1): nessuna azione. (8) `/admin-automod immagini rubato_minuti_uguali:5 rubato_minuti_malevole:30` e ripeti (1) e (5): timeout di 5 e di 30 minuti; `/admin-automod immagini` senza opzioni mostra i minuti. (9) Con l'account di prova in due server col ModMail pronto, fai scattare (1) in entrambi: il suo DM mostra il menu «Sei stato bloccato o limitato in più server…» con i due server; scelto uno, il ticket nasce lì con il campo «Blocco o limitazione»; chiusa la conversazione, il DM successivo apre il ticket nell'altro server.
- [ ] Regole AutoMod su eventi (A9, r17automod, #116) — crea regole personali con `evento` e innesco (dal pannello `/admin-automod regole`, o scrivendole nel database) e prova con un account non esente: (1) evento `vocale`, innesco `spostamenti_vocali` 3 in 30 s: spostati 3 volte fra canali vocali, scatta alla terza (timeout o log). (2) evento `thread`, innesco `thread_raffica` 3 in 5 minuti: crea 3 thread. (3) evento `nome`, innesco `nome` con la parola «prova»: cambia soprannome in «prova prova», scatta; vale anche al cambio del nome utente e all'ingresso. (4) evento `ruolo_dato` (con `ruoli`) e `ruolo_tolto`: dai e togli il ruolo a mano, scatta; se è la stessa regola a dare il ruolo, NON deve ripartire all'infinito. (5) eventi `ingresso` e `uscita` con azione `log`. (6) evento `caso` con `casi: ["ban"]`: fai un `/modban ban` a mano, scatta; un ban fatto da una regola non ne fa partire un'altra. (7) Quattro regole `ingresso` insieme: ne scattano 3 ogni 10 secondi. (8) Stato personalizzato (AMD-018): senza `AUTOMOD_STATO_ATTIVO=1` e senza l'intent Presenze acceso nel portale di Discord non succede nulla; con entrambi, un testo vietato nello stato fa scattare la regola `stato`.
- [ ] Ticket T1 (D66, r16ticket) — (1) `/admin-ticket-pannelli motivo-aggiungi` due motivi su un pannello: il bottone mostra un menu con i motivi e «Altro»; un motivo apre il ticket con il suo testo nell'embed; «Altro» apre la finestra (o il modulo, se il pannello ne ha uno). 24 motivi: il 25° è rifiutato. (2) Tasto destro su un messaggio → App → «Apri ticket»: un utente apre il ticket con il messaggio citato; lo staff con «Gestisci messaggi» sceglie anche «Apri e aggiungi l'autore». (3) `/admin-ticket ruolo aggiungi ruolo livello:admin` e un altro ruolo addetto: l'addetto che usa `/ticket forceclose` riceve «Solo gli admin»; l'admin la esegue. (4) Menu «Gestisci» sul benvenuto → «Solo admin»: gli addetti perdono la vista del canale e gli admin restano; «Tutto lo staff» la ridà. `/admin-ticket-opzioni accesso solo_admin:sì`: i ticket nuovi nascono già così. Controlla che il menu non superi le 5 righe con il bottone dell'assistente AI.
- [ ] Menu «Gestisci» in ogni benvenuto (r16ticket) — ogni ticket nuovo mostra sotto il benvenuto il menu «Gestisci (staff)», anche senza assistente AI. Controlla che sia leggibile da telefono, che l'utente che preme riceva «Solo gli admin dei ticket possono farlo» e che con il bottone dell'assistente AI le righe siano 2. Scegli due volte di fila la stessa voce (es. «Etichette»): deve rispondere anche la seconda volta. Con «Solo admin» attivo, un admin prende e poi rilascia il ticket: gli addetti (anche un reperibile) non tornano a vederlo.
- [ ] Ticket T2 (D66, r16ticket) — `/admin-ticket-opzioni chiusura formato:entrambi allegati_zip:sì` su un pannello. In un ticket scrivi un messaggio con `<b>prova</b>`, allega una foto, un PNG con in coda uno ZIP e un PDF; chiudi. Nel canale dei log e in DM arrivano il `.txt`, il `.html` e lo `.zip`. Apri l'HTML da telefono e da PC (anche offline): testo `<b>prova</b>` visibile come testo, foto ricodificata visibile, il PNG trappola solo con nome e impronta, il PDF solo nell'elenco; nessun avatar remoto. Lo ZIP contiene `immagine-001-….png` ed `elenco-allegati.txt`, mai i file originali. Con una conversazione molto lunga (o molte foto) l'HTML si divide in parti sotto i 10 MiB. Con `formato:testo allegati_zip:no` il transcript è quello di sempre.
- [ ] Ticket T3 (D66, r16ticket) — (1) `/admin-ticket etichette aggiungi nome:Urgente colore:#E74C3C`, poi una seconda; `elenco` le mostra. In un ticket, menu «Gestisci» → «Etichette»: scegli due etichette; il benvenuto prende il colore della prima e mostra il campo «Etichette»; riapri il menu: le due sono già selezionate; toglile tutte: il campo sparisce. Il nome del canale non cambia. (2) Con due pannelli in due categorie e ruoli diversi: «Gestisci» → «Sposta in un altro pannello» (solo admin dei ticket; un addetto riceve il rifiuto): il canale cambia categoria, i ruoli del vecchio pannello perdono la vista e quelli del nuovo la ottengono; compare l'avviso. Con la categoria di destinazione piena (50 canali): messaggio chiaro e nessuna modifica. Con più di 24 pannelli compare «Altri…» e la finestra col nome. (3) `/admin-ticket risposte articolo`: crea «Rimborso acquisto» (finestra); `numero:` con completamento lo corregge, con `elimina:sì` lo toglie. In una conversazione ModMail, `/ticket rispondi testo:` suggerisce gli articoli: scegline uno e l'utente riceve il testo dell'articolo (un valore a mano «a:999» dà «Nessun articolo»). Apri un ticket scrivendo «vorrei un rimborso per il mio acquisto»: compare l'articolo suggerito; con un testo senza attinenza no.

## giro r17mod, M4 — voce (#115)
- `/mod-canali vocale muta membro:@X` (poi `attivo:False`) e `sordina`: il mute/sordina del server compare e si toglie; chi non ha «Silenziare i membri» (o «Mettere in sordina») è rifiutato con il nome del permesso; riga nel log di moderazione.
- `/mod-canali vocale scollega membro:@X` e `sposta membro:@X canale:#altro`: il membro esce o cambia canale; se non è in vocale il messaggio lo dice.
- `/mod-canali vocale sposta-tutti da:#A a:#B` con 5+ persone in #A: tutte passano in #B; con oltre 200 la risposta dice quanti ne restano.
- `/mod-sanzioni mute membro:@X motivo:... vocale:scollega` mentre è in vocale: riceve il mute e viene scollegato; con `vocale:sposta` senza `canale_vocale` il mute non parte.
- `/mod-canali vocale dove membro:@X`: da in vocale dice il canale; fuori dal vocale con `avvisa:True` ti arriva un messaggio privato appena entra (una sola volta).

## giro r17mod, M5 — opzioni dei comandi (#115)
- `/mod-sanzioni warn membro:@X` senza motivo: con le opzioni di base risponde «il motivo è obbligatorio»; dopo `/mod-sanzioni opzioni imposta motivo_obbligatorio:False` il warn parte con «Nessun motivo indicato».
- `/mod-casi motivi aggiungi nome:spam testo:...`, poi in `/mod-sanzioni warn` scrivi nel campo motivo «sp»: compare il suggerimento; scelto, il caso riporta il testo intero. `elenco` e `togli` funzionano; chi non ha «Gestire il server» non può aggiungere né togliere.
- `/mod-ban tempban membro:@X duration:1h giorni_messaggi:2`: i messaggi di 2 giorni spariscono; senza l'opzione vale quella di `/mod-sanzioni opzioni`.
- `/mod-ban kick membro:@X cancella_messaggi:5`: spariscono i suoi ultimi 5 messaggi del canale; senza «Gestire i messaggi» il kick non parte.
- `/mod-sanzioni warn membro:@X dm:False`: nessun DM; con `dm:True` il DM parte anche se spento nelle opzioni del server.
- `/mod-casi caso motivo` con un motivo pronto nel campo: il caso prende il testo.

## giro r17mod, M7 — canali, nomi, entrati (#115)
- `/mod-canali slowmode seconds:30 categoria:<una categoria>`: tutti i canali di testo della categoria prendono 30 secondi; con `seconds:0` si tolgono.
- `/mod-canali slowmode lunga:2d` in un canale: Discord mostra 6 ore; un utente senza permessi scrive, poi riscrive dopo 7 ore: il secondo messaggio sparisce (con 2 giorni di attesa) e arriva un solo avviso in privato; lo staff scrive senza limiti. `slowmode seconds:0` nello stesso canale toglie anche il lungo.
- `/mod-canali slowmode` senza valori: elenco dei canali con slowmode, quelli lunghi segnati «gestito dal bot».
- `/mod-sanzioni nick membro:@X nuovo:Prova`, poi senza `nuovo`: il soprannome cambia e si azzera; senza «Gestire i soprannomi» è rifiutato; su chi sta più in alto di te è rifiutato.
- `/mod-ban massa entrati minuti:10 azione:Espelli motivo:prova` con un account di prova appena entrato: compare il numero e «Conferma»/«Annulla»; «Conferma» lo espelle (caso nel registro); un altro utente che preme il bottone è rifiutato.
- [ ] Calore e soglie per canale (A10, r18automod, #116) — (1) `/admin-automod calore attivo:Sì soglia:100 calo:10 timeout_minuti:2 avviso:Sì`; in `/admin-automod regole` metti 60 di calore (finestra «Gruppo e calore») a un filtro attivo, per esempio le maiuscole. Con un account di prova non staff manda due messaggi di seguito che fanno scattare il filtro: al secondo il timeout di 2 minuti e un avviso (warn). (2) Manda un solo messaggio, aspetta 6 minuti, mandane un altro: nessuna sanzione (il calore è sceso a zero). (3) `fermo_minuti:5 fermo_peso:3` su un canale rimasto fermo più di 5 minuti: un solo messaggio con 40 di calore vale 120 e scatta subito. (4) Regola personale con innesco `soglia_canale` e soglia `5/10` (azione: rallenta il canale): 5 messaggi di persone diverse in 10 secondi la fanno scattare; i bot non contano. (5) Regola personale con evento `ruolo_dato` e un ruolo nel campo «Ruoli (ID o menzioni)»: scatta solo dando quel ruolo; con evento `caso` e «warn, ban» scatta solo per quei casi.
- [ ] Pulizia dei canali (A11, r18automod, #116) — (1) `/admin-automod pulizia canale:#prova ogni:1h tipo:tutti`: risponde con lo stato e dice che il primo giro parte dopo un'ora. Metti nel canale 3 messaggi nuovi, uno fissato e uno di un bot; per provare senza aspettare, sul database `UPDATE automod_pulizie SET ultimo_giro = now() - interval '2 hours'` e attendi al massimo 5 minuti: spariscono i messaggi nuovi e quello del bot, il fissato resta. (2) Con `tipo:persone` il messaggio del bot resta; con `tipo:link` o `inviti` vanno solo i messaggi con link o inviti; con `tipo:allegati` quelli con file. (3) Con `fissati:Sì` va anche il fissato. (4) Un canale con messaggi di più di 14 giorni: li cancella uno per uno (al massimo 100 per giro, lentamente), senza errori nel log. (5) Togli a Yokai «Gestisci messaggi» nel canale: lo stato lo segnala e il giro non cancella nulla. Con il permesso solo sui nuovi (messaggi vecchi che Discord rifiuta) dopo 3 rifiuti la pulizia si spegne e lo staff riceve un avviso. (6) Cancella il canale: la riga sparisce (`SELECT * FROM automod_pulizie`). (7) `/admin-automod pulizia canale:#prova rimuovi:Sì` toglie la pulizia.
- [ ] Strumenti rapidi (B1, r19util, #128) — (1) `/utility strumenti caratteri testo:aé€` mostra 3 campi con nome e codice. (2) `/utility strumenti cronometro`, premi Giro due volte e Ferma: i giri compaiono nel testo, dopo Ferma i bottoni spariscono; riavvia il bot con un cronometro attivo e premi Giro: funziona ancora. (3) `/utility novita` mostra la voce del file. (4) `/utility-web wiki cerca:Roma` e `/utility-web dizionario parola:casa` rispondono con link e fonte; con un testo senza voce risponde «non trovata». (5) `/utility-web emergenza paese:ital` suggerisce Italia e mostra 112/113/118/115. (6) Il nome del gruppo `/utility-web` compare per tutti, anche in inglese (`/utility-web`).
- [ ] Servizi web (B2, r19util, #128) — (1) `/utility-web meteo citta:Milano` dà adesso e 3 giorni con la fonte; una città inesistente dice «non trovo»; scrivere nel campo città non propone nulla. (2) `/utility-web film titolo:Dark tipo:serie` e `tipo:film`. (3) `/utility-web gioco titolo:Portal`. (4) Senza `COINGECKO_API_KEY` `/utility-web prezzo` dice che non è attivo; con la chiave `/utility-web prezzo simbolo:btc` mostra prezzo e variazione. (5) `/utility-web accorcia` risponde «spento»; dopo l'accensione (B3) accorcia un link normale e rifiuta un link in lista phishing e uno già corto (bit.ly). Controlla che nei log non compaia la chiave.
- [ ] Messaggi dello staff (B3, r19util, #128) — (1) `/admin-messaggi scrivi canale:#x`: compare la finestra; il testo `@everyone ciao` arriva senza menzionare nessuno; con `rispondi_a:` (link) il messaggio è una risposta. (2) `/admin-messaggi auto citazioni:Sì`, poi incolla un link a un messaggio di un canale che vedi: il bot risponde con un embed; con un utente che non vede quel canale non cita. (3) `auto correggi_link:x.com → fixupx.com`, scrivi un link x.com: il bot risponde col link corretto; ripeti la scelta per spegnere. (4) `auto pubblica:#annunci` (canale annunci): un messaggio nuovo viene pubblicato; dopo 10 in un'ora il resto non parte e arriva un solo avviso nel canale dei log «server»; un canale normale è rifiutato. (5) `auto accorcia:Sì` e poi `/utility-web accorcia`. (6) `/admin-messaggi fissi imposta channel:#x modello:regole` e `fissi elenco`.
- [ ] Embed avanzati (B4, r19util, #128) — (1) Esporta un embed di un messaggio con `/admin-messaggi embed json azione:esporta nome:prova messaggio:<link>`, poi `azione:importa nome:copia` con il file: l'embed «copia» è uguale; senza file si apre la finestra per incollare. (2) `embed pubblica nome:a altri:b,c` manda un solo messaggio con 3 embed; due embed da 3.500 caratteri insieme sono rifiutati. (3) `embed bottoni azione:aggiungi nome:a tipo:link etichetta:Sito valore:https://...` e poi `tipo:tag valore:<tag>`: sul messaggio già pubblicato compaiono; il bottone tag risponde solo a chi lo preme; riavvia il bot e premilo ancora. `azione:togli numero:1` li toglie. (4) `embed pubblica nome:a formato:v2`: messaggio con componenti V2; con troppi campi risponde con l'errore dei 40 componenti; `embed modifica` lo aggiorna senza romperlo.
- [ ] Programmati che si ripetono (B5, r19util, #128) — (1) `/admin-messaggi programmati crea channel:#x duration:1h message:ciao ripeti:10m`: l'elenco mostra «ogni 10 minuti»; dopo l'invio il messaggio successivo è già in coda. (2) `ripeti:5m` è rifiutato. (3) `ora:09:30` senza altro: parte ogni giorno alle 9:30 ora del server. (4) `salta_se_ultimo:Sì`: se nessuno scrive nel canale, il secondo giro non invia. (5) `ping_ruolo:@Ruolo`: arriva un secondo messaggio con la menzione che sparisce dopo 10 secondi; senza «Menziona tutti» è rifiutato. (6) `programmati salta id:` (completamento) salta il prossimo giro; `annulla` ferma la serie; cancella il canale: la serie sparisce.
- [ ] Compleanni, promemoria e orari (B6, r19util, #128) — (1) `/admin-moduli compleanni membro membro:@X giorno:5 mese:11`: il bot lo registra; `/utility-server compleanno mostra membro:@X` lo mostra; `/utility-server compleanno prossimi` elenca i prossimi 15 con pagine. (2) `/utility reminder set duration:2m message:prova nel_canale:Sì`: messaggio pubblico con «Ricordalo anche a me»; un secondo utente lo preme; allo scatto il bot menziona tutti e due (senza @everyone); il bottone funziona dopo un riavvio e, a promemoria scattato, risponde «già scattato». (3) `/utility lingua fuso:Asia/Tokyo`, poi tasto destro su un tuo messaggio con «alle 21:00» > App > «Orari nel mio fuso»: l'orario compare nel fuso di chi legge. `fuso:nessuno` lo toglie.
- [ ] Suggerimenti: opzioni (B7, r19util, #128) — (1) `/admin-bot-config canale-suggerimenti channel:#sugg anonimi:Sì`, poi `/utility suggest text:prova`: l'embed dice «Anonimo»; con un utente senza permessi «Chi l'ha scritto» è rifiutato; con un admin mostra l'autore e nel canale dei log di moderazione compare la richiesta. (2) `soglia:2 colore:#FFD700`: con due 👍 di utenti (il bot non conta) l'embed diventa oro; togli un voto e torna al colore normale. (3) `solo_da:#sugg`: `/utility suggest` da un altro canale è rifiutato; rimetti lo stesso canale per toglierlo. (4) `esito:messaggio nuovo`: «Approva» lascia l'originale (senza bottoni) e scrive l'esito come risposta.

## giro r18mod, D68 e M6 — motivi con sanzione, DM unico (#115)
- Server nuovo: `/mod-casi motivi elenco` mostra 14 motivi con severità e sanzione (Spam lieve warn, Insulti media timeout 1h, Raid gravissima ban...). `/mod-casi motivi togli nome:Spam`, poi di nuovo `elenco`: Spam non torna.
- `/mod-casi motivi aggiungi nome:Bestemmie testo:... severita:Media azione:Timeout durata:2h` e `/mod-casi motivi modifica nome:Insulti azione:Kick`: l'elenco mostra la sanzione nuova. `durata` con azione Warn è rifiutata.
- `/mod-sanzioni applica membro:@X motivo:` (scegli «Insulti» dal completamento, che mostra `[media, timeout 1h]`): messaggio privato col menu, «Cambia durata», «Conferma», «Annulla». Cambia in Kick: il tasto durata si spegne. Con Timeout e «Cambia durata» 6h poi «Conferma»: timeout di 6 ore e caso nel registro. Un altro staff che preme i tasti è rifiutato. Un motivo scritto a mano è rifiutato con la spiegazione.
- `/mod-sanzioni opzioni imposta anonimo:True`, poi un warn a un account di prova: il suo DM dice «Staff di <server>», il canale di log e il caso nominano il moderatore.
- `/mod-sanzioni opzioni dm azione:Kick attivo:True testo:True`: si apre la finestra; scrivi «Via da {server}: {motivo} ({moderatore})», salva: l'anteprima è corretta. Un kick di prova manda quel testo nel DM; finestra vuota = torna il messaggio di base.
- AutoMod: una regola con warn manda il DM dal nuovo punto (stesso testo del server, nessun moderatore: «Staff di <server>»).

## giro r18mod, M8 — scheda, tasto destro, mie sanzioni (#115)
- `/mod-casi scheda utente:@X` e con l'ID di uno che ha lasciato il server: la scheda mostra date, casi attivi, ultimi casi, note; solo chi è nel server ha il «Rischio».
- Tasto destro su un membro, «App», «Scheda moderazione»: scheda col rischio e 5 tasti. «Warn» apre una finestra col motivo e dà un warn vero (caso nel registro, DM, log). «Timeout» chiede motivo e durata (es. 1h). «Ban» con durata 7d fa un tempban, senza durata un ban. «Nota» salva una nota. Con un account con solo il ruolo Mod (senza quello di `/mod-ban`) Kick e Ban sono spenti.
- Tasto destro su un membro che ha lasciato il server (da un messaggio vecchio): solo «Nota» è acceso.
- Tasto destro su un messaggio, «App», «Segnala messaggio» con un account senza permessi: finestra col motivo; nel canale delle segnalazioni arrivano link, testo e i 5 messaggi prima; con un messaggio lungo (oltre 1.024 caratteri) c'è anche `contesto.txt`. Sul proprio messaggio è rifiutato.
- `/utility mie-sanzioni` con un account che ha un warn: lo elenca (mai le note, mai un caso nascosto con `/mod-casi caso nascondi`). Con `/mod-sanzioni opzioni imposta anonimo:True` il moderatore diventa «Staff di <server>»; con `utente_vede_casi:False` il comando dice che il server non le mostra.
- [ ] Ticket T4 (D66, r18ticket) — (1) `/admin-ticket-opzioni attesa pannello:… categoria:In attesa dopo_minuti:5`: in un ticket risponde lo staff, dopo circa 5-7 minuti il canale passa nella categoria «In attesa»; l'utente scrive: entro altri 10 minuti torna nella categoria di prima. Con la categoria «In attesa» piena (50) non si sposta e nei log c'è l'avviso. (2) `/admin-ticket-opzioni regole operazione:aggiungi chi:utente minuti:5 azione:messaggio testo:"Ci sei {utente}?"`: l'utente tace, il messaggio arriva una volta (con `ripeti:sì` ogni 5 minuti); se l'utente scrive si riarma. `azione:chiudi` e `azione:elimina`: transcript e voto come per la chiusura per inattività, `elimina` toglie il canale. La sesta regola è rifiutata; `elenco` e `togli numero:` funzionano. (3) `/admin-ticket-opzioni limiti riserva:2`: entro 4 minuti compaiono due canali «ticket-pronto» nascosti nella categoria del pannello; aprire un ticket ne usa uno (nome giusto, permessi giusti) e la riserva si rifornisce; `riserva:0` li elimina.
- [ ] Ticket come thread privati (#156, r18ticket) — Dai al bot nel canale scelto «Creare thread privati», «Scrivere nei thread» e «Gestire i thread». `/admin-ticket-opzioni canale pannello:… thread:sì canale_thread:#ticket-thread canale_avvisi:#staff-avvisi`. Un utente senza permessi nel canale dei thread apre un ticket: nasce un thread privato (nome `ticket-…`), l'utente lo vede e ci scrive (CONTROLLA se vede il canale padre anche senza «Vedere il canale»: se no, ridai «Vedere il canale» e togli «Inviare messaggi» a @everyone nel padre). Lo staff con ruolo chiamato nel benvenuto entra da solo? Se no, preme «Entra» nell'avviso del canale avvisi: entra, il bot risponde con il link; un non-staff che preme riceve il rifiuto. Un membro con «Gestisci thread» vede già il thread. Chiudi con `/ticket close` (transcript + voto + thread eliminato dopo il ritardo); con la chiusura in due passi l'utente esce dal thread e «Riapri» lo rimette. Lascia il thread fermo oltre l'archivio: con ticket aperto si riapre da solo. `/ticket add` e `remove` con un utente funzionano; con un ruolo rispondono che non è disponibile. Menu «Gestisci» → «Solo admin»/«Sposta» in un thread: messaggio che non è disponibile. Senza uno dei permessi nel padre: l'utente legge il messaggio con i permessi mancanti e nessun ticket nasce.
- [ ] Starboard B8 (r20util) — `/admin-moduli starboard imposta canale:#bacheca blocca:True`: un membro non riesce a scrivere nella bacheca, il bot sì. `canale_auto:#foto`: un messaggio in #foto compare in bacheca (non i messaggi dei bot). `/utility-server stelle classifica` e `/utility-server stelle caso` dopo qualche messaggio pubblicato.
- [ ] Giveaway B9-B10 (r20util) — `/admin-giveaway opzioni`: scegli un ruolo escluso, un canale di log e scrivi un messaggio ai vincitori; `avvia ... ruolo_premio:@Vincitore immagine:<file>`: a fine giveaway i vincitori hanno il ruolo, ricevono il messaggio privato e il log scrive la riga; «Partecipanti» e «Riepilogo» rispondono solo a te; tasto destro sull'annuncio finito > «Riestrai giveaway». L'immagine è l'indirizzo dell'allegato: controlla che si veda ancora dopo un giorno (i link di Discord scadono). `/fun casuale tipo:Membro a caso ruolo:@X`: il nome compare senza notifica.
- [ ] Inviti B11 (r20util) — `/admin-inviti impostazioni eta_minima_giorni:7 rientri_finti:True`: un account creato ieri entra e `/utility-server inviti utente` di chi lo ha invitato dice «ingressi non contati: 1». `/admin-inviti bonus membro:@X quanti:5`: `/utility-server inviti classifica` mostra X con 5 in più. `/admin-inviti escludi aggiungi ruolo:@Staff`: chi ha quel ruolo sparisce dalla classifica. Un comando spento in precedenza come `admin-moduli inviti` risulta spento come `admin-inviti impostazioni`.
- [ ] Inviti B12 (r20util) — `/admin-inviti crea canale:#benvenuto usi:5 etichetta:Twitch ruolo:@Streamer`: l'invito funziona, `/admin-inviti codici membro:@bot` lo elenca con il nome; un account nuovo entra con quel codice (dopo la verifica del server, se attiva) e riceve il ruolo. `/admin-inviti cancella usi_sotto:1` mostra quanti inviti e chiede conferma; i link personali dei membri non spariscono.
- [ ] Inviti B13 (r20util) — nel messaggio di benvenuto scrivi `{user} è stato invitato da {invitante} ({inviti_invitante} inviti), account del {creato_il}, rientri {rientri}`: un nuovo membro entra con un invito e il testo mostra il nome di chi lo ha invitato. `/admin-inviti esporta cosa:ingressi formato:csv` allega un file che si apre in un foglio di calcolo. `/admin-inviti riallinea` dopo un periodo in cui il bot era spento mostra i codici con ingressi mancanti. `/admin-inviti azzera` chiede conferma.
- [ ] Conteggio B14 (r20util) — `/admin-giochi conteggio canale azione:aggiungi canale:#conta modo:romani`: scrivi I, II (altra persona), III: ✅; `IIII` o un numero sbagliato: ❌, messaggio con il record e ripartenza da I. `regole canale:#conta punizione_minuti:5`: chi sbaglia riceve ⛔ per 5 minuti. `ruolo_ultimo:@Ultimo`: il ruolo passa a chi ha contato per ultimo. `/giochi conteggio classifica` mostra le pagine. Cancella il canale: sparisce da `elenco`.
- [ ] Conteggio B15 (r20util) — `/admin-giochi conteggio traguardo azione:aggiungi canale:#conta ogni:10 ruolo:@Contatore messaggio:Bravo {utente} a {numero}!`: al 10 chi conta riceve il ruolo e il bot scrive il messaggio. `/giochi conteggio avvisami numero:20`: al 20 il bot ti cita nel canale, una volta sola; con 6 avvisi il sesto è rifiutato. `/admin-giochi conteggio importa canale:#conta file:<csv>`: `/giochi conteggio classifica` mostra i punteggi del file.
- [ ] Citazioni e registro dello staff B16 (r21util) — tasto destro su un messaggio, «Salva citazione»: risposta nascosta con il numero. `/fun citazioni caso` mostra una citazione senza pingare l'autore; `cerca` e `elimina numero:` (solo le tue). `/admin-moduli citazioni azione:esporta` allega un JSON; `importa` con quel file rimette le citazioni; `elimina tutte` chiede conferma. Usa qualche comando e poi `/utility serverstats metrica:Comandi usati`: classifica con gli usi. Usa un comando `/admin-…` o `/mod-…`: nel canale dei log di moderazione compare «Comando dello staff usato»; spegnilo da `/admin-log eventi` e non compare più.
- [ ] Strumenti del server B17 (r21util) — `/mod-canali espressione tipo:emoji nome:prova file:<png>`: l'emoji compare; con `emoji:` un'emoji di un altro server funziona uguale; senza il permesso «Crea espressioni» è rifiutato; con i posti finiti dice che servono boost. `/mod-canali thread azione:crea nome:test`, poi `archivia` e `elimina` (chiede conferma). `/vocali vai canale:#vocale` da dentro un vocale: ti sposta; con il canale pieno e senza «Sposta membri» dice che è pieno. `/admin-ruoli massa azione:esporta l'elenco ruolo:@X formato:csv`: allega il file con solo chi ha @X.
- [ ] Risposte automatiche B18 (r21util) — `/admin-messaggi risposte crea parola:ciao\s+(\w+) modalita:espressione regolare risposta:Ciao!`: "CIAO   mario" risponde; un'espressione non valida (`(?=x)`) è rifiutata. `modalita:il messaggio inizia così parola:!eco risposta:{resto}` e scrivi `!eco @everyone ciao`: ripete il testo senza ping. `risposte svuota` chiede conferma. Come owner `/owner system risposte-globali azione:aggiungi innesco:buongiorno risposta:salve`: in un altro server il bot risponde; lì `risposte globali accese:False` e non risponde più; al 21° inserimento dice che ce ne sono già 20.
- [ ] Tag B19 (r21util) — `/utility-server tag usa nome:regole` e `/admin-messaggi-tag crea|modifica|elimina|elenco`. `/admin-messaggi-tag opzioni nome:x permesso:serve: bannare`: chi non ha il permesso è rifiutato (con il prefisso il bot tace). `invio:in privato`: la risposta arriva in DM e nel canale solo «Ti ho scritto in privato»; con DM chiusi dice che non riesce. `invio:in un altro canale canale:#log`; cancella #log: il tag torna a rispondere nel canale d'uso. `bersaglio:True` e `/utility-server tag usa nome:abbraccio bersaglio:@Mario` usa `{bersaglio}`. `/admin-messaggi-tag risposte nome:x` con `9| spesso` e `1| raro`: dopo molti usi esce quasi sempre la prima. Un tag lungo 3.000 caratteri esce in due messaggi.
- [ ] Tag B20 (r21util) — `/admin-messaggi-tag opzioni nome:x reazioni:👍 🎉 si_cancella_dopo:10`: la risposta ha le due reazioni e sparisce dopo ~10 secondi (anche dopo un riavvio del bot). `cancella_messaggi:3` con un utente senza «Gestire i messaggi»: rifiutato; con il permesso cancella i 3 messaggi prima del comando e il bot risponde. `anche_modificati:True`: scrivi `ciao`, modificalo in `!x`: il tag risponde; modificalo ancora in `!x ora`: non risponde di nuovo.
- [ ] Tag B21 (r21util) — `/admin-messaggi-tag creatori ruolo:@Autori`; un membro con @Autori fa `/utility-server tag crea nome:ciao testo:salve @everyone`: il tag esiste e `/utility-server tag usa nome:ciao` risponde senza ping; `/utility-server tag modifica` e `/utility-server tag elimina` valgono solo per i suoi tag. Se chi lo ha creato lascia il server, un altro @Autori fa `/utility-server tag prendi`. `/admin-messaggi-tag sostituisci da:vecchio.it a:nuovo.it` mostra quanti tag cambiano e chiede conferma. `esporta formato:codice` dà un codice: in un altro server `/admin-messaggi-tag importa codice:...` copia i tag (non i ruoli); dopo 7 giorni il codice è scaduto. `gruppi azione:imposta gruppo:staff canale:#staff ruolo:@Mod`, poi `opzioni nome:x gruppo:staff`: il tag funziona solo in #staff e per @Mod.
- [ ] Ban per invito (r21util, UTL-184) — `/mod-ban massa invito codice:<codice> azione:Banna reason:test`: il completamento mostra i codici con il numero di ingressi; il bot dice quanti membri trovati e chiede conferma; chi era uscito o ha un ruolo protetto non è nell'elenco. Con `Conferma` partono i ban in blocco con i casi nel registro.


## giro r19mod, M6 resto — conferma e risposte compatte (#115)
- `/mod-sanzioni opzioni imposta conferma:True`, poi `/mod-sanzioni warn` su un account di prova: arriva un messaggio solo tuo con «Conferma» e «Annulla», nessun warn ancora. «Annulla»: nessun caso. Rilancia e aspetta 60 secondi: «Tempo scaduto», nessun caso. Rilancia e premi «Conferma» due volte in fretta: un solo caso, la risposta compare nel canale. Prova anche `/mod-ban kick`, `/mod-ban ban`, `/mod-sanzioni timeout` e `/mod-ban softban`.
- Con la conferma aperta toglimi il ruolo Mod (o alza il ruolo del bersaglio sopra al tuo) e premi «Conferma»: rifiutato, nessuna sanzione. Con `/mod-sanzioni applica` e la conferma accesa: una sola conferma, non due.
- `/mod-sanzioni opzioni imposta risposte:Compatta`: il warn risponde con una riga («Warn · utente · #caso · motivo»). `risposte:Cancella dopo qualche secondo risposte_secondi:10`: la riga sparisce dopo 10 secondi. `risposte:Normale` rimette il riquadro di prima. Il riepilogo delle opzioni mostra conferma e risposte.

## giro r19mod, M9 — ricerca ban, membri, invito, prove (#115)
- `/mod-ban cerca testo:spam` con qualche ban di prova (uno con motivo «spam»): elenco di ID, nome e motivo, solo tuo. Una parola che non c'è: «Nessun ban». Banna un altro account e rilancia subito: non compare (cache di 5 minuti); con `aggiorna:True` compare. Con un account senza ModBan il comando non si apre.
- `/mod-ban unban user_id:` e scrivi parte di un nome: il completamento propone fino a 25 ban; sceglierne uno e confermare toglie il ban.
- `/mod-casi membri ruolo:@Prova` elenca i membri con quel ruolo (menzioni che non avvisano nessuno); `nome:re:^ann` filtra con un'espressione; `nome:re:(` dice che l'espressione non è valida; `entrato_dopo:2026-11-01`, `account_piu_giovane_di:7d`, `in_vocale:True`, `bot:True`. Con `esporta:True` arriva `membri.csv` (apribile in un foglio; un nome che inizia con «=» compare con un apice davanti).
- `/mod-casi invito codice:` con un invito del server (anche come link `https://discord.gg/...`): server, canale, creatore, membri/online, scadenza. Un codice cancellato: «non esiste o è scaduto». Testo senza senso: «non sembra un invito».
- `/mod-casi caso prova numero:1 file:` con un PNG, poi un PDF, poi un file .exe (rifiutato): le prime due si accettano. Dopo 5 prove la sesta è rifiutata. `/mod-casi caso prova numero:1` senza file le elenca e rimanda le immagini (ricodificate); il PDF non si scarica da qui. `/mod-casi nota aggiungi member: note: file:` crea la nota anche se la prova è rifiutata.

## giro r19mod, MOD-102 — dehoist e simboli nei nomi (#115)
- Di base nessun cambio: un account di prova con nome «!!Prova» entra e resta com'è. `/admin-automod odio nomi attiva:True dehoist:True`: un nuovo account «!!Prova» (o che cambia nome così) riceve il nickname «Prova»; il log AutoMod lo dice. Un nome con le sole punte («!!!») diventa «Nome rimosso».
- `simboli:True`: un nome come «𝓟𝓻𝓸𝓿𝓪» diventa «Prova»; un nome con lettere accentate («Zoë») non cambia; testo impilato («P̴̢r̷o̵v̶a̷» con molti segni) perde i segni di troppo. Il bot non entra in un giro: dopo il cambio non ci sono altre modifiche.
- `applica_ora:True` con una decina di membri col nome da ripulire: risponde con quanti ha cambiato (bot, proprietario ed esenti restano); lanciato due volte insieme, il secondo dice che il giro è già in corso. Con più di 1.000 da cambiare ne fa 1.000 e dice di rilanciare.

## giro r21gif, B1 — GIF di reazione e azione (#131)
- Prima di tutto: copia `config/gif_fornitori.env.example` in `config/gif_fornitori.env` (fuori dal repository) e riavvia. Senza file valgono i valori di base (nekos.best, purrbot, waifu.pics, otakugifs accese).
- `/immagini gif reazione nome:` scrivi «pian»: il completamento propone fino a 25 voci; scegli «Piange»: messaggio pubblico con la GIF, la frase «<tuo nome> piange», sotto la fonte (credito). Con `testo:` lungo 200 caratteri compare dopo la frase; `@everyone` nel testo non avvisa nessuno. Scrivere a mano un nome inventato: risposta nascosta «Non conosco questa voce».
- `/immagini gif azione nome:Abbraccia utente:@Prova`: la GIF e «@tu abbraccia @Prova»; avvisa solo @Prova. Un bot come bersaglio e te stesso sono rifiutati (messaggio nascosto). Il bottone «Ricambia»: lo preme solo @Prova (un altro riceve un avviso nascosto); dopo il clic è spento e arriva la GIF di ritorno, senza un nuovo bottone. Dopo 10 minuti non risponde più.
- `/immagini gif privacy modo:Blocca tutti` poi un altro account prova `/immagini gif azione`: rifiutato e nessun avviso a chi è bloccato. `Consenti a tutti` ripristina. `Blocca un utente` con `utente:`: blocca solo quello. `Mostra l'elenco`: elenco nascosto (massimo 25); al blocco numero 26 dice che il tetto è raggiunto. Funziona anche con il modulo Divertimento spento.
- `/admin-bot politica` spegni `gif azione`: `/immagini gif azione` è rifiutato in quel server, `/immagini gif reazione` no.
- Spegni una fonte con `GIF_NEKOSBEST_ATTIVO=no`, riavvia: le GIF arrivano dalle altre. Spegni tutte: «Per ora non trovo una GIF». Controlla che nessuna GIF sia per adulti (solo categorie SFW).
- Da fare dall'owner: leggere i termini di nekos.best (vieta l'uso commerciale; D70), inviare la richiesta a Giphy prima di accenderla.
- [ ] Giveaway immagine durevole, bacheca e conteggio (r20util, revisione) — `/admin-giveaway avvia` con `immagine:` un PNG: l'annuncio esce nel canale con l'immagine; aspetta più di 24 ore (o cancella il messaggio originale dell'allegato): l'immagine dell'annuncio c'è ancora, anche dopo `/admin-giveaway modifica`. Con un file non sicuro risponde che non può conservarlo. `/admin-moduli starboard imposta blocca:True` su #uno, poi di nuovo su #due: #uno torna libero a tutti e #due è bloccato. `/admin-giochi conteggio canale azione:togli`: chiede conferma e solo «Togli il canale» cancella punteggi, traguardi e avvisi.

## giro r21fun, B2 — giochi piccoli (#131)
- `/fun coinflip quante:10`: una striscia di 10 monete (testa chiara, croce scura) e la riga «Teste: n · Croci: m»; `quante:1` resta solo testo.
- `/giochi minato difficolta:Difficile (9x9)`: il messaggio arriva intero (81 celle in spoiler, una zona già aperta). **Prova il tetto di emoji per messaggio** su Discord (desktop e telefono); se i numeri non si vedono, ridurre la griglia.
- `/fun ship tema:Amicizia`: titolo «Amicizia», frasi da amici. `/fun joke tema:Chuck`: battuta in italiano. `/fun casuale tipo:Classe di un gioco gioco:Overwatch` (scrivi «over» e scegli dal completamento): una classe; senza gioco, messaggio nascosto.

## giro r21fun, B3 — gare con classifica (#131)
- `/giochi dado-del-giorno`: messaggio con il tuo numero (1-100) e la classifica di oggi; un secondo `/giochi dado-del-giorno` dice che hai già tirato. `vista:Ieri` e `vista:Sempre` cambiano il titolo. Nessun ping oltre al tuo.
- `/giochi spinner` e clic su «Gira» (solo chi ha dato il comando; un altro riceve un avviso nascosto): il messaggio si aggiorna ogni 3 secondi per 1-60 secondi, poi mostra la classifica della settimana. Un secondo giro entro un'ora: «Hai già girato da poco».
- `/giochi mazzo` (pesca 3), `azione:Carte restanti` (49), `azione:Rimescola` (52). Dopo 52 carte pescate: «Il mazzo è finito».
- `/admin-giochi punteggi azzera gara:Dado`: messaggio nascosto con Conferma/Annulla; Conferma cancella, Annulla no; un non-admin non lo vede.

## giro r21fun, B4 — foto (#131)
- `/immagini animal specie:Cane quante:5`: un messaggio con 5 immagini (embed). `specie:Uccello quante:3`: 3 foto di uccelli allegate, con il nome Pixabay; senza `PIXABAY_API_KEY` risposta nascosta che spiega come attivarla. `specie:Sorpresa`: un mix.
- `/immagini foto tema:Cibo` e `Buonumore`: una foto con credito Pixabay; un secondo comando entro 10 secondi: «aspetta».
- `/immagini xkcd` (ultima) e `numero:927`: titolo `#927 · Standards`, testo alternativo in descrizione, immagine, piè di pagina con la licenza CC BY-NC 2.5; `numero:404`: «Non trovo questa vignetta».

## giro r21fun, B5 — effetti e scherzi (#131)
- `/immagini effetto tipo:Pingato tutti nome:Luca`: avatar con il riquadro blu «@Luca ha pingato tutti» (nessun ping vero). Poi `Specchio`, `Seppia`, `Pixel art`, `Cornice`, `Vignetta`, `Neon`: ognuno un PNG quadrato col nome del file dell'effetto; un allegato non immagine è rifiutato come prima.
- `/fun scherzo tipo:Tutto in spoiler utente:@Prova testo:ciao a tutti`: ogni parola in spoiler, nessun ping (anche con «@everyone» nel testo). Senza `testo`: messaggio nascosto. `Barra di caricamento` (sempre 99%) e `Brindisi` (frase a caso).

## giro r22fun, B6 — quiz (#131)
- `/giochi quiz avvia domande:3 tema:Scienza secondi:10`: arriva una domanda con A-D; un clic dà «Risposta registrata» nascosta, il secondo «Hai già risposto»; a fine tempo i bottoni si spengono e compare la risposta giusta. Un secondo `avvia` nello stesso canale: «c'è già un quiz». In un altro canale parte.
- Fine partita: classifica con le menzioni senza ping. `/giochi quiz classifica vista:Di sempre`.
- Prepara `d.csv` (`Capitale?,Roma,Milano,Napoli,Torino`) e usa `/admin-giochi quiz carica`; `elenca` mostra l'ID; `rimuovi numero:`. Un CSV con 3 risposte: errore chiaro. Un non-admin non vede i comandi.
- `/admin-giochi quiz regole bot_gioca:sì`: il bot compare in classifica col suo nome. `/admin-giochi punteggi azzera gara:Quiz` svuota la classifica.

## giro r22fun, B7 — giochi di gruppo (#131)
- `/giochi battitura durata:30`: sala con Ci sono / Esci / Avvia; un altro utente preme «Ci sono» (l'elenco si aggiorna, nessun ping), Avvia solo per chi ha dato il comando. Arriva l'immagine del testo (leggibile su telefono). Scrivi il testo giusto: reazione ✅; sbagliato: niente. Fine: classifica con le parole al minuto. **Serve l'intent «contenuto dei messaggi»** acceso per il bot.
- `/admin-giochi battitura aggiungi`: finestra a 1 campo; un testo di 3 parole è rifiutato; `elenca` mostra l'ID; `rimuovi`. Il testo del server può uscire in una partita.
- `/giochi acronimi giocatori:4 turni:2` con 3 persone: lettere e bottone «Scrivi la frase»; una frase senza le iniziali giuste è rifiutata (nascosto); poi embed numerato con menu: non puoi votare te stesso, un voto solo. Fine turno: autori svelati; fine partita: classifica. Un secondo comando nello stesso canale: «c'è già una partita».

## giro r22fun, B8 — carte a frasi (#131)
- `/giochi carte avvia punti:2` con 3 account: sala (Ci sono/Avvia), poi carta nera con «Le mie carte». Ogni clic apre un messaggio nascosto con 7 carte; sceglierne una; il giudice vede un avviso nascosto se clicca. Dopo 15 minuti dall'avvio, cliccare ancora «Le mie carte»: deve funzionare (nuovo messaggio).
- Risposte numerate in un embed + bottoni; solo il giudice sceglie, gli altri avviso nascosto. `modo:Voto di tutti`: non si vota se stessi, un voto solo. Fine: classifica.
- `/giochi carte avvia pacchetto:Adulti` in un canale normale: rifiutato. Dopo `/admin-giochi carte pacchetti adulti:sì` funziona solo in un canale con limite d'età. `/admin-giochi carte pacchetti base:no nerd:no gamer:no` è rifiutato (ne serve uno).

## giro r22fun, B9 — `/utility-web scheda` (#131)
- `/utility-web scheda tipo:Pokémon nome:charizard` (e `pikachu`, e un nome sbagliato come `charzard`): scheda nascosta con immagine, tipi, statistiche; bottone «Debolezze»: roccia ×4, acqua ×2... Un altro utente che clicca riceve un avviso.
- `tipo:Anime nome:frieren`, `tipo:Manga nome:berserk`: descrizione ≤1000, copertina. Un titolo per adulti in un canale normale: rifiutato; nel canale con limite d'età: scheda.
- `tipo:Magic: carta nome:lightning bolt`: immagine della carta intera, credito Scryfall. `tipo:Hearthstone: carta nome:palla di fuoco`.
- `tipo:osu!: giocatore` e `Fortnite: giocatore` senza chiave: «scheda non attiva». Con le chiavi in `config/giochi_servizi.env` (riavvio): osu! `nome:peppy`; Fortnite con un nome a profilo pubblico (profilo privato: «non ho trovato nulla»). Controlla che nei log non compaiano chiavi né token.
- Rifai la stessa ricerca entro pochi minuti: risposta immediata dalla cache (nessuna nuova richiesta nei log).
## giro r22util, B22 — sondaggio a bottoni (#128)
- `/utility-server sondaggi bottoni domanda:Pizza? opzioni:Si|No|Forse durata:5m`: embed con barre, tre bottoni in fondo; vota, cambia voto, «Togli voto», «Risultati» (con l'elenco dei votanti, se non anonimo). Riavvia il bot: i bottoni funzionano ancora.
- `anonimo:true` e `risultati:alla fine`: nessuno vede chi ha votato né i totali; alla scadenza (5 minuti) il messaggio si chiude con i totali.
- `/admin-moduli sondaggi pesi azione:imposta ruolo:@X peso:3` poi `pesato:true`: il voto di chi ha @X vale 3. «Gestisci» (autore o Gestisci messaggi): chiudi ora e ruoli che possono votare. `/utility-server sondaggi modifica`: togliere un'opzione votata chiede conferma.
- Esci dal server (o fatti bannare) con un voto aperto: il voto sparisce.

## giro r23util, B23 — sondaggi programmati e gestione (#128)
- `/utility-server sondaggi bottoni ... inizia_tra:2m`: risposta «programmato»; dopo 2 minuti compare il messaggio e parte la durata. `/utility-server sondaggi gestisci elenco` lo mostra prima come «programmato»; `chiudi` prima dell'ora lo annulla (non compare).
- `/utility-server sondaggi crea question:Pizza? inizia_tra:2m`: dopo 2 minuti il sondaggio nativo è nel canale. `chiudi_a_voti:2` (anche senza `inizia_tra`): al secondo voto il sondaggio si chiude da solo.
- `/utility-server sondaggi gestisci riepilogo` con `risultati:alla fine`: solo il numero dei votanti; da chiuso, le barre. Estraneo senza «Gestisci messaggi»: «non puoi».
- `/utility-server sondaggi modifica` toglie un'opzione, poi clicca il vecchio bottone prima dell'aggiornamento: messaggio «opzione tolta», non «già chiuso».

## giro r23util, B24 — eventi con iscrizioni (#128)
- Senza «Crea eventi»: `/utility-server eventi crea titolo:Serata quando:10m` rifiuta. Con il permesso: `/utility-server eventi crea titolo:Serata quando:10m posti:2 evento_discord:true`: messaggio con 4 bottoni; compare l'evento esterno di Discord (il bot deve avere «Gestisci eventi»).
- Tre account: «Ci sono» x3 -> il terzo è in attesa; il primo preme «Esco»: il terzo entra e il bot lo menziona (il messaggio sparisce dopo un'ora). «Forse» libera il posto. «Iscritti»: elenco a pagine, solo chi l'ha aperto usa < >.
- 15 minuti prima (prova con `quando:20m`): promemoria con menzione dei soli «sì». `/utility-server eventi modifica evento:... quando:3h` sposta: il vecchio promemoria non parte. `/utility-server eventi annulla`: bottoni spariti, evento di Discord tolto.
- `ruolo_ping` con un utente senza «Menziona tutti»: il ruolo non viene avvisato e la risposta lo dice.

## giro r24util, B25 — script nei tag (#128)
- `/admin-messaggi-tag crea nome:dado testo:{se:{args}==|Tira: {caso:1-6}|Hai scritto {maiuscolo:{args}}}`: `/utility-server tag usa dado` risponde con un numero da 1 a 6; `/utility-server tag usa dado argomenti:ciao` risponde «Hai scritto CIAO».
- Lo stesso con il prefisso (`!dado`). Con `argomenti:@everyone` nessuno viene avvisato.
- `{ripeti:50|{ripeti:50|x}}`: risposta «lo script si è fermato», nessun blocco del bot.

## giro r24util, B26 — dati, errori e prova degli script (#128)
- Tag con testo `{dati:set|giri|{calcola:{dati:get|giri|0}+1}}Giro {dati:get|giri}`: ogni `/utility-server tag usa` aumenta il numero, anche dopo un riavvio del bot.
- `/utility-server tag prova` con lo stesso script: mostra il numero successivo ma, rifatto, il numero reale non è cambiato. Senza «Gestisci server» e senza il ruolo dei creatori: rifiuto.
- Tag con `{ripeti:50|{ripeti:5|{var:a=1}}}`: il tag risponde «lo script si è fermato»; `/admin-automazioni script errori nome:...` mostra l'errore. Eliminato il tag, l'elenco è vuoto.

## giro r24util, B27 — inneschi dei tag (#128)
- `/admin-automazioni inneschi aggiungi tag:dado tipo:intervallo valore:10m canale:#prove`: dopo 10 minuti il tag scrive nel canale, poi di nuovo ogni 10 minuti. Con `valore:5m` rifiuta. `elenco` lo mostra; `togli` lo ferma (anche il giro già prenotato non scrive).
- `tipo:orario valore:*/5 * * * *` rifiuta (troppo spesso); `valore:0 9 * * 1` accetta. `avvia-ora numero:...` fa scrivere il tag subito, anche in un'ora esclusa.
- `tipo:reazione valore:👍`: mettere 👍 sotto un messaggio fa rispondere il tag nel canale; un bot che reagisce non lo fa partire. `ruolo_dato` con `ruolo:` e `canale:`: dando il ruolo a un membro il tag scrive.
- `tipo:bottone valore:benvenuto:1` (embed con un bottone «tag»): premendo, il tag risponde nel canale per tutti. Cancellando il canale dell'innesco, sparisce dall'elenco.

## giro r24util, B28 — comandi e menu del server (#128)
- `/admin-automazioni slash pubblica nome:regole tag:regole`: dopo qualche secondo `/regole` compare nel server (non negli altri) e risponde come `/utility-server tag usa regole`. Provare con un nome che inizia per `admin`, `mod` o `founder` e con `tag`: rifiutati.
- Un secondo `pubblica` entro 5 minuti dice «tra circa N min»: allo scadere compaiono insieme. `elenco` mostra tutto; `togli` fa sparire il comando.
- `pubblica nome:wiki sotto:uno tag:...` e `sotto:due`: compare `/wiki uno` e `/wiki due`.
- `menu azione:aggiungi tipo:utente nome:Dai il benvenuto tag:benvenuto`: tasto destro su un membro, App, la voce risponde col tag (con il bersaglio). Con `tipo:messaggio` la risposta riceve il testo del messaggio (`{args}`). Sei voci dello stesso tipo: la sesta è rifiutata.
- Riavviare il bot: i comandi del server rispondono ancora, senza una nuova sync.
## giro r23fun, B10 — `/immagini post` e `/immagini gif cerca` (#131)
- `/immagini post comunita:aww` con il comando spento: risposta nascosta «spento». `/admin-giochi servizi immagini_post:sì`, poi di nuovo: immagine con titolo, autore, comunità, link alla fonte e bottone «Segnala». Ripeti entro 5 secondi: «aspetta».
- Il completamento mostra le 15 comunità; una scritta a mano non in elenco è rifiutata. Nessun post nsfw esce (prova con più comunità).
- «Segnala» da 3 account diversi sullo stesso post: ai primi due risposta nascosta, al terzo il messaggio diventa «post nascosto». Lo stesso account che preme due volte conta una volta.
- `/immagini gif cerca testo:gatto` senza chiave Giphy (`GIF_GIPHY_ATTIVO=si` e `GIF_GIPHY_KEY` in `config/gif_fornitori.env`): «spenta». Con la chiave ma `/admin-giochi servizi gif_cerca:no`: «spenta». Con tutto acceso: GIF con «Powered by GIPHY». Un testo per adulti è rifiutato.

## giro r23fun, B11 — suoni per ruolo, turni, smash, fusione (#131)
- `/admin-musica suono-ruoli suono:<uno> modo:Consenti ruolo:@A`, poi `/music suono` da chi non ha @A: «non disponibile per i tuoi ruoli»; da chi ha @A: parte. `modo:Vieta ruolo:@B` e chi ha @B è bloccato anche se ha @A. `Mostra` elenca; `Togli` ripristina. @everyone rifiutato; oltre 20 ruoli per un suono: rifiutato. Un amministratore passa sempre. Cancella il ruolo @A dal server: sparisce dall'elenco.
- `/utility-web turni gioco:Splatoon 3`: modalità con mappe, orari nel tuo fuso e Salmon Run; confronta con l'app. `gioco:World of Warcraft`: reset US martedì 15:00 UTC ed EU mercoledì 04:00 UTC; confronta con l'orologio del gioco (se l'ora europea è diversa, correggi `RESET_WOW` in `core/turni_logic.py`).
- `/giochi smash` in un canale normale: rifiutato. In un canale con limite d'età: link AniList con anteprima, due bottoni; il secondo clic dello stesso account è «hai già votato»; il conteggio sul messaggio sale.
- `/immagini fusione a:pikachu b:charizard`: nome fuso e due immagini affiancate; un nome sbagliato: messaggio nascosto; due richieste entro 10 s: «aspetta». L'owner conferma di tenere il comando (marchio Pokémon).
## giro r1liv, B1 — azzeramenti e diagnosi dei livelli (#124)
- `/admin-livelli azzera server` con un account che ha «Gestisci server»: si apre una finestra. Scrivi un nome sbagliato: «Non ho azzerato niente». Scrivi il nome giusto (anche tutto minuscolo): XP e livelli di tutti a 0, monete e ruoli-premio restano; risposta con il numero della copia.
- `/admin-livelli azzera ripristina`: il menu mostra la copia; conferma con il bottone: gli XP tornano (chi ne ha già di più li tiene). Un secondo clic sul bottone: «già fatto». Dopo 30 giorni la copia non c'è più.
- `/admin-livelli azzera auto azzera_su:Uscita e ban copia:sì`: fai uscire un account di prova con XP: i suoi XP vanno a 0 e compare una copia («utente»). Con `azzera_su:Chi viene bannato` un'uscita semplice non azzera; un ban sì. Con `Chi esce o viene espulso` un ban non conta come uscita.
- `blocca_xp:sì` e `blocca_azzeramento:sì`, poi prova con un admin che NON è il proprietario: `/admin-livelli membro` e `azzera server` rispondono «solo il proprietario»; il proprietario può. Con un blocco acceso l'admin non può spegnerlo.
- `/admin-livelli diagnosi membro:@X canale:#Y`: prova con un canale escluso, un ruolo escluso, un membro che ha appena scritto (attesa), un membro al livello massimo, il modulo spento. Un solo messaggio nascosto con ✅/❌.


## giro r24fun, B12 — telefono tra server (#131)
Serve: due server di prova A e B con il bot, un canale di testo ciascuno (il bot deve poter scrivere e gestire i webhook).
- Su A e B: `/admin-giochi telefono canale`. `/fun telefono chiama` prima del consenso: «telefono spento». `/admin-giochi telefono consenso attivo:sì` su entrambi.
- Da A `/fun telefono chiama effetto:capovolto`: su B compare «chiamata in arrivo» con Accetta/Rifiuta. Un membro senza «Gestisci server» che preme: rifiutato in modo nascosto. Rifiuta: A vede «non ha risposto». Nessuna risposta per 60 s: bottoni tolti e A avvisato.
- Accetta: nei due canali «siete collegati»; esiste 1 webhook «iYokai Telefono» per canale. Scrivi da A: su B arriva con nome «Nome · Server» (senza «discord»/«clyde»), avatar, nessuna menzione (prova @everyone), link e inviti diventati 🔗, allegati come indirizzo. Due messaggi in meno di 2 secondi: il secondo non passa.
- Una parola vietata di B (AutoMod) scritta da A non arriva. Canale di A con limite d'età e B senza: niente passa.
- `/fun telefono riaggancia` (da chi ha chiamato o con «Gestisci messaggi»): avviso in entrambi, webhook spariti. `/fun telefono segnala`: chiude e blocca l'altro server; `/admin-giochi telefono blocca` mostra il blocco, e il server bloccato non trova più A.
- Cancella a mano il webhook durante la chiamata e scrivi: la chiamata si chiude, senza ripetere. Lascia 10 minuti di silenzio: chiamata chiusa.
- Riavvia il bot durante una chiamata: al riavvio i webhook rimasti vengono tolti. `/admin-giochi telefono registro`: solo server, ora, durata, nessun testo.
- Revisione r24fun: un testo su minori (es. «teen di 13 anni») non arriva, nemmeno con un effetto. Un allegato arriva come indirizzo solo se il canale di B ha il limite d'età (altrimenti il messaggio cade). Togli il limite d'età a B durante la chiamata: i messaggi di A con allegati o da canale per adulti non passano più. `/admin-giochi telefono consenso attivo:no` su uno dei due chiude la chiamata. Chi non ha «Gestisci messaggi» né ha chiamato non può usare `segnala`.

## giro r152img — copia sicura delle immagini (D61, #152)
Serve: log avanzato acceso, evento «messaggi cancellati» acceso, `WEB_ALLEGATI_PUBLIC_URL` = sotto-dominio separato (es. `https://allegati.example.invalid`) che il proxy manda alla porta del pannello; `IYOKAI_ALLEGATI_DIR` fuori dalla cartella del sito; un server di backup con mirror.
- Scrivi un messaggio con una foto (JPG o PNG) e cancellalo: nel log compare «Copie salvate» con il link «scarica» e una anteprima PNG; il file nel canale dei log NON è l'originale. Il file in `IYOKAI_ALLEGATI_DIR` ha nome casuale di 32 cifre e permessi 0640.
- Apri il link «scarica» dal browser: parte il download (mai l'apertura in linea). Negli strumenti del browser: `Content-Disposition: attachment`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy: sandbox`, nessun `Set-Cookie`. Con le stesse parti del link sul dominio del pannello: «Non trovato». Cambia una cifra del link: «Non trovato». Dopo 7 giorni il link non vale più.
- Rinomina un file HTML in `foto.png` e invialo, poi cancellalo: nel log solo il nome, nessuna anteprima; il download (se c'è) è un file generico mai aperto dal browser.
- Una foto trappola nota (o sospetta) cancellata: nel log «immagine con contenuto sospetto, non conservata», nessun file.
- Backup: scrivi una foto nel server principale: nel mirror arriva un PNG ricodificato (nome `.png`); una sospetta o un `.png` finto non arriva. Un PDF non arriva più come file (D74): nel testo del messaggio c'è la scheda (nome, tipo, peso, impronta).
- Ticket: proponi una risposta standard da un messaggio staff con foto e PDF: nel canale dei log la foto è un PNG nuovo, il PDF non c'è (D74).
- Spam trap con ban: il transcript ha le miniature; con una foto gigantesca (oltre 16 milioni di pixel) niente miniatura e il bot non rallenta.
- `/privacy` (richiesta di cancellazione di un utente che aveva foto copiate): le righe di `allegati_copie` spariscono e i file orfani sono tolti entro un'ora. Dopo 30 giorni le copie spariscono da sole.

## giro r160 — nessun file utente conservato o rimandato così com'è (D74, #160, prima parte)
Serve: log avanzato acceso con l'evento «messaggi cancellati».
- Scrivi un messaggio con un PDF, uno ZIP e un DOCX veri e cancellalo: nel log «Copie salvate» ci sono tre righe di scheda (nome, tipo, KiB, impronta), nessun link «scarica», nessun file in `IYOKAI_ALLEGATI_DIR`.
- Rinomina un `.exe` in `foto.png` e invialo, poi cancellalo: riga di avviso «file non conservato, travestito…», nessun file e nessuna anteprima.
- Invia un file chiamato `foto.png.exe` e uno con il carattere U+202E nel nome (es. `fotogpj.exe`): avviso nel log; il nome non compare mai con le lettere rovesciate (log, transcript, ModMail, snipe).
- Invia un video o un archivio oltre 8 MiB e cancellalo: scheda senza impronta (non si scarica). Un archivio con nome `.exe` oltre 8 MiB: avviso.
- Backup mirror e copia chat: una foto vera arriva come PNG ricodificato; un PDF, uno ZIP o un `.exe` NON arrivano come file: nel testo c'è la scheda o l'avviso, nessun link al file originale. Dopo «ricarica chat» lo stesso.
- Ticket: risposta staff con foto e PDF proposta alla chiusura: nel canale dei log la foto è un PNG nuovo, il PDF non c'è.
- ModMail: un utente scrive in DM con un `.exe` allegato: nell'inoltro staff il nome compare con «⚠️» e senza link; una foto vera arriva come PNG rifatto (dalla parte 2a, senza link).

## giro r160 parte 2a — formati in più e link all'originale tolti (D74, #160)
- Invia una foto `.bmp`, una `.tiff`, una `.ico` e una `.avif` vere in un canale con il log dei messaggi acceso e cancellale: nel log ci sono PNG rifatti (nome `.png`), mai l'originale. Un `.heic` vero: dalla parte 2b e' un PNG rifatto come gli altri.
- Una `.tiff` con centinaia di pagine e un `.ico` rotto: nessun errore del bot, nessuna copia (scheda o avviso).
- ModMail: scrivi in DM con una foto e un PDF: nell'inoltro staff la foto è un PNG nuovo (immagine dell'embed), il PDF è una riga di scheda, nessun link `cdn.discordapp.com`.
- Starboard: un messaggio con foto e PDF che raggiunge la soglia: in bacheca la foto è un PNG nuovo, il PDF una riga di scheda.
- Cita un messaggio con foto incollando il suo link: nella risposta l'immagine è la copia rifatta.
- Telefono (canali per adulti): un allegato esce come riga «📎 nome (tipo, peso)», mai come link.
- Ricarica una chat salvata dopo che i link sono scaduti: gli allegati compaiono come schede, nessun link.

## giro r160 parte 2b — conversioni di PDF, audio, video e testo (D74, #160)
- **Prima sul server:** `apt install ffmpeg`, aggiorna `pip install -r requirements.txt` (pypdf, pillow-heif), copia l'unita' aggiornata (`deploy/systemd/iyokai-sandbox.service`), `systemctl daemon-reload && systemctl restart iyokai-sandbox`, poi riavvia il bot. Guarda `journalctl -u iyokai-sandbox -f` durante le prove: un `SIGSYS` o «Operation not permitted» di ffmpeg vuol dire che il filtro di chiamate (`SystemCallFilter`) e' troppo stretto.
- PDF: un PDF con JavaScript e un file incorporato (es. fatto con LibreOffice) in un ticket: nel canale dei log arriva un PDF nuovo che si apre, senza script, senza allegato interno; il PDF cifrato o rotto: solo la riga di scheda. Un PDF oltre 200 pagine: solo scheda.
- Audio: un `.mp3`/`.wav` in un ticket e in ModMail: arriva un `.ogg` che si ascolta (Opus). Un audio di oltre 10 minuti: `.ogg` di 10 minuti con `-tagliato` nel nome. Nei metadati del file nuovo niente titolo/artista (`ffprobe`).
- Video: un `.mp4` da 1080p in un ticket, in ModMail e in un backup: arriva un `.mp4` a 720p al massimo, con audio, che si guarda. Un video di oltre 2 minuti: solo i primi 2 con `-tagliato`. Misura quanto ci mette un video da 2 minuti (se viene scartato, `journalctl` dice «ucciso_tempo»: serve piu' CPU nell'unita'). Un video nel log dei messaggi cancellati: solo la scheda, mai il file.
- Playlist travestita: un file di testo `#EXTM3U` rinominato `.mp4` o `.mp3`: avviso di file travestito, nessuna copia, nessun errore.
- Log dei messaggi: cancella un messaggio con un PDF, un `.wav` e un `.txt`: nel log ci sono i tre link (se il sotto-dominio e' attivo) e il download da' PDF pulito, `.ogg` e `.txt`; i file sul disco sono solo le copie.
- Tempo al giorno: `sandbox_secondi_giorno` (pannello, scheda Filtri) a 1: dopo la prima conversione i file successivi restano scheda. A 0: nessuna conversione.
- Servizio fermo (`systemctl stop iyokai-sandbox`): PDF, audio, video e testo restano scheda e il bot non da' errori.
- HEIC: una foto `.heic` di un iPhone in un canale con il log: PNG rifatto.

## giro r160 parte 3 — ultime voci D74 (#160)
- ModMail `/ticket rispondi allegato:` con una foto vera: l'utente riceve nel DM una copia PNG rifatta (nessun link `cdn.discordapp.com`). Con un `.exe`: lo staff legge «File non inviabile: …», l'utente non riceve nulla.
- Log a nome utente: `/admin-log webhook attivo:sì a_nome_utente:sì`; modifica e cancella un messaggio di prova: nel canale dei log il messaggio ha nome «<tuo nome> · log» e il tuo avatar, nessuno viene avvisato. Con nome che contiene «discord» o «clyde»: il log esce senza quella parola. `a_nome_utente:no`: tornano nome e avatar del webhook. Cancella un messaggio con un'immagine: il log esce come prima (nome del webhook).
- Copie 30 giorni: chiudi un ticket con una foto e un PDF (transcript solo testo e poi con ZIP): in `allegati_copie` ci sono righe con origine `ticket` e scadenza a 30 giorni; lo stesso per una conversazione ModMail (origine `modmail`). `/privacy` dell'utente toglie le righe e, entro un'ora, i file dalla cartella.
- Menu «Richiedi copia sicura» (tasto destro su un messaggio con allegati): senza «Gestisci messaggi» rifiuto nascosto; con il permesso arrivano solo a te le copie rifatte e le righe di scheda; due richieste entro 10 secondi: la seconda aspetta; un video si converte solo dentro un ticket o ModMail. Il bot parte con 6 menu su messaggio (prima 5).

## Voce di Yokai nei ticket (#142, passo 2)
- Con motore vocale installato e `/admin-ai voce imposta attiva:sì`: apri un ticket da un pannello. Sotto il benvenuto arriva un vero vocale (forma d'onda) con il tuo nome, tono scherzoso anche se il server ha `piccante`, e sotto i bottoni «Trascrivi» e «Nella mia lingua».
- Ticket di un nome strano (`x_y_z`): il vocale non dice il nome. Voce spenta o motore assente: nel ticket non arriva nessun vocale né testo in più.

## giro r2liv, B2 — premi dei livelli (#124)

- [ ] `LIV-042` — `/admin-livelli premi aggiungi` due o tre volte con lo stesso livello: tutti i ruoli restano; il quarto è rifiutato. Salendo a quel livello i ruoli arrivano con una sola modifica.
- [ ] `LIV-047` — premio con `avvisa_dm:sì`: al level-up arriva un DM con i nomi dei ruoli. Con i DM chiusi nessun errore.
- [ ] `LIV-043` — togli a mano un ruolo-premio a un membro e fai `/level rank` su di lui: il ruolo torna. Dopo `/admin-livelli azzera server` i ruoli-premio spariscono a lotti; dopo `azzera ripristina` tornano. Metti il ruolo del bot sotto un ruolo-premio: nessun errore, una riga sola nel registro.
- [ ] `LIV-034/038` — `/admin-livelli annuncio testo:"{utente} è al {livello}!{premio: Ruolo: {ruolo_premio}}" prova:sì`: arriva l'annuncio di prova, nessun ruolo viene notificato; subito dopo una seconda prova è rifiutata (5 minuti). Senza permesso di scrittura del bot nel canale: messaggio chiaro.
- [ ] B1 — dopo `azzera ripristina` anche la classifica del mese e della settimana ritrova gli XP.

## Musica — coda (#126 B3, MUS-027/030/035/037/038)

- [ ] `MUS-035` — con 12 brani in coda `/music coda cerca testo:` (parte di un titolo, anche senza accenti): risposta visibile solo a te, al massimo 10 righe con la posizione. Testo senza risultati: messaggio nascosto.
- [ ] `MUS-030` — `/music coda salta da:2 a:4` toglie le posizioni 2-4 e dice quanti; `utente:@x` toglie solo i brani di x; senza opzioni o senza «Gestisci server» risposta nascosta di rifiuto.
- [ ] `MUS-027` — due utenti mettono brani, uno esce dal canale vocale: `/music coda pulisci` toglie i brani di chi e' uscito e lascia gli altri; senza «Gestisci server» e' rifiutato.
- [ ] `MUS-037` — `/admin-musica impostazioni coda:equa` e il riepilogo la mostra; A mette 3 brani, B ne mette 2: `/music coda mostra` li mostra a giro (A, B, A, B, A). Con `coda:normale` tornano in ordine di arrivo.
- [ ] `MUS-038` — `/music shuffle resta:sì` mescola e dice che resta acceso; un brano aggiunto dopo non va sempre in fondo; `/music coda mostra` mostra «Mescola fisso acceso»; `resta:no` lo spegne. Con la coda vuota `resta:sì` si accende comunque.


## Benvenuto e ruoli — catalogo #123 (giro r1ben)

- [ ] `RUO-022/026` — `/admin-benvenuto messaggio message:"Sei il {math: {membercount} + 1}º{se_nuovo:7| (account nuovo!)}"` e `anteprima`: il numero è giusto, la parte tra graffe esce solo se l'account ha meno di 7 giorni. `{math: 2 * 3}` resta scritto.
- [ ] `RUO-004/007/008/010` — `/admin-benvenuto immagine attiva:sì opacita:30 testo:"Leggi {server}" ordine:immagine prima allineamento:centro colore_nome:#FFD700`: entra un account di prova; escono due messaggi (immagine, poi testo). Con `solo immagine` esce solo l'immagine.
- [ ] `RUO-001/014/015` — salva un embed con `/admin-messaggi embed crea` (titolo con `{username}`), poi `/admin-benvenuto embed dove:benvenuto nome:…` e lo stesso per `dm` e `addio`: l'embed esce con i segnaposto. `nome:togli` lo toglie.
- [ ] `RUO-024` — `/admin-benvenuto extra` > Testi e reazioni, campo «Emoji sul primo messaggio»: entra un account di prova e scrive: il bot reagisce solo al primo messaggio.
- [ ] `RUO-027` — `/admin-benvenuto avviso-topic canale:#annunci`; cambia l'argomento di un canale pubblico: un solo avviso (due cambi in un minuto = un avviso), nessuna menzione. Su un canale privato: nessun avviso.
- [ ] `RUO-040/041` — `/admin-ruoli auto ricorda-ruoli elenco:esclusi azione:aggiungi ruolo:@X`; un membro con @X esce e rientra: @X non torna. Il ruolo di mute non si può escludere.
- [ ] `RUO-044` — `/admin-ruoli vocale azione:aggiungi canale:🔊 ruolo:@InVocale`: entra e esci dal canale, il ruolo va e viene. Riavvia il bot con qualcuno dentro: il ruolo resta a posto.
- [ ] `RUO-062/063/065/068` — `/admin-ruoli-menu modifica massimo:2 minimo:1` su un menu a bottoni: il terzo ruolo è rifiutato, l'ultimo non si toglie. `aggiungi max_membri:1`: il secondo membro riceve «posti finiti». `accesso azione:svuota` svuota l'elenco.
- [ ] `RUO-052/081/082/085/086/087/084` — `menu modifica colore:#C24A3A risposta:"Hai preso {ruolo}!" avvisa:no voce_azzera:sì contatori:sì`; `aggiungi colore:verde descrizione:"…"`: colori, testi e numeri si vedono; con `avvisa:no` il clic non mostra nulla ma il ruolo arriva.
- [ ] `RUO-070/088` — `menu modifica scade_tra_ore:1`: dopo un'ora il menu sparisce con il messaggio. `menu modifica tipo:bottoni` su un menu a reazioni: nasce un messaggio nuovo con le stesse opzioni e il vecchio sparisce.
- [ ] `RUO-048/049/076/077/080` — `/admin-ruoli-menu aggiungi-molti coppie:"🎮 @Gamer; 🎨 @Artista"`, `opzione ruolo:@Gamer posto:1 emoji:🔥`, `svuota` (prima senza `conferma`, poi con).
- [ ] `RUO-071/089` — `/admin-ruoli-menu canale` crea un canale dove tutti leggono e non scrivono; `modello modello:verifica ruoli:@Membro` crea il bottone verde che dà il ruolo e non lo toglie.
- [ ] `RUO-072/073/074/075/079` — `/admin-ruoli-menu sposta` su un messaggio scritto da una persona: le reazioni arrivano, il messaggio non cambia; cancella il menu: il messaggio resta. `ripara` rimette le reazioni tolte. `aggiungi emoji_esterna:sì` con un'emoji di un altro server: la reazione la metti tu. `elimina tieni_messaggio:sì` lascia il messaggio senza più bottoni.,

## Livelli — guadagno di XP e card (#124 r3liv: LIV-004, 006-009, 011, 012, 014-018, 021, 031, 051, 054-056, 059, 060)

- [ ] `LIV-004` — con qualche membro già con XP, `/admin-livelli-guadagno formula formula:costante`: il messaggio dice quante persone sono cambiate; `/level rank` mostra il livello nuovo (XP/200). Tornare a «classica» rimette i livelli di prima. Con `/admin-livelli azzera auto blocca_azzeramento:sì` un amministratore non proprietario viene rifiutato.
- [ ] `LIV-006` — `/admin-livelli-guadagno messaggi modo:a parola xp_parola:2`: un messaggio di 5 parole dà ~10 XP, «ok» non dà nulla. `LIV-007` — `bonus:5 caratteri:100`: un messaggio lungo o con un'immagine dà 5 XP in più (una volta sola).
- [ ] `LIV-017` — `/admin-livelli-guadagno comandi attivo:sì`: usare `/level rank` dà XP, ma non due volte nella stessa attesa dei messaggi; spento (di base) non dà nulla.
- [ ] `LIV-018` — `/admin-livelli-guadagno prefissi azione:aggiungi prefisso:!`: un messaggio «!play x» non dà XP, «ciao !» sì; 11° prefisso rifiutato; l'elenco si vede con `azione:elenco`.
- [ ] `LIV-021` — escludi un canale con `/admin-livelli escludi`, poi `/admin-livelli-guadagno canali modo:solo i canali dell'elenco`: l'XP arriva solo lì (anche in vocale). Con elenco vuoto il bot avvisa e l'XP resta ovunque. `/admin-livelli diagnosi` lo tiene in conto.
- [ ] `LIV-014/015/016` — `/admin-livelli-guadagno contesti thread:no forum:no chat_vocale:no`: messaggi in un thread, in un post di forum e nella chat di un canale vocale non danno XP; il riepilogo (`/admin-livelli mostra`) li elenca.
- [ ] `LIV-011/012` — `/admin-livelli-guadagno vocale persone:3`: in due in vocale nessun XP, in tre sì; `anti_farm:no`: chi è assordato prende XP, il canale AFK mai.
- [ ] `LIV-008/009/060` — `/admin-livelli-guadagno reazioni messa:3 ricevuta:2 attesa:60`: A reagisce al messaggio di B: A +3 e B +2; di nuovo entro 60 s: niente; reazione al proprio messaggio, a un bot o da un bot: niente. `/level leaderboard metric:Reazioni messe` mostra la classifica.
- [ ] `LIV-059` — dopo qualche minuto in vocale in due, `/level leaderboard metric:Minuti in vocale` li elenca.
- [ ] `LIV-051/054` — `/level rank colore_testo:#FF0000 velo:20` con uno sfondo proprio: nome e anello rossi, sfondo più visibile; `reimposta:sì` toglie tutto.
- [ ] `LIV-055/056` — `/admin-livelli card colore:auto` (il server ha un'icona): le card di chi non ha un colore usano il colore dell'icona; `sfondo:` allegato = sfondo per chi non ne ha uno suo; `senza_sfondo:sì` e `senza_colore:sì` tolgono.
- [ ] `LIV-031` — `/admin-livelli annuncio testo:{utente} a {xp} XP` con `prova:sì` mostra gli XP veri.
- [ ] `LIV-001/002/003` — `/admin-livelli xp testo:10 testo_max:30 velocita:200`: gli XP dei messaggi variano tra 20 e 60; `attesa:3600` accettata; `testo_max` sotto `testo` rifiutato.
- [ ] `LIV-044/045` — `/admin-livelli classifica-ruoli fascia:Primo ruolo:@Re` e `fascia:Primi 10 ruolo:@Top`: entro un'ora (o riavviando il bot) il primo della classifica XP ha @Re, gli altri nove @Top; chi scende perde il ruolo; ruolo più alto del bot o di te rifiutato; senza ruolo toglie la fascia (chi lo ha lo tiene).

## Economia e giochi (#125, r5eco)

- [ ] `ECO-002/014` — `/admin-economia limiti saldo_iniziale:100`: un account nuovo che entra riceve 100 una volta sola (esce e rientra: niente di nuovo). `saldo_uscita:Cancella il saldo`: chi esce perde il saldo.
- [ ] `ECO-003` — `/admin-economia limiti tetto_saldo:500`: daily, lavoro, vincite ed `/monete pay` non portano oltre 500; il pay verso chi arriverebbe oltre dice che non si può.
- [ ] `ECO-024/025/026/028/019` — `/admin-economia premi daily_ore:12 bonus_serie:10 settimanale:300 mensile:1000 lavoro_attesa:5`: `/monete daily` ogni 12 h con bonus dal 2° giorno di fila (se i progressi sono accesi); `/monete settimanale` e `mensile` una volta per periodo; `/monete attese` mostra le attese nuove.
- [ ] `ECO-021/022` — `/admin-economia limiti puntata_min:10 puntata_max:100 attesa_gioco:30`: monetina, dadi, slot, roulette, carta e scala rifiutano puntate fuori misura e partite troppo ravvicinate.
- [ ] `ECO-090/099/100/115/116` — `/giochi roulette`, `/giochi carta`, `/giochi scala` (una puntata alla volta): saldo giusto dopo ogni partita; `/giochi statistiche` e `/giochi record` mostrano i conteggi.
- [ ] `ECO-023/008/010/012` — `/admin-economia stato` e `statistiche`; `ruolo` aggiunge/toglie a tutti i membri di un ruolo (mai sotto zero, bot esclusi); `azzera` col nome del server sbagliato non fa nulla, con quello giusto rimette i saldi a zero.
- [ ] `ECO-058/059/070/071/072/073/086` — compra un oggetto senza ruolo: compare in `/monete inventario`; `usa` lo consuma (mostra il testo di risposta); `regala` a un amico (non a te né a un bot); `/admin-economia regalabile` lo blocca; `vendi` rende metà prezzo; `oggetto` mostra la scheda; `azzera-inventari` col nome del server.
- [ ] `ECO-052` — `/monete lascia importo:20` in un canale: il saldo scende subito; il primo che clicca «Prendi» (non chi le ha lasciate) le riceve; se nessuno clicca entro 5 minuti (o dopo un riavvio del bot) tornano a chi le ha lasciate, una volta sola.
- [ ] `ECO-053/055` — `/admin-economia drop per_mille:50 minimo:5 massimo:9 pausa:60 canale:#chat`: i drop compaiono solo lì, con importi 5-9 e almeno 60 s tra uno e l'altro; `per_mille:0` li spegne; `/admin-economia forziere quanti:3 canale:#chat` ne fa comparire 3.

## Musica — giro r4mus (#126, MUS-040/041/042/045/057/058/060/063/067/068/069/070/072-087/011)

- [ ] `MUS-057/058` — `/admin-musica impostazioni annunci:sì canale-annunci:#musica`: a ogni brano nuovo parte un embed «ora in riproduzione» nel canale (con copertina, MUS-060), senza menzioni; un loop non lo ripete; in un canale dove il bot non scrive il comando rifiuta.
- [ ] `MUS-060` — `/music nowplaying` mostra la copertina del brano (miniatura).
- [ ] `MUS-038` — `/music shuffle resta:sì`, lasciar finire la coda col bot che resta in canale (`resta-a-coda-finita:sì`): il mescola fisso si spegne da solo.
- [ ] `MUS-073/074/075/077/079` — `/music-playlist crea`, `aggiungi nome brano:<titolo o link>` (pausa di 3 s tra due ricerche), `elenco nome:` (a pagine di 15), `togli posizione:`, `rinomina`.
- [ ] `MUS-076` — salvare due volte lo stesso brano: nella playlist ne resta uno solo.
- [ ] `MUS-072/083` — `/music-playlist salva nome link:https://…` (playlist SoundCloud o Bandcamp); poi `aggiorna nome` rilegge il link. Un link `http://` o un percorso e' rifiutato.
- [ ] `MUS-084` — `condividi nome` da un account, `ricevi codice` da un altro: arriva una copia (nome «x (2)» se esiste); `condividi nome nuovo:sì` rende inutile il vecchio codice; `revoca:sì` lo spegne; un codice sbagliato ripetuto subito viene frenato (5 s).
- [ ] `MUS-081` — con «Gestisci server»: `server-salva`, poi da un utente normale `server-elenco` e `server-carica`; `server-elimina` solo per chi gestisce.
- [ ] `MUS-086` — `/music-playlist collabora nome utente:@x` (massimo 5); x usa `aggiungi/togli/carica/elenco … di:@proprietario`; un terzo no; `togli:sì` toglie il permesso.
- [ ] `MUS-085` — nel canale richieste il bottone ❤ Preferito mette il brano in ascolto in «Preferiti» (nessun doppione).
- [ ] `MUS-041/040` — `/admin-musica impostazioni playlist-di-riserva:<playlist del server>`: a coda finita, con qualcuno in canale, parte la playlist (a caso, 50 brani); canale vuoto: non parte.
- [ ] `MUS-045` — `playlist-del-giorno:sì`: dopo qualche brano `server-elenco` mostra «Oggi»; il giorno dopo riparte vuota.
- [ ] `MUS-042` — `coda-salvata:sì`, mettere 5 brani, riavviare il bot, entrare nel canale: `/music coda ripristina` rimette i brani.
- [ ] `MUS-070/067/068/069` — `/owner-radio nodi` (senza password), `stato` (player attivi), `riconnetti` (una volta al minuto), `log` (file `lavalink.log` senza chiavi; serve `LAVALINK_LOG_FILE`).
- [ ] `MUS-011` — `/owner-radio sorgente fonte:YouTube stato:Spenta`: una ricerca YouTube dice «fonte non disponibile»; `Come da ambiente` la riaccende.
- [ ] `MUS-063` — `/owner-radio blocca-parola aggiungi parola:x`: un brano con x nel titolo e' rifiutato in ogni server.

- [ ] `RUO-072/073/074/075/079` — `/admin-ruoli-menu sposta` su un messaggio scritto da una persona: le reazioni arrivano, il messaggio non cambia; cancella il menu: il messaggio resta. `ripara` rimette le reazioni tolte. `aggiungi emoji_esterna:sì` con un'emoji di un altro server: la reazione la metti tu. `elimina tieni_messaggio:sì` lascia il messaggio senza più bottoni.
- [ ] `ALR-020/021/022/029` — `/admin-alert messaggio id_avviso:TW-1 testo:"{ruolo} {label} gioca a {gioco}: {title}"`; scegli il ruolo con `/admin-alert piattaforme opzioni`; alla prossima diretta il ruolo è nominato dove hai messo `{ruolo}`. `quale:fine` cambia il testo di fine. Un titolo con `@everyone` non fa partire nessun ping.
- [ ] `ALR-012` — con `quale:fine testo:"Finita. Rivedi: {vod}"` e un avviso Twitch: a fine diretta arriva il link della registrazione (a volte serve qualche minuto).
- [ ] `ALR-023/014/024/009` — su un feed YouTube: `{thumbnail}`, `{descrizione}`, `{durata}` (con la chiave) nel testo; `/admin-alert formato id_avviso:RSS-1 formato:embed` e `embed:<nome salvato>`; `shorts:senza Short` salta gli Short.
- [ ] `ALR-037/038/039/040` — `sposta`, `ferma-tutti` (con e senza canale, prima «Annulla» poi «Conferma»), `/admin-alert piattaforme elenco` mostra il pallino rosso su chi è in diretta, `/admin-alert diretta servizio:Twitch nome:…` risponde e la seconda richiesta subito dopo dice di aspettare.
- [ ] `ALR-006/007/011/014/016` — `bluesky nome.bsky.social`, `podcast nome:…` (menu di scelta), `youtube link:<un video, uno Short, @nome>` (con `anche_live:sì` e la chiave), `subreddit nome:… formato:embed` e `immagini:sì`.
- [ ] `ALR-015/017` — `feed-noto` per ogni voce dell'elenco: i feed rispondono ancora? (alcuni siti cambiano indirizzo).
- [ ] `ALR-008` — `/admin-alert picarto` con un canale in diretta: avviso e fine; `PC-n` si rimuove con `/admin-alert piattaforme rimuovi`.
- [ ] `ALR-013` — `/admin-alert eventi-twitch id_avviso:TW-1 attivo:sì` su un canale con un calendario: nascono gli eventi (entro 30 minuti), senza doppioni; senza «Gestisci eventi» il comando lo dice.
- [ ] `ALR-041` — con 25 avvisi dello stesso tipo il 26° è rifiutato; con il premium del server si arriva a 100.
- [ ] `ALR-034` — `ALERT_TWITCH_SECONDI=45` nel `.env` e riavvio: nel log «controllo ogni 45s»; un valore sotto il minimo viene alzato.
- [ ] `ALR-042..048` — con l'intent delle presenze acceso (`AUTOMOD_STATO_ATTIVO=1`): `/admin-alert ruolo-live aggiungi ruolo:@InDiretta`, poi `filtri`, `esclusi`, `eccezioni`, `annuncio`. Un membro con lo stato «Streaming» riceve il ruolo; a fine diretta lo perde; un escluso no; un riavvio durante la diretta si sistema entro 15 minuti.
- [ ] `VOC-002/003` — in un tuo vocale: `/vocali permit` e `/vocali deny` con un ruolo. Un ruolo dello staff o più alto del tuo è rifiutato; chi è dentro viene scollegato.
- [ ] `VOC-009` — creando un vocale arriva il pannello con otto bottoni (Rinomina, Limite, Blocca, Sblocca, Nascondi, Mostra, Espelli, Cedi); funzionano dopo un riavvio; un altro utente non può usarli.
- [ ] `VOC-019` — `/admin-vocali crea`: nascono categoria e canale generatore e il bot è configurato; senza «Gestisci canali» lo dice.

- [ ] `STA-001..024` — `/utility serverstats vista:Panoramica`, poi messaggi, vocale, canale (con `canale:`), membro (vuoto = tu), membri nel tempo, ingressi e uscite: i grafici compaiono, i bottoni 7/30/90 e Aggiorna funzionano, anche dopo un riavvio del bot (STA-010). Un canale che non puoi vedere non compare.
- [ ] `STA-056` — `/utility serverstats vista:Messaggi formato:File CSV`: si apre in un foglio di calcolo senza formule strane.
- [ ] `STA-011/013` — tasto destro su un membro: «Statistiche del membro»; su un messaggio: «Statistiche del canale». Con `ruolo_vista:@Staff` in `/admin-moduli statistiche impostazioni` un membro senza quel ruolo riceve il rifiuto (anche dai menu e dai bottoni).
- [ ] `STA-025..027` — `impostazioni canale:<categoria>`: i messaggi nei canali della categoria non contano; `modo_canali:Conta solo questi` conta solo l'elenco; `membro:@x` lo esclude.
- [ ] `STA-028` — `/utility privacy statistiche anonimo:sì`: nelle classifiche compari come «utente anonimo», anche per i giorni passati.
- [ ] `STA-006` — due minuti in vocale col microfono spento, poi `vista:Minuti in vocale`: compare «Muto». Nel canale AFK compare «AFK».
- [ ] `STA-008` — `impostazioni online:sì`; dopo qualche ora `vista:Membri online nel tempo` ha un grafico.
- [ ] `STA-030..032` — `/admin-moduli statistiche ruolo-aggiungi metrica:Messaggi soglia:5 metrica2:Minuti in vocale soglia2:10 unione:Tutte e due`: entro 30 minuti il ruolo va solo a chi le soddisfa.
- [ ] `STA-033..052` — `/admin-moduli contatori categoria modello:Base`: la categoria con 4 canali chiusi compare e i nomi si aggiornano entro 10 minuti; `crea tipo:orologio etichetta:Ore {ora}`; `crea tipo:goal traguardi:100,200`; `crea tipo:youtube parametro:<ID canale>` (serve YOUTUBE_API_KEY); `modifica`, `azzera` (con conferma).
- [ ] `STA-053..055` — `vista:Chi resta dopo l'ingresso`, `Da dove arrivano i nuovi membri`, `Inviti e invitanti migliori`.
- [ ] `STA-057/058` — `/admin-moduli statistiche esporta` manda un ZIP; `/utility scheda membri file:sì` manda il CSV (rifiutato senza «Gestisci server»).
- [ ] `STA-059` — `/utility scheda invito codice:<link>` e `/utility scheda emoji emoji:<:nome:id>`.

- [ ] `ECO-057` — `/admin-economia-negozio evento avvia canale:#chat monete:5 tetto:20`: chi scrive in #chat riceve 5 (una volta ogni 30 s, i bot no); dopo 4 messaggi validi l'evento si chiude da solo; `/admin-economia-negozio evento chiudi` lo chiude prima; un secondo `avvia` con uno attivo è rifiutato.
- [ ] `ECO-004` — `/monete conto banca azione:Deposita importo:50`, `Preleva`, `Vedi`: contanti e banca cambiano insieme; prelievo oltre il tetto del saldo rifiutato.
- [ ] `ECO-029` — `/monete work` dieci volte: da «commesso» la paga è al 130%; `/monete conto lavoro` mostra turni e promozione; `/monete conto dimettiti` riparte da stagista.
- [ ] `ECO-030/032/040/041` — `/monete rischio colpo` (pausa 2 h, multa alla cassa, saldo mai sotto zero), `avventura` (pausa 1 h), `elemosina` (10 min, a volte niente), `cerca luogo:Divano` (30 min).
- [ ] `ECO-031/156` — `/admin-economia limiti furto:sì`: `/monete rischio furto membro:@x` ruba una quota dei soli contanti (non della banca); la vittima riceve un DM e per un'ora non si può derubare di nuovo; contro bot e te stesso rifiutato; spento di base.

## Log — giro r2log (#119: LOG-001..004, 010, 011, 014, 015, 016, 018..020, 025, 026, 028)

- [ ] `LOG-004` — scrivi un messaggio con un link che fa l'anteprima (o un messaggio di un altro bot con un embed) e cancellalo: nel log «messaggi» compare il campo «Embed» con titolo e descrizione, senza link attivi; il file allegato resta una scheda col nome.
- [ ] `LOG-016` — `/admin-log rotta evento:Ban e sban canale:#ban-log`: un ban di prova esce in #ban-log e non nel canale degli eventi; un ingresso esce ancora dove usciva. `/admin-log stato` elenca la rotta. Cancella #ban-log: il ban torna nel canale del gruppo. `/admin-log rotta evento:Ban e sban` (senza canale) toglie la scelta.
- [ ] `LOG-026` — `/admin-log formato evento:Messaggi cancellati testo:{autore} ha cancellato: {descrizione} ({data}) data:Relativa`, poi cancella un messaggio: il log ha solo il tuo testo. Un segnaposto sbagliato (`{inventato}`) resta scritto com'è. Senza testo torna il formato di prima.
- [ ] `LOG-028` — con `WEB_PANEL_PUBLIC_URL` impostato: `/admin-log istantanea azione:Crea canale:#generale` dà un link (una volta sola). Aperto da te (admin) mostra i messaggi e i cancellati di recente; senza accedere con Discord porta al login; un membro senza permessi (accesso «solo chi gestisce») vede «Pagina non trovata» come per un link sbagliato. Con `accesso:Chi gestisce il server e chi ha un ruolo` + `ruolo:@X` lo vede chi ha @X e non gli altri; togli @X e ricarica: non lo vede più. `Elenco` e `Togli` funzionano; la sesta istantanea è rifiutata; dopo la scadenza il link non si apre.
- [ ] `LOG-010/011` — un tempban corto, un mute a tempo e un lock a tempo che scadono lasciano una riga nel canale delle sanzioni (`/admin-log canale tipo:Sanzioni`); `/mod-canali lock`, `slowmode` e `clear` lasciano la loro riga con il moderatore.

- [ ] `ECO-104/106` — `/giochi sfide duello membro:@amico posta:50`: solo l'amico può premere «Accetta» (tu e gli altri no); vince chi ha il totale più alto, la posta passa dal perdente al vincitore; se uno dei due non ha più la posta il duello è annullato; `/giochi sfide duelli` mostra la classifica e i tuoi ultimi.
- [ ] `ECO-088/089` — `/giochi sfide blackjack puntata:50`: bottoni Carta/Stai/Raddoppia/Arrenditi solo per te; naturale paga 3:2; raddoppia toglie una seconda puntata; arrenditi restituisce metà; lascia scadere i 2 minuti: il banco gioca e la partita si chiude; riavvia il bot a metà partita: la puntata ti torna entro 15 minuti (o all'avvio).
- [ ] `ECO-094/098` — `/giochi sfide alto-basso puntata:50` e `/giochi sfide torre puntata:50`: bottoni solo per te; «Incassa» paga il premio mostrato; l'errore o il crollo perde la puntata; lascia scadere 2 minuti: si incassa quel che c'è; mai due pagamenti.
- [ ] `ECO-034/036/038` — `/admin-economia-negozio stipendi imposta ruolo:@Staff importo:100`, `ruolo:@Ricco importo:-30` (tassa), `ruolo:@Soci importo:50 in_banca:sì`: `/monete riscuoti` dà contanti e banca, toglie la tassa (mai sotto zero, va alla cassa), di nuovo entro 20 ore dice di aspettare; `elenco` mostra tutto; 11° ruolo rifiutato.
- [ ] `ECO-035/037` — `/admin-economia-negozio stipendi auto attivo:sì ora:<ora UTC tra poco>`: entro 10 minuti dopo quell'ora gli stipendi arrivano da soli, una volta al giorno (non a chi ha già riscosso).
- [ ] `ECO-033` — `/admin-economia-negozio stipendi auto monete_messaggio:3 pausa:30 tetto_giorno:20 aggiungi_canale:#chat`: scrivere in #chat dà 3 (una volta ogni 30 s, al massimo 20 al giorno), altrove niente.

## Musica — giro r5mus (#126, MUS-010/014/019/065)

- [ ] `MUS-010` — in un canale vocale `/music radio nome:jazz`: arriva un menu (massimo 10 stazioni) e i bottoni Precedente/Successiva; scegli una stazione: il bot entra e si sente la radio. Un'altra persona che tocca il menu e' respinta. Due ricerche entro 3 s: la seconda dice di aspettare. I server `*.api.radio-browser.info` rispondono davvero? (de1, de2, fi1).
- [ ] `MUS-014` — da owner: `/owner-radio genere azione:aggiungi genere:Rock titolo:Classici link:<playlist Spotify o YouTube>`, `elenco`, `togli`. Da un utente in vocale `/music genere`: scegli il genere, poi la playlist: il bot la mette in coda. Un link `http` o di un brano e' rifiutato.
- [ ] `MUS-065` — `/admin-musica impostazioni prezzo-jukebox:10`, il riepilogo dice «10 monete». Con 50 monete `/music play` costa 10 e la cassa (`/admin-economia`) sale di 10; con meno di 10 monete il bot dice che non bastano e non entra in canale. Una ricerca senza risultati (titolo assurdo) rimborsa. `prezzo-jukebox:0` lo spegne.
- [ ] `MUS-019` — in vocale, con almeno 3 brani non locali nella playlist dell'owner (`/owner-radio list-tracks`): `/giochi indovina-canzone giri:3`. Il bot entra, suona circa 15 s da un punto del brano (non dall'inizio) e poi tace; scrivere il titolo (anche senza accenti o con un piccolo errore) nel canale dà il punto al primo; nessun messaggio rivela il titolo prima del tempo; `/music nowplaying` e `/music coda mostra` dicono che il titolo e' segreto. A fine partita classifica e il bot esce. `ferma:sì` (solo chi ha avviato o chi gestisce il server) ferma e fa uscire il bot. Con il jukebox acceso la partita non costa monete. Una seconda partita subito dopo: «aspetta».

- [ ] `ECO-107/108/109` — `/giochi sfide tris membro:@amico puntata:30` e `forza4`: solo l'amico accetta; le puntate di entrambi si tolgono all'accettazione (se uno non ha abbastanza la sfida si annulla senza togliere nulla); tocca a turno, un estraneo o chi non ha il turno è rifiutato; chi vince prende il doppio, il pareggio restituisce; chi non muove per 2 minuti perde. Con `puntata:0` è solo per gioco.
- [ ] `ECO-081` — `/monete conto potenzia` mostra i livelli; `potenzia tipo:Lavoro` costa 500, poi 1000... fino al livello 5; ogni livello dà +10% a `/monete work` (o a `/monete daily`).
- [ ] `ECO-077` — `/monete rischio scrigno` costa 100 e dà 0, 50, 150, 300 o 800; di nuovo entro 30 secondi è rifiutato.
- [ ] `ECO-079/082` — `/monete conto guadagni` elenca come si guadagna e la rivendita di oggi; `/monete vendi` rende il tasso del giorno (40-60% del prezzo, uguale per tutto il giorno).
- [ ] `ECO-118/121` — `/admin-economia-negozio stipendi lotteria prezzo:10`: `/monete conto lotteria quanti:3` compra (massimo 10 al giorno, saldo controllato), senza numero mostra lo stato e le ultime estrazioni; dopo mezzanotte UTC (entro 10 minuti) il vincitore, scelto a sorte in proporzione ai biglietti, prende il 90% di quanto speso (DM), il 10% va alla cassa.
- [ ] `ECO-117` — `/admin-economia-negozio stipendi lotteria rimborso:10`: dopo qualche perdita ai giochi `/monete conto rimborso` dà il 10% della perdita netta; subito di nuovo: niente; dopo vincite che compensano le perdite: niente.

- [ ] `CFG-013/014/033` risposte del server (#122) — `/admin-bot-config risposte solo_private:Sì`: un comando pubblico qualsiasi (es. `/utility info`) risponde ora in privato, anche con un'attesa («sta pensando»). `cancella_dopo:20` con `solo_private:No`: la risposta pubblica sparisce dopo 20 secondi. `colore_successo:#2ECC71` senza premium: rifiutato; con premium un messaggio verde di base (es. un log) cambia colore. `colore_successo:base` lo toglie. Senza argomenti mostra lo stato.
- [ ] `CFG-012` ruolo richiesto (#122) — `/admin-bot politica ruolo-richiesto comando:fun ruolo:@Prova`: un utente senza @Prova che usa un comando di `/fun` riceve «serve uno dei ruoli»; chi ha @Prova no; un admin («Gestisci server») non è bloccato. Cancella @Prova dal server: il comando resta chiuso ai non-admin. `/admin-bot politica elenco` mostra la regola; `azzera:ruoli richiesti` la toglie.
- [ ] `CFG-022/023/026` staff (#122) — `/admin-bot-config staff` mostra i tre ruoli con i gruppi che aprono; `mod:@Mod` lo salva; `admin:@Capi` con chi non ha «Amministratore» è rifiutato; `togli:mod` lo toglie. `/admin-bot-config permessi membro:@qualcuno` elenca i livelli con ✅/❌ e il motivo (permesso, ruolo, proprietario).
- [ ] `CFG-029` lingua di partenza (#122) — invita il bot in un server nuovo con la lingua di Discord impostata su English: `/admin-bot lingua show` dice `en`; con Italiano dice `it`.
- [ ] `CFG-034/035` posti premium (#122) — `/owner premium grant duration:Mensile utente:@tu posti:1` (module_name qualsiasi). In un server tuo: `/admin-bot premium assegna`: un comando premium ora funziona; `/admin-bot premium stato` dice «Posto premium messo da @tu». Un secondo `assegna` in un altro server subito dopo: «riprova tra un'ora»; senza posti liberi: «hai già usato tutti i posti». `togli-posto`: il premium sparisce. Con `posti:0` l'owner toglie tutto.
- [ ] `CFG-043` esporta/importa (#122) — `/admin-bot-config export` su un server A (con canale log e ruolo mod scelti), poi `/admin-bot-config import` del file su un server B che ha un canale e un ruolo con lo stesso nome: il messaggio dice quanti ritrovati e quante voci tolte; `/admin-bot-config history` mostra l'import. Il file ha un campo `riferimenti`.
- [ ] `ECO-042/044/046` — `/monete rischio scava` (pausa 1 h), `meme tipo:Azzardato` (30 min), `coccole` (15 min): ogni uso paga o dice «niente» e consuma la pausa; di nuovo subito: «Non ancora».
- [ ] `ECO-043` — `/monete rischio gratta`: 5 caselle `?`, solo tu le premi, una sola vale; costa 20, premi 0/20/50/100/300; un minuto tra due biglietti.
- [ ] `ECO-047` — `/monete rischio bersaglio`: dopo 2-5 secondi compare 🎯; clicca entro 5 secondi per 5-15 monete (pausa 20 minuti); in ritardo: «Troppo tardi».
- [ ] `ECO-060` — compra un oggetto senza ruolo, `/admin-economia-negozio oggetto-azione item_id azione:Dà monete monete:40`: `/monete usa` consuma il pezzo e dà 40; con `Dà un ruolo ruolo:@x` il ruolo viene dato (se il bot non può, il pezzo resta); `Toglie un ruolo` lo toglie.
- [ ] `ECO-122/123/124/130/131` — `/giochi-animali compra specie:Volpe nome:Kit` (800, un solo posto di base), `lista` (fame, pulizia, gioco calano nelle ore), `cura` (cibo 5 monete, una volta all'ora per tipo), `posto` (1000 poi 2000, massimo 2 in più), `attivita` (ogni 2 ore, serve salute almeno 30); un animale ben tenuto aumenta `/monete work` e `/monete daily` (volpe: 4% lavoro, 6% premio, +10% a livello, mai oltre 15%); trascurato per giorni: nessun bonus.
- [ ] `ECO-132/133/134/138` — `/giochi-animali pesca lancia luogo:Fiume` (ogni 15 minuti), `guida` (deposito e specie trovate), `vendi` (tutto il deposito), `classifica` (punti di oggi); deposito pieno a 200 pesci.
- [ ] `ECO-005` — `/monete conto deposito importo:60` (dalla banca): la banca scende, un secondo deposito è rifiutato; senza numero prima di 7 giorni dice quanto manca; dopo 7 giorni restituisce il 110% alla banca, una volta sola.
- [ ] `ECO-097/092/095/096` — `/giochi rps scelta:Sasso puntata:20` (vince 1,9x, pareggio restituisce, sconfitta perde); `/giochi gioca` con monetina, dadi e slot continua a usare puntata, minimo/massimo e pausa del server.
- [ ] `ECO-013` — `/level leaderboard metric:Monete period:Di sempre solo_presenti:sì`: chi ha lasciato il server non compare.
- [ ] `ECO-119` — `/admin-economia-negozio evento riffa premio:100 minuti:2` con almeno 100 monete in cassa: chi clicca «Partecipa» entra una volta; alla fine un vincitore a sorte riceve il premio dalla cassa; senza abbastanza cassa la riffa non parte (o, se la cassa si svuota nel frattempo, è annullata senza pagare).
- [ ] `ECO-155` — `/level sociale blocca membro:@x`: poi @x non può farti `/monete pay`, `/monete regala`, `/giochi sfide duello|tris|forza4`, `/level sociale amico|sposa` (messaggio «non accetta niente da te»); il blocco vale solo in quel verso; `/level sociale sblocca` (senza nome: l'elenco).
- [ ] `ECO-154` — `/level sociale amico membro:@y`: solo @y vede il bottone valido; da amici `/monete pay` non ha tassa; `/level sociale amici` li elenca (togli:@y).
- [ ] `ECO-153` — `/level sociale sposa membro:@y`: solo @y accetta; 200 monete a testa alla cassa (se uno non basta non si toglie nulla); `/level sociale mantieni` entro 14 giorni, poi il matrimonio scade e si può sposare un altro; `divorzia` lo chiude.
- [ ] `ECO-148/149` — `/monete conto prestigio` mostra cosa serve (10.000 tra contanti e banca per il livello 1, poi 20.000...); con `conferma:AZZERA` azzera monete, banca, potenziamenti e turni di lavoro e dà +5% permanente a `/monete work` e `/monete daily` (massimo 5 livelli).
- [ ] `ECO-159` — `/level sociale azzera-dati conferma:AZZERA`: cancella monete, inventario, animali, pesci, statistiche, amici e matrimonio dell'utente in quel server.

## Benvenuto e ruoli, giro r2ben (#123, SIC-041 di #117)

- [ ] `RUO-012` — `/admin-benvenuto immagini azione:aggiungi allegato:<foto>` per 3 foto, poi fai entrare un account di prova più volte: il benvenuto usa a caso una delle foto (sfondo del biglietto, oppure allegata se il biglietto è spento). L'11ª foto è rifiutata. Un file `.svg` o `.exe` rinominato `.png` è rifiutato. `elenco` e `togli numero:` funzionano.
- [ ] `RUO-045` — `/admin-ruoli-menu personale membro:@prova`; da quell'account `/utility identita ruolo-mio nome:Volpe colore:#C24A3A`: nasce il ruolo «Volpe» col colore giusto, senza permessi, sotto il ruolo del bot, e lo ha lui. Un secondo cambio subito dopo dice di aspettare (5 minuti). `nome:@everyone` diventa «everyone», `colore:rosso` è rifiutato. `elimina:sì` lo cancella. `personale togli:sì` cancella ruolo e permesso; chi esce dal server perde il ruolo. Un account senza permesso riceve il rifiuto.
- [ ] `RUO-046` — crea un menu `comportamento:unique` con 3 ruoli colore, poi `/admin-ruoli-menu colori menu_id:`. `/utility identita colore` suggerisce i colori (max 25); sceglierne uno toglie il precedente senza toccare gli altri ruoli; `togli:sì` lo toglie. Un ruolo colore con un permesso pericoloso (es. «Gestisci ruoli») non viene dato.
- [ ] `RUO-047` — `/admin-ruoli-menu guidata`: tipo, testo, canale, ruoli, emoji, crea. Un altro admin che tocca i bottoni è respinto. Lascia passare 10 minuti: il messaggio dice «Tempo scaduto». Un ruolo pericoloso fa annullare tutto (nessun menu a metà).
- [ ] `RUO-053` — `/admin-ruoli-menu immagine menu_id: allegato:<foto>`: il messaggio del menu mostra la foto; dopo aver aggiunto un'opzione la foto resta. Con `indirizzo:https://…/foto.png` idem; con un indirizzo di rete privata (es. `http://192.168.1.1/a.png`) è rifiutato. `togli:sì` la toglie anche dal messaggio.
- [ ] `RUO-069` — due menu con `/admin-ruoli-menu gruppo nome:colori`: prendi un ruolo dal primo e poi uno dal secondo: il primo si toglie nello stesso istante (nel registro del server una sola modifica). Tocca due bottoni quasi insieme su menu diversi: resta un solo ruolo.
- [ ] `RUO-083` — `/admin-ruoli-menu ruoli-extra menu_id: ruolo: extra:`: cliccando l'opzione si ricevono tutti i ruoli, cliccando di nuovo si tolgono tutti. Il 5° ruolo in più è rifiutato (4 in più + il suo); un ruolo con permessi pericolosi è rifiutato.
- [ ] `SIC-041` — `/admin-automod-filtri phishing enabled:sì azione_extra:ban` e, da un account di prova senza ruoli, scrivi un link di phishing noto: messaggio cancellato, account bannato, caso nel log di moderazione con motivo «AutoMod: link di phishing…». Ripeti con un account con «Gestisci server», con il proprietario e con un ruolo sopra il bot: nessuna sanzione in più. `azione_extra:nessuna` la spegne.


## Pannello web — giro r1web (#122, #124, #127, #130)

- [ ] `CFG-002` — `/server/<id>/accesso` (da admin): scegli un ruolo «sola lettura» e uno «lettura e scrittura». Con un account che ha solo il primo ruolo: il server compare in «I tuoi server», le pagine si aprono con l'avviso «sola lettura» e ogni «Salva» è rifiutato. Con il secondo ruolo: salva, ma «Chi usa il pannello», «Statistiche pubbliche», «Classifica web» e «Chiave API» danno «Accesso negato». Togli il ruolo su Discord: entro 30 secondi la pagina non si apre più.
- [ ] `CFG-027` — `/admin-bot politica` spegni il gruppo `admin-musica` (o chiedi un ruolo per `admin-musica`): con l'account «lettura e scrittura» il salvataggio di una impostazione di Musica dal pannello è rifiutato; chi ha «Gestisci server» con il ruolo richiesto mancante salva, con il comando spento no.
- [ ] `CFG-003` — `/server/<id>/panoramica`: moduli accesi, punteggio di sicurezza e consigli (uguali a `/admin-sicurezza score`), azioni rapide, ultime modifiche.
- [ ] `VOC-020` — dopo `/admin-vocali crea`: `/server/<id>/vocali` mostra le opzioni attuali; cambia nome (`Stanza {numero}`), registro, tetto e colore, poi entra nel generatore: il canale nuovo ha il nome e il pannello i nuovi testi. Un modello storto (`{utente.x}`) è rifiutato.
- [ ] `STA-012`/`STA-028` — `/server/<id>/statistiche`: accendi la pagina e, a parte, i membri; da un browser senza accesso apri `/stats/<id>`: niente canali privati; chi ha usato `/utility privacy statistiche anonimo:sì` compare come «utente anonimo». Spegni: la stessa pagina diventa «non trovata».
- [ ] `LIV-062` — `/server/<id>/classifica`: scegli `il-mio-server`; da un altro server lo stesso indirizzo è rifiutato; `/c/il-mio-server` mostra la classifica XP; con indirizzo `admin` o `iyokai-x` è rifiutato.
- [ ] `STA-061` — `/server/<id>/api`: crea la chiave (si vede una volta, ricaricando non c'è più). `curl -H "Authorization: Bearer <chiave>" <sito>/api/v1/stats` dà il JSON; con una chiave sbagliata 401; creane un'altra: la prima smette; oltre 30 richieste al minuto 429.
- [ ] `CFG-006` — `/server/<id>/avvisi`: scegli «Nel sito» per Sicurezza; da un altro admin crea una chiave API: compare un avviso (senza la chiave). Con «In DM» arriva un messaggio privato (al massimo 3 all'ora). Non c'è la scelta «email» e la pagina dice perché.

- [ ] `ECO-007` — `/level movimenti` elenca gli ultimi movimenti delle tue monete (daily, lavoro, pagamenti, spese, guadagni) dal più nuovo, a pagine di 15; si tengono 30 giorni; i minuti in vocale non compaiono (sono troppi).
- [ ] `ECO-017` — `/monete balance`: immagine con nome, contanti, banca, posizione e (se il server l'ha caricata) l'immagine della moneta.
- [ ] `ECO-161` — `/admin-livelli-guadagno vocale max_minuti:60`: dopo 60 minuti in vocale in un giorno non arrivano più XP né monete (di base 360).
- [ ] `ECO-158` — `/admin-economia limiti controllo:500`: `/monete work`, `/monete daily` e i piccoli guadagni, una volta su due, si fermano con una domanda «quanto fa a + b?» con tre bottoni (solo per te, un tentativo); risposta giusta = verificato 10 minuti, poi ripeti il comando; con `controllo:0` mai.

## Trascrizioni dei ticket — giro r3tkt (#120, TKT-072)

- Metti `TICKET_TRASCRIZIONI_KEY` nel `.env` (vedi `.env.example`) e riavvia. Chiudi un ticket con testo, uno screenshot e uno zip: nel canale dei log arriva `transcript.html`; aprilo: orario con i secondi, autore, testo, immagine incorporata, lo zip solo come nome/tipo/peso, nessun link cliccabile.
- Apri `/server/<id>/ticket/trascrizioni` come staff: il ticket è in elenco; cerca per utente, pannello, voto, motivo; «Apri» mostra la pagina. Come membro non staff (o con ruolo solo lettura): «non trovata», uguale a un numero inventato.
- Opzioni (solo admin del pannello): spegni la conservazione o metti 7 giorni, chiudi un altro ticket: nessuna nuova riga / scadenza a 7 giorni. In database la colonna `cifrato` non deve mostrare testo leggibile.
- `/utility privacy cancella` di chi ha aperto il ticket: la sua trascrizione sparisce dall'elenco.

## Musica — giro r6mus (#126, MUS-013/022-026/028/033/034/046/051/052/053/061)

- [ ] `MUS-024/025/026` — in vocale metti 3 brani tuoi e 2 di un amico. `/music coda togli posizione:2` toglie il tuo; su un brano dell'amico dice «solo i tuoi». `/music coda ultimo` toglie l'ultimo tuo; `/music coda miei` toglie tutti i tuoi e non quelli dell'amico. Un utente con «Gestisci server» o il ruolo DJ toglie anche quelli degli altri.
- [ ] `MUS-028/022/023` — `/music coda sposta da:3 a:1` e `cima posizione:4` cambiano l'ordine (controlla con `/music coda mostra`). `/music coda subito posizione:2` come DJ/staff: il brano in corso salta e parte quello scelto; da non-DJ con altre persone nel canale è rifiutato; da solo nel canale funziona.
- [ ] `MUS-033/034` — durante un brano lungo: `/music brano ricomincia` lo rifà da capo; `/music brano vai-a punto:1:30` va a 1:30; `+0:30` avanti e `-0:15` indietro; `xx` e `1:99` sono rifiutati; su una diretta/radio dice che non si può.
- [ ] `MUS-013` — `/music brano cerca testo:<titolo>`: menu con al massimo 10 risultati; un'altra persona che lo tocca è respinta; scegli un brano: va in coda come con `/music play`; dopo 60 s senza scelta il menu si spegne. Due ricerche entro 3 s: «aspetta».
- [ ] `MUS-051` — `/admin-musica impostazioni modalita-dj:sì ruolo-dj:@DJ`; il riepilogo lo dice. Un utente senza @DJ e senza «Gestisci server», con altre persone nel canale: pausa, stop, volume, loop, ricomincia, vai-a, coda sposta su brani altrui sono rifiutati; `play`, `skip` (voto) e togliere i propri brani funzionano. Con @DJ, staff o da solo nel canale tutto funziona. `modalita-dj:no` toglie la regola.
- [ ] `MUS-052` — con 4 persone nel canale e `voto-salto:50`: un non-DJ che non ha messo il brano fa `/music skip`: «1 su 2»; di nuovo: «già votato»; un secondo ascoltatore vota: il brano salta. Chi ha messo il brano, un DJ o lo staff salta subito. Uno che esce dal canale perde il voto.
- [ ] `MUS-046` — con un brano famoso: `/music brano testo` mostra il testo (solo a te, in lingua originale, troncato). `/music brano karaoke`: un messaggio che cambia riga a tempo, senza raffiche (circa ogni 2,5 s al massimo); a fine brano o con `/music stop` scrive «Karaoke finito»; un secondo karaoke nello stesso server dice «già in corso». Un brano senza testo: «non ho trovato il testo». **Prova dal vivo del servizio:** da questa macchina lrclib.net risponde (`/api/get` e `/api/search`), ma `core/safe_http` con la rete del server va provato; con un brano strumentale deve dire che non c'è. Con la rete di LRCLIB spenta deve dire che il servizio non risponde.
- [ ] `MUS-053` — con `pausa-canale-vuoto` acceso (di base): esci dal canale lasciando il bot con un brano: va in pausa; rientra: riprende. Se avevi messo la pausa a mano, al rientro NON riprende. Non vale per la radio 24/7.
- [ ] `MUS-061` — `/admin-musica impostazioni stato-bot:sì`: lo stato del music bot mostra «Ascolta <titolo>»; cambia con i brani, non più di una volta ogni 15 s; sparisce a coda finita e quando il bot esce. Il bot principale NON cambia stato. Durante «indovina la canzone» non compare il titolo.


## Giro r2tkt (#120, ticket e ModMail)

- Pannello: `pannelli pubblica` con colore, miniatura, immagine, `per_riga`; `pannelli aspetto` (colore bottone, testo menu, embed di apertura con {utente} {nome} {server} {numero} {pannello}); `pannelli modello`.
- Finestra del modulo con menu a scelta e selezione di utente/ruolo/canale dentro la finestra (da provare su Discord vero), minimo e massimo di caratteri.
- `voto` con questionario: dopo le stelle si apre la finestra con la domanda.
- `admin-ticket log` (azioni accese una a una, canale scelto), `stats dettagli`, `/ticket tieni-aperto`, `/ticket pronta`.
- ModMail: `modmail opzioni` (anonimo predefinito, inoltra tutto con `//` come nota, conferma disattivabile).
- Riassunto AI alla chiusura: `/admin-ai staff riassunto-ticket` (serve l'AI accesa).

## Backup e AI — giro r2bkp (#121, #132)

- [ ] BKP-003 permessi — un admin non owner (livello «Gli admin creano e caricano») carica una copia con un ruolo nuovo che ha «Amministratore». Risultato atteso: il ruolo nasce senza «Amministratore» e il riepilogo lo dice; se carica l'owner il ruolo lo ha.
- [ ] BKP-006/007 — `/admin-backup lista copia:1` mostra i conteggi; `/admin-backup elimina copia:1` chiede conferma (bottone solo per chi l'ha chiesto); `elimina tutte:Sì` toglie ogni copia dopo il clic.
- [ ] BKP-008 — `/founder backup automatico ore:4 copie:2`; con `ultimo` portato indietro nel database (o dopo 4 ore) compare una copia «auto …» (⏱️ in `lista`); alla terza la più vecchia automatica sparisce, le copie a mano restano.
- [ ] BKP-002 — `/admin-backup salva thread:Sì` in un server con un forum e un thread archiviato; `/admin-backup carica` scegliendo «Thread e post dei forum» in un server vuoto con gli stessi canali. Risultato atteso: i post e i thread tornano senza doppioni, il primo messaggio del post è senza menzioni vere.
- [ ] BKP-020/021 — `/admin-backup modello azione:Elenco`, poi `Scheda` con `gioco`, poi `Usa` con un vero link `discord.new/…`. Risultato atteso: il modello di Discord si legge (ruoli, canali, categorie) e il menu delle parti compare.
- [ ] BKP-028 — owner di due server: `/founder backup sincronia-canali azione:Attiva canale:#a altro_canale:<ID di #b> direzione:In tutte e due le direzioni`. Scrivi in #a: il messaggio compare in #b con nome e avatar; il messaggio copiato non torna in #a. `Disattiva` ferma tutto.
- [ ] AI-001 — `/ai scrivi richiesta:una poesia sulla luna`. Risultato atteso: risposta con avviso «Scritto dall'AI», nessuna menzione vera anche se il testo contiene @everyone.
- [ ] AI-017 — `/admin-ai interruttore funzione:scrivi acceso:No`, poi `/ai scrivi`: risposta «funzione spenta»; `/ai traduci` continua a funzionare.
- [ ] AI-004 — `/ai immagina` con un fornitore vero: l'immagine arriva come PNG sotto 9,5 MiB.

## Economia e giochi (#125, r6eco)
- [ ] `ECO-075` — `/admin-economia-negozio rotazione quanti:2` e `rotazione oggetto` su 4 oggetti: `/monete shop list` mostra solo 2 oggetti a rotazione, cambiano il giorno dopo; comprare uno nascosto dice «non in vetrina».
- [ ] `ECO-076` — `/admin-economia-negozio offerta lampo oggetto sconto:50 minuti:5 usi:1`: appare il messaggio col bottone; il primo clic paga metà, il secondo dice che il prezzo è cambiato; `/monete shop list` mostra il prezzo barrato. Dopo un riavvio il bottone non funziona più, ma `/monete shop buy` sì finché l'offerta dura.
- [ ] `ECO-078` — `/admin-economia-negozio ricetta crea` poi `/monete shop ricette` e `/monete shop crea`: gli ingredienti spariscono e arriva il risultato; con un ingrediente in meno non cambia niente.
- [ ] `ECO-091/101-103/105/110-112` — `/giochi-sala roulette|corsa|lotta|bomba|carte|bingo puntata:10` con 2-3 account: la sala si riempie, la puntata esce a tutti alla partenza, solo i giocatori premono i bottoni, il piatto va al vincitore. Con un solo giocatore la partita non parte e nessuna moneta si muove. Riavvio a metà partita: le puntate tornano.
- [ ] `ECO-113/114` — `/giochi-sala impiccato` e `/giochi-sala quiz`: premio in monete con il tetto di 300 al giorno per tipo.
- [ ] `ECO-074/120` — `/monete mercato vendi|elenco|compra|offri|accetta|ritira|dona|fondo` con due account: oggetto e monete cambiano mano insieme; un blocco personale impedisce lo scambio; `/admin-economia-negozio fondo dai` consegna dal fondo.
- [ ] `ECO-039/152` — `/admin-economia-negozio guadagno crea` poi `/monete rischio guadagna nome:`; `/level righe scelta:banca,monete` mostra solo quelle righe in quell'ordine.
- [ ] `ECO-125..129` — `/giochi-animali sitter|lotta|incontro|abbandona|adozioni|adotta` con due account: incontro accettato dal secondo, cucciolo nella coda, adozione solo con un posto libero.
- [ ] `ECO-135..141` — `/giochi-animali pesca abilita|attrezzi|stagione|rete|acquario|storico`: perle dopo qualche lancio, esca e rete comprate, rete riscossa dopo un'ora, premio del pass.
- [ ] `ECO-018/027/045/087/142/146/147` — `/giochi-mondo diretta|vacanza|casa|fattoria|personaggio|avventura`: un tentativo al giorno per personaggio, gettoni per i mobili, la vacanza non fa perdere la serie del daily.
- [ ] `ECO-083..085` — `/giochi-mondo borsa prezzi|scambia|ordine|ordini` e `/giochi-mondo autovendita`: commissione del 3%, un ordine scatta all'ora successiva, la vendita automatica agisce nel giro orario.
- [ ] `ECO-054/056/144/145` — `/admin-economia-negozio evento codice|bonus|casuali|server`: il primo che prende vince; il bonus si vede in `/monete work`.

## Pannello web — giro r2web (#120, #121, #122, #129, #132)

- [ ] `AI-017` — `/server/<id>/ai/interruttori`: spegni «Ricerca sul web»; `/admin-ai interruttore` mostra la stessa funzione spenta e la ricerca sul web dell'AI è rifiutata. Riaccendila dal comando e la pagina lo mostra.
- [ ] `BKP-041` — `/server/<id>/backup` dal proprietario: elenco uguale a `/admin-backup lista`; scheda con i conteggi; «Elimina» chiede conferma e la copia sparisce anche da `/admin-backup lista`. Con un admin e `/founder backup permessi` su «solo owner»: pagina negata. Non esiste nessun modo di caricare dal sito.
- [ ] `TKT-085` — apri un ticket: da `/server/<id>/ticket` scrivi una risposta con `@everyone` dentro: nel canale del ticket compare «nome (dal sito)» e nessuno è menzionato. Un membro senza ruolo di supporto non vede il ticket né può scrivere.
- [ ] `ALR-049` — Prima: `TWITCH_CLIENT_ID`, `TWITCH_CLIENT_SECRET`, `OAUTH_ENCRYPTION_KEY` nel `.env`; indirizzo `…/ruoli-collegati/twitch` nella console Twitch e `…/ruoli-collegati/discord` nel Developer Portal (Redirects). `/ruoli-collegati` → «Collega Twitch»: Twitch, poi Discord con «collegamenti di ruolo». In un server: Impostazioni → Ruoli → Collegamenti → aggiungi iYokai con «Affiliato Twitch» o «Partner Twitch»: il ruolo arriva a un canale affiliato o partner e non a uno senza. «Scollega» toglie il requisito. Controllare nel database che i token siano cifrati (iniziano con `v2.`).
- [ ] `ALR-049 giro e invito` — Con Twitch collegato da un account di prova: cambia il tipo di canale (o revoca l'app dalle impostazioni di Twitch) e attendi il giro (12 ore, o riavvia il bot: parte dopo 5 minuti); controlla che il requisito su Discord si aggiorni, e che dopo la revoca il collegamento sparisca. Su `/ruoli-collegati` premi «Controlla i miei collegamenti»: Discord chiede il permesso `connections`; dopo il ritorno la pagina dice se hai Twitch (e propone «Collega Twitch»). Controlla nel database che `ruoli_collegati_connessioni` abbia solo due sì/no e che nelle impostazioni delle app autorizzate di Discord il permesso non resti. «Dimentica» cancella la riga.
- [ ] `TKT-085 tempo reale e anonimo` — Con il bot che ha «Gestisci webhook» nel canale del ticket: apri `/server/<id>/ticket/<n>`, rispondi: nel canale il messaggio esce con il tuo nome («dal sito») e la tua foto, senza menzioni attive (prova `@everyone`). Rispondi con «forma anonima»: esce «Staff» con l'icona del server. Togli «Gestisci webhook»: la risposta esce come messaggio del bot. Lascia la scheda aperta e scrivi come utente nel ticket: entro 5 secondi appare «L'utente ha scritto»; prendi in carico o chiudi il ticket dal comando: lo stato e il modulo si aggiornano. Con un thread: il webhook è nel canale padre.
- [ ] `MUS-015 Spotify` — Metti `SPOTIFY_CLIENT_ID` e `SPOTIFY_CLIENT_SECRET` anche nell'.env del bot (le stesse di Lavalink) e riavvia. Con `/admin-musica impostazioni paese:` su un paese dove un brano Spotify noto non è ascoltabile (controlla `available_markets` sul sito di Spotify per sviluppatori), `/music play` con il suo link: il brano non entra in coda e il bot dice che non è disponibile nel paese; un brano ascoltabile entra. Senza le chiavi nel bot: il brano entra sempre. Nei log non deve comparire nessuna chiave.
- [ ] `AI-010` — `/admin-ai lore tema:nessuno testo:<1500 caratteri>` su un server senza Premium: risposta «al massimo 1000 caratteri… Con Premium arriva a 2000», niente salvato. Su un server con Premium: salva e `/admin-ai riepilogo` mostra la lore. Stesso test nel pannello (`/server/<id>/ai/altro`): il modulo dice il tetto. Finito il Premium, la lore lunga resta salvata ma all'AI arrivano solo i primi 1000 caratteri.
- [ ] `24.2` — `/server/<id>/modulo/leveling` e `…/logging_basic`: scegli il canale dei log e l'obiettivo del server; `/admin-bot-config history` mostra le modifiche.


## Sicurezza dei link e rete di protezione — giro r1rete (#116, #118)

- [ ] `AMD-030` — Prima: `GOOGLE_SAFE_BROWSING_KEY` (e, se vuoi, `CLOUDFLARE_API_TOKEN` + `CLOUDFLARE_ACCOUNT_ID`, `VIRUSTOTAL_API_KEY`) nel `.env`; riavvia. `/admin-automod-filtri phishing enabled:sì link_pericolosi:Solo i pericolosi`. Scrivi un link di prova di Safe Browsing (`https://testsafebrowsing.appspot.com/s/malware.html`): il messaggio sparisce, il log dice «Link pericolosi». Dopo 12 ore (o al primo messaggio) la cartella `data/cache_liste/` contiene urlhaus.txt, phishing_army.txt, openphish.txt; un dominio di quelle liste viene bloccato senza chiavi. Senza chiavi nessun errore.
- [ ] `AMD-030` — Un tag o una risposta automatica con un link pericoloso mostra «⛔ link bloccato»; un embed con quel link come immagine è rifiutato; una voce di feed con quel link non è pubblicata.
- [ ] `VER-025 avvisi` — Con due server grandi (50 membri o più, bot dentro da 7 giorni) e un utente in entrambi: `/mod-ban` con motivo «Truffa o phishing» nel server A. L'owner (o il canale scelto con `/admin-sicurezza rete impostazioni`) del server B riceve l'avviso senza testo dei messaggi. Con `ricezione:no` in B non arriva. Il nome di A compare solo con `mostra_origine:sì` in A. Un server piccolo non fa partire avvisi. `/owner rete blocca server_id:` ferma un server scorretto.
- [ ] `VER-025 compromesso` — Account di prova che manda lo stesso messaggio in 3 canali (account rubato): timeout in tutti i server dove c'è, caso «Rete di protezione», avviso agli owner con tasto «Togli il timeout»; il tasto e `/admin-sicurezza rete timeout-togli` funzionano solo per il proprietario del server o del bot. Mai su proprietari né bot; un utente con ruolo sopra il bot è saltato.
- [ ] `VER-025 ban` — Due server con `/admin-sicurezza rete ban aderisce:sì`: un ban per truffa in A fa comparire in B la proposta con «Banna» e «Ignora»; con `modo:Ban automatico` B banna da solo e avvisa. `/admin-sicurezza rete ban annulla:utente` toglie il ban. Il ban di rete non ne genera altri.

## AutoMod: avviso e bottone Traduci — giro r3automod (#116, #115, D110)

1. Con un filtro acceso (es. `/admin-automod-filtri anti-link-mode`), scrivi con un secondo account un messaggio che lo viola. Il messaggio sparisce e l'account riceve un DM «Messaggio rimosso» con le regole non rispettate.
2. Chiudi i DM dell'account e ripeti dopo 30 secondi: nel canale compare un messaggio breve con la sola menzione, che sparisce dopo 8 secondi.
3. Viola due regole insieme (link + maiuscole): un solo avviso con tutte e due le regole. Ripeti subito: nessun secondo avviso prima di 30 secondi; dal sesto in 10 minuti, nessuno.
4. `/admin-automod avviso attivo:no` spegne l'avviso; `testo:` con `{server} {canale} {regole} {utente}` cambia il DM; `testo:-` torna a quello di base.
5. Sul registro di moderazione, sull'esito di un `/mod-sanzioni warn` e sul log AutoMod compare il bottone «Traduci». Riavvia il bot: il bottone sui vecchi messaggi risponde ancora.
6. Con il client in una lingua diversa da quella del server (es. turco su server inglese) il bottone dà una risposta effimera tradotta; con client italiano/inglese i testi fissi sono quelli del bot. Con l'AI spenta (`/admin-ai`) dice che la traduzione non è disponibile. Sei pressioni in un minuto: la sesta è rifiutata. Nessuna menzione fa notifica.

## Musica — giro r7mus (#126, MUS-018/015/017)

- [ ] `MUS-018` — nel `.env` `MUSICA_CARTELLA_OWNER=<cartella>` (la stessa vista da Lavalink, `LAVALINK_LOCAL_ROOT`), nodo locale collegato. Metti 2 file `.mp3` e uno `.txt`; `/owner-radio cartella azione:Rileggi la cartella ora`: «2 brani (2 nuovi)». Dopo 5 minuti aggiungine un altro: compare da solo. `elenco` mostra id e titoli puliti, mai percorsi. Da un utente in vocale `/music coda anteprime`: il bot entra, suona tutta la playlist «Anteprime»; `/music coda mostra` e `/music nowplaying` mostrano solo titoli. Con un brano in coda da YouTube (bot gia' su un nodo pubblico) il comando dice di fermare la musica. `anteprime-no`: un utente riceve «non sono disponibili», l'owner puo' ancora. Prova `/music play query:local:/audio/local/x.mp3` e un percorso: rifiutati. Un link simbolico verso fuori dalla cartella non compare nell'elenco.
- [ ] `MUS-015` — `/admin-musica impostazioni paese:TR`: il riepilogo mostra «Paese delle ricerche: TR». `/music play query:<link Deezer di un album o di un brano che non esce in Turchia>`: i brani non ascoltabili in TR sono scartati («N non ascoltabili nel paese TR»); un brano YouTube o Spotify passa sempre (la fonte non dice il paese). `paese:x1` e' rifiutato; `paese:-` toglie il filtro. Da owner `/owner-radio paese codice:IT`: vale per i server senza scelta propria; `/owner-radio paese` senza codice mostra il valore; `-` lo toglie (di base: tutto il mondo). Un riavvio del bot tiene il paese globale.
- [ ] `MUS-017` — con `YOUTUBE_API_KEY` nel `.env` del bot: `/music play` con un mix YouTube di piu' di 10 minuti che ha nella descrizione un elenco «0:00 Titolo / 3:30 Titolo ...»: parte il video e compare (solo a te) la proposta «ho trovato un elenco di N brani». «Usa l'elenco»: il video in coda e' sostituito da N voci con i titoli; ogni voce parte dal punto giusto dello stesso video e finisce all'orario del brano dopo (controlla il cambio con `/music coda mostra`, `/music nowplaying`: la barra e' relativa al brano; `/music brano vai-a` e `ricomincia` restano dentro il brano). «Tieni il video intero» o 90 secondi senza risposta: non cambia niente. Un altro utente che tocca i bottoni e' respinto. Senza chiave, o con un video corto, o senza elenco nella descrizione: nessuna proposta. Un video di piu' di 8 ore (es. un loop di 10 ore) e' rifiutato con un messaggio; 8 ore esatte passano. Un'altra voce di un elenco gia' in coda non si propone di nuovo per lo stesso video dopo la sostituzione.


- [ ] `UTL-226` pulizia dopo 7 giorni (D111) — Cancella un canale usato come canale dei log: `/admin-bot-config pulisci` lo elenca con «tra 7 giorni». Ricrealo non si può con lo stesso ID: prova invece con un ruolo di staff cancellato e ripristinato da backup (ID nuovo, impostazioni rimappate): il segno sparisce. Dopo 7 giorni (o spostando `mancante_dal` nel database di prova) il giro delle 6 ore toglie la voce e `/admin-bot-config history` mostra la riga. Mai prima dei 7 giorni, anche se molti oggetti spariscono insieme.
- [ ] `UTL-228` azzeramento dei dati dopo 30 giorni (D111) — Con un server di prova: `/admin-bot-config reset anche_i_dati:sì` da un admin (non proprietario) è respinto; dal proprietario apre la finestra, un nome sbagliato non fa niente, il nome giusto registra la richiesta e arriva il messaggio privato. Ripeti il comando: dice che c'è già. `annulla_dati:sì` da un admin è respinto, dal proprietario (o dall'owner del bot) annulla. Poi cambia il proprietario del server (trasferimento): la richiesta si sospende, il nuovo proprietario riceve l'avviso e `reset anche_i_dati:sì` apre la finestra di conferma. Nel database di prova sposta `esegui_il` nel passato: lo scheduler cancella (la configurazione e i dati spariscono, ban e kick di sicurezza restano) e arriva la conferma.
- [ ] `CFG-032` strumenti del bot con marchio (D111) — Con un marchio collegato e acceso: `/admin-bot premium marchio azione:risincronizza i comandi` risponde «risincronizzati» e i comandi compaiono sul bot con marchio; subito dopo, una seconda volta, dice di aspettare. Con il bot spento dice che non è acceso. Rimuovi lo scope dei comandi dall'invito (o usa un token con l'app senza permessi): la risincronizzazione fallisce e `azione:ultimi errori` mostra `comandi` con `HTTP 403`, senza token né testi. Un admin che non è proprietario né ha collegato il bot è respinto da entrambe le azioni.
- [ ] `FUN-078` fermare il suono (D111) — Con il bot musicale libero: `/music suono` e subito `/music suono-ferma` (o il bottone «Ferma il suono») con la stessa persona: il bot esce dal canale e il suono SI INTERROMPE (da verificare: se Discord lo lascia finire, dirlo all'owner). Un secondo utente nel canale è respinto finché chi l'ha avviato c'è; se chi l'ha avviato esce dal canale, il secondo lo ferma. Un utente con «Gestire il server» (staff) o il ruolo DJ lo ferma sempre; un utente in un altro canale mai. Con musica in riproduzione il comando risponde che non può fermare solo il suono e il bot resta.


## Divertimento: battaglia, auto e tela — giro r1fun (#131)

- [ ] `FUN-013` — `/giochi tela colora x:10 y:10 colore:4`: risposta privata; un secondo pixel subito dopo dice quanto aspettare; con `accorcia: sì` e monete a sufficienza passa e le monete scendono una volta sola. `/giochi tela vedi` mostra la tela, `/giochi tela vedi x:10 y:10 zoom:3` la zona ingrandita; `/giochi tela pixel x:10 y:10` dice chi l'ha messo (senza menzionarlo). Due persone che colorano la stessa casella insieme: ne resta uno.
- [ ] `FUN-014` — `/admin-giochi tela impostazioni pubblica:sì`: il bot dà il link; `…/tela/<id server>` si apre senza accedere, mostra l'immagine, il nome del server non esegue HTML, e con la pagina spenta dà «Pagina non trovata». `/admin-giochi tela togli-utente`, `blocca` (la persona non colora più), `sblocca`, `azzera` (senza `conferma: sì` non fa niente).
- [ ] `FUN-017` — `/giochi-mondo auto catalogo`, `/giochi-mondo auto compra auto:Risaia 600` (monete tolte una volta; di nuovo = «già nel garage»), `/giochi-mondo auto potenzia` (costo crescente, al livello 5 «massimo»), `/giochi-mondo auto garage` e `/giochi-mondo auto vedi`. `/giochi-mondo auto gara auto:` contro il banco (nessuna moneta in palio, pausa di 10 secondi); `/giochi-mondo auto gara membro: puntata:50`: solo lo sfidato accetta e a entrambi mancano 50 monete, chi vince prende 100. `/giochi-mondo auto foto` con una foto vera: il bot risponde che conserva solo una copia; con un file `.exe` rinominato `.png` o un PDF: rifiutato. Foto in `/giochi-mondo auto vedi` e nella gara con il bottone «Segnala»: con 3 persone diverse l'immagine sparisce. `/giochi-mondo auto foto-togli` e `/admin-giochi auto togli-foto utente:` la tolgono.
- [ ] `FUN-019` — Con due utenti: `/giochi sfide battaglia membro:@B puntata:20`. Solo B vede i bottoni utili: A non può accettare. Dopo «Accetta» a entrambi mancano 20 monete; agisce solo chi è di turno (l'altro riceve un messaggio privato). L'abilità resta spenta per 2 turni dopo l'uso. Lascia passare 40 secondi al tuo turno: perdi e l'altro prende 40. `/giochi sfide battaglie` mostra vinte e perse. Con `/level sociale` blocca l'altro: la sfida è rifiutata.

## Pannello web, identità e ripristino — giro r3web (#118, #121, #126)

- [ ] `MUS-090` — Con Mod, NSFW o App nel server: `/admin-bot setup identita-bot` senza scelte elenca i bot. Con `bot:iYokai Mod nome:Custode` il nome di Mod cambia solo in quel server; con `logo:` (PNG) cambia l'avatar del server. Con `originale:sì` tornano nome e logo veri. Dopo quattro cambi ravvicinati risponde «aspetta», ma `originale:sì` funziona ancora. Un utente senza «Gestisci server» è rifiutato. I bot musicali non compaiono e restano «iYokai Music».
- [ ] `VER-027` — Prima: `OAUTH_ENCRYPTION_KEY`, `OAUTH2_CLIENT_ID`/`OAUTH2_CLIENT_SECRET` e il token del bot nel `.env`; nel Developer Portal l'indirizzo `…/ruoli-collegati/discord` tra i Redirects (è lo stesso di Twitch). `/ruoli-collegati` → «Collega la verifica»: un solo passo su Discord. In un server: Impostazioni → Ruoli → Collegamenti → aggiungi iYokai: compaiono «Verifica superata», «Età dell'account (giorni)» e «Avatar presente». Il ruolo con «Verifica superata» arriva a chi ha superato la verifica di un server (anche dopo, quando la supera) e non a chi no. Con Twitch collegato insieme, nessuno dei due perde i suoi valori. «Scollega» toglie i valori. Nel database il token inizia con `v2.`.
- [ ] `BKP-039` — Prima: `OAUTH2_CLIENT_ID`/`OAUTH2_CLIENT_SECRET`, `OAUTH2_REDIRECT_URI` (indirizzo di `/oauth/callback`, già nei Redirects del Developer Portal), `OAUTH_ENCRYPTION_KEY`, restore e pannello avviati; il dominio `iyokai.dev` punta al pannello. Da `/server/<id>/join` accendi la pagina con nome `prova-server` e due colori: `/join/prova-server` mostra nome, icona e colori. Da un altro account: «Accedi con Discord per continuare» riporta alla stessa pagina; «Autorizzo il rientro» apre l'autorizzazione di Discord (identify e guilds.join) e finisce con «Autorizzazione salvata». Un nome riservato (`admin`, `join`) o già preso è rifiutato. Spegni la pagina, usa un nome sbagliato, o metti il ripristino su «invito classico»: la pagina è sempre la stessa 404. Senza nome vale `/join/<id del server>`.



## Voci solo nei documenti — giro r1doc (D119)

- [ ] `LIV-013` — Con un server dove qualcuno ha scritto e qualcuno è stato in vocale: `/level leaderboard metric:XP da messaggi` e `metric:XP da vocale` mostrano due elenchi diversi, ognuno con «(livello N)». Il totale e `/level rank` non cambiano. Gli XP dati con `/admin-livelli membro` non compaiono nelle due classifiche.
- [ ] `LIV-046` — `/admin-livelli premi aggiungi level:5 role:@Veterano livello_vocale:2`: chi ha livello 5 ma niente vocale non riceve il ruolo; dopo abbastanza minuti in vocale (al massimo 10 minuti dopo il livello vocale 2) lo riceve. `/admin-livelli membro azione:azzera` lo toglie di nuovo al controllo successivo.
- [ ] `LIV-053` — `/level rank sfondo_pronto:` mostra gli otto sfondi mentre scrivi; scegline uno e la card cambia. `/admin-livelli card sfondo_pronto:` lo mette per tutto il server; `senza_sfondo:sì` lo toglie; un nome inventato è rifiutato.
- [ ] `LIV-061` — `/admin-economia annunci vincitori-set channel:#canale settimanale:sì`; il lunedì dopo la mezzanotte UTC compare l'embed «Top 10 della settimana» (una volta sola, anche dopo un riavvio). `vincitori-off settimanale:sì` lo spegne. Senza i permessi di scrittura nel canale il comando lo dice.
- [ ] `LIV-090` — `/level profilo presentazione:` con una parola vietata dal server (`/admin-automod-filtri`) è rifiutata; una frase normale si salva.
- [ ] `LIV-091` — `/level progressi sezione:globale` mostra «XP globali» e il livello globale solo se hai XP in almeno un server.
- [ ] `CFG-011` — `/admin-bot-config risposte canale_bot:#bot`: un comando scritto in un altro canale risponde in privato (anche il messaggio dopo il primo), nel canale dei bot risponde come prima. `comandi_canale_bot:fun, giochi` limita la regola a quei gruppi; `comandi_canale_bot:tutti` toglie l'elenco; `senza_canale_bot:sì` spegne la regola. Un pannello permanente (menu dei ruoli, ticket) resta pubblico.
- [ ] `VOC-017` — `/admin-vocali opzioni azione:kick ruolo:@Ospiti consenti:no`: chi ha quel ruolo e possiede un vocale temporaneo non può usare `/vocali kick` né il bottone «Espelli» del pannello (risposta «Il server ha tolto questa azione al tuo ruolo»); le altre azioni e chi gestisce i canali non sono toccati. `consenti:sì` la ridà.
- [ ] `MUS-043` — Con brani in coda: `/music coda mostra file:sì` allega `coda.txt` con un brano per riga (titolo, autore, indirizzo), senza nomi di utenti.
- [ ] `FUN-030` — `/fun citazioni caso immagine:sì` (dal server e con `fonte:famose`) manda un PNG con la frase; senza citazioni salvate dice che non ce ne sono.
- [ ] `AI-022` — Con l'app installata: menu «Traduci» su un messaggio di una persona che ne ha scritti tre di fila: la traduzione contiene tutti e tre. In un canale che il bot non può leggere traduce solo quello scelto.

## Reputazione, annuncio, import e voto — giro r1rep (D120)

- [ ] `LIV-076` `LIV-077` — `/admin-livelli-rep impostazioni attiva:sì`; `/level rep dai membro:@A`: risposta pubblica con il totale. Il secondo `/level rep dai` subito dopo dice quanto aspettare. `/level rep dai` a te stesso o a un bot è rifiutato. `/level rep togli` è rifiutato a chi non ha il ruolo scelto con `ruolo_togliere:`.
- [ ] `LIV-078` — `/admin-livelli-rep impostazioni grazie:sì grazie_canale:#chat`: in #chat scrivere «grazie @A» dà un punto e mette 🙏; in un altro canale, o nominando due persone, no.
- [ ] `LIV-079` `LIV-080` `LIV-081` — `/level rep mostra`, `/level rep classifica` (a pagine), `/level rep registro` (il proprio; di un altro solo con «Gestisci server»).
- [ ] `LIV-082` `LIV-087` — `/admin-livelli-rep imposta membro: punti:`, `/admin-livelli-rep cancella`, `/admin-livelli-rep azzera conferma:AZZERA`.
- [ ] `LIV-083` `LIV-084` `LIV-085` — `/admin-livelli-rep impostazioni nome:onore pausa_ore:2 massimo:3 tetto:10 dare_richiesto:@Ruolo`: chi non ha il ruolo non può dare.
- [ ] `LIV-086` — `/admin-livelli-rep premio soglia:5 ruolo:@Stimato`: a 5 punti il ruolo arriva da solo, sotto 5 si toglie. Un ruolo sopra quello del bot è rifiutato.
- [ ] `LIV-032` `LIV-033` — Con un embed salvato: `/admin-livelli impostazioni-annuncio embed:nome immagine:sì prova:sì` mostra testo, embed e la card piccola con avatar e livello.
- [ ] `LIV-072` — `/admin-livelli azzera importa file:` con un file `.json` o `.csv` (colonne `id` e `xp`) esportato da un altro bot: «Import fatto: N persone»; di nuovo lo stesso file: 0 cambiate. Un file con un id sbagliato è rifiutato per intero. Se la funzione `livelli_importa` è Premium, un server senza premium è fermato.
- [ ] `LIV-089` — `/level progressi carta:sì` manda la card con i dati di tutti i server.
- [ ] `LIV-019` `ECO-048` `ECO-049` `CFG-039` — Con `VOTO_SEGRETO` nel `.env` e il webhook messo su top.gg (indirizzo del reverse proxy verso `VOTO_PORT`, percorso `/voto`): «Test» su top.gg risponde 200 senza premio. Un voto vero: `/admin-economia-negozio voto attivo:sì monete:50 xp:20 bonus_xp:10 bonus_ore:12`; `/monete conto voto` dà il premio una volta sola, la seconda volta dice che non c'è nulla. `/monete conto voto automatico:sì` e un nuovo voto: il premio arriva da solo con un messaggio privato. Senza `VOTO_SEGRETO`: `/monete conto voto` risponde «non è attivo», nessuna porta aperta, nessun errore nel registro.


## Giro r1med (D121)

- [ ] `LOG-029` — Fai cancellare e modificare qualche messaggio a un utente di prova (con i log dei messaggi accesi), poi dagli un warn. `/mod-casi caso chat numero:<caso> archivio:sì` manda `archivio_caso_N.txt` con una riga per evento (quando, canale, id messaggio) e dice che il testo non è conservato. Un caso senza eventi risponde che non c'è archivio.
- [ ] `ECO-006` — `/admin-economia annunci vincitori-set channel:#registro registro:sì` poi fai un daily e un acquisto: entro un minuto compare UN messaggio «Registro dei movimenti di monete» con i totali e le righe. `vincitori-off registro:sì` lo spegne.
- [ ] `ECO-050` — Su un server con premium: `/monete work automatico:sì`; dopo il primo giro (5 minuti) compare un movimento «lavoro» nello storico e il saldo sale; `/monete work automatico:no` ferma. Senza premium risponde che serve il premium.
- [ ] `SIC-021` — `/owner system chiave-soccorso azione:crea` mostra il codice solo a te; riprovare dice che c'è già; `stato` mostra data e ultimo uso. Sul server: `python scripts/chiave_soccorso.py verifica`, codice giusto = «Codice giusto», sbagliato 5 volte = bloccata.
- [ ] `MUS-016` — `/admin-musica impostazioni solo-audio:sì`, poi `/music play query:<titolo di una canzone con video ufficiale>`: parte la versione audio se tra i risultati c'è; con un link non cambia nulla.
- [ ] `RUO-005` — `/admin-benvenuto immagine attiva:sì trasparente:sì larghezza:800 altezza:300`, poi fai entrare un account di prova: il PNG è 800x300 senza sfondo (su Discord scuro e chiaro si vede il fondo del canale). Con `larghezza:5000` Discord rifiuta il valore.
- [ ] `CFG-044` — `/admin-ticket-pannelli duplica da:Supporto nome:Supporto 2`: il nuovo pannello ha le stesse domande e opzioni (poi pubblica il bottone); `duplica da:Supporto risposta:<titolo> a:Supporto 2` copia la risposta pronta. Un nome già usato è rifiutato.
- [ ] `VOC-014` — `/admin-vocali opzioni scorta:sì`: compare una stanza vuota nella categoria dei vocali temporanei; entra con un account: la stanza diventa tua (nome, pannello) e ne compare un'altra; con `/admin-vocali cap` pieno non ne nascono. `scorta:no` non ne crea più (le vuote restano finché non entra qualcuno).
- [ ] `ECO-160` — `/admin-giochi sospensione azione:sospendi utente:@prova motivo:test durata:1h`; l'account di prova scrive `/monete work`: risposta privata con il motivo e il bottone; il bottone apre la finestra, la richiesta compare nel canale dei casi; `azione:accogli utente:@prova` toglie la sospensione e manda un messaggio privato. `/level rank` per la persona sospesa funziona.
- [ ] `UTL-024` — `/admin-messaggi-tag azioni nome:prova operazione:aggiungi tipo:dai ruolo ruolo:@Giochi`, poi `!prova` (o `/utility-server tag usa`): chi lo usa riceve il ruolo. Con un ruolo da amministratore l'aggiunta è rifiutata. `tipo:reazione emoji:👍` mette la reazione al messaggio col prefisso; con `/utility-server tag usa` non fa niente.
- [ ] `UTL-111` — `/admin-automazioni programma operazione:aggiungi tipo:togli ruolo ruolo:@Prova utente:@qualcuno tra:2m`: dopo 2 minuti il ruolo è tolto. `elenco` mostra i numeri, `togli numero:` ferma l'azione. La sesta dà errore.
- [ ] `ECO-051` — `/utility-server sondaggi crea question:Quale gioco? option1:A option2:B duration_hours:1 premio_monete:500 vincitori:1`: dopo la fine un messaggio «Premio del sondaggio» nomina chi ha vinto e il saldo sale di 500; con il modulo livelli spento il comando rifiuta.
- [ ] `D176 ticket` — Apri un ticket con un motivo scritto in italiano: sotto il benvenuto c'è «Traduci» (insieme al menu «Gestisci»); un altro utente con il client in inglese lo preme e riceve in privato il testo in inglese (nessuna menzione). Chiudi un ticket con `/ticket close motivo:...`: il messaggio di chiusura ha «Traduci»; con `admin-ticket log` acceso su «chiuso» anche il log ha il bottone. Un log senza motivo non ha il bottone. Dopo un riavvio del bot i bottoni vecchi rispondono ancora.
- [ ] `TKT-073` — `/admin-ticket archivio canale:#archivio-ticket` risponde «fatto»; senza il permesso di allegare file nel canale lo rifiuta. Chiudi un ticket: nel canale compare «Archivio del ticket #NNNN» con il file del transcript (nessuna menzione). `/admin-ticket archivio` senza parametri mostra il canale, con `togli:sì` lo toglie e il ticket dopo non copia più. Nel pannello, «Ticket > Trascrizioni» ha il link «Scarica»: il file si salva come `ticket-NNNN-transcript.html`.
- [ ] `TKT-088` — `/admin-ticket bloxlink` apre una finestra: incolla la chiave (campo vuoto = toglie). Risposta privata «salvata», mai la chiave. Prima della chiave `/admin-ticket setup category:... roblox:sì` dice di inserirla; dopo, apri un ticket con un account collegato su Bloxlink: sotto il benvenuto compare «Profilo Roblox» (e per chi non è collegato niente). Con una chiave sbagliata: al primo ticket l'integrazione si spegne e il log dei ticket (o il ticket) dice «Chiave Bloxlink rifiutata», una volta sola. Un utente senza «Gestisci server» è rifiutato.
- [ ] `ECO-093` — `/giochi-sala tamburo puntata:10` con due account: entrambi entrano nella sala; si preme a turno; chi trova la sfera rossa è fuori; l'ultimo prende il piatto (moneta) e lo storico lo mostra. Chi non preme entro 30 secondi esce.
- [ ] `ECO-080` — `/admin-economia limiti negozio_web:sì`, poi apri `<indirizzo del pannello>/n/<id del server>` da fuori Discord: l'elenco del negozio senza accesso; con `negozio_web:no` la pagina dà 404. Un oggetto con `<b>` nel nome si vede come testo.
- [ ] `SIC-016` — `/founder backup automatico ore:3 copie:2`; dopo 3 ore compare «auto …» in `/admin-backup lista`. Dopo una prova di danno (canale cancellato), il proprietario: `/admin-backup carica ultima_automatica:sì` mostra il menu con solo Ruoli e Canali; «Carica» ricrea ciò che manca. Un amministratore che non è il proprietario è rifiutato.

## Backup — BKP-004 cancella prima (D133, #121)

- [ ] BKP-004 — in un server di prova (sei il proprietario) con alcuni canali, ruoli e un ruolo di bot: `/admin-backup carica copia:N`. Il menu mostra due bottoni «Cancella prima i canali/ruoli già presenti: no». Accendili, premi «Carica»: compare il riepilogo con il numero di canali e ruoli e il bottone «Sì, cancella e poi carica» (con «No» non succede niente). Dopo il sì: il canale in cui lavori, @everyone, i ruoli del bot/booster e quelli pari o sopra il bot restano; il resto sparisce, poi la struttura viene caricata; il riepilogo nel canale dice quanti cancellati e quanti saltati. Con un server Community le regole e gli aggiornamenti restano e sono nei saltati. Nel registro del server c'è «carica … prima cancella». Da admin non proprietario i due bottoni non compaiono. Un secondo ripristino avviato subito dopo dice «c'è già un caricamento in corso».

## Backup — giro r3bkp (#121)

- [ ] BKP-022/023 — da un server con una copia: `/admin-backup raccolta proponi copia:1 nome:Prova`. Risultato atteso: «Proposta inviata»; `elenco` non la mostra. Come owner del bot apri `/proprietario/modelli`, controlla che non ci siano ID né membri, approva. Ora `/admin-backup raccolta elenco` la mostra; `vota` due volte dà «già votato» e il conteggio resta 1; la pagina pubblica `modelli` (senza accesso) la mostra senza la struttura. Rifiutala: sparisce dall'elenco e `usa` dice «non trovato».
- [ ] BKP-022 uso — in un server di prova cancella a mano un canale e un ruolo, poi `/admin-backup raccolta usa modello:N` come proprietario: «Solo ciò che manca (proprietario)» ricrea solo quelli, senza toccare gli altri né i permessi; come admin non proprietario il bottone risponde «lo conferma il proprietario». Con un ruolo «Amministratore» nel modello: senza il bottone «Confermo i ruoli con permessi pericolosi» il ruolo nasce senza; con il bottone acceso (solo proprietario) lo riceve.
- [ ] BKP-040 — nel pannello `/server/<id>/join` accendi «Chiedi di non usare VPN o proxy prima del consenso». Da una VPN (o Tor) apri la pagina di rientro, entra con Discord e premi «Autorizzo il rientro». Risultato atteso: pagina «Rete non ammessa», nessun link a Discord. Senza VPN lo stesso passaggio porta a Discord. Controlla che il servizio della verifica web non mostri avvisi allo staff e che nel database non ci sia l'IP.

## Giro r2log029 (D122, #119)

- [ ] `LOG-029 (testo cifrato)` — Con `LOG_TESTI_KEY` (o `TICKET_TRASCRIZIONI_KEY`) nel `.env` e i log dei messaggi accesi: un account di prova scrive, modifica e cancella qualche messaggio con un file allegato; poi un warn. `/mod-casi caso chat numero:<caso> archivio:sì` manda il file senza testo e un link al pannello; il link (account staff con «Modera i membri») apre la pagina con i messaggi nell'ordine giusto e per i file solo nome, tipo e peso; un account senza permessi vede «Archivio non trovato», come per un numero inesistente. Nel database `log_messaggi_testi.cifrato` non contiene il testo. Senza chiave nel `.env`: nessuna riga salvata e il link non compare. Dopo 7 giorni le righe sono tolte; la copia nel caso resta finché il caso esiste.
- [ ] `FUN-017 (controllo foto)` — Con un fornitore di moderazione nel `.env` (`AI_TIPI_…=moderazione_immagine`, vedi `config/ai_fornitori.env.example`): `/giochi-mondo auto foto` con una foto normale di un'auto passa e compare in `/giochi-mondo auto vedi`; con un'immagine per adulti (prova su un server di test) risponde che non va bene e chiede un'altra foto, e non si salva nulla. Una foto già salvata prima del controllo, se per adulti, sparisce alla prossima visualizzazione. Senza fornitore la foto passa come prima.

## Procedure guidate, cerca e preferenze GIF — giro r1guidata (D124)

- [ ] `UTL-121` — `/admin-giveaway guidato`: premio, durata (`2h`), vincitori, canale, requisiti; al riepilogo `Annulla` non crea niente, `Conferma` pubblica l'annuncio nel canale scelto con il bottone di partecipazione. Un altro utente che preme i bottoni riceve «di un'altra persona». Togli il ruolo admin all'account prima di confermare: la procedura si chiude senza creare niente. `/admin-bot setup guidato`: su un server nuovo il titolo è «Primo setup», su uno già configurato «Modifica del setup»; il riepilogo elenca solo i cambiamenti e `Conferma` li salva.
- [ ] `UTL-216` — Con almeno un fornitore con `AI_TIPI_<NOME>=...,ricerca` e la sua chiave: `/utility-web cerca domanda:<qualcosa di attuale> tipo:Video` risponde in privato con link tra `<>` e il riepilogo; senza fornitore dice che manca il servizio; con la privacy `senza_messaggi` o il filtro «ricerca» spento dice perché; la seconda ricerca entro 20 secondi aspetta.
- [ ] `FUN-138` — `/immagini gif preferenze tipo:Solo non anime aggiungi:Mario`, poi `/immagini gif reazione nome:ridi`: con Giphy attiva la GIF viene cercata con «Mario … -anime»; `/immagini gif preferenze azzera:sì` riporta tutto com'era. `/miei-dati`-esportazione include le preferenze.

- [ ] `MOD-SHADOW` (D127/D128, r3mod) — server di prova, il bot con «Gestire i ruoli» e «Gestire i canali» e il ruolo sopra quelli dei membri. (1) `/mod-sanzioni shadowban dai member:<B> reason:prova durata:10m` con B che ha 2 ruoli: B perde i ruoli, riceve «Shadowban», vede solo il canale «shadowban» e il vocale «Shadowban»; il log di moderazione elenca i ruoli tolti. (2) B scrive nel canale dedicato: nessun XP (`/livelli` invariato) e niente nelle statistiche. (3) Un secondo moderatore prova `dai` su B insieme al primo: una sola risposta «è già in shadowban». (4) `dai` su owner, su un utente sopra il bot, su un utente sopra di te: rifiutato. (5) B esce e rientra: riprende «Shadowban». (6) `/mod-sanzioni shadowban togli member:<B>`: B riprende i ruoli (non uno messo sopra il bot nel frattempo). (7) Riprova con durata `2m`, riavvia il bot prima della fine: alla scadenza i ruoli tornano. (8) `/mod-sanzioni shadowban canali testo:#x vocale:#y`: #x e #y sono visibili solo allo shadowbannato e agli admin. (9) Crea un canale nuovo mentre B è in shadowban: B non lo vede.
- [ ] `MOD-SHADOW-D136` (D136, controllo finale) — (1) un moderatore senza «Gestisci canali» lancia `/mod-sanzioni shadowban canali testo:#generale`: rifiutato, il canale non cambia. (2) Con il permesso, scegliendo un canale che @everyone vede compare il riepilogo con Conferma/Annulla: Annulla non cambia niente, Conferma lo nasconde a @everyone. Un canale già nascosto non chiede conferma. (3) Con un autoruolo che dà «vedi canale», B esce e rientra durante lo shadowban: non riceve l'autoruolo (né dal menu a tasti, che risponde «sei in shadowban», né dalla verifica) e vede solo i due canali dedicati. (4) `togli` con il bot senza «Gestire i ruoli»: errore e la scadenza a tempo resta attiva.
- [ ] `MOD-MUTE-SCALA` (D128, r3mod) — `/admin-sicurezza escalation set-step level:2 action:Mute (ruolo) duration_minutes:2`, `enable warn_manuali:sì`; dai due warn a mano a B: al secondo B riceve il ruolo «Muted», `/mod-casi caso attive` lo mostra, riavvia il bot; dopo 2 minuti il ruolo sparisce e il caso si chiude.

- [ ] `FUN-075` — Server A: `/admin-musica suono-condividi condividi:sì`. Server B (stesso bot, tu in un vocale): `/music suono-altri`: nel menu compare un suono di A; scegliendolo l'anteprima mostra nome e, solo se A è pubblico, il suo nome. «Ascolta in anteprima» ti manda il file (solo a te); «Invia» fa suonare nel tuo vocale (verifica che un bot musicale che non è in A riesca a suonare un suono di A: se dice «non riuscito» annotalo). Con `condividi:no` su A il suono sparisce dal menu e un menu già aperto risponde «non è più disponibile». Con `usa-esterni:no` su B il comando dice che il server non li usa. Dopo 12 suoni in un'ora: messaggio del tetto.
- [ ] `FUN-101` — Con `GIF_GIPHY_KEY` o `GIF_TENOR_KEY` nel `.env` (riavvio): `/immagini gif reazione nome:Salta` mostra una GIF con il credito «Powered by GIPHY» o «Via Tenor»; `/immagini gif reazione nome:Canta` usa otakugifs; senza chiavi `Salta` risponde solo con la frase. Prova anche `/immagini gif azione nome:Sposa utente:@prova`.
- [ ] `ECO-112` — `/giochi-sala bingo puntata:10` con due account; premendo «La mia cartella» arriva (solo a te) un'immagine con 3 righe da 5 numeri; i numeri usciti sono cerchiati in rosso e una riga completa ha il bordo evidenziato.
- [ ] `ECO-087` — `/giochi-mondo casa`: compare (solo a te) l'immagine della stanza 4x3 con i mobili posseduti e i gettoni sotto; `/giochi-mondo casa compra:Letto` aggiunge la tessera «Letto». Nel dubbio sul font: i nomi devono essere leggibili, senza quadrati.


- [ ] `CFG-040` — `/owner premium piano azione:limite livello:gratuito chiave:backup_copie valore:2`, poi `/admin-backup salva` tre volte su un server gratuito: la terza è rifiutata (e il messaggio dice 2). `azione:concedi livello:premium periodo:mensile server:<ID>` e `azione:limite livello:premium chiave:backup_copie valore:20`: ora la terza passa. `azione:mostra` elenca limiti e prezzi. Lo stesso per `pannelli_ticket` e `programmati_serie`.
- [ ] `CFG-041` — `/owner premium piano azione:prezzo livello:premium periodo:mensile valore:499`, poi `azione:sconto chiave:lancio valore:20 livello:premium`: `/premium info` (serve almeno una funzione premium in `livelli_funzione`) mostra il prezzo pieno barrato e quello scontato, e dice che il pagamento non si fa dal bot. `azione:sconto chiave:lancio` (senza valore) lo toglie.
- [ ] `AI-003` — `/admin-bot premium chiave azione:imposta ambito:server`: si apre una finestra, scrivi servizio `gemini` e una chiave finta; risposta privata «salvata». `elenco` mostra `gemini` (mai la chiave). Un utente senza «Gestisci server» è rifiutato. Il server ora ha il livello VIP (una funzione VIP si apre) solo se il servizio accetta la chiave: con una chiave finta la risposta è «non ha accettato la chiave» e il livello non cambia; con un servizio inventato risponde «servizio non riconosciuto». Se poi la chiave viene revocata dal fornitore, alla prima richiesta AI il VIP decade. `azione:togli` la toglie e il livello torna. Senza OAUTH_ENCRYPTION_KEY nel .env il bot risponde che non può custodire chiavi.
- [ ] `CFG-036` — Senza PATREON_* nel `.env` all'avvio il log dice «Patreon: chiavi non impostate» e nessuna porta si apre. Con le tre chiavi: `azione:patreon chiave:<ID livello Patreon> livello:ultra`, poi dal pannello (`/premium` → «Collega Patreon»; il tuo reverse proxy deve portare `/patreon/callback` alla porta `PATREON_PORT`) collega l'account Patreon e torna a `/premium?patreon=ok`; «Scollega» toglie il livello; collegando lo stesso Patreon a un secondo Discord il primo perde il livello; una donazione di prova (o «Send test» del webhook) cambia il livello; la disdetta lo toglie; lo stesso evento ripetuto non cambia nulla.
- [ ] `UTL-110` — `/admin-messaggi programmati crea ... message:"@everyone prova"` con un account senza «Menziona @everyone»: rifiutato. Con il permesso: programma 2 minuti, poi togli il permesso prima dell'invio: il messaggio parte con «@\u200beveryone» (nessuna notifica) e l'autore riceve un messaggio privato. Con il permesso: parte con la notifica e una riga compare nel canale dei log. Dopo 2 invii nello stesso giorno (tetto predefinito) il terzo parte senza menzione.

- [ ] `ECO-101` — `/admin-economia-negozio oggetto-azione item_id:N azione:Evoca una creatura specie:1` su un oggetto del negozio; compralo e usalo con `/monete usa`: nasce una creatura (forza 50-70, il pezzo sparisce). Con 5 creature l'uso è rifiutato e il pezzo resta. `/giochi sfide creature` le elenca. Con un secondo account che ha una creatura: `/giochi sfide scontro membro:@amico posta:30`: solo l'amico vede e usa il menu (tu puoi solo annullare con «Rifiuta»); vince una creatura (+1 forza), la posta passa dal perdente al vincitore, la sconfitta perde 10 forza; sotto 30 la creatura fugge. Se uno dei due non ha la posta lo scontro è annullato e nessuna moneta si muove. Due clic insieme sul menu: un solo scontro.
- [ ] `ECO-105` — `/giochi-sala combattimento puntata:20 vite:2 giri:4 oggetti:sì` con 3-4 account: la sala mostra le regole; solo chi ha creato preme Avvia; la puntata esce a tutti all'avvio. Bottoni dei turni: solo chi è di turno muove (gli altri ricevono un avviso privato), estranei non giocano; Pozione e Scudo funzionano una volta a testa (con `oggetti:no` i bottoni non ci sono). Chi non muove in 30 secondi esce. Vince l'ultimo in piedi (o chi ha più vite a fine giri; i pari dividono) e prende il piatto. Nella sala d'attesa «Annulla» è solo del creatore; a partita iniziata il bottone Annulla non c'è (eliminato il creatore, la partita va avanti e la puntata non torna). Premere un bottone subito dopo la mossa vincente dà «la partita è già finita» e il piatto va al vincitore, nessun rimborso. Se la sala non parte nessuno paga.


- [ ] `D137` — Riordino dei comandi (24/11/2026): dopo la sincronizzazione i vecchi nomi spariscono e i nuovi appaiono. Prova: `/play`, `/skip`, `/stop`, `/pause`, `/resume`, `/queue` (come `/music ...`); `/ban`, `/kick`, `/mute`, `/shadowban` visibili solo a chi ha il permesso; spegni `music play` con `/admin-bot politica` e controlla che `/play` risponda «comando spento»; `/help` senza testo (pannello) e con testo; `/monete balance immagine:sì`; `/music coda mostra`, `/music-playlist elenco`, `/giochi tela vedi`, `/giochi-sala roulette`, `/utility-server tag usa`, `/admin-sicurezza-verifica setup`, `/admin-bot-config history`, `/owner-radio stato` (solo nel server dell'owner). Un comando spento prima del riordino resta spento.

- [ ] `C-AUTONOMIA` — Blocco C (25/11/2026), da provare con il bot vero: (1) `sudo scripts/installa_servizio.sh`, poi `kill -9` del processo: dopo pochi secondi il bot è di nuovo online e `curl http://127.0.0.1:8424/salute` dà 200; (2) `systemctl stop postgresql` per 2 minuti: il bot resta su, l'owner riceve UN DM «servizi in difficoltà», `/salute` dà 503; riaccendi PostgreSQL: arriva UN DM «tutto a posto» e i giri riprendono; (3) ferma e riaccendi Lavalink (Docker): dopo 2 minuti giù arriva un DM, alla ripartenza `/play` funziona senza riavviare il bot; (4) avvia il bot con Lavalink spento: `avvia.sh` dà un AVVISO e il bot parte; (5) metti un token sbagliato a un bot Mod: un DM «token sbagliato», nessun riavvio continuo; (6) riavvia con un cog rotto (rinomina una funzione in un cog di prova): DM «avvio incompleto» e i comandi dei server NON spariscono.

- [ ] `CLIP-BOT` — Clip di iYokai Desktop, parte del bot (D159, #108). Servono: `CLIP_ARCHIVIO_CHANNEL_ID` di un canale PRIVATO nel server del bot (livello 3 di boost per i 100 MB), il pannello su https e un Desktop collegato (blocco CL1). (1) Senza `CLIP_ARCHIVIO_CHANNEL_ID`: il programma dice «clip spenta» e non carica. (2) Carica una clip mp4 (poi una webm): compare nel canale archivio con titolo, gioco e autore (nessun ping), e il programma mostra `/clip/<codice>`. Un file rinominato `.mp4` che non è un video è rifiutato; oltre 100 MB è rifiutato prima di leggere; l'11ª clip in 24 ore è rifiutata («limite»). (3) Nessun file resta in `/tmp` (`ls /tmp/iyokai-clip-*`). (4) Condividi in un server dove puoi scrivere: arriva l'INOLTRO della clip e sotto un messaggio con titolo, link e il bottone «Qualità troppo bassa»; verifica che Discord permetta davvero l'inoltro dal bot (altrimenti il bot ripubblica il file con il bottone nello stesso messaggio: prova anche questo togliendo il permesso di inoltro). In un canale dove NON puoi scrivere, o con `/admin-bot politica` che spegne `desktop`, la condivisione è rifiutata («permesso negato»). Non compare mai un link cdn.discordapp.com nel testo. (5) Premi «Qualità troppo bassa» con due account: ognuno vede in privato i consigli nella propria lingua, la seconda pressione dello stesso account dice «già segnalato»; il bottone funziona anche dopo il riavvio del bot. (6) Apri `/clip/<codice>` senza accesso: il video parte; aspetta oltre 24 ore (o un giorno dopo) e riaprila: parte lo stesso (link rinnovato). Incolla il link in Discord: anteprima con il video. Controlla negli strumenti del browser: CSP con `media-src` solo di cdn.discordapp.com e media.discordapp.net, nessuno script. (7) Dalla pagina, da autore: «Rimuovi la clip» toglie il messaggio d'archivio e le condivisioni; da altra persona il bottone non c'è e la richiesta dà 404. (8) `GET /api/desktop/clip/social`: YouTube, Instagram, TikTok e X «in attesa di approvazione», Twitch e Kick «non possibile». Risultato atteso: tutto come descritto.
- [ ] `D146` — Alias a prefisso (#167). Con un account con «Banna i membri» e uno senza: `!p ciao` (musica), `!q`, `!s`; `!b @prova spam giorni=1 dm=no` banna come `/ban` (caso e log uguali), senza il permesso risponde «non hai i permessi» e si cancella da solo; `!bal @amico`, `!rank`, `!help`. `/admin-bot alias aggiungi alias:x comando:fun joke` e `!x`; `togli alias:p` e `!p` tace, di nuovo `togli alias:p` e torna; `/admin-bot alias elenco` (pagine); nome di un tag del server rifiutato; `comando:owner eval` rifiutato. Spegni `mod-ban ban` con `/admin-bot politica comando` e `!b` risponde «comando spento». Metti un ruolo richiesto, un divieto per un canale o per un utente in Impostazioni → Integrazioni su `mod-ban` e prova `!b`. Un comando con finestra (es. un pannello con modal) risponde con il nome slash. Una risposta privata (es. `!reminders`) arriva in DM; con i DM chiusi avvisa nel canale. `/admin-bot alias prefisso simbolo:?` poi `?p` funziona e `!p` no; `spegni:sì` spegne anche i tag a testo. `/admin-bot setup guidato`: il secondo passo è il prefisso e si salva alla conferma. In un server con un altro bot che usa `!` controlla che non si pestino i piedi.
- [ ] `D146-PREFISSI` — Più prefissi (30/11/2026). (1) In un server senza prefisso scelto: `!p ciao` funziona; `/admin-bot alias prefisso` dice che vale solo `!`. (2) `/admin-bot alias prefisso simbolo://`: `//p ciao` e `!p ciao` fanno entrambi `/music play`; un comando personalizzato risponde sia a `!nome` sia a `//nome`. (3) `simbolo:/` rifiutato («/» da solo), `simbolo:abc`, `simbolo:@` e un testo di 6 simboli rifiutati. (4) `spegni:sì`: `//p` tace, `!p` funziona ancora. (5) `/admin-bot setup guidato`, passo del prefisso: il testo dice che `!` resta sempre; scegliendo `?` e confermando valgono `!` e `?`; «nessuno in più» toglie l'extra. (6) Con un altro bot che usa `!`, il server lo può solo affiancare: provare che non ci sia doppia risposta è compito dell'admin.

- [ ] `D145` — Percorsi nei testi (25/11/2026): con il client Discord in inglese, un messaggio che cita un comando (es. `/admin-bot-config reset`, poi leggi il testo di conferma che cita `rollback`) mostra la menzione cliccabile con il nome inglese; un clic apre il comando. Con il client in giapponese o russo il nome è quello della lingua. Subito dopo l'avvio, prima che il bot abbia letto gli ID, il testo mostra `` `/nome-tradotto` `` e non un segnaposto `{cmd:...}`. Nelle descrizioni delle opzioni (es. `monete usa`, campo `item_id`) il comando citato ha il nome della lingua.

- [ ] `APP-PONTE` — iYokai App a ponte (D154, 30/11/2026). Servono un server con il bot principale e un account con l'app installata sull'utente. (1) Nel server col bot: tasto destro su un messaggio di una persona che ne ha scritti 3 di fila, «Traduci»: la traduzione contiene tutti e 3. (2) `/canale riassumi messaggi:30`: riassunto privato; con `pubblica:sì` lo vedono tutti. `/canale traduci`, `/canale cerca testo:<parola>` (con link «Vai» giusti). (3) `/canale promemoria durata:2m testo:prova`: dopo 2 minuti il bot scrive nel canale e ti menziona (e menziona solo te). (4) Togli al bot «Leggere la cronologia» in quel canale: i comandi `/canale` dicono che qui non si può e «Traduci» traduce solo il messaggio. (5) Con un account che non vede il canale privato dove sei tu non succede nulla di diverso: `/canale riassumi` dice che non si può. (6) Metti quel canale tra quelli vietati (`/admin-bot-config` politica comandi): `/canale cerca` risponde col motivo. (7) Server senza il bot principale e DM con persone: `/canale ...` dice che qui non si può; «Traduci» non genera errori 403 nel log. (8) `/segnalibri elenco` con più di 10 segnalibri: Successiva e Precedente girano le pagine, solo per te, e dopo 14 minuti i bottoni si spengono. (9) Una risposta di `/canale riassumi pubblica:sì` più lunga di 6 messaggi: i primi 6 con l'app, il resto scritto dal bot.
- [ ] `DSK-DK0` — iYokai Desktop, basi sicure (D155, #108). (1) `python -m iyokai_desktop configura --servizio https://… --app-id …`, poi `collega`: il programma mostra un codice come `ABC-DEF`. (2) Nell'app (installata come utente) scrivi `/desktop collega codice:abc-def`: compare il nome del PC e i bottoni Conferma e Annulla; con Annulla il programma resta in attesa e poi dice «Il codice è scaduto» dopo 5 minuti; con Conferma il programma scrive «Collegato come…». Controlla che il codice sia nel Gestore credenziali di Windows (non in `codice.txt`) e che un `codice.txt` di una versione vecchia sparisca al primo avvio. (3) Arriva il messaggio privato «Nuovo dispositivo collegato»; con i DM chiusi non succede nulla di brutto. (4) `/desktop dispositivi`: elenco con «mai usato» poi «ultimo uso», e il menu scollega: il programma risponde «Codice non valido o revocato». (5) `/desktop staff` sul dispositivo: conferma, poi `python -m iyokai_desktop staff blocca …` funziona; senza l'ambito dice «non ha il permesso staff». (6) `python -m iyokai_desktop riepilogo` due volte di fila: la seconda non conta nel limite. (7) Un codice sbagliato 6 volte in un minuto: «Troppi tentativi». Risultato atteso: tutto come descritto.
- [ ] `DSK-DK1` — iYokai Desktop, la finestra (D157, #108), da provare **su Windows** (10 o 11). (1) Costruisci con `desktop\costruzione\costruisci.ps1` (o scarica l'esito del flusso `desktop-windows`): l'autotest dell'exe finisce con 0; installa con l'installatore senza chiedere amministratore. (2) Prima apertura: scrivi l'indirizzo del servizio, «Collega», nell'app `/desktop collega codice:…` e conferma: la finestra mostra le pagine. (3) Home: server e numero di non letti; chiudi con la X: resta l'icona nella barra con il numero. (4) Fai menzionare l'account (con `/desktop avvisi` acceso): arriva una notifica di Windows con i bottoni «Apri» (apre il messaggio nel client) e «Segna letto» (il numero scende). Con «Non disturbare» (menu dell'icona) la notifica non compare ma l'avviso è nell'elenco. (5) Stato: scrivi due righe e un bottone con https: l'anteprima si aggiorna; con testo di 1 carattere compare l'errore e «Applica» si spegne; «Applica ora» con Discord aperto cambia lo stato (serve l'ID applicazione nelle impostazioni); salva due profili e prova la rotazione (minimo 20 secondi). (6) Strumenti: traduci un testo; copia una risposta pronta. (7) Impostazioni: cambia lingua (la finestra e l'icona cambiano subito) e tema; accendi «Apri all'avvio di Windows», riavvia: parte nella barra senza finestra; spegnilo: la voce sparisce da `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`. (8) Tasti rapidi: Ctrl+Alt+T con del testo copiato mette la traduzione negli appunti; Ctrl+Alt+I apre la finestra; un tasto già preso da un altro programma dà il messaggio «non è disponibile»; un tasto senza Ctrl/Alt/Win è rifiutato. (9) Apri una seconda copia: si apre la prima, la seconda esce. (10) Dispositivi: scollega un altro PC e poi questo: la finestra torna al collegamento. (11) Disinstalla: la voce di avvio sparisce. Risultato atteso: tutto come descritto; senza firma SmartScreen avvisa al primo avvio dell'installatore.
- [ ] `DSK-STREAMER` — iYokai Desktop, pagina «Streamer» (D158, #108), da provare **su Windows** con QtWebView (`PySide6-Addons`) e con il pannello e l'hub accesi. (1) Apri «Streamer»: schede di Twitch con anteprima, titolo, categoria, spettatori e «in onda da…»; cambia su Kick: «Apri su Kick» c'è su ogni scheda; le sezioni iYokai, Popolari, Preferiti e Ricerca si cambiano senza errori; scegli una categoria. (2) Ricerca: due ricerche di fila: la seconda aspetta (compare «una ricerca ogni 2 secondi») e poi parte; con 2 caratteri il programma dice «da 3 a 50». (3) Stella su una scheda: il canale compare in Preferiti e nel pannello `/hub`; toglila; con 50 preferiti il programma lo dice. (4) «Guarda» su un canale Twitch: si apre la finestra del lettore con la pagina del pannello (la prima volta chiede l'accesso con Discord); partono video e chat; il video è almeno 400x300 e non c'è niente sopra; chiudi la finestra: il video si ferma. Prova anche un canale Kick (il lettore di Kick non è documentato: se non parte, «Apri su Kick» deve funzionare). (5) Senza `PySide6-Addons` (o con l'exe costruito senza QtWebView): «Guarda» apre la stessa pagina nel browser e la barra lo dice. (6) Scegli 4 canali con «In griglia» e premi «Griglia (4)»: 2x2, audio su uno solo; al settimo canale il programma dice «al massimo 6». (7) Aggiungi un preferito che sta per andare in diretta: arriva l'avviso `streamer` nel centro avvisi e la notifica di Windows con «Guarda» (apre il lettore) e «Apri su Twitch» (apre il sito); con «Non disturbare» solo l'elenco. (8) Costruisci l'exe (`costruisci.ps1`): l'autotest finisce con 0 e il lettore funziona anche dall'exe (se Nuitka non porta QtWebView, aggiungere `--include-qt-plugins=all` o il plugin QML a `costruisci.ps1`). Risultato atteso: tutto come descritto; nessun file:// né localhost nel lettore.
- [ ] `DSK-CLIP` — iYokai Desktop, pagina «Clip» (#108, blocco CL1; serve anche il blocco CL2 del bot con `CLIP_ARCHIVIO_CHANNEL_ID`), da provare **su Windows** con una build di ffmpeg inclusa (`ffmpeg\ffmpeg.exe`). (1) «Clip > Registrazione»: scegli 60 secondi, 60 fps, schermo; «Accendi la registrazione»: lo stato dice «attiva», nella cartella `iyokai-desktop\clip_buffer` compaiono file `seg_*.ts` e i più vecchi spariscono; con una scheda NVIDIA, AMD o Intel controlla in Gestione attività che usi l'encoder hardware, altrimenti x264 senza scatti nel gioco (un codificatore scelto che non parte: il registro `ffmpeg.log` lo dice). (2) Scegli l'audio del PC (es. «Stereo Mix» o un cavo virtuale) e il microfono: nella clip salvata, aprendola con un lettore che mostra le tracce (VLC), ci sono due tracce audio separate, PC e Microfono. Se ddagrab o la cattura della finestra (`gfxcapture`, serve ffmpeg recente) danno errore, scrivi la versione di ffmpeg: le opzioni sono in `clip.filtro_cattura`. (3) In un gioco a schermo intero e in finestra senza bordi premi `Ctrl+Alt+C`: il gioco non scatta né perde il fuoco, compare la notifica «Clip salvata», la clip sta in `Videos\iYokai Clip\<nome del processo del gioco>\` con gli ultimi 60 secondi e audio allineato al video; con Esplora risorse in primo piano la cartella è «Desktop». (4) Galleria: titolo, taglio (clip nuova di durata giusta, l'originale intatto), miniatura, «Elimina» a due clic, «Apri la cartella». (5) «Condividi» solo link: la clip va sotto i 100 MB (comprimila a bitrate basso: controlla che sia sotto 100 MB e che il suono sia uno solo, mescolato), il link `/clip/<codice>` si apre nel pannello con il video; «Copia il link» lo mette negli appunti. (6) «Condividi» in un server e canale: nel menu compaiono solo server dove c'è il bot e dove puoi scrivere; la clip arriva inoltrata (non come link CDN); con un canale dove non puoi scrivere il programma dice «Non hai il permesso» ma il link resta valido. (7) Una clip lunga che a 720p/30 supera 100 MB (es. 20 minuti importati nella cartella): il programma NON carica e mostra il limite con le tre alternative. (8) Con il bot senza `CLIP_ARCHIVIO_CHANNEL_ID` il programma dice che le clip non sono attive. (9) Costruisci l'exe con `costruisci.ps1` (con `costruzione\ffmpeg\ffmpeg.exe`): l'autotest finisce con 0 e `build\avvio_exe.dist\ffmpeg\ffmpeg.exe` c'è e parte da solo. (10) **Buffer lungo (CL3, D162)**: scegli 15 minuti e guarda la stima in GB, i MB al secondo e i GB all'ora accanto alla durata; con un disco quasi pieno (o scegliendo un disco con meno del doppio della stima) «Accendi» deve dire quanti GB servono e non partire. Cambia il disco del buffer (altro SSD): dentro compaiono solo `clip_buffer` e `clip_sessioni`. Lascia girare 20 minuti giocando: la cartella `clip_buffer` resta di circa 15 minuti di `seg_*.ts` (non cresce), il gioco non scatta e Gestione attività mostra la scrittura continua prevista. (11) **Due tasti**: con il buffer spento `F10` e `F11` funzionano normalmente (F11 mette il browser a schermo intero); accendi il buffer: `F10` salva la clip rapida con i secondi scelti (30, 60 o 120, indipendenti dal buffer) e `F11` non arriva più al browser; spegni il buffer e F11 torna al browser. Prova a mettere `F9` o `Maiusc+F10` come tasto: deve funzionare; una lettera sola no. Un tasto già preso da un altro programma dice «tasto occupato». (12) **Momenti salienti sopra un gioco**: in un gioco a schermo intero (e senza bordi) premi `F11` tre volte a distanza di un minuto: nessuna finestra si apre, il gioco non perde il fuoco, compare una notifica discreta «Momento segnato (segnalibri: N)»; in «Clip > Momenti salienti» c'è UNA sessione con tre segnalibri. Esci dal gioco (o metti la finestra normale), premi `F11`: l'editor si apre in primo piano. Con «Apri sempre l'editor» si apre anche sopra il gioco; con «Segna soltanto» mai. (13) **Editor**: aggiungi più parti, sposta inizio e fine, clic sulla linea del tempo e sulle miniature (il cursore si muove, l'anteprima cambia), «Salva le parti come clip separate», «Unisci le parti in una clip», «Salva tutto il buffer»: le clip entrano nella galleria con durata giusta (senza ricodifica al segmento da 2 secondi più vicino, con «Taglio preciso» esatto al decimo) e audio allineato con le due tracce; con un disco senza spazio per il file il programma lo dice e non scrive niente. (14) **Sessioni**: controlla che i file di `clip_sessioni` siano hard link (stesso spazio del buffer: `fsutil hardlink list`; su exFAT sono copie); «Elimina la sessione» a due clic la toglie dal disco; imposta «Cancella dopo 2 giorni» e cambia la data del PC di 3 giorni: all'apertura della pagina la sessione sparisce, e con un tetto basso spariscono le più vecchie. (15) **Condividi una clip dell'editor** in un canale come al passo (6): sotto 100 MB parte com'è, sopra si comprime. (16) Il browser e le altre app non devono perdere altri tasti: con il buffer acceso solo `F10` e `F11` sono presi. Risultato atteso: tutto come descritto; la registrazione non pesa sul gioco in modo visibile; nessun file del buffer resta dopo lo spegnimento.
- [ ] `DSK-COMANDI` — iYokai Desktop, pagine «Comandi» e «Wiki» (D160, #108), da provare **su Windows** con Discord (app, non browser) aperto e il bot in un server con ruoli e politica dei comandi diversi. (1) «Comandi»: scegli il server; l'elenco è diviso per famiglia e mostra solo ciò che puoi usare. Accendi «Mostra anche quelli che non posso usare»: compaiono in grigio con il motivo giusto (ruolo, permesso di Discord, modulo spento, premium). (2) Con un account senza permessi e con uno staff: l'elenco cambia come cambia ciò che Discord ti lascia usare davvero. (3) Dai al server una politica (comando spento, canale vietato, ruolo richiesto) e scrivi l'ID di un canale vietato: i comandi diventano grigi con «in questo canale non si può usare»; senza canale le regole sui canali non contano. (4) Nelle Integrazioni di Discord vieta un comando al tuo ruolo: dopo «Aggiorna» è in grigio («l'amministratore l'ha vietato»). (5) Alias del server: la scheda mostra il prefisso e l'alias (es. `!tira`). (6) Scheda: descrizione, opzioni con tipo e scelte; compila il modulo: il testo si costruisce, un valore sbagliato spegne Copia e dice quale opzione. «Copia» mette il testo negli appunti: incollalo in Discord. (7) «Incolla in Discord» è acceso di base (D182; vedi `DSK-INCOLLA`): premi «Incolla in Discord» con Discord aperto: la finestra di Discord viene in primo piano, il testo compare nella casella e **non viene inviato** (nessun Invio, lo premi tu). Con Discord chiuso o minimizzato in un'altra area: il programma lo dice e il testo resta negli appunti; con il browser aperto su Discord non incolla. Spegni l'interruttore in Impostazioni: il bottone si spegne. (8) Preferiti (stella) e Recenti si ricordano dopo il riavvio. (9) «Wiki»: si apre subito con la copia salvata e poi si aggiorna; stacca la rete: compare «Senza rete: ti mostro la copia salvata»; cambia lingua: stesse pagine nella lingua nuova. (10) «Apri nella wiki» / «Apri nel pannello» aprono la pagina del pannello nel browser. Risultato atteso: tutto come descritto; mai un messaggio inviato dal programma.
- [ ] `DSK-AGGIORNA` — iYokai Desktop, aggiornamento firmato, licenza e integrità (D163, #108), da provare **su Windows** con il pannello acceso e `RILASCI_CHIAVE_PUBBLICA` scritta. (1) Genera le chiavi con `firma_rilascio.py genera-chiavi`, metti la pubblica nel `.env` e in `chiave_rilasci.py`. (2) Costruisci e installa la versione 0.2.0 (`costruisci.ps1`, `integrita`, `rilascio`), copia l'uscita in `data/rilasci/`. (3) Costruisci la 0.3.0 e pubblicala con `--minima 0.2.0`: il programma 0.2.0 mostra la barra di avanzamento, scarica, controlla lo SHA, si chiude e si riapre alla 0.3.0 da solo; i file vecchi (dll, pyd) non restano. (4) Interrompi il download a metà (stacca la rete) e riprova: riprende dal punto giusto. (5) Pubblica la 0.4.0 con `--minima 0.4.0`: la 0.3.0 si aggiorna prima di funzionare (426). (6) Canale `prova` e aggiornamento automatico spento in Impostazioni: fanno quello che dicono. (7) Cambia un file installato a mano: il programma lo dice e il servizio risponde 403 `build_sconosciuta`. (8) `/owner desktop licenza stato|revoca|ripristina|limite|piano` e la sezione di `/proprietario`: dopo la revoca il dispositivo è spento (403) e va ricollegato; un quarto dispositivo viene rifiutato; un account in blacklist non entra. (9) L'installatore mostra la licenza del programma e le licenze di terzi. Risultato atteso: tutto come descritto; la chiave privata non compare mai nel repository né sul server.
- [ ] `AC-DRIVER` — Driver di iYokai AC (D165, #108), da provare **in una VM Windows 11 con test signing** (mai su un PC vero prima della firma e della verifica di sicurezza). Scarica l'artefatto `iyokai-ac-non-firmato` del flusso `ac-driver-windows`, firma `iyac.sys` con un certificato di prova creato nella VM (passi in `ac_driver/docs/FIRMA_DRIVER.md` §2), installa con `strumenti\installa.ps1 -Sorgente … -DesktopExe …`. (1) `sc qc iYokaiAcDrv` e `sc qc iYokaiAC` dicono `DEMAND_START`; dopo un riavvio `driverquery | findstr iyac` non trova niente. (2) Come SYSTEM (`psexec -s`): `iyac_servizio.exe prova <64 caratteri esadecimali minuscoli>` stampa un rapporto JSON con `pci` uguale a Gestione dispositivi, `segnali` con `test_signing_attivo`, `smbios_coerente: true`; alla fine il driver non è più caricato. (3) Da un amministratore NON SYSTEM l'apertura di `\\.\iYokaiAc` fallisce. (4) `sc start iYokaiAC`, poi `taskkill /f` sul suo processo: rifiutato; `sc stop iYokaiAC` funziona e il driver si scarica. (5) Lascia il servizio acceso senza richieste: dopo 15 minuti si ferma da solo. (6) Driver Verifier standard su `iyac.sys` e 20 sessioni: nessuna schermata blu. Risultato atteso: tutto come descritto; poi si passa al piano completo `ac_driver/docs/VERIFICA_SICUREZZA.md`.
- [ ] `HUB-STREAMER` — Hub degli streamer (D158, #108), pannello e bot. Servono TWITCH_CLIENT_ID/SECRET e KICK_CLIENT_ID/SECRET e un pannello su https. (1) Accedi al pannello: voce «Hub degli streamer»; `/hub` mostra le dirette di Twitch con anteprima, spettatori e i bottoni «Guarda qui» e «Apri su Twitch»; la scheda Kick uguale con «Apri su Kick». Filtra per categoria; pagina successiva. (2) «Guarda qui» su Twitch: il lettore ufficiale parte e la chat sta a destra (il `parent` è il dominio del pannello); controlla che la pubblicità non sia coperta. Da provare nella WebView2 di Windows (finestra Desktop) e nel browser. (3) «Guarda qui» su Kick: `player.kick.com` si apre nel riquadro; se Kick lo vieta resta il bottone «Apri su Kick» (da confermare con developers@kick.com). (4) `/hub/griglia`: aggiungi 4 canali (2x2), poi fino a 6; il settimo è rifiutato; l'audio è su uno solo e «Audio su questo» lo sposta. (5) Preferiti: aggiungi/togli; con Desktop collegato, quando un preferito va in diretta arriva l'avviso (tipo `streamer`, testo con il link) entro 90 s (Twitch) o 120 s (Kick), una volta sola. (6) Consenso: collega il canale Kick (nome o indirizzo; uno slug che non esiste è rifiutato); «Nascondimi» lo toglie dalla sezione «Con iYokai» anche se un server lo segue con un avviso live. (7) Ricerca: una ogni 2 secondi; con meno di 3 caratteri nessuna richiesta. (8) Controlla negli strumenti del browser che solo `/hub…` abbia `frame-src` nella CSP e che il resto del pannello non possa mettere riquadri. (9) Spegni le chiavi Kick: la scheda Kick dice che non risponde, senza errori nel log. Risultato atteso: tutto come descritto.

- [ ] `AU-ARCHIVIO` — Canale archivio clip creato dal bot (D161, #108). Nel `.env` lascia `CLIP_ARCHIVIO_CHANNEL_ID` a 0, il bot con «Gestire i canali» nel server `MAIN_GUILD_ID`. (1) Avvia: nel server compare `archivio-clip`, che gli altri non vedono; il bot sì. (2) Riavvia: non ne compare un secondo. (3) Cancella il canale e riavvia: ne crea uno nuovo. (4) Togli «Gestire i canali» e cancella il canale: all'avvio c'è un avviso nel log e il Desktop dice «clip spenta», il bot parte lo stesso. (5) Scrivi un ID tuo nel `.env`: vince quello. Risultato atteso: tutto come descritto.
- [ ] `AU-INSTALLA` — Installatore del server (D161, #108). Su un Debian 12 o Ubuntu 22.04/24.04 PULITO (x86_64 e, se puoi, arm64): `git clone` in `/opt/iyokai` e `sudo scripts/installa.sh`. (1) `--prova` prima: elenca i 9 passi e non cambia niente. (2) Lancio vero: chiede token, OWNER_ID, MAIN_GUILD_ID (il token non si vede mentre lo scrivi); alla fine il riepilogo dice cosa è fatto e cosa resta; nessuna password a video. (3) `ls -l /opt/iyokai/.env` è `-rw-------` dell'utente `iyokai`; `psql` col DATABASE_URL del `.env` si collega. (4) `systemctl status iyokai-bot` attivo, `docker ps` mostra Lavalink, `ffmpeg -version` risponde. (5) Rilancia lo script: non rifà niente, non cambia il `.env`; aggiungi una variabile nuova a `.env.example`, rilancia: compare in fondo al `.env` e nient'altro cambia. (6) Con `--senza-domande`: il riepilogo elenca token, OWNER_ID e MAIN_GUILD_ID da compilare e il servizio non parte. Risultato atteso: tutto come descritto.
- [ ] `AU-WINDOWS` — `avvia.ps1` (D161, #108), da provare su un Windows 11 pulito. (1) Senza Python 3.11: lo script si ferma e scrive il comando `winget install --id Python.Python.3.11 -e --accept-package-agreements --accept-source-agreements`. (2) Con `-Installa`: lo lancia, poi dice di riaprire PowerShell; dopo, `.\avvia.ps1` crea il `.env` da solo e elenca token, OWNER_ID e MAIN_GUILD_ID da compilare. (3) Stesso per PostgreSQL (se il database è locale e manca) e per Docker Desktop (solo avviso senza `-Installa`). (4) `logs\` e `data\` esistono. (5) Costruzione del Desktop su Windows senza `costruzione\ffmpeg\`: `costruisci.ps1` scarica ffmpeg e controlla lo SHA-256 (cambia una lettera dello SHA nello script: si ferma con errore e non usa il file); `build\avvio_exe.dist\ffmpeg\` contiene `ffmpeg.exe` e `LICENSE-ffmpeg.txt`. Risultato atteso: tutto come descritto.

- [ ] `AC-TORNEO` — iYokai AC, parte del bot (D164, #108). Serve un server con il bot e, per il punto 6, un endpoint di PROVA tuo in `.env` (`AC_PARTNER_PROVA_NOME`, `AC_PARTNER_PROVA_URL` https, `AC_PARTNER_PROVA_SEGRETO`; mai un partner vero per la prova). (1) `/admin-torneo crea` con partner `prova`; `/admin-torneo documento` per eula, contratti, privacy e regolamento; `/admin-torneo apri`; `/admin-torneo codice`. (2) Con un secondo account: `/torneo iscriviti` (o il codice dal programma, quando ci sarà) e `/torneo consenso`: si leggono documenti, cosa si raccoglie, **cosa NON si prende (DMA, BIOS flashati, cheat nel kernel)** e la scadenza; «Non accetto» non registra nulla; il consenso di base è del modulo `tornei` (elenca solo iscrizione, punteggi e screenshot) e il modulo `anticheat` non si accende (`ac_modulo_non_disponibile`) finché `AC_MODULO_DISPONIBILE` non è 1. (3) `/admin-torneo match crea` con due giocatori e `match inizia`: senza il consenso `tornei` di entrambi non parte e dice chi manca. (4) Con il consenso e il match in corso, un verdetto di prova (rotta `/api/ac/verdetto` con il token del dispositivo) si salva; dopo `match fine`, dopo `/torneo revoca` o dopo la scadenza viene rifiutato e nulla si salva. (5) Cambia un documento: il consenso vecchio non vale più. (6) Verdetto sospetto con «Accetto e invio»: all'endpoint di prova arriva un JSON con solo ID, torneo, match, esito, categorie e conteggio (nessun nome di programma) e la firma `X-iYokai-Firma` si verifica con il segreto; senza il consenso all'invio, o dopo la revoca, non arriva niente. (7) `/torneo dati` mostra tutto; `/torneo cancella` toglie verdetti e segnalazioni. (8) Codice sbagliato 6 volte: blocco temporaneo. (9) Registrazioni, con il token del dispositivo di due account del match: `POST /api/ac/registrazione/impronta` in partita salva l'impronta (senza consenso del modulo `registrazione` viene rifiutata); `POST /api/ac/registrazione/richiesta` da un moderatore con il motivo; dopo il caricamento un pezzo con impronta diversa, o la scadenza con pezzi mancanti, manda un messaggio privato all'organizzatore e nulla cambia sul giocatore. (10) **Tornei completi (D167)**: con `/admin-torneo spazio imposta` (o la pagina `/server/<id>/tornei`) inserisci un bucket di PROVA (R2, B2 o MinIO): endpoint con http, IP, porta o nome locale sono rifiutati; la prova di collegamento passa e dice se lo spazio vincola peso e impronta; segreto e chiave non compaiono mai (comando, pagina, log). (11) Con una richiesta aperta e il consenso `registrazione`, `POST /api/ac/registrazione/destinazione` dà URL `PUT` a 15 minuti; carica un pezzo con `curl` e le intestazioni date, poi `caricamento`: con un byte cambiato dopo la firma l'S3 rifiuta; con un file diverso ma firmato uguale il servizio dice `diverso`. `/admin-torneo match visione` dà link di lettura a tempo solo ai moderatori. (12) Senza spazio e con `AC_RIPIEGO_MB=1`: il ripiego accetta fino alla quota (poi `ac_quota_ripiego`). (13) `/admin-torneo spazio togli` con pezzi dentro è rifiutato; a fine finestra (`/admin-torneo impostazioni` giorni 1, torneo chiuso) il giro orario cancella gli oggetti e poi si toglie. (14) `GET /api/ac/match/<id>`: avversari giusti (con le squadre non i compagni), orario, microfono, fine finestra. (15) Classifica con nomi e `ETag` (304 con `If-None-Match`); `/diretta` manda un evento a ogni risultato; la quarta connessione della stessa persona è `429`. Il driver kernel non fa parte di questa prova.
- [ ] `DSK-TORNEI` — iYokai Desktop, modulo Tornei (D166, #108), da provare **su Windows** con il backend dei tornei acceso (ramo `feat/iyokai-ac`) e un torneo di prova con due iscritti. (1) Avvia il programma: nessun modulo è acceso, niente in basso. Riavvialo dopo averne acceso uno: torna tutto spento. (2) Pagina «Tornei» > «Accendi…» su Tornei: «Accetto» resta spento finché non scorri il documento fino in fondo; scegli 30 minuti: in basso compare «Modulo Tornei attivo — si spegne alle …» (anche nel tray, a finestra chiusa); compare l'elenco dei tuoi tornei. (3) Codice sbagliato o scaduto: «Il codice non è valido…»; codice giusto (o torneo dell'elenco): documenti del torneo e «Chi riceve i dati» da leggere tutti; «Accetto» dà il consenso al servizio (nel bot il consenso del torneo risulta valido, con la versione dei documenti); poi regolamento, match attivo e classifica. Spegni il modulo: nel bot il consenso risulta revocato. Allo scadere si spegne da solo e avvisa; per riaccenderlo i documenti si accettano di nuovo. (4) Accendi «Registrazione delle partite» (altro documento, altra durata, altro consenso): quando il match è attivo parte da sola, in basso «Registrazione in corso»; i pezzi (`tornei_registrazioni/<match>/pezzo_*.ts`, 720p30, ~4 Mbit/s, audio del gioco, microfono solo se lo spunti e l'hai scelto nelle clip) compaiono ogni 2 minuti e il servizio riceve l'impronta di ognuno. Audio e video restano allineati in una registrazione di almeno 30 minuti (battito di mani o suono ripetuto). (5) A fine match la registrazione si ferma e i pezzi restano: «Elimina» è spento (30 giorni, o una richiesta aperta) e non si carica niente da solo. (6) Il regolamento o un moderatore chiede la registrazione: compare «il servizio chiede la registrazione» con la scadenza; «Carica ora» (a modulo acceso) manda i pezzi all'indirizzo firmato; spegni il PC o stacca la rete a metà e riprova: riprende dal primo pezzo mancante; cambia un byte di un pezzo: «pezzo diverso dall'originale», non parte. Non caricare entro la scadenza: il bot lo segna e avvisa l'organizzatore. Con lo spazio S3 del server (o il ripiego) il pezzo arriva e il servizio controlla l'oggetto vero; senza nessuno dei due «Carica ora» dice che il server non ha dove caricare e i pezzi restano. (6b) La finestra dei pezzi segue la fine vera della revisione del torneo (non 30 giorni fissi); la regola del microfono del torneo: «vietato» lo spegne anche se spuntato, con «richiesto» o «facoltativo» si registra solo se lo spunti; la classifica mostra i nomi e si aggiorna da sola (stacca la rete: ripiega sul polling). (7) Riempi il disco o abbassa il tetto: la registrazione non parte e lo dice. (8) CS2: copia la configurazione dalla pagina nella cartella cfg, gioca una partita (l'avversario arriva dal servizio: il campo ID a mano compare solo se il servizio non lo dà): a «gameover» il punteggio arriva una volta sola (con l'altro giocatore uguale, il match si chiude); guardando un altro giocatore non parte. Altri giochi: punteggio e indirizzo della schermata caricata su Discord scritti dal capitano, poi l'avversario conferma o contesta (con motivo). (9) Anticheat: bottone «In arrivo», niente da installare, nessun processo nuovo. (10) Chiudi il programma con un modulo acceso: al riavvio è spento e i pezzi sono ancora sul disco. Risultato atteso: niente di nascosto; nessun file si carica senza richiesta del servizio; nessun credenziale del deposito nel programma.

- [ ] `TKT-CACCIA` — Ticket, log e vocali dopo la caccia ai bug (#170). (1) Bottone dei vocali: premi due volte di fila: un solo canale, la seconda volta il bot ti dà il link di quello che hai. Non entrare: dopo 3 minuti il canale sparisce, anche dopo un riavvio del bot. (2) Modalità automatica: togli al bot «Sposta membri»: il canale creato e rimasto vuoto si cancella. (3) `/vocali deny` su un ruolo che ha anche un moderatore dentro il vocale: gli altri escono, il moderatore resta. (4) `/ticket remove` sul bot: rifiutato. (5) Bottone «Elimina» di un ticket chiuso con uno staff che non è admin dei ticket: rifiutato; con un admin funziona. (6) Server in inglese: «Riapri» dal bottone toglie i bottoni dal messaggio. (7) Chiudi un ticket e vota: la risposta arriva subito, il log dopo; i motivi nel log sono nella lingua del server. (8) Un utente con due ticket lascia il server: si chiudono entrambi. (9) Un utente in blacklist preme i bottoni di consenso dei tornei, delle pagine dell'app e della qualità delle clip: il bot non risponde. Risultato atteso: tutto come descritto.
- [ ] `MUS-CACCIA` — Musica dopo la caccia ai bug (#171), con Lavalink 4.2+ e i 5 bot musicali. (1) Canale richieste con modalità DJ accesa: chi non è DJ preme pausa, stop, mescola, ripeti e riceve «solo i DJ»; il bottone «Salta» di chi non ha messo il brano registra un voto, non salta subito. (2) Con la modalità DJ accesa `/music nonstop on` e `off` sono rifiutati a chi non è DJ. (3) `/music mondo radio`: cerca una stazione, sceglila: suona davvero (http e https); una stazione con porta strana non parte. Prima sul server Lavalink segui «Rete isolata di Lavalink» in `docs/music-lavalink.md` e verifica che dal contenitore `curl http://169.254.169.254/` fallisca. (4) Importa un file di playlist con un brano `http` il cui `identifier` punta a un host fuori elenco: il brano è scartato. (5) Durante «indovina la canzone» `/music testo`, `/music-playlist salva`, `server-salva` e il cuore del canale richieste non mostrano né salvano il brano. (6) Sposta a mano un bot musicale nel canale dove ce n'è già un altro: il bot spostato esce; `/music play` da un altro canale non finisce nella coda del primo. (7) `/music coda subito` e `/music previous` mentre un amico toglie un brano: nessun errore, parte il brano giusto. (8) Ricarica il cog musica da `/owner`: nei log un solo giro «controlla nodi» e nessun nodo che si ricollega due volte. (9) Server in inglese: `/music nowplaying`, `/music queue` e il file della coda sono in inglese. (10) Con `MUSIC_QUEUE_MAX=10`: l'undicesimo brano è rifiutato con «coda piena», una playlist lunga entra solo fino al tetto. (11) `/music join` e `/music play` lanciati insieme: il bot entra una volta sola. Risultato atteso: tutto come descritto.
- [ ] `MUS-PLAUS` — Musica, plausibili di #175, con Lavalink 4.2+ e i bot musicali. (1) Riavvia il Lavalink mentre un bot musicale suona in vocale: il bot esce dal canale da solo (non resta muto), lo slot si libera e un nuovo `/music play` funziona. (2) Server con «solo siti conosciuti» acceso: una playlist salvata che contiene un link di un sito fuori elenco, caricata con `/music-playlist carica`, scarta quel brano; stessa cosa per `/music coda ripristina` e per la playlist di riserva del server. (3) Due utenti lanciano `/music brano karaoke` nello stesso istante: parte un solo messaggio, l'altro riceve «già attivo»; ricarica il cog durante l'invio: il compito si ferma. (4) Radio condivisa con una playlist lunga (50+ brani): `/music nonstop main start` fa partire subito il brano giusto, al punto giusto, e il resto entra in coda dopo. Risultato atteso: tutto come descritto.
- [ ] `MOD-LINGUA` — Esiti dell'anti-nuke e riepilogo del blocco nella lingua del server (#168). In un server con lingua en-US: (1) `/blocco` e `/panico`: il riepilogo è tutto in inglese (anche ruoli, canale avviso, ingressi; con canali scelti «Entries: unchanged» o equivalente). (2) Dai un permesso pericoloso a un ruolo con un account non fidato: l'avviso allo staff ha dettaglio ed esito in inglese. Risultato atteso: nessuna frase italiana.
- [ ] `BKP-CACCIA` — Backup e ripristino dopo la caccia ai bug (#173). Servono un server principale, il suo backup collegato, 2 account di prova e `OAUTH_ENCRYPTION_KEY`. (1) Un membro che ha detto «Sì, avvisami» viene bannato dal principale; poi lanci `/admin-backup ripristino utenti`: non riceve né DM né invito; se aveva già un link, la pagina lo rifiuta. Sbannalo: torna a poter ricevere il link. Dopo la sua richiesta di cancellazione dei dati il ban resta. (2) Un admin che non è il proprietario del backup lancia `ripristino utenti` e `ripristino modo`: rifiutato (livello «solo il proprietario carica»); alzando il livello funziona. (3) `/admin-backup chat carica` di una chat salvata: nel canale arriva il riepilogo («Messaggi ricaricati: N»), non l'errore. (4) Riavvia il bot mentre la copia iniziale è in corso: alla ripartenza il lavoro riprende, `/admin-backup stato` non resta «già in coda» per ore. (5) Modo «invito classico» lanciato da dentro un thread: gli inviti partono e il riepilogo compare. (6) Ruota la chiave (`OAUTH_ENCRYPTION_KEY=nuova,vecchia`) e riavvia: un link mandato prima funziona ancora. (7) Server in inglese: le pagine della callback, il DM all'owner a fine copia e `/admin-backup stato` sono in inglese. (8) Fai una chat salvata con i messaggi di un amico; l'amico chiede la cancellazione dei dati (`/privacy`): ricaricando la chat i suoi messaggi sono «[cancellato]», senza avatar. (9) La pagina privacy del pannello elenca le copie salvate con «90 giorni». Risultato atteso: tutto come descritto.
- [ ] `ECO-CACCIA` — Economia, livelli e giochi dopo la caccia ai bug (#174). (1) Offerta lampo 50% su un oggetto da 1000 senza limite d'usi: compra e rivendi con `/monete vendi`: ricevi solo la percentuale del giorno su 500, mai su 1000; regala il pezzo a un amico e fallo rivendere: stessa cifra. (2) `/admin-economia azzera` con un utente che ha monete in banca, un deposito vincolato, una partita aperta e un'offerta sul mercato: tutto a zero, la partita non paga più; chi esce dal server con «cancella all'uscita» perde anche la banca. (3) Evento di monete con tetto non multiplo (300 a messaggio, tetto 1000): l'ultimo messaggio prende 100 e l'evento si chiude da solo. (4) Un tris o forza 4 con puntata che dura più di 15 minuti non viene rimborsato a metà: alla fine vince/perde davvero. (5) Riffa di 20 minuti: il vincitore è annunciato nel messaggio della riffa. (6) Server in inglese: puntata fuori limiti, esiti di monetina, dadi, roulette, carta, scala e sasso-carta-forbici, blackjack, alto-basso, torre, tris e forza 4 sono in inglese; in blackjack «Raddoppia» e «Arrenditi» si spengono alla terza carta. Risultato atteso: tutto come descritto.
- [ ] `WEB-CACCIA` — Pannello e API del Desktop dopo la caccia ai bug (#177). (1) Con un dispositivo Desktop collegato, riavvia il bot: durante l'avvio il programma riceve 503 `bot_non_pronto` e NON si scollega; a bot pronto torna a funzionare con lo stesso token. Una persona solo nel server di un bot con marchio resta collegata. Chi esce davvero da tutti i server perde il token. (2) Da una rete lenta (o con un proxy che spezza i pacchetti) «Traduci» e le azioni dello staff del Desktop non danno `corpo_non_valido`. (3) Nel pannello `/ruoli-collegati` «Collega Twitch» e `/premium` «Collega Patreon» aprono davvero Twitch e Patreon (nessun blocco `form-action` nella console del browser; provare Chrome e Safari). (4) `/api/ac/classifica/99999999999999999999` e `DELETE /api/desktop/dispositivi/99999999999999999999` rispondono 400 o 404 JSON, mai 500. (5) L'archivio del caso (`/server/<id>/moderazione/archivio/<caso>`) con il sito in inglese, giapponese e tedesco è tradotto e `lang` è giusto. (6) L'anteprima dell'embed ha la barra del colore scelto; il video di una clip non supera il 70% dell'altezza; nella console nessun errore CSP sugli stili. (7) `/scarica/…` e `/api/desktop/versione` hanno `Cache-Control: public, max-age=…`, le altre pagine `no-store`. (8) Un admin messo in blacklist dal proprietario non vede più il server nel pannello e non può salvare niente; l'owner del bot resta libero. Risultato atteso: tutto come descritto.
- [ ] `WEB-PLAUS` — Plausibili della caccia al pannello (#175). (1) Con più di 500 codici di accoppiamento aperti da molti indirizzi, un programma Desktop nuovo ottiene comunque il suo codice (parte il più vecchio). (2) In un server con più di 250 canali o ruoli, scegli un canale del log inviti o del registro vocali oltre la 250ª voce: dopo aver salvato e riaperto la pagina la scelta c'è ancora. (3) Dal sito cambia lore, limiti, parole vietate, canali spenti dell'AI e il benvenuto: in `/server/<id>/storico` compare una riga per ogni modifica con il tuo nome. Risultato atteso: tutto come descritto.
- [ ] `UTI-CACCIA` — Utilità e NSFW dopo la caccia ai bug (#176). (1) Giveaway con ruolo premio: chi ha il ruolo admin del bot ma non «Gestisci ruoli» prova un ruolo sopra il suo o con «Bannare i membri»: rifiutato; dopo la creazione dai al ruolo un permesso pericoloso e lascia finire il giveaway: il vincitore non lo riceve e il log dice «falliti». (2) Compleanno di oggi: ricevi gli auguri, cambia la data e rimettila a oggi: niente secondi auguri. (3) Promemoria con DM chiusi impostato in un canale dove non puoi scrivere: nel canale solo la menzione e l'avviso, senza il testo; dove puoi scrivere arriva il testo (i link pericolosi sono bloccati). Con `ripeti` e DM chiusi: un solo avviso che dice che la serie è ferma, poi più niente. (4) Promemoria ripetuto: riavvia il bot mentre scatta; ogni giro arriva una volta sola (un solo promemoria in `/utility reminder list`); stessa prova con un messaggio programmato ripetuto. (5) Un tag con `{dati:set|chiave|x}` creato da un membro non staff non può leggere, riscrivere né cancellare una chiave creata dallo staff. (6) Un tag di un membro non staff con `{sostituisci:<#ID>|#|@}` non menziona la persona dell'ID. (7) Server in inglese: `/admin-bacheca stato`, le opzioni del giveaway, `/admin-nsfw ricerca` (accendi, lista tag vuota) e le durate dei promemoria sono in inglese. (8) Due admin premono «Riestrai giveaway» insieme: un solo annuncio. Un iscritto esce dal server prima della fine: non vince. (9) Con `/admin-messaggi` dato a un ruolo basso: embed pubblica, messaggio programmato e sticky in un canale dove quel ruolo non può scrivere sono rifiutati. (10) Nome visibile `{invitante}` entrando in un server col benvenuto che usa `{invitante}`: il nome resta scritto così. Risultato atteso: tutto come descritto.
- [ ] `DSK-CACCIA` — iYokai Desktop dopo la caccia ai bug (#178), **su Windows** con il pannello e il bot accesi, un torneo di prova con due tornei e un S3 di prova. (1) Tornei: accendi il modulo, scegli il torneo A, accetta, accendi la registrazione (e il microfono); passa al torneo B e accetta solo i documenti del torneo: la registrazione risulta spenta, il microfono non scelto, nessuna registrazione parte sul match di B finché non la riaccendi per B; nel pannello il consenso di A (tornei e registrazione) risulta revocato. (2) Spegni il modulo Tornei durante una registrazione: la finestra non si blocca; ffmpeg si ferma, le impronte arrivano al servizio; con il bot spento (503) o senza rete la revoca resta in coda e parte da sola al ritorno del servizio. (3) Chiudi il programma con un modulo acceso: le revoche partono entro 5 secondi; con la rete staccata il programma si chiude lo stesso e al riavvio la revoca parte. (4) Cambia una impostazione mentre arrivano avvisi: lingua, canale, tasti e indirizzo restano; se `impostazioni.json` è rotto a mano, il programma parte con i valori predefiniti e il file vecchio resta come `impostazioni.json.rotto`. (5) Aggiornamenti: passa da canale «prova» (versione più nuova) a «stabile»: nessun «firma non valida»; un manifesto vecchio sullo stesso canale resta rifiutato; con l'installatore scaricato premi «Più tardi»: dopo il controllo delle 6 ore (o «Controlla ora») la barra torna a «pronto» senza riscaricare. (6) Rete: stacca la rete a metà di un controllo aggiornamenti: la barra dice «il servizio non risponde», non un errore generico; con il bot non pronto compare il testo «si sta avviando» nella tua lingua (prova anche in giapponese). (7) Avvisi: blocca l'account o revoca la licenza dal bot: il programma smette di chiedere avvisi e lo dice; con una versione sotto la minima (426) idem. (8) Impostazioni: cambia l'indirizzo del servizio e salva: il programma dice di ricollegarsi e il codice vecchio non parte più verso il nuovo indirizzo (guarda il registro del servizio nuovo: nessuna richiesta con il Bearer). (9) Dispositivi: con la rete giù all'apertura della pagina premi «Scollega questo PC»: il programma dice che il servizio non risponde e NON toglie il codice; a rete tornata il dispositivo sparisce dall'elenco del pannello e il codice dal PC. (10) Lettore (QtWebView): apri «Guarda» su un canale; nel video o nella chat clicca un link che esce dal pannello: si apre nel browser di sistema e il lettore resta sul pannello; i video di Twitch e Kick continuano a partire. Risultato atteso: tutto come descritto.

- [ ] `TKT-PLAUS` — Ticket, log e vocali, plausibili di #175. (1) Vocale temporaneo: il proprietario, dal client Discord, non vede «Sposta membri» e «Silenzia membri» nei permessi del suo canale e non riesce a scollegare un moderatore; `/vocali kick` su un moderatore resta rifiutato; `/vocali transfer` dà al nuovo proprietario solo «Gestisci canale». (2) `/admin-log esporta` su un server con molti eventi: il bot resta reattivo, arrivano al massimo 10 file e, se ce ne sono di più, un avviso «Mi sono fermato a 10 file». Se il lavoro supera i 14 minuti i file arrivano in DM; con i DM chiusi compare un avviso nel canale (senza file). (3) `/admin-ticket chiudi-tutti` con 25 ticket lunghi: se passano 14 minuti gli avvisi e l'esito vanno nel canale con la citazione di chi ha lanciato il comando.
- [ ] `BKP-PLAUS` — Backup e ripristino, voci plausibili (#175). Servono un principale con il suo backup collegato (specchio acceso) e 2 account di prova. (1) Scrivi un messaggio nel principale: compare nel backup. Modificalo: la copia prende il testo nuovo. Cancellalo: sparisce anche dal backup; cancella 3 messaggi insieme (o con `/purge`): spariscono tutte le copie. (2) Con almeno 12 utenti nello snapshot, togli il ruolo verificato a quasi tutti (o simula un nuke): al giro successivo la lista salvata non viene sostituita (riga di avviso nel log); un calo normale (poche uscite) invece sì. (3) `/admin-backup promuovi` nel server di backup mentre iYokai è ancora nel principale: compare il messaggio «non risulta perso» con i bottoni; «No» non cambia niente, «Sì» promuove. Con il principale davvero perso (iYokai fuori) promuove subito. (4) Un utente con token valido esce da solo dal principale: `/restore-utenti` non lo aggiunge e il riepilogo dice «usciti da soli: 1». Se rientra nel principale, al ripristino successivo viene aggiunto. (5) Due ripristini insieme sulla stessa origine verso due destinazioni: il secondo risponde «ripristino in corso».
- [ ] `ECO-PLAUS` — Plausibili dell'economia (#175). (1) Con tetto al saldo 1000: `/monete conto deposito importo:1500` risponde che il tetto è 1000 e non tocca la banca. (2) Banca 950, deposito 900, scade dopo 7 giorni (o si anticipa `scade_at`): al ritiro l'interesse è solo 50, non 90. (3) Senza tetto (0) il 10% resta intero. (4) Compra in offerta al 50% un oggetto regalabile, mettilo sul mercato e fallo comprare a un altro account: `/monete vendi` del compratore paga sul prezzo dell offerta, non sul prezzo pieno; lo stesso se ritiri l annuncio.
- [ ] `UTI-PLAUS` — Resti plausibili di #175. (1) Messaggio programmato ripetuto con `/admin-messaggi`: chi l'ha creato esce dal server (o viene espulso) prima del giro: niente messaggio e la serie non riparte (`/admin-messaggi` elenco senza il ripetuto). (2) Messaggio programmato con un ruolo da avvisare: togli a chi l'ha creato «Menziona tutti» prima dell'invio: il testo parte senza il ruolo che suona e il ping breve non arriva; con il permesso ancora presente arrivano tutti e due. (3) Un oggetto del negozio in offerta, regalabile, comprato a metà prezzo: donalo al fondo con `/economia` e fallo dare a un membro dallo staff: venduto, rende come il pezzo originale (non il prezzo pieno). Risultato atteso: tutto come descritto.

## B1 — correzioni prima del rilascio (07/12/2026)
- [ ] **Vocali (VOC-017):** con un divieto «rename» sul ruolo del proprietario, il canale nuovo non mostra «Rinomina» dal client; `/vocali rename` risponde con il rifiuto.
- [ ] **Pannello, pagina AI:** in un server con più di 200 canali di testo, un canale spento oltre il 200° compare già spuntato e salvando non si perde.
- [ ] **Immagini (#165):** la stessa immagine mandata due volte arriva due volte come copia rifatta.
- [ ] **Lavalink:** si avvia con youtube-plugin 1.18.2 e riproduce un brano YouTube.
- [ ] `DSK-DISPOSITIVI` — Tetto dei dispositivi (D179, #181), **su Windows** con il bot acceso e un account di prova. (1) Collega due PC con il codice breve: entrambi entrano. (2) Un terzo PC: scrivi il codice nell'app e conferma: la risposta elenca i due PC e dice come toglierne uno (`/desktop dispositivi` o la pagina Dispositivi di un PC collegato); il programma del terzo PC mostra lo stesso avviso e continua ad aspettare. (3) Togli un PC dall'elenco, riscrivi lo stesso codice entro i 5 minuti: il terzo si collega. (4) Con il collegamento a mano (`/desktop collega` senza codice) al terzo PC: stesso messaggio. (5) `/owner desktop licenza stato`: «2 dispositivi» di base. Risultato atteso: mai più di 2 PC Windows; i telefoni Android (quando ci saranno) contano a parte.
- [ ] `DSK-INCOLLA` — «Incolla in Discord» acceso di base (D182, #181), **su Windows** con l'app Discord (non il browser) aperta. (1) Programma appena installato (o senza `impostazioni.json`): in Impostazioni «Incolla in Discord» è già spuntato. (2) Pagina Comandi: scegli `/giochi dado`, compila le opzioni, premi «Incolla in Discord»: Discord viene in primo piano, il testo compare nella casella **con il comando riconosciuto da Discord** (il nome del comando diventa una pillola e le opzioni sono campi), e **non viene inviato**: l'Invio lo premi tu. (3) Prova un comando con più opzioni, una scelta e un numero: restano riconosciute. (4) Spegni l'interruttore: il bottone si spegne e non incolla più; riaccendi: torna a funzionare. (5) Chi aveva già salvato l'interruttore spento lo trova ancora spento. Risultato atteso: mai un messaggio inviato dal programma; se Discord non riconosce il comando incollato (resta testo semplice) scrivilo nelle note: serve un altro modo di preparare il comando.
- [ ] `DSK-CLIP-GRANDI` — Clip oltre i 100 MB su una piattaforma (D181, #181), **da provare solo quando l'owner ha acceso una piattaforma** (app registrata e approvata, `APPROVATE` in `core/clip_connettori.py`, token dell'account del bot salvato con `ID 0` o account collegato dalla persona). Finché è spenta: (1) una clip sopra i 100 MB non mostra il bottone «Carica l'originale sulla piattaforma»; oltre il limite il programma spiega e non carica nulla. Con YouTube o X accesi e un account collegato: (2) scegli una clip sopra i 100 MB nella pagina Clip: compare l'elenco «YouTube (il tuo account)» / «(account di iYokai)»; premi il bottone: barra di avanzamento, poi il link sotto e negli appunti; il video è sulla piattaforma (di base privato su YouTube) e **l'originale non compresso è ancora nella cartella delle clip**. (3) Premi «Incolla in Discord» dopo aver copiato il link: nessun Invio. (4) Senza account collegato: «Su quella piattaforma non c'è nessun account collegato». (5) Un file fermo a metà (stacca la rete): errore chiaro, nessun file temporaneo `iyokai-clip-*` resta nella cartella temporanea del bot. Risultato atteso: mai il token dell'account Discord, mai un video nell'archivio del bot per le clip grandi.

## L1 — lingue, parte 1 (#180, D176, D177)
- [ ] `LIN-MOTIVI` — Server inglese: `/mod-sanzioni warn` senza motivo salva «No reason given»; server italiano salva «Nessun motivo indicato». Un'azione fatta dal menu di Discord (kick senza motivo) con i casi esterni accesi salva il testo nella lingua del server (italiano o inglese). `/admin-ticket chiudi-tutti` senza motivo e `/admin-blocco` senza motivo scrivono nella lingua del server. Sotto lo storico (`/mod-casi storico`), la scheda del caso e l'appello allo staff c'è il bottone «Traduci»: da un client in un'altra lingua dà la traduzione solo a te (effimera); i motivi predefiniti si traducono senza AI.
- [ ] `LIN-FONT` — Immagini con font Noto (#180, D177). Con un nome giapponese (山田太郎), coreano (홍길동), cinese (李明) e cirillico (Иван) guarda: `/livelli rank`, il profilo, il benvenuto con immagine, `/monete balance immagine`, un meme con testo giapponese e un grafico delle statistiche con titolo giapponese. Nessun quadrato né lettera sparita; i nomi latini restano con il font di sempre.
- [ ] `LIN-NOMI` — Nomi di gioco e moduli (#180, D177). Con il client in giapponese o inglese: `/fattoria` mostra le colture (fiore, grano, zucca) tradotte e `/casa` i mobili tradotti; i dati restano le chiavi. Nel pannello web la lista dei moduli di un server in inglese ha nomi e descrizioni in inglese (e in tedesco, francese, ecc. con la lingua del server cambiata).

## BAN1 — ban a vita e secondi account (D183-D185, #182, 07/12/2026)
- [ ] **IP e impronta (voce 2):** con `VERIFY_IP_ENCRYPTION_KEY` messa, verificati dalla pagina web con un account di prova; `/owner system segnali-account` sull'account mostra IP e impronta; un admin di server non vede niente. Nel Desktop, dopo il collegamento, compare anche una riga con fonte `desktop`.
- [ ] **Secondi account (voce 3):** con un account di prova bannato dalla rete e segnali salvati, un secondo account con lo stesso dispositivo che si verifica dal sito riceve il DM (prima del ban), viene bannato e il log della verifica mostra l'avviso col ban collegato; con la sola IP uguale va in quarantena e lo staff vede l'avviso. Lo stesso all'ingresso nel server.
- [ ] **Nome di caso (voce 4):** con un account di prova che ha messaggi in un'istantanea dei log e in una chat salvata, `/utility privacy cancella` e approvazione dell'owner: nell'istantanea e nella chat salvata l'autore diventa `caso_xxxxxx` (o `ban_N.xxxxxx` se bannato dalla rete), senza nome né menzione; `/owner system codice-caso` dà l'ID. Limite di Discord: i messaggi già mandati nello specchio dei backup con webhook tengono il nome dell'autore (non si può cambiare).
- [ ] **Avvisi e ban della rete (voce 5):** un secondo account (e un verdetto sospetto dell'AC) lascia una nota del bot nello storico del membro (`/mod-casi caso esporta`). `/owner system ban-rete` chiede conferma; dopo «Conferma il ban» la persona è segnata a vita e i server con «ricevi» acceso ricevono l'annuncio; rilanciandolo non si riannuncia.
## L2 — lingue, parte 2 (#180, D175, D178)
- [ ] `LIN-DUNGEON` — Storie del dungeon in tutte le lingue (D175). Con l'AI spenta (o senza libreria per il tema) e il server in inglese: `/admin-ai dungeon avvia` apre la lobby in inglese (titolo «Dungeon: The Door in the Shadow», classi «Warrior (strength)»…, bottoni delle classi in inglese) e le stanze escono in inglese; cambia la lingua del server in giapponese e avvia un altro dungeon: tutto in giapponese. Chi preme una classe vede «Sei nel gruppo come…» nella sua lingua personale. Un server in italiano vede la storia di sempre.
- [ ] `LIN-AI` — Istruzioni dell'AI in inglese (D178). Con l'AI accesa e un server in giapponese: `/ai riassumi`, `/ai scrivi` e il riepilogo a orario rispondono in giapponese; un dungeon con l'AI scrive la storia in giapponese e un server in italiano non la riceve. `/admin-ai` e i comandi dell'owner restano in italiano.
- [ ] `LIN-BARZELLETTE` — `/fun joke` e `/fun fact` in un server italiano: italiano; in un server inglese o tedesco: inglese; la barzelletta «papà» in inglese è una barzelletta inglese vera, non tradotta.

## AN1 — app Android (#183, D193, D180, D179)
- [ ] `AND-COLLEGA` — Collegamento del telefono, **su un telefono Android vero** (Android 8 o più nuovo) con l'APK firmato e un account di prova. (1) Apri l'app, tocca «Collega questo telefono»: compare un codice `ABC-DEF` con il conto alla rovescia di 5 minuti. (2) Su Discord `/desktop collega` con quel codice e conferma: l'app passa da sola alla schermata con le 5 schede; arriva il messaggio privato «nuovo dispositivo» con il nome del telefono. (3) `/desktop dispositivi`: il telefono è in elenco come Android. (4) Collega un secondo telefono (ok) e un terzo: l'app mostra «Hai già 2 telefoni», il codice resta valido; togli un telefono da Discord e riscrivi il codice: si collega. (5) Togli il telefono da `/desktop dispositivi`: alla prossima azione l'app torna al codice. (6) Chiudi e riapri l'app: resta collegata (token nell'Android Keystore). Risultato atteso: mai più di 2 telefoni; nessun token in chiaro (`adb shell run-as it.iyokai.app cat shared_prefs/iyokai_sicuro.xml` mostra solo testo cifrato).
- [ ] `AND-HUB` — Hub degli streamer sul telefono. Schede Twitch e Kick con le dirette, ricerca (una ogni 2 secondi), «Aggiungi ai preferiti» e «Guarda»: si apre il browser sulla pagina del sito, mai su un indirizzo di un altro sito. Preferiti in comune con il programma per PC.
- [ ] `AND-CLIP` — Clip dal telefono. «Carica un video»: scegli un mp4 corto (ok, compare nell'elenco), un file da oltre 100 MB e un file che non è un video (rifiutati con il messaggio giusto, prima dell'invio). «Condividi» manda la clip nel canale scelto; «Togli» la rimuove. Con le clip spente l'app lo dice.
- [ ] `AND-AVVISI` — Notifiche. Accendi «Notifiche sul telefono» (Android 13: chiede il permesso). Fai arrivare una menzione o un promemoria: entro circa 15 minuti il telefono mostra la notifica (titolo con l'autore e il canale, testo corto); toccarla apre il messaggio su Discord. Spegni l'interruttore: niente più notifiche.
- [ ] `AND-TORNEI` — Tornei sul telefono. Con un torneo di prova aperto: «Entra» con il codice, «Cosa si raccoglie» e «Accetto» (solo punteggi e iscrizione), la classifica e «Il tuo match». Risultato atteso: nessuna voce per l'anti-cheat o la registrazione; chiamando a mano `/api/ac/verdetto` con il token del telefono il servizio risponde 403 `solo_windows`.
- [ ] `AND-APK` — APK di rilascio: `apksigner verify --print-certs` mostra il certificato di iYokai; l'APK si installa sopra la versione precedente (stessa chiave); l'impronta SHA-256 pubblicata sul sito coincide.
## Età dichiarata per il bot NSFW — giro NS1 (#94, D195)

Serve: il pannello web acceso con `WEB_PANEL_PUBLIC_URL`, il bot NSFW attivo in un server di prova con un canale vietato
ai minori, due account di prova (uno che dichiara di essere maggiorenne, uno minorenne) e l'account dell'owner.

- [ ] `NS1` staff — dall'account dell'owner nel server dell'owner: `/owner nsfw` con azione Stato sull'account minorenne dice «bloccato»; con azione Sblocca e un motivo non lo sblocca (la data dice minorenne) e lo dice; con azione Correggi, una data da maggiorenne e un motivo lo sblocca; senza motivo (Sblocca, Correggi) o senza data (Correggi) risponde con un messaggio chiaro e non scrive nulla; da un altro account tutte e tre le azioni sono rifiutate. Il motivo e chi ha agito restano nel registro.
- [ ] `NS1` senza dichiarazione — con un account che non ha dichiarato, `/nsfw cerca` (e un comando di `/nsfw-admin`) risponde
  in privato con il link alla pagina `/nsfw-eta`; nessun contenuto esce.
- [ ] `NS1` pagina — il link porta all'accesso con Discord e, dopo l'accesso, torna alla pagina. Si vedono data, casella di
  conferma e link ai termini. Una data nel futuro o prima di 120 anni fa è rifiutata; senza la casella spuntata non si salva.
- [ ] `NS1` maggiorenne — con una data da maggiorenne: «Dichiarazione registrata», `/nsfw cerca` funziona nel canale vietato ai
  minori. Aprendo di nuovo la pagina il modulo non c'è; reinviando con un'altra data nulla cambia.
- [ ] `NS1` minorenne — con una data da minorenne: pagina di blocco, `/nsfw cerca` risponde «non può usare il bot NSFW», senza
  link; riprovare con un'altra data non funziona.
- [ ] `NS1` segnala — con «Gestisci server» `/nsfw-admin segnala-minorenne utente:@account motivo:...` blocca l'account subito
  (anche se aveva dichiarato di essere maggiorenne). Senza il permesso risponde che serve «Gestisci server».
- [ ] `NS1` autopost — una pubblicazione automatica impostata da un account poi segnalato si toglie al giro successivo; una
  impostata da un account senza dichiarazione non pubblica e sparisce dopo 5 giri.
- [ ] `NS1` dati — `/miei-dati`: «Scarica» contiene `nsfw_eta` con la data. Dopo la cancellazione dei dati di un account
  bloccato resta solo la riga di blocco, senza data; di un account maggiorenne non resta nulla.
- [ ] `PR1` livello — `/owner premium piano azione:livello chiave:ai_voce livello:premium`: risponde «Vale subito»; senza riavvio
  compare `/premium` e `/ai parla` da un account senza Premium risponde con il rifiuto. Con `livello:gratuito` `/premium` sparisce.
- [ ] `PR1` completamenti — con `ai_voce` Premium, da un account senza Premium le scelte di `/ai parla` si vedono; il rifiuto arriva solo al lancio.
- [ ] `PR1` abbonamenti — `/owner premium piano azione:concedi livello:ultra periodo:mensile utente:@x`, poi `azione:concessioni utente:@x`
  mostra Ultra con la scadenza; `azione:revoca` la toglie (anche una a vita).

- [ ] `AC-FIRMA` — rapporto firmato (AC3, #179). Serve il servizio vero su Windows. (1) Il Desktop chiede `GET /api/ac/nonce`, lo dà a `RAPPORTO <nonce>` e manda `risposta`: l'esito è `pulito` e il rischio compare nello storico se sale. (2) Rimanda la stessa risposta: `non_firmato` con motivo `nonce`. (3) Cambia un carattere del testo: motivo `firma`. (4) Un secondo account con la stessa chiave del PC: motivo `chiave`. (5) Lo staff riceve un solo avviso per match e il punteggio non cambia.
- [ ] `AC-VARIANTI` — varianti per torneo (AC3, #179, D172). Con un torneo aperto: `/admin-torneo variante aggiungi` con l'impronta SHA-256 del programma scaricato; `elenco` la mostra con la scadenza; con almeno una variante un rapporto di un'altra impronta è rifiutato (409) e senza varianti il torneo non controlla; `togli` la toglie; lo stesso dalla pagina Tornei del pannello (solo admin, CSRF); un altro server non vede né tocca le varianti.
- [ ] `AC-STAFF` — canale dello staff del torneo (AC3, #179). `/admin-torneo staff torneo:<n> canale:#staff` risponde con il canale; un rapporto che porta il rischio a «avviso» o «alto» (o non firmato) scrive l'avviso anche in #staff (embed corto, nessuna menzione); `/admin-torneo staff torneo:<n>` senza canale lo toglie; un canale cancellato non ferma nulla; un altro server non lo tocca.
- [ ] `DSK-AC` — pagina Tornei con iYokai AC (AC3, #179). Serve Windows con il servizio e il driver firmato (`ANTICHEAT_DISPONIBILE` vero). Modulo Tornei acceso, torneo scelto; «Anticheat»: «Accendi…» mostra EULA e informativa, «Accetto» dà il consenso `anticheat` al bot; compare il pannello iYokai AC. «Prepara iYokai AC» apre l'avvio con Windows: se serve un riavvio compaiono «Riavvia ora» e «Riavvia tra 5 minuti» (poi «Rimanda», una volta sola). A match attivo il rapporto parte subito (nonce dal bot) e poi ogni 5 minuti; la pagina dice «inviato e accettato» o «non accettato». Spegnendo il modulo o Tornei il consenso `anticheat` viene revocato. Con `ANTICHEAT_DISPONIBILE` falso resta «In arrivo».
- [ ] `WP1-LIVELLO` — livello delle funzioni dal sito (WP1, #91). Da proprietario, `/proprietario`, sezione «Livello delle funzioni»: metti `ai_voce` su Premium e premi «Applica»: senza riavvio compare `/premium` e `/ai parla` da un account senza Premium dà il rifiuto; rimettilo su gratuito e `/premium` sparisce. Da un account che non è il proprietario la pagina e la rotta non rispondono.
- [ ] `WP1-STAFF` — canale dello staff del torneo dal sito (WP1, #91). Pagina Tornei, per un torneo scegli un canale e «Salva»: lo stesso effetto di `/admin-torneo staff`; un avviso anti-cheat arriva anche lì. «Nessuno» lo toglie. Un canale di un altro server è rifiutato.
- [ ] `WP1-RISPOSTE` — pagina «Risposte del bot» (WP1, #122). Come admin: private «Sì», cancella dopo 30 secondi, canale dei bot e un comando: un comando fuori dal canale risponde in privato e sparisce dopo 30 s, come con `/admin-bot-config risposte`. Colori `#rrggbb` solo con Premium (senza, messaggio chiaro); vuoto toglie. Un lettore non vede la pagina.
- [ ] `WP1-SCHEDE` — nuove impostazioni nelle pagine dei moduli (WP1, #91). Verifica: colore del captcha (`#rrggbb`), testo della pagina di verifica fino a 1500 caratteri, mute/isolamento/«secondo account» (un ruolo che il bot non può dare è rifiutato), appelli per i timeout, vocale di scorta, solo audio in musica, età minima e rientri finti negli inviti: l'effetto è quello dei comandi.
- [ ] `WP1-TICKET` — impostazioni dei ticket dal sito (WP1, #91). Pagina Ticket, «Impostazioni»: cambia categoria, ruolo e Roblox, aggiungi e togli un ruolo di supporto: stesso effetto di `/admin-ticket setup` e `ruolo aggiungi|togli`. La chiave Bloxlink non si rivede mai sulla pagina. Canale d'archivio: un canale di un altro server è rifiutato.
- [ ] `WP1-BACKUP-MODO` — modalità di ripristino dal sito (WP1, #91). Pagina «Pagina di rientro», sezione «Come raccogliere il consenso»: scegli «Solo invito classico» con il DM automatico e salva; `/admin-backup restore-modo` (stessa impostazione) mostra lo stesso valore. Chi non gestisce il backup riceve 403.
- [ ] `WP1-MODERAZIONE` — pagina «Moderazione» (WP1, #91). Togli la spunta al DM di `kick` e salva: un kick non manda più il DM (come `/mod-opzioni dm`). Metti colore `#c24a3a` e icona 🔨 al tipo `ban` e salva: il prossimo caso di ban nel log ha quel colore; svuota il colore e torna quello di base. Colore storto è rifiutato.
- [ ] `WP1-AUTOMOD` — pagina «AutoMod» (WP1, #91). Emergenza: soglia 40 menzioni, 20 s, 15 minuti, panico acceso: `/admin-automod emergenza` mostra gli stessi valori; soglia 3 è rifiutata; il blocco lo accende solo chi gestisce il server. Parole: spegni la lista di base senza conferma (rifiutato), poi con la conferma; aggiungi e togli una parola propria e una lecita.
- [ ] `WP1-POLITICA` — pagina «Politica dei comandi» (WP1, #91). Scegli due canali in «solo in questi canali», salva: un comando fuori da quei canali è rifiutato, come con `/admin-bot canali`. Spegni `moderazione ban` e riaccendilo; prova a spegnere `admin-bot comando` (rifiutato). Aggiungi un ruolo richiesto a un comando e toglilo. Ruoli e utenti ignorati: scegli, salva, `/admin-bot elenco` mostra gli stessi.
- [ ] `WP1-SICUREZZA` — pagina «Sicurezza» (WP1, #91). Verifica: scegli fino a 3 ruoli extra (un ruolo sopra quello del bot è rifiutato) e la modalità cieca per 2 ore: `/admin-sicurezza-verifica tempi` la mostra attiva; 0 con la spunta la spegne. Spam Trap (dopo `/admin-sicurezza spamtrap`): ruoli staff e un canale trappola in più; un canale uguale a quello dei log non viene accettato.
- [ ] `WP1-ALIAS-LOG-TAG` — alias, log personalizzati, gruppi di tag e modello AI dal sito (WP1, #91). Alias: aggiungi `bb` per `moderazione ban`, `!bb` funziona; prefisso `?`. Log: canale tutto suo e testo per un evento, come `/admin-log rotta` e `formato`; un canale senza permessi è rifiutato. Tag: un gruppo con canale e ruolo come `/admin-messaggi-tag gruppi`. Proprietario: tetto di token e modello di un fornitore come `/owner ai modello`.

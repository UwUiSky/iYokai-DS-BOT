# Caccia ai bug: pannello web e API di iYokai Desktop

`main` 0668f43b, 06/12/2026, solo lettura. Prove nella scratchpad `pannello/` (test_prova_desktop.py, test_prova_corpo.py), database `iyokai_wweb`.

## Confermati

1. **Ogni riavvio scollega tutti i dispositivi Desktop** · alta · confermato (prova)
   - `core/app/desktop_api.py:132-135` + `main.py:874` (pannello avviato prima di `bot.start`, riga 892).
   - Scenario: il bot riparte. Il pannello risponde subito, ma `bot.guilds` è vuoto (o i membri non sono ancora in memoria). Il programma Desktop interroga `/api/desktop/eventi`. `any(g.get_member(...))` è falso → `revoca_token(utente)` cancella TUTTI i token della persona. Prova: 401 `token_revocato`, poi 401 `token_non_valido` anche a bot pronto, 0 dispositivi.
   - Correzione: non revocare finché il bot non è pronto e i server non sono tutti caricati (`core/base/bot_ready.py`, `guild.chunked`); meglio rispondere 503 e non cancellare mai per «non trovato in memoria» (controllare con `fetch_member` o lasciarlo al giro di pulizia).

2. **Il corpo JSON arrivato in più pezzi viene troncato** · media · confermato (prova)
   - `core/app/desktop_api.py:87` (`request.content.read(MAX_CORPO + 1)` legge solo quello che è già arrivato).
   - Scenario: rete lenta o proxy; il corpo arriva in due segmenti TCP. Traduci, azione dello staff, accoppiamento, condivisione clip, preferiti e TUTTE le rotte `/api/ac/` (stessa funzione) rispondono 413 `corpo_non_valido` a una richiesta valida. Prova: intero → 400 (letto), in due pezzi → 413 (anche con Content-Length).
   - Correzione: leggere fino alla fine con il tetto (`await request.read()` con `client_max_size` 8 KB, o ciclo su `readany()` fino a EOF).

3. **«Collega Twitch» e «Collega Patreon» bloccati dalla CSP** · alta · confermato nel codice (comportamento dei browser: Chrome e Safari controllano `form-action` anche sui redirect)
   - `core/pannello/web_panel_logic.py:173-176` (`form-action 'self' https://discord.com`), `core/pannello/web_panel_ruoli_collegati.py:115` (POST → `https://id.twitch.tv`), `core/pannello/web_panel_patreon.py:66` (POST → patreon.com).
   - Scenario: l'utente preme il bottone (modulo POST). Il server risponde 302 verso Twitch/Patreon; il browser rifiuta il redirect per la CSP. Il collegamento non parte mai. Discord funziona solo perché è nell'elenco.
   - Correzione: aggiungere `https://id.twitch.tv` e l'origine di Patreon a `form-action` (solo per `/ruoli-collegati` e `/premium`), o rendere quei bottoni link GET con lo stesso CSRF.

4. **Numero enorme nel percorso = 500** · bassa · confermato (prova)
   - `core/app/desktop_api.py:310` (`/api/desktop/dispositivi/{id}`), `core/anticheat/iyokai_ac_api.py:162` (`_torneo_visibile`), `:188` (`match`), `:146` (`risultato/{match}`), `:76` (`consenso/{torneo}`).
   - Scenario: `/api/ac/classifica/99999999999999999999` → asyncpg fuori dal BIGINT → 500 con traccia nel log, risposta non JSON.
   - Correzione: limitare a `0 < n < 2**63` (come `_intero_id`) o regex `\d{1,18}` nella rotta.

5. **Archivio del caso solo in italiano** · bassa · confermato (lettura)
   - `core/log/log_testi_logic.py:157-170`: «canale», «messaggio», «(senza testo)», «Nessun messaggio salvato…», «Archivio del caso», `lang="it"`. Correzione: passare la lingua di chi guarda e usare chiavi `pw_`.

6. **Stile in linea bloccato dalla CSP** · bassa · confermato (lettura)
   - `pannello_web/templates/editor_embed.html:31` (colore dell'anteprima), `clip.html:23` (misure del video): `style-src 'self'` vieta gli attributi `style`. L'anteprima non mostra mai il colore; il video non ha il tetto di altezza. Correzione: classi CSS nel foglio, colore come classe o `<svg>`/elemento con `data-` letto da CSS.

7. **Cache dei rilasci sovrascritta** · bassa · confermato (prova)
   - `core/pannello/web_panel_server.py:281` mette `Cache-Control: no-store` su tutto, dopo l'handler: `/scarica/…` e `/api/desktop/versione` perdono `public, max-age`. Correzione: non sovrascrivere se l'handler l'ha già messo (`setdefault`).

## Plausibili

8. **La blacklist del bot non vale nel pannello** · media · plausibile (codice certo, intenzione da confermare)
   - Nessun controllo di `user_blacklist` in `core/pannello/web_panel_server.py` (sessione, `_server`) né in `core/panel_bridge.server_gestibile`. Desktop invece blocca (`desktop_repo.motivo_di_blocco`). Un admin bloccato dal proprietario continua a configurare il bot dal sito. Correzione: rifiutare in `sessione` o in `server_gestibile`.

9. **Token Desktop revocato a chi è solo in server col bot con marchio** · bassa · plausibile
   - `core/app/desktop_api.py:132`: guarda solo `bot.guilds` del bot principale.

10. **Tetto globale di 500 accoppiamenti** · bassa · FATTO (#175, d5a1db94: a tetto pieno scarta i più vecchi)
    - `core/app/desktop_api.py:332`: 10 codici ogni 10 minuti per IP; 50 indirizzi bloccano l'accoppiamento per tutti per 5 minuti.

11. **Menu con 250 voci che cancellano la scelta** · bassa · FATTO (#175, 2348a881; resta il taglio a 200 canali in `web_panel_ai.py:54` per i canali spenti)
    - `core/pannello/web_panel_inviti.py:146-149` (e `web_panel_pagine.py:41`): ruolo o canale scelto oltre la 250ª voce non è nel menu; salvare lo cancella.

12. **Modifiche AI dal sito senza storico** · bassa · FATTO (#175; anche i canali spenti e il benvenuto)
    - `core/pannello/web_panel_ai.py:63-77`, `web_panel_editor.py:104`: lore, limiti, parole vietate e benvenuto non passano l'autore → niente riga nello storico.

## Controllato e a posto

Tabella delle rotte (ogni rotta registrata c'è); `_server` non scende sotto la tabella; IDOR su ticket, trascrizioni, archivio casi, backup, istantanee, clip (tutti filtrano per `guild_id` o autore); CSRF su ogni POST (lingua: solo Origin, va bene); cookie `__Host-`, HttpOnly, Secure, SameSite=Lax; sessione nuova al login e vecchia cancellata; `state` OAuth firmato e legato al cookie; ritorno dopo l'accesso solo `/join/<nome>`; Referer della lingua senza redirect aperto; `th()` protegge i valori; nessun `|safe`; JS senza `innerHTML`; upload con tetto e formato; percorsi di `/scarica` senza `..`; errori 500 senza traccia all'utente.

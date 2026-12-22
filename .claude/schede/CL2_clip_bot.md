# Blocco CL2 — clip: archivio nel server del bot, condivisione, pagina /clip, predisposizione social (agente clip-bot, dev-utilita). Decisione dell'owner 06/12/2026
Copia /home/user/wt-clip-bot, ramo feat/clip-bot, DB iyokai_wclipbot. Refs #108. Regole: commit piccoli, autore Yokai Bot Dev <dev@yokai-bot.local>, italiano, nessuna riga di attribuzione; prima il test che fallisce; cricchetti invece di test singoli; testi solo nei file delle lingue (bot: locales, 10 lingue, stessi segnaposto; Desktop: desktop/iyokai_desktop/lingue/); test solo mirati, a gruppi piccoli; usa SEMPRE la .venv della tua copia e installa con `.venv/bin/python -m pip`; Qt con QT_QPA_PLATFORM=offscreen. REGOLE ASSOLUTE: mai il token dell account Discord, mai selfbot, mai azioni a nome dell utente, solo API del bot e IPC ufficiale. Fine: riepilogo con SHA pubblicato, voci chiuse, cricchetti, decisioni, test lanciati, cosa resta.
Decisione: le clip NON stanno sul disco del server (200 GB in tutto). Il bot le carica come allegato in un canale «archivio clip» del SUO server (livello 3 di boost: 100 MB
per file) e salva solo gli ID. I link diretti cdn.discordapp.com scadono (~24 h): non si condividono mai grezzi.
1. Configurazione: CLIP_ARCHIVIO_CHANNEL_ID (canale nel server del bot) in .env.example e config; senza, la funzione è spenta con un messaggio chiaro.
2. Rotta dell'API del Desktop (ambito base) per caricare una clip (multipart, massimo 100 MB, solo video mp4/webm controllati dai byte, limiti per utente e al giorno,
   passa dal cancello dei download core/log/allegati_cancello.py per non riempire la memoria: stream su file temporaneo e rimozione subito dopo il caricamento su Discord).
   Il bot la carica nel canale archivio con titolo e autore, salva id messaggio e allegato, crea un codice per /clip/<codice>.
3. Condivisione nel server scelto dal creator: solo dove c'è il bot e dove l'utente ha il permesso di scrivere nel canale (permessi veri, politica dei comandi, modulo);
   il bot INOLTRA il messaggio dell'archivio (inoltro ufficiale di Discord, message_reference di tipo inoltro) o, se non si può, ripubblica l'allegato; mai il link CDN grezzo.
4. Pagina pubblica del pannello /clip/<codice>: chiede a Discord un link fresco dell'allegato (endpoint ufficiale di rinnovo dei link degli allegati) a ogni apertura, mostra
   il video (tag video, nessuno script esterno, CSP stretta) con titolo, autore, gioco; meta tag per l'anteprima su Discord; rimozione su richiesta dell'autore.
5. Bottone sotto la clip condivisa nei server: «Qualità troppo bassa»: conta le segnalazioni e risponde in privato con i consigli per una qualità migliore (clip più corta,
   meno fps, caricamento sul proprio canale quando attivo). Testi nelle 10 lingue.
6. Predisposizione dell'invio automatico ai social del creator (spento finché non approvato): interfaccia unica «connettore» con collegamento OAuth del proprio account e
   un adattatore per piattaforma, ognuno con stato (disponibile / in attesa di approvazione / non possibile) e motivo. Prima di scrivere gli adattatori VERIFICA sulla documentazione
   ufficiale aggiornata e annota in .claude/rapporti/clip_social.md (con le pagine): YouTube Data API (videos.insert, quota 1600 per caricamento, verifica del progetto),
   Instagram Graph API (Reels, account Business/Creator, revisione dell'app), TikTok Content Posting API (revisione: senza, solo privato), X API (caricamento media e post: piano e
   costi), Twitch (nessun caricamento di video dall'esterno: segnala «non possibile»), Kick (verifica se esiste un'API di caricamento; se no «non possibile»). Gli adattatori
   restano spenti e ben provati con risposte finte. I token dei social cifrati come gli altri segreti del progetto.
7. Test: rotta di caricamento (dimensione, tipo, limiti, cancello), archivio e inoltro con oggetti fedeli, pagina /clip (rinnovo del link, CSP), bottone qualità, connettori finti.
   Decisione in revisione/02-piano/DECISIONI.md (prossimo numero libero dopo D158). VERIFICA_LIVE (CLIP-BOT).

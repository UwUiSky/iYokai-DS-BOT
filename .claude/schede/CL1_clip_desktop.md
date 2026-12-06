# Blocco CL1 — clip «come Medal»: registrazione nel Desktop (agente clip-desktop, dev-web). Decisione dell'owner 06/12/2026
Copia /home/user/wt-clip-desktop, ramo feat/clip-desktop, DB iyokai_wclipdesktop. Refs #108. Regole: commit piccoli, autore Yokai Bot Dev <dev@yokai-bot.local>, italiano, nessuna riga di attribuzione; prima il test che fallisce; cricchetti invece di test singoli; testi solo nei file delle lingue (bot: locales, 10 lingue, stessi segnaposto; Desktop: desktop/iyokai_desktop/lingue/); test solo mirati, a gruppi piccoli; usa SEMPRE la .venv della tua copia e installa con `.venv/bin/python -m pip`; Qt con QT_QPA_PLATFORM=offscreen. REGOLE ASSOLUTE: mai il token dell account Discord, mai selfbot, mai azioni a nome dell utente, solo API del bot e IPC ufficiale. Fine: riepilogo con SHA pubblicato, voci chiuse, cricchetti, decisioni, test lanciati, cosa resta.
Coordina con il blocco CL2 (feat/clip-bot): il bot espone le rotte di caricamento (vedi la sua scheda .claude/schede/CL2_clip_bot.md); tu usi solo l'API del bot.
1. Registrazione continua in memoria (replay buffer) di gioco o schermo: durata scelta (30 s, 60 s, 120 s), audio del PC e microfono su tracce separate. Su Windows: cattura nativa
   (Windows Graphics Capture / ffmpeg con ddagrab) e codifica hardware (NVENC, AMF, QSV; ripiego x264). ffmpeg come processo esterno incluso nella build; la logica
   (comandi ffmpeg, buffer a segmenti, scelta del codificatore) in moduli puri e provati; ciò che è solo Windows dietro controllo della piattaforma.
2. Tasto rapido «salva clip» (RegisterHotKey, già presente) che salva gli ultimi secondi senza fermare il gioco; riconoscimento del gioco dal processo in primo piano
   (solo il nome del processo) e cartella per gioco.
3. Editor semplice: taglio inizio/fine, titolo, miniatura; galleria locale delle clip.
4. Compressione per Discord: obiettivo sotto 100 MB (limite del server del bot, livello 3). Calcolo del bitrate dalla durata; due passaggi se serve; se anche al minimo
   accettabile (es. 720p30) resta sopra 100 MB, il programma SPIEGA il limite e propone le alternative (accorciare, abbassare la qualità, caricare sul proprio YouTube quando
   sarà attivo) invece di caricare.
5. Condivisione: invio della clip compressa al bot (rotta del blocco CL2) scegliendo il server di destinazione tra quelli dove c'è il bot e dove l'utente può scrivere, il canale,
   un titolo; mostra il link /clip/<codice> e permette di copiarlo.
6. Pagina «Clip» nella finestra Desktop (impostazioni registrazione, galleria, condividi) e testi nelle 10 lingue del programma.
7. Test: logica pura (bitrate, comandi ffmpeg, buffer a segmenti, decisione oltre 100 MB) e GUI con servizio finto; la cattura vera non gira qui: scrivi i passi in
   VERIFICA_LIVE (DSK-CLIP). Aggiorna desktop/README.md e la ricetta della build (ffmpeg incluso).

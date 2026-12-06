# Clip: invio ai social, verifica sulla documentazione ufficiale (clip-bot, 06/12/2026)
Pagine lette oggi. Ogni adattatore resta SPENTO finché l'owner non registra l'app e non passa la revisione.
- Discord, rinnovo link: https://docs.discord.com/developers/reference (sezione «Signed Attachment CDN URLs»). Il link scade; il documento NON descrive più
  `POST /attachments/refresh-urls`: dice che il messaggio letto con l'API ha già un link valido. Scelta: pagina /clip legge il messaggio d'archivio (`fetch_message`) a ogni apertura.
- YouTube: https://developers.google.com/youtube/v3/docs/videos/insert -> `POST https://youtube.googleapis.com/upload/youtube/v3/videos`, ambito `youtube.upload`,
  costo 1 unità del gruppo «Video Uploads» (100 al giorno e al minuto per progetto): NON 1600 come nella scheda. Guida caricamenti
  (https://developers.google.com/youtube/v3/guides/uploading_a_video): senza revisione si caricano video pubblici/non in elenco; da riverificare prima dell'accensione.
- Instagram: https://developers.facebook.com/docs/instagram-platform/instagram-api-with-instagram-login/content-publishing -> solo account professionali;
  `POST /<IG_ID>/media` (REELS, `video_url` pubblico) poi `POST /<IG_ID>/media_publish`; 100 post al giorno; permessi `instagram_business_content_publish`
  (accesso Standard/Avanzato). Il video deve stare su un indirizzo pubblico: il bot NON ha disco, serve un indirizzo temporaneo (da decidere: stato «in attesa di approvazione»).
- TikTok: https://developers.tiktok.com/doc/content-posting-api-get-started -> `video.publish`; init `/v2/post/publish/video/init/` (`FILE_UPLOAD`, PUT sul `upload_url`);
  senza revisione (audit) i contenuti sono solo privati.
- X: https://docs.x.com/x-api/media/introduction e https://docs.x.com/x-api/getting-started/pricing -> `POST /2/media/upload/initialize` (a pezzi, fino a 16 GB) e `POST /2/tweets`;
  costo a consumo (post 0,015 USD, 0,20 con link); il prezzo del caricamento media non è scritto.
- Twitch: https://dev.twitch.tv/docs/api/reference/ -> nessun endpoint di caricamento video dall'esterno (clip solo dalla propria diretta/VOD): «non possibile».
- Kick: https://docs.kick.com/ e /llms.txt -> pagine Categories, Users, Channels, Chat, Moderation, Livestreams, KICKs, Ads: nessun caricamento di video: «non possibile».

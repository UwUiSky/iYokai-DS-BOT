# Hub degli streamer — riassunto della ricerca ufficiale (guardiano dei limiti, 30/11/2026)
Fonti: dev.twitch.tv/docs (streams, games, search, users, guide, eventsub, embed, embed/chat), legal.twitch.com developer-agreement (12/04/2024),
docs.kick.com (livestreams, channels, categories, events), kick.com/terms-of-service (23/03/2026), doc.qt.io qtwebview, learn.microsoft.com webview2.
1. Twitch embed: con `parent=X` lettore e chat mandano `frame-ancestors https://X`: nessun valore funziona in una WebView diretta; il programma carica
   una pagina NOSTRA in https (`https://<pannello>/hub/guarda/...`), mai file:// o localhost. Video almeno 400x300, niente sopra il lettore, autoplay solo se visibile.
2. Developer Agreement: solo lettore ufficiale, pubblicità non tolte né coperte; cache massimo 24 ore, dati non a terzi; niente «Twitch replicato senza valore
   aggiunto»; NON si può far pagare la visione (il premium può dare più preferiti o avvisi, non più live in griglia).
3. Helix: `streams` 100 login per richiesta; games/top e search/channels fino a 100 (la ricerca non dà spettatori); limite a punti letto da Ratelimit-*.
4. EventSub webhook: token dell'app, https 443, tetto di costo 10.000 (stream.online/offline costano 1 per canale non autorizzato); websocket inutile per elenchi grandi.
5. Kick: GET /public/v2/livestreams fino a limit 1000, ordinato dalla diretta più vecchia (v1 per spettatori deprecata); niente ricerca per nome; limiti non
   pubblicati (tetto nostro 1 richiesta/s); eventi livestream.status.updated con token dell'app; termini: vietato scraping e accesso con mezzi non forniti da Kick.
   player.kick.com/<slug> si mette in iframe ma non è documentato: bottone «Apri su Kick» sempre, conferma da chiedere a developers@kick.com.
6. Motore esistente da riusare: token e cache degli id nei watcher, blocchi da 100, giro 90 s (Twitch) / 120 s (Kick), passaggio a «live» di live_alert_flow,
   token dei ruoli collegati Twitch, protetta() e LimiteFrequenza di desktop_api, canale eventi D.5. Manca: spettatori/anteprima/id/ora di inizio nei parser,
   cache condivisa, gestione 429, id salvati, slug Kick di chi collega, consenso, preferiti, CSP del pannello per i frame (oggi none).
7. Disegno: /api/desktop/streamer (pagine da 24), /streamer/categorie, /streamer/cerca (3-50 caratteri, 1 ogni 2 s), /streamer/preferiti, /streamer/guarda;
   pannello /hub, /hub/guarda/..., /hub/griglia con CSP propria; cache in memoria 90 s-10 min; griglia 4 (max 6), audio su una.
8. Lettore nel Desktop: PySide6 6.12 contiene QtWebView con il plugin WebView2 (qtwebview_webview2.dll): ok; ripiego pywebview; Qt WebEngine no (pesante, niente H.264).

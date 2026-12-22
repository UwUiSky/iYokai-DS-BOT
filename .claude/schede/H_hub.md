# Blocco H — hub degli streamer, parte del bot e del pannello (agente hub-streamer). Decisioni dell'owner 01/12/2026
Copia /home/user/wt-hub-streamer, ramo feat/hub-streamer, DB iyokai_whubstreamer. Refs #108. Regole: commit piccoli, autore Yokai Bot Dev <dev@yokai-bot.local>, italiano,
nessuna riga di attribuzione; prima il test che fallisce; testi solo nei locales (10 lingue, stessi segnaposto); cricchetti invece di test singoli; test solo mirati.
LEGGI PRIMA .claude/rapporti/hub_streamer.md (regole ufficiali, disegno, cosa riusare).
Decisioni: hub GRATIS per tutti (per ora; il premium non può allargare la visione: regola Twitch); sezione «iYokai» solo con consenso (canale collegato o seguito dagli
avvisi live di un server; chi collega può scegliere di non comparire); Twitch e Kick trattati allo stesso modo: anteprima della live e SEMPRE i bottoni
«Apri su Twitch» / «Apri su Kick». Scrivile come decisione in revisione/02-piano/DECISIONI.md (prossimo numero libero dopo D157).
1. Watcher Twitch e Kick (riuso): parser con spettatori, anteprima, id, ora di inizio, categoria; cache condivisa in memoria (massimo 24 ore); 429 con attesa da
   Ratelimit-*; tetto 1 richiesta/s verso Kick.
2. Dati: canale collegato (Twitch con i ruoli collegati; Kick con OAuth se l'API lo permette, altrimenti slug dichiarato e verificato), consenso, preferiti.
   Migrazione: prossimo numero libero in core/migrations.
3. Rotte in core/app/desktop_api.py (ambito `base`): /api/desktop/streamer, /streamer/categorie, /streamer/cerca, /streamer/preferiti (GET/POST/DELETE), /streamer/guarda.
   Anche nella tabella di core/pannello/web_panel_accesso.py.
4. Pannello: /hub, /hub/guarda/<piattaforma>/<canale> (lettore ufficiale + chat; Twitch parent = dominio del pannello; Kick player.kick.com), /hub/griglia (4, max 6,
   audio su uno). CSP propria per queste pagine con frame-src solo player.twitch.tv, www.twitch.tv, player.kick.com, kick.com; il resto del pannello resta senza frame.
   Testi nelle 10 lingue (chiavi pw_*), regole del cricchetto del pannello.
5. Avvisi dei preferiti: evento per il Desktop (core/desktop_eventi) riusando il passaggio a «live» del motore degli avvisi.
6. Test: parser con risposte finte, cache e 429, consenso, preferiti, CSP delle pagine hub, rotte con la matrice dei permessi. Aggiorna LIM-46 in
   revisione/01-analisi/LIMITI.md e VERIFICA_LIVE.md (lettore Twitch in WebView2, chat Twitch, Kick, griglia 2x2).
NON fare: copia dei video, scraping, pubblicità tolte o coperte, visione a pagamento. Clip e trasmissione dal Desktop sono blocchi successivi.
Fine: riepilogo con SHA pubblicato, voci chiuse, cricchetti, decisioni, test lanciati, cosa resta.

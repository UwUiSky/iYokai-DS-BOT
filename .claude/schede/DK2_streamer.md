# Blocco DK2 — pagina «Streamer» di iYokai Desktop (agente desktop-streamer). Approvato dall'owner
Copia /home/user/wt-desktop-streamer, ramo feat/desktop-streamer, DB iyokai_wdesktopstreamer. Refs #108. Regole: commit piccoli, autore Yokai Bot Dev <dev@yokai-bot.local>,
italiano, nessuna riga di attribuzione; prima il test che fallisce; cricchetti; test mirati (Qt con QT_QPA_PLATFORM=offscreen; PySide6 e pytest-qt sono nella .venv della copia).
Leggi .claude/rapporti/hub_streamer.md e .claude/schede/H_hub.md (il bot è già fatto: rotte /api/desktop/streamer*, pagine del pannello /hub, /hub/guarda, /hub/griglia, evento `streamer`).
REGOLE: mai il token dell'account Discord; il programma parla solo con l'API del bot e con l'IPC ufficiale; il lettore Twitch va caricato da una pagina https del pannello
(/hub/guarda/...), mai file:// o localhost; niente sopra il lettore; Twitch e Kick con anteprima e bottoni «Apri su Twitch»/«Apri su Kick» sempre visibili.
1. Pagina «Streamer» nella finestra (desktop/iyokai_desktop/gui/pagine/streamer.py): sezioni iYokai e popolari, categorie, ricerca (rispetta 1 ricerca ogni 2 s), schede con
   anteprima, titolo, categoria, spettatori, da quanto; preferiti (stella); bottoni «Guarda» e «Apri su ...».
2. «Guarda»: finestra con QtWebView (motore WebView2 su Windows) che apre la pagina del pannello /hub/guarda/<piattaforma>/<canale>; se QtWebView manca, apre nel browser.
   «Griglia»: apre /hub/griglia con i canali scelti (max 6).
3. Avvisi: il tipo `streamer` nel centro avvisi, nelle notifiche (toast «X è in diretta» con «Guarda» e «Apri su ...») e nei filtri; testi nelle 10 lingue del programma
   (desktop/iyokai_desktop/lingue/).
4. Libreria (desktop/iyokai_desktop/libreria.py): metodi per le rotte streamer; la GUI non fa rete da sola (cricchetto esistente).
5. Test pytest-qt: pagina con servizio finto (elenco, ricerca con attesa, preferiti), apertura della pagina del pannello (URL https giusto, mai file://), ripiego sul browser,
   avviso streamer; cricchetti esistenti verdi. Aggiorna VERIFICA_LIVE (DSK-STREAMER) e desktop/README.md.
Fine: riepilogo con SHA pubblicato, voci chiuse, cricchetti, test lanciati, cosa resta.

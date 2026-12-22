# Blocco IC — indice dei comandi e wiki nel Desktop (agente indice-comandi, dev-web). Disegno approvato dall'owner 06/12/2026
Copia /home/user/wt-indice-comandi, ramo feat/indice-comandi, DB iyokai_windicecomandi. Refs #108. Regole: commit piccoli, autore Yokai Bot Dev <dev@yokai-bot.local>, italiano, nessuna riga di attribuzione; prima il test che fallisce; cricchetti invece di test singoli; testi solo nei file delle lingue (bot: locales, 10 lingue, stessi segnaposto; Desktop: desktop/iyokai_desktop/lingue/); test solo mirati, a gruppi piccoli; usa SEMPRE la .venv della tua copia e installa con `.venv/bin/python -m pip`; Qt con QT_QPA_PLATFORM=offscreen. REGOLE ASSOLUTE: mai il token dell account Discord, mai selfbot, mai azioni a nome dell utente, solo API del bot e IPC ufficiale. Fine: riepilogo con SHA pubblicato, voci chiuse, cricchetti, decisioni, test lanciati, cosa resta.
1. Bot: rotta /api/desktop/comandi?server=<id>[&canale=<id>] (ambito base): l'elenco dei comandi dell'albero con nome, descrizione, opzioni (tipo, scelte, obbligatorie) nella lingua
   dell'utente, divisi per famiglia; per ognuno «puoi usarlo» o il motivo per cui no, calcolato con i controlli VERI (stessa logica dei comandi: permessi Discord e default_permissions,
   livello di GruppoYokai, politica dei comandi del server con il canale se dato, moduli accesi, premium) — riusa le funzioni esistenti, niente doppioni. Include gli alias del server
   con i loro prefissi. Cache breve ed ETag. Anche nella tabella di core/pannello/web_panel_accesso.py.
2. Desktop: pagina «Comandi»: scelta del server, ricerca, famiglie, interruttore «mostra anche quelli che non posso usare» (in grigio con il motivo), scheda con descrizione, opzioni,
   esempio, link alla wiki; modulo che costruisce il testo del comando; «Copia» (appunti); «Incolla in Discord» SPENTO di base: porta Discord in primo piano e incolla con
   Ctrl+V tramite input di Windows, MAI Invio; preferiti e recenti.
3. Wiki: pagina «Wiki» con le pagine della wiki del pannello nella lingua del programma, copia locale per la lettura senza rete.
4. Testi nelle 10 lingue (bot e programma). Test: rotta con matrice dei permessi (utente senza permesso, ruolo richiesto, modulo spento, premium, canale vietato), GUI con servizio
   finto, cricchetto: l'«Incolla in Discord» non invia mai (nessun Invio/Return simulato). Decisione in DECISIONI.md (prossimo numero libero; coordina con il blocco clip-bot:
   tu prendi il numero dopo il suo, se scrive per primo). VERIFICA_LIVE (DSK-COMANDI).

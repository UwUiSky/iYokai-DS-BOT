# Aggiunta 1 alla scheda AC (06/12/2026, nuove indicazioni dell'owner)

Vale sopra la scheda AC dove sono in contrasto.

## Cosa cambia per questo ramo

1. **Solo il backend in questo ramo.** Il client dei tornei sarà un **modulo della versione Desktop**
   (blocco separato, dopo che il ramo `feat/desktop-aggiornamenti` sarà unito). Se hai già creato `iyokai_ac/`,
   fermati lì e lascialo com'è: lo sposteremo dopo. Il driver kernel è un altro blocco (`feat/ac-driver`).

2. **Codice del torneo.** Lo generano gli amministratori del server che ospita il torneo (comando e pannello),
   e lo danno durante il briefing. Codice breve, non indovinabile (entropia sufficiente, limite di tentativi per
   utente e per IP, scadenza). Con il codice il client riceve: EULA, contratti, privacy e regolamento **di quel
   server/torneo**, più dashboard e risultati.

3. **Moduli spenti di base, consenso a ogni accensione.** I moduli (tornei, registrazione partita, anti-cheat)
   sono spenti di base. Ogni volta che l'utente ne accende uno per una sessione si registra il consenso con:
   modulo, versione esatta di ogni documento accettato (EULA del modulo, documenti del server/torneo), elenco di
   cosa si raccoglie, durata richiesta, scadenza. Alla scadenza il modulo si spegne da solo. Il servizio rifiuta i
   dati di un modulo senza un consenso valido e non scaduto. Così «non l'ho visto» non regge: c'è la prova.

4. **Partner per torneo.** Tornei **pubblici** o **privati**: ogni torneo ha la sua lista di partner (tra quelli
   configurati dall'owner) scelta da chi lo crea; su un torneo privato può non essercene nessuno. La segnalazione
   parte solo verso i partner di **quel** torneo e solo col consenso di quel torneo.

5. **Registrazione integrale delle partite** (lato server: solo metadati e destinazione, il video lo fa il client).
   - Ogni server che ospita definisce dove vanno i video: uno spazio S3 compatibile suo (es. Cloudflare R2,
     Backblaze B2) con credenziali nel pannello, cifrate nel database; il nostro server solo come ripiego con
     una quota per torneo. Il nostro disco è 200 GB in tutto: senza quota si riempie in un torneo.
   - Caricamento a pezzi riprendibile (multipart S3 con URL firmati a tempo dati dal bot: le credenziali non
     arrivano mai al client).
   - Visibili solo agli organizzatori/moderatori di quel torneo. Scadenza: si cancellano N giorni dopo la fine del
     torneo (di base 30, il tempo dei ricorsi), impostabile.
   - Revisione manuale: i moderatori guardano, decidono (espulsione, squalifica, nessuna azione), con motivo e
     registro. Mai decisioni automatiche dal sistema.

6. **Punteggi e classifiche in tempo reale.**
   - Fine partita: il punteggio arriva al servizio e aggiorna subito classifiche e tabellone (pannello con
     aggiornamento in diretta via SSE o WebSocket, e i messaggi Discord del torneo modificati).
   - Fonti, in ordine: (a) integrazione ufficiale del gioco dove esiste (es. Game State Integration di CS2/Dota 2,
     API Riot): predisponi l'interfaccia per fonte e una prima fonte; (b) dichiarazione del capitano con
     screenshot, conferma dell'avversario; (c) contestazione → decidono i moderatori. Mai leggere la memoria del
     gioco.
   - Formati: girone all'italiana ed eliminazione diretta come base.

## Regole che restano
Tutte quelle della scheda AC (niente di nascosto, endpoint dei partner solo dal `.env`, niente segreti nel
repository, migrazioni da 0995, guardiano-limiti per i comandi `/torneo`, autore e commit come scritto).

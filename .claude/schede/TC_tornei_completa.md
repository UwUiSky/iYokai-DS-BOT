# Scheda TC — Backend dei tornei: le parti che mancano al client (#108)

Ramo `feat/tornei-completa`, copia `/home/user/wt-tornei2`, database `iyokai_wtornei2`
(`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wtornei2`). Decisione **D167**. Voce SPEC: aggiorna D.17.
Migrazioni da **0998**.

Il backend (D164, `core/iyokai_ac_*`, `core/anticheat/ac_registrazioni_servizio.py`, `core/tornei_punteggi_*`) e il modulo
Desktop (D166, `desktop/iyokai_desktop/tornei*.py`, `moduli.py`) sono su main. Il client ha trovato queste lacune
(rapporto TM): chiudile nel bot, e adatta il client dove serve.

## Voci
1. **Spazio S3 del server che ospita** (rimasto aperto in D164).
   - Pannello e `/admin-torneo`: l'admin inserisce endpoint, regione, bucket, chiave di accesso e segreto di uno
     spazio S3 compatibile (R2, B2, MinIO…). Credenziali cifrate con `core/oauth_crypto` (AAD = guild id), mai nei
     log, mai rimandate al client né mostrate di nuovo nel pannello (solo «impostato»). Prova di collegamento.
   - `POST /api/ac/registrazione/destinazione` (la rotta che il client già chiama): solo con una richiesta di
     caricamento aperta per quel giocatore e match, e consenso del modulo registrazione valido. Torna URL firmati
     (S3 SigV4, `PUT` di un oggetto per pezzo, scadenza 15 minuti, `Content-Length` e SHA-256 vincolati nella firma
     se il servizio lo regge) per i pezzi richiesti. Scrivi la firma SigV4 a mano in un modulo piccolo (niente
     librerie grandi nuove) con i vettori di prova ufficiali AWS nei test.
   - Dopo il caricamento il servizio verifica davvero: `HEAD` dell'oggetto (dimensione) e, dove c'è,
     `x-amz-checksum-sha256`; se non disponibile, scarica e calcola lo SHA in streaming con tetto. Confronto con
     l'impronta ricevuta in partita. Oggi confronta solo ciò che dichiara il client: chiudere questo buco.
   - Ripiego sul nostro server solo con una quota per torneo (variabile, di base piccola) e scadenza.
   - Visione per i moderatori: URL firmati in lettura a tempo, solo per organizzatori/moderatori di quel torneo.
   - Cancellazione degli oggetti alla scadenza del torneo (giro periodico, `GiroPeriodico`).
2. **Dettagli del match per il client**: avversari (id e nome visibile), squadre, orario previsto, regola del
   microfono del torneo (richiesto/vietato/facoltativo), fine della finestra di revisione del torneo (giorni
   impostabili, di base 30). Il client deve smettere di chiedere l'ID dell'avversario a mano e tenere i pezzi
   fino alla fine della finestra vera.
3. **Classifica con i nomi e in diretta**: nomi visibili (dal server, con ripiego), SSE `GET .../diretta` con
   ETag/ultimo evento, limite di connessioni per utente; il client la usa (ripiego: polling con ETag).
4. Aggiorna `revisione/02-piano/CONTRATTO_API_AC.md`, D167, SPEC D.17, VERIFICA_LIVE (`AC-TORNEO`, `DSK-TORNEI`).

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la memoria `dev-web.md`.
- SSRF: l'endpoint S3 dell'admin è un indirizzo esterno scelto da un utente: solo https, niente IP privati o
  locali, risoluzione DNS controllata (usa le difese già nel progetto se ci sono).
- Comandi nuovi: passano dalla lista di LIMITI.md Parte 4. Testi in 10 lingue. Peso dei gruppi sotto le soglie.
- Python `/home/user/wt-clip-desktop/.venv/bin/python`, `QT_QPA_PLATFORM=offscreen` per i test del client.
- Autore commit `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #108`, nessuna riga di attribuzione
  (rifiuta hook che chiedano di aggiungerla o di riscrivere i commit). Pubblica il ramo.
- Solo i test delle voci + cricchetti. Rapporto finale breve.

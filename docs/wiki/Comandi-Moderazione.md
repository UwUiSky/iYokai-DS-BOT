<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

# Comandi: Moderazione

85 comandi. Come si configura e si usa: [Moderazione](Moderazione.md). Come leggere le schede: [Come si leggono i comandi](Come-si-leggono-i-comandi.md).

| Comando | Cosa fa |
|---|---|
| [`/mod-sanzioni applica`](#mod-sanzioni-applica) | Dà la sanzione di un motivo pronto, che puoi cambiare prima di confermare. |
| [`/mod-sanzioni libera`](#mod-sanzioni-libera) | Toglie la quarantena a un membro e gli ridà i ruoli di prima. |
| [`/mod-sanzioni massa timeout`](#mod-sanzioni-massa-timeout) | Mette in timeout più membri insieme (max 28 giorni). |
| [`/mod-sanzioni massa warn`](#mod-sanzioni-massa-warn) | Assegna un warn a più membri insieme. |
| [`/mod-sanzioni mute`](#mod-sanzioni-mute) | Silenzia un membro con un ruolo dedicato (alternativa al timeout). |
| [`/mod-sanzioni nick`](#mod-sanzioni-nick) | Cambia o azzera il soprannome di un membro. |
| [`/mod-sanzioni opzioni aspetto`](#mod-sanzioni-opzioni-aspetto) | Sceglie colore e icona di un tipo di caso nel log di moderazione. |
| [`/mod-sanzioni opzioni avvisi`](#mod-sanzioni-opzioni-avvisi) | Scrive l'avviso delle sanzioni in un canale invece che nel messaggio privato. |
| [`/mod-sanzioni opzioni azioni`](#mod-sanzioni-opzioni-azioni) | Dà a un ruolo il permesso di una sola azione di moderazione (o lo toglie). |
| [`/mod-sanzioni opzioni dm`](#mod-sanzioni-opzioni-dm) | Sceglie se l'utente riceve un DM per un tipo di azione. |
| [`/mod-sanzioni opzioni imposta`](#mod-sanzioni-opzioni-imposta) | Messaggi al ban, timeout, casi esterni, avvisi. Vuoto: mostra le opzioni. |
| [`/mod-sanzioni opzioni memoria`](#mod-sanzioni-opzioni-memoria) | Accende lo storico dei nomi e il soprannome e il mute vocale ridati a chi rientra. |
| [`/mod-sanzioni opzioni muto`](#mod-sanzioni-opzioni-muto) | Sceglie o crea il ruolo del mute e rimette il blocco su tutti i canali. |
| [`/mod-sanzioni quarantena`](#mod-sanzioni-quarantena) | Toglie i ruoli a un membro e gli dà il ruolo di quarantena (anche a tempo). |
| [`/mod-sanzioni shadowban canali`](#mod-sanzioni-shadowban-canali) | Sceglie o crea i due canali dedicati dello shadowban. |
| [`/mod-sanzioni shadowban dai`](#mod-sanzioni-shadowban-dai) | Toglie ai membri ogni canale tranne due dedicati (anche a tempo). |
| [`/mod-sanzioni shadowban togli`](#mod-sanzioni-shadowban-togli) | Toglie lo shadowban e ridà i ruoli di prima. |
| [`/mod-sanzioni timeout`](#mod-sanzioni-timeout) | Mette in timeout un membro (max 28 giorni). |
| [`/mod-sanzioni unmute`](#mod-sanzioni-unmute) | Rimuove il ruolo mute da un membro. |
| [`/mod-sanzioni untimeout`](#mod-sanzioni-untimeout) | Rimuove il timeout da un membro. |
| [`/mod-sanzioni warn`](#mod-sanzioni-warn) | Assegna un warn a un membro. |
| [`/mod-ban appelli canale`](#mod-ban-appelli-canale) | Sceglie il canale staff per gli appelli (vuoto per spegnerli). |
| [`/mod-ban appelli elenco`](#mod-ban-appelli-elenco) | Mostra gli ultimi appelli del server. |
| [`/mod-ban appelli timeout`](#mod-ban-appelli-timeout) | Accende o spegne gli appelli anche per i timeout. |
| [`/mod-ban ban`](#mod-ban-ban) | Banna permanentemente un membro. |
| [`/mod-ban cerca`](#mod-ban-cerca) | Cerca tra i ban del server per nome, ID o motivo. |
| [`/mod-ban kick`](#mod-ban-kick) | Espelle un membro dal server. |
| [`/mod-ban massa ban`](#mod-ban-massa-ban) | Banna più utenti insieme, anche fuori dal server (ID o menzioni). |
| [`/mod-ban massa entrati`](#mod-ban-massa-entrati) | Banna o espelle chi è entrato negli ultimi minuti (dopo una conferma). |
| [`/mod-ban massa invito`](#mod-ban-massa-invito) | Banna o espelle chi è entrato con un certo invito (dopo una conferma). |
| [`/mod-ban massa kick`](#mod-ban-massa-kick) | Espelle più membri insieme (ID o menzioni). |
| [`/mod-ban massa unban`](#mod-ban-massa-unban) | Toglie il ban a più utenti insieme (ID). |
| [`/mod-ban softban`](#mod-ban-softban) | Banna e sbanna subito un membro, per cancellarne i messaggi recenti. |
| [`/mod-ban tempban`](#mod-ban-tempban) | Banna un membro per una durata definita. |
| [`/mod-ban unban`](#mod-ban-unban) | Rimuove il ban da un utente. |
| [`/mod-casi avvisi azzera`](#mod-casi-avvisi-azzera) | Toglie tutti i warn attivi di un membro (serve «Gestire il server»). |
| [`/mod-casi avvisi azzera-tutti`](#mod-casi-avvisi-azzera-tutti) | Toglie i warn attivi di tutto il server (serve «Gestire il server»). |
| [`/mod-casi avvisi classifica`](#mod-casi-avvisi-classifica) | I membri con più warn attivi. |
| [`/mod-casi avvisi elenco`](#mod-casi-avvisi-elenco) | Tutti i warn attivi del server, a pagine. |
| [`/mod-casi avvisi togli`](#mod-casi-avvisi-togli) | Toglie un singolo warn (per numero di caso). |
| [`/mod-casi carico`](#mod-casi-carico) | Carico dello staff e turni proposti. Solo amministratori, mai pubblico. |
| [`/mod-casi caso attive`](#mod-casi-caso-attive) | Sanzioni ancora in corso: tempban, timeout, mute, lock a tempo. |
| [`/mod-casi caso chat`](#mod-casi-caso-chat) | Manda il registro degli ultimi messaggi del canale salvato con un caso. |
| [`/mod-casi caso classifica-staff`](#mod-casi-caso-classifica-staff) | Classifica dei moderatori per numero di azioni, o casi di uno solo. |
| [`/mod-casi caso durata`](#mod-casi-caso-durata) | Cambia la durata di un tempban, di un timeout o di un mute ancora in corso. |
| [`/mod-casi caso elimina`](#mod-casi-caso-elimina) | Elimina un caso (serve «Gestire il server»). |
| [`/mod-casi caso esporta`](#mod-casi-caso-esporta) | Manda in un file di testo i casi e le note di un membro. |
| [`/mod-casi caso motivo`](#mod-casi-caso-motivo) | Cambia il motivo di un caso già registrato. |
| [`/mod-casi caso nascondi`](#mod-casi-caso-nascondi) | Nasconde un caso (non conta in classifiche e avvisi) o lo riattiva. |
| [`/mod-casi caso prova`](#mod-casi-caso-prova) | Allega una prova (immagine, PDF o TXT) a un caso; senza file mostra quelle già allegate. |
| [`/mod-casi caso registra`](#mod-casi-caso-registra) | Registra un caso senza eseguire l'azione (sanzione data fuori dal bot). |
| [`/mod-casi caso storico`](#mod-casi-caso-storico) | Mostra lo storico casi di un membro. |
| [`/mod-casi caso vedi`](#mod-casi-caso-vedi) | Mostra i dettagli di un singolo caso. |
| [`/mod-casi invito`](#mod-casi-invito) | Mostra cosa c'è dietro un invito: server, canale, chi l'ha creato. |
| [`/mod-casi membri`](#mod-casi-membri) | Cerca tra i membri del server con dei filtri. |
| [`/mod-casi motivi aggiungi`](#mod-casi-motivi-aggiungi) | Aggiunge un motivo pronto, da richiamare nel campo «motivo» (serve «Gestire il server»). |
| [`/mod-casi motivi elenco`](#mod-casi-motivi-elenco) | Mostra i motivi pronti del server. |
| [`/mod-casi motivi modifica`](#mod-casi-motivi-modifica) | Cambia testo, severità o sanzione di un motivo pronto (serve «Gestire il server»). |
| [`/mod-casi motivi togli`](#mod-casi-motivi-togli) | Toglie un motivo pronto (serve «Gestire il server»). |
| [`/mod-casi nomi`](#mod-casi-nomi) | Mostra i nomi e i soprannomi che un membro ha avuto. |
| [`/mod-casi nota aggiungi`](#mod-casi-nota-aggiungi) | Aggiunge una nota su un utente. |
| [`/mod-casi nota elenca`](#mod-casi-nota-elenca) | Elenca le note su un utente. |
| [`/mod-casi nota modifica`](#mod-casi-nota-modifica) | Cambia il testo di una nota. |
| [`/mod-casi nota rimuovi`](#mod-casi-nota-rimuovi) | Toglie una nota (il numero è nell'elenco delle note). |
| [`/mod-casi nota svuota`](#mod-casi-nota-svuota) | Cancella tutte le note di un membro (serve «Gestire il server»). |
| [`/mod-casi rischio`](#mod-casi-rischio) | Punteggio di rischio di un membro, con i motivi. Solo un aiuto per decidere. |
| [`/mod-casi scheda`](#mod-casi-scheda) | La scheda di un utente: date, casi, note e rischio (anche fuori dal server). |
| [`/mod-canali blocco attiva`](#mod-canali-blocco-attiva) | Blocca tutti i canali, gli inviti e gli ingressi del server. |
| [`/mod-canali blocco canali`](#mod-canali-blocco-canali) | Blocca solo alcuni canali (scelti da un menu) o il gruppo salvato. |
| [`/mod-canali blocco stato`](#mod-canali-blocco-stato) | Mostra se c'e' un blocco attivo, da quando e quando finisce. |
| [`/mod-canali blocco togli`](#mod-canali-blocco-togli) | Riapre il server com'era prima del blocco. |
| [`/mod-canali clear`](#mod-canali-clear) | Cancella un numero di messaggi, con filtri opzionali. |
| [`/mod-canali esporta-chat`](#mod-canali-esporta-chat) | Manda in un file di testo gli ultimi messaggi di un canale (solo a te). |
| [`/mod-canali espressione`](#mod-canali-espressione) | Aggiungi un'emoji o uno sticker al server da un file o da un'emoji. |
| [`/mod-canali lock`](#mod-canali-lock) | Blocca la possibilità di scrivere in un canale. |
| [`/mod-canali reazioni`](#mod-canali-reazioni) | Toglie le reazioni dagli ultimi messaggi di un canale, senza cancellarli. |
| [`/mod-canali slowmode`](#mod-canali-slowmode) | Slowmode di un canale o di una categoria. Senza valori: mostra i canali con slowmode. |
| [`/mod-canali thread`](#mod-canali-thread) | Crea, archivia o elimina un thread. |
| [`/mod-canali unlock`](#mod-canali-unlock) | Sblocca la possibilità di scrivere in un canale. |
| [`/mod-canali vocale dove`](#mod-canali-vocale-dove) | Mostra in quale vocale è un membro, e chiedi un avviso quando entra. |
| [`/mod-canali vocale muta`](#mod-canali-vocale-muta) | Silenzia o riattiva il microfono di un membro in vocale. |
| [`/mod-canali vocale scollega`](#mod-canali-vocale-scollega) | Scollega un membro dal vocale. |
| [`/mod-canali vocale sordina`](#mod-canali-vocale-sordina) | Sordina o riattiva l'audio di un membro in vocale. |
| [`/mod-canali vocale sposta`](#mod-canali-vocale-sposta) | Sposta un membro in un altro vocale. |
| [`/mod-canali vocale sposta-tutti`](#mod-canali-vocale-sposta-tutti) | Sposta tutti i membri di un vocale in un altro. |

## mod-sanzioni

### /mod-sanzioni applica

Dà la sanzione di un motivo pronto, che puoi cambiare prima di confermare.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni applica membro:@utente motivo:testo`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Il membro da sanzionare (membro) |  |
| `motivo` | sì | Un motivo pronto del server (scegli dal completamento) (testo) | da 3 a 512 caratteri |

**Quando dice di no, o avvisa:**

- Scegli un motivo pronto con una sanzione di base dal completamento. Puoi darla con `/mod-casi motivi modifica`.
- Kick e ban li dà chi ha il ruolo di `/mod-ban`. Scegli un'altra sanzione o chiedi a chi può.

### /mod-sanzioni libera

Toglie la quarantena a un membro e gli ridà i ruoli di prima.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni libera member:@utente`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da liberare (membro) |  |
| `reason` | no | Motivo (testo) | da 3 a 512 caratteri |

**Quando dice di no, o avvisa:**

- … non è in quarantena a mano.
- Non sono riuscito a sistemare i ruoli: controlla i miei permessi e la posizione del mio ruolo.
- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.
- Non riesco a verificare i tuoi permessi in questo server.

### /mod-sanzioni massa timeout

Mette in timeout più membri insieme (max 28 giorni).

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni massa timeout utenti:testo duration:testo`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utenti` | sì | ID o menzioni separati da spazi (al massimo 50) (testo) | da 1 a 1500 caratteri |
| `duration` | sì | Durata, es. 10m, 2h, 1d (max 28d) (testo) | da 1 a 20 caratteri |
| `reason` | no | Motivo del timeout (testo) | da 3 a 512 caratteri |

**Quando dice di no, o avvisa:**

- Il timeout nativo di Discord non può superare i 28 giorni.
- `…`: Discord ha rifiutato
- Non ho trovato utenti: scrivi ID o menzioni separati da spazi.
- Hai già usato questo comando … volte nell'ultima ora: riprova più tardi.
- non riesco a leggere il membro da Discord
- proprietario del server
- non riesco a verificare i tuoi permessi

### /mod-sanzioni massa warn

Assegna un warn a più membri insieme.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni massa warn utenti:testo`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utenti` | sì | ID o menzioni separati da spazi (al massimo 50) (testo) | da 1 a 1500 caratteri |
| `reason` | no | Motivo del warn (testo) | da 3 a 512 caratteri |

**Quando dice di no, o avvisa:**

- Non ho trovato utenti: scrivi ID o menzioni separati da spazi.
- Hai già usato questo comando … volte nell'ultima ora: riprova più tardi.
- non riesco a leggere il membro da Discord
- proprietario del server
- non riesco a verificare i tuoi permessi
- … dai warn in massa kick e ban non partono: decidi tu.
- … non l'ho applicato: ….
- … c'è già un timeout più lungo: resta quello.
- … non ci sono riuscito: controlla i miei permessi.

### /mod-sanzioni mute

Silenzia un membro con un ruolo dedicato (alternativa al timeout).

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni mute member:@utente`
- **Scorciatoia:** `/mute`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da silenziare (membro) |  |
| `reason` | no | Motivo del mute (testo) | da 3 a 512 caratteri |
| `durata` | no | Per quanto tempo (es. 2h, 3d). Vuoto: finché non lo togli (max 1 anno) (testo) | da 1 a 20 caratteri |
| `hardmute` | no | Toglie anche tutti gli altri ruoli e li ridà alla fine del mute (sì o no) |  |
| `vocale` | no | Se è in vocale: lascialo, scollegalo o spostalo (default: niente) (testo) | scegli tra: niente, scollega, sposta |
| `canale_vocale` | no | Il vocale dove spostarlo (serve con «sposta») (canale) | tipo: vocale, palco |
| `dm` | no | Mandare il DM all'utente? Vuoto: come impostato per il server (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non sono riuscito a creare il ruolo mute: controlla i miei permessi e che il server non abbia già 250 ruoli.
- Un mute a tempo dura al massimo un anno. Per un mute senza fine lascia la durata vuota.
- Non sono riuscito ad assegnare il ruolo mute: controlla i miei permessi e la posizione del mio ruolo.
- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.
- Il mute c'è, ma non sono riuscito a scollegare o spostare il membro dal vocale.
- Non riesco a verificare i tuoi permessi in questo server.
- Con «sposta» devi scegliere il vocale di arrivo.
- Per scollegare o spostare serve il permesso «Spostare i membri», a te e al bot.

### /mod-sanzioni nick

Cambia o azzera il soprannome di un membro.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni nick membro:@utente`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Il membro (membro) |  |
| `nuovo` | no | Il nuovo soprannome (da 1 a 32 caratteri). Vuoto: torna al nome normale (testo) | da 1 a 32 caratteri |

**Quando dice di no, o avvisa:**

- Ti serve il permesso «Gestire i soprannomi».
- Al bot serve il permesso «Gestire i soprannomi».
- Discord non ha accettato il cambio di soprannome.
- Non riesco a verificare i tuoi permessi in questo server.

### /mod-sanzioni opzioni aspetto

Sceglie colore e icona di un tipo di caso nel log di moderazione.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni opzioni aspetto tipo:warn`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tipo` | sì | Il tipo di caso (testo) | scegli tra: warn, timeout, mute, kick, ban, tempban, softban, isolamento, quarantena |
| `colore` | no | Colore, per esempio #c24a3a; «nessuno» toglie la scelta (testo) | da 4 a 7 caratteri |
| `icona` | no | Emoji davanti al titolo; «nessuno» toglie la scelta (testo) | da 1 a 60 caratteri |

**Quando dice di no, o avvisa:**

- Le opzioni le cambia chi ha «Gestire il server».

### /mod-sanzioni opzioni avvisi

Scrive l'avviso delle sanzioni in un canale invece che nel messaggio privato.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni opzioni avvisi`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Il canale degli avvisi (vuoto: si torna al messaggio privato) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Nel canale … mi servono i permessi di vedere, scrivere e mettere embed.
- Le opzioni le cambia chi ha «Gestire il server».

### /mod-sanzioni opzioni azioni

Dà a un ruolo il permesso di una sola azione di moderazione (o lo toglie).

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni opzioni azioni`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | no | Il ruolo. Vuoto: mostra chi ha già permessi (ruolo) |  |
| `azione` | no | L'azione. Vuoto con «togli»: le toglie tutte a quel ruolo (testo) | scegli tra: warn, timeout, mute, quarantena, shadowban, kick, ban, tempban, softban, unban, verifica |
| `togli` | no | Sì: toglie il permesso invece di darlo (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nessun ruolo ha permessi per singola azione.
- Permessi tolti: ….
- Scegli quale azione dare a questo ruolo.
- Le opzioni le cambia chi ha «Gestire il server».

### /mod-sanzioni opzioni dm

Sceglie se l'utente riceve un DM per un tipo di azione.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni opzioni dm azione:Warn attivo:True`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Il tipo di azione (testo) | scegli tra: Warn, Kick, Ban, Tempban, Softban, Timeout, Mute con ruolo |
| `attivo` | sì | Mandare il DM? (sì o no) |  |
| `testo` | no | Sì: apre una finestra per scrivere il testo del DM di questa azione (vuoto: messaggio di base) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Le opzioni le cambia chi ha «Gestire il server».

### /mod-sanzioni opzioni imposta

Messaggi al ban, timeout, casi esterni, avvisi. Vuoto: mostra le opzioni.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni opzioni imposta`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `giorni_ban` | no | Giorni di messaggi cancellati quando il ban non li dice (0-7) (numero intero) | da 0 a 7 |
| `durata_timeout` | no | Durata del timeout quando non la scrivi, es. 10m, 1h; «no» per toglierla (testo) | da 1 a 20 caratteri |
| `casi_esterni` | no | Crea un caso anche per ban, kick e timeout fatti dal menu di Discord o da altri bot (sì o no) |  |
| `avviso_warn` | no | Avvisa lo staff quando chi riceve un warn ne ha già questi (0 = spento) (numero intero) | da 0 a 200 |
| `avviso_rientro` | no | Avvisa lo staff quando rientra nel server chi ha dei casi (sì o no) |  |
| `scadenza_automod` | no | Dopo quanti giorni i casi dell'AutoMod non contano più (0 = mai) (numero intero) | da 0 a 200 |
| `motivo_obbligatorio` | no | Il motivo delle sanzioni è obbligatorio (sì) o si può omettere (no) (sì o no) |  |
| `anonimo` | no | Nei messaggi privati delle sanzioni scrivi «Staff di <server>» invece del nome del moderatore (sì o no) |  |
| `utente_vede_casi` | no | Ogni utente vede i propri casi con /utility mie-sanzioni (sì o no) |  |
| `conferma` | no | Prima di sanzionare chiede «Conferma» o «Annulla» (solo a chi comanda) (sì o no) |  |
| `risposte` | no | Come risponde il bot dopo una sanzione: normale, compatta o cancellata dopo qualche secondo (testo) | scegli tra: Normale, Compatta (una riga), Cancella dopo qualche secondo |
| `risposte_secondi` | no | Se cancellata dopo: dopo quanti secondi (5-300) (numero intero) | da 5 a 300 |

**Quando dice di no, o avvisa:**

- La durata del timeout va da 1 minuto a 28 giorni.
- Le opzioni le cambia chi ha «Gestire il server».

### /mod-sanzioni opzioni memoria

Accende lo storico dei nomi e il soprannome e il mute vocale ridati a chi rientra.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni opzioni memoria`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nomi` | no | Tiene i nomi e i soprannomi di ogni membro per 90 giorni (si legge con /mod-casi nomi) (sì o no) |  |
| `persistenza` | no | Chi esce e rientra entro 30 giorni riprende il soprannome e il mute vocale (sì o no) |  |
| `registro_chat` | no | Con warn, timeout, kick e ban salva gli ultimi 100 messaggi del canale (30 giorni) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Le opzioni le cambia chi ha «Gestire il server».

### /mod-sanzioni opzioni muto

Sceglie o crea il ruolo del mute e rimette il blocco su tutti i canali.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni opzioni muto`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | no | Un ruolo che c'è già, da usare per il mute (ruolo) |  |
| `nome_nuovo` | no | Oppure crea un ruolo nuovo con questo nome (testo) | da 1 a 100 caratteri |
| `aggiorna` | no | Rimette il blocco del mute sui canali che non l'hanno (fino a 500) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Scegli un ruolo che c'è già oppure un nome per crearne uno nuovo, non tutti e due.
- Mi manca il permesso «Gestire i ruoli».
- Mi manca il permesso «Gestire i canali».
- Nessun ruolo mute scelto. Il primo mute ne crea uno, oppure indicane uno qui.
- Non sono riuscito a creare il ruolo: controlla i miei permessi e il numero di ruoli.
- Le opzioni le cambia chi ha «Gestire il server».

### /mod-sanzioni quarantena

Toglie i ruoli a un membro e gli dà il ruolo di quarantena (anche a tempo).

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni quarantena member:@utente`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da mettere in quarantena (membro) |  |
| `reason` | no | Motivo della quarantena (testo) | da 3 a 512 caratteri |
| `durata` | no | Per quanto tempo (es. 2h, 3d). Vuoto: finché non lo liberi (max 1 anno) (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Mi manca il permesso «Gestire i ruoli».
- Non sono riuscito a mettere in quarantena: controlla i miei permessi e il mio ruolo. Non è cambiato niente.
- La durata va da 1 minuto a 1 anno.
- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.
- Non riesco a verificare i tuoi permessi in questo server.

### /mod-sanzioni shadowban canali

Sceglie o crea i due canali dedicati dello shadowban.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni shadowban canali`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | no | Il canale di testo dedicato. Vuoto: quello già scelto, o ne creo uno (canale) | tipo: testo, annunci |
| `vocale` | no | Il canale vocale dedicato. Vuoto: quello già scelto, o ne creo uno (canale) | tipo: vocale, palco |

**Quando dice di no, o avvisa:**

- Mi mancano i permessi «Gestire i ruoli» e «Gestire i canali».
- Non sono riuscito a preparare il ruolo e i canali dello shadowban: controlla i miei permessi.
- Non puoi scegliere questo canale: ti serve «Gestisci canali» su ciascun canale che scegli.

### /mod-sanzioni shadowban dai

Toglie ai membri ogni canale tranne due dedicati (anche a tempo).

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni shadowban dai member:@utente`
- **Scorciatoia:** `/shadowban`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da mettere in shadowban (membro) |  |
| `reason` | no | Motivo dello shadowban (testo) | da 3 a 512 caratteri |
| `durata` | no | Per quanto tempo (es. 2h, 3d). Vuoto: finché non lo togli (max 1 anno) (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Mi mancano i permessi «Gestire i ruoli» e «Gestire i canali».
- … è già in shadowban.
- Non sono riuscito a mettere in shadowban: controlla i miei permessi e il mio ruolo. Non è cambiato niente.
- La durata va da 1 minuto a 1 anno.
- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.
- Non riesco a verificare i tuoi permessi in questo server.

### /mod-sanzioni shadowban togli

Toglie lo shadowban e ridà i ruoli di prima.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni shadowban togli member:@utente`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da liberare (membro) |  |
| `reason` | no | Motivo (testo) | da 3 a 512 caratteri |

**Quando dice di no, o avvisa:**

- … non è in shadowban.
- Non sono riuscito a sistemare i ruoli: controlla i miei permessi e la posizione del mio ruolo.
- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.
- Non riesco a verificare i tuoi permessi in questo server.

### /mod-sanzioni timeout

Mette in timeout un membro (max 28 giorni).

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni timeout member:@utente`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da mettere in timeout (membro) |  |
| `reason` | no | Motivo del timeout (anche un motivo pronto) (testo) | da 3 a 512 caratteri |
| `duration` | no | Durata, es. 10m, 1h, 7d (max 28 giorni). Vuoto: quella di /mod-sanzioni opzioni (testo) | da 1 a 20 caratteri |
| `dm` | no | Mandare il DM all'utente? Vuoto: come impostato per il server (sì o no) |  |
| `appello` | no | No: timeout senza possibilità di appello (vale se il server accetta appelli per i timeout) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Il timeout nativo di Discord non può superare i 28 giorni. Per durate più lunghe usa `/mod-ban tempban` se l'intento è allontanare l'utente dal server.
- Scrivi una durata, oppure impostane una predefinita con ``/mod-sanzioni opzioni imposta` durata_timeout:`.
- Non sono riuscito a mettere in timeout questo utente: controlla i miei permessi e la posizione del mio ruolo.
- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.
- Non riesco a verificare i tuoi permessi in questo server.

### /mod-sanzioni unmute

Rimuove il ruolo mute da un membro.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni unmute member:@utente`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da cui rimuovere il mute (membro) |  |
| `reason` | no | Motivo (testo) | da 3 a 512 caratteri |

**Quando dice di no, o avvisa:**

- Nessun ruolo mute configurato su questo server.
- … non ha il ruolo mute.
- Non sono riuscito a sistemare i ruoli: controlla i miei permessi e la posizione del mio ruolo.
- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.
- Non riesco a verificare i tuoi permessi in questo server.

### /mod-sanzioni untimeout

Rimuove il timeout da un membro.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni untimeout member:@utente`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da cui rimuovere il timeout (membro) |  |

**Quando dice di no, o avvisa:**

- Non sono riuscito a rimuovere il timeout da questo utente: controlla i miei permessi.
- Non riesco a verificare i tuoi permessi in questo server.

### /mod-sanzioni warn

Assegna un warn a un membro.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni warn member:@utente`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da avvisare (membro) |  |
| `reason` | no | Motivo del warn (anche un motivo pronto) (testo) | da 3 a 512 caratteri |
| `dm` | no | Mandare il DM all'utente? Vuoto: come impostato per il server (sì o no) |  |

**Quando dice di no, o avvisa:**

- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.
- … dai warn in massa kick e ban non partono: decidi tu.
- … non l'ho applicato: ….
- … c'è già un timeout più lungo: resta quello.
- … non ci sono riuscito: controlla i miei permessi.
- Non riesco a verificare i tuoi permessi in questo server.

## mod-ban

### /mod-ban appelli canale

Sceglie il canale staff per gli appelli (vuoto per spegnerli).

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Si scrive:** `/mod-ban appelli canale`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | no | Il canale dove arrivano gli appelli; vuoto = appelli spenti (canale) | tipo: testo, annunci |

### /mod-ban appelli elenco

Mostra gli ultimi appelli del server.

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Si scrive:** `/mod-ban appelli elenco`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `stato` | no | Solo gli appelli in questo stato (testo) | scegli tra: Aperti, Accettati, Rifiutati |

**Quando dice di no, o avvisa:**

- Nessun appello.

### /mod-ban appelli timeout

Accende o spegne gli appelli anche per i timeout.

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Si scrive:** `/mod-ban appelli timeout attivo:True`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | sì | Sì: il messaggio privato di un timeout porta il bottone «Fai appello» (sì o no) |  |

### /mod-ban ban

Banna permanentemente un membro.

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Si scrive:** `/mod-ban ban member:@utente`
- **Scorciatoia:** `/ban`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da bannare (membro) |  |
| `reason` | no | Motivo del ban (testo) | da 3 a 512 caratteri |
| `delete_message_days` | no | Giorni di messaggi da cancellare (0-7). Vuoto: quelli di /mod-sanzioni opzioni (numero intero) | da 0 a 7 |
| `dm` | no | Mandare il DM all'utente? Vuoto: come impostato per il server (sì o no) |  |
| `appello` | no | No: ban senza possibilità di appello (niente bottone nel messaggio privato) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non sono riuscito a bannare questo utente: controlla i miei permessi e la posizione del mio ruolo.
- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.
- Non riesco a verificare i tuoi permessi in questo server.

### /mod-ban cerca

Cerca tra i ban del server per nome, ID o motivo.

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Si scrive:** `/mod-ban cerca testo:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | sì | Parte del nome, l'ID o una parola del motivo (testo) | da 1 a 100 caratteri |
| `aggiorna` | no | Rilegge i ban da Discord (di base si usa l'elenco di 5 minuti fa) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nessun ban corrisponde a «…».
- Non riesco a leggere l'elenco dei ban da Discord. Riprova tra poco.

### /mod-ban kick

Espelle un membro dal server.

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Si scrive:** `/mod-ban kick member:@utente`
- **Scorciatoia:** `/kick`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da espellere (membro) |  |
| `reason` | no | Motivo dell'espulsione (anche un motivo pronto) (testo) | da 3 a 512 caratteri |
| `cancella_messaggi` | no | Cancella i suoi ultimi N messaggi in questo canale (0-100, solo quelli di meno di 14 giorni) (numero intero) | da 0 a 100 |
| `dm` | no | Mandare il DM all'utente? Vuoto: come impostato per il server (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non sono riuscito a espellere questo utente: controlla i miei permessi e la posizione del mio ruolo.
- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.
- Non riesco a verificare i tuoi permessi in questo server.
- Qui non posso cancellare messaggi: usa il comando in un canale di testo.

### /mod-ban massa ban

Banna più utenti insieme, anche fuori dal server (ID o menzioni).

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Si scrive:** `/mod-ban massa ban utenti:testo`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utenti` | sì | ID o menzioni separati da spazi (al massimo 50) (testo) | da 1 a 1500 caratteri |
| `reason` | no | Motivo del ban (testo) | da 3 a 512 caratteri |
| `delete_message_days` | no | Giorni di messaggi da cancellare (0-7). Vuoto: quelli di /mod-sanzioni opzioni (numero intero) | da 0 a 7 |

**Quando dice di no, o avvisa:**

- Non ho trovato utenti: scrivi ID o menzioni separati da spazi.
- Hai già usato questo comando … volte nell'ultima ora: riprova più tardi.
- non riesco a leggere il membro da Discord
- proprietario del server
- non riesco a verificare i tuoi permessi

### /mod-ban massa entrati

Banna o espelle chi è entrato negli ultimi minuti (dopo una conferma).

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Si scrive:** `/mod-ban massa entrati minuti:10 azione:Espelli`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `minuti` | sì | Entrati negli ultimi quanti minuti (1-1440) (numero intero) | da 1 a 1440 |
| `azione` | sì | Cosa fare a chi è entrato (testo) | scegli tra: Espelli, Banna |
| `reason` | no | Motivo (anche un motivo pronto) (testo) | da 3 a 512 caratteri |

**Quando dice di no, o avvisa:**

- Per questa azione serve il permesso «…», a te e al bot.
- Nessuno è entrato negli ultimi … minuti (o sono tutti protetti).
- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.
- proprietario del server
- non riesco a verificare i tuoi permessi

### /mod-ban massa invito

Banna o espelle chi è entrato con un certo invito (dopo una conferma).

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Si scrive:** `/mod-ban massa invito codice:testo azione:Espelli`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | sì | Il codice dell'invito (testo) | da 2 a 40 caratteri |
| `azione` | sì | Cosa fare a chi è entrato (testo) | scegli tra: Espelli, Banna |
| `reason` | no | Motivo (anche un motivo pronto) (testo) | da 3 a 512 caratteri |

**Quando dice di no, o avvisa:**

- Per questa azione serve il permesso «…», a te e al bot.
- Nessun membro presente è entrato con l'invito `…` (o sono tutti protetti).
- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.
- proprietario del server
- non riesco a verificare i tuoi permessi

### /mod-ban massa kick

Espelle più membri insieme (ID o menzioni).

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Si scrive:** `/mod-ban massa kick utenti:testo`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utenti` | sì | ID o menzioni separati da spazi (al massimo 50) (testo) | da 1 a 1500 caratteri |
| `reason` | no | Motivo dell'espulsione (testo) | da 3 a 512 caratteri |

**Quando dice di no, o avvisa:**

- `…`: Discord ha rifiutato
- Non ho trovato utenti: scrivi ID o menzioni separati da spazi.
- Hai già usato questo comando … volte nell'ultima ora: riprova più tardi.
- non riesco a leggere il membro da Discord
- proprietario del server
- non riesco a verificare i tuoi permessi

### /mod-ban massa unban

Toglie il ban a più utenti insieme (ID).

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Si scrive:** `/mod-ban massa unban utenti:testo`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utenti` | sì | ID separati da spazi (al massimo 50) (testo) | da 1 a 1500 caratteri |
| `reason` | no | Motivo dello sblocco (testo) | da 3 a 512 caratteri |

**Quando dice di no, o avvisa:**

- `…`: non è bannato
- `…`: Discord ha rifiutato
- Non ho trovato utenti: scrivi ID o menzioni separati da spazi.
- Hai già usato questo comando … volte nell'ultima ora: riprova più tardi.

### /mod-ban softban

Banna e sbanna subito un membro, per cancellarne i messaggi recenti.

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Si scrive:** `/mod-ban softban member:@utente`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da softban (membro) |  |
| `reason` | no | Motivo del softban (testo) | da 3 a 512 caratteri |
| `delete_message_days` | no | Giorni di messaggi da cancellare (1-7, default 1) (numero intero) | da 1 a 7 |
| `dm` | no | Mandare il DM all'utente? Vuoto: come impostato per il server (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non sono riuscito a fare il softban di questo utente: controlla i miei permessi e la posizione del mio ruolo.
- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.
- Non riesco a verificare i tuoi permessi in questo server.

### /mod-ban tempban

Banna un membro per una durata definita.

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Si scrive:** `/mod-ban tempban member:@utente duration:testo`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da bannare temporaneamente (membro) |  |
| `duration` | sì | Durata, es. 7d, 12h, 30m (testo) | da 1 a 20 caratteri |
| `reason` | no | Motivo del ban (testo) | da 3 a 512 caratteri |
| `modo` | no | Fuori dal server, fuori con invito e ruoli al rientro, oppure isolamento (testo) | scegli tra: Fuori dal server, Fuori, con invito e ruoli al rientro, Isolamento: resta, vede un solo canale |
| `giorni_messaggi` | no | Giorni di messaggi da cancellare (0-7). Vuoto: quelli di /mod-sanzioni opzioni (numero intero) | da 0 a 7 |
| `dm` | no | Mandare il DM all'utente? Vuoto: come impostato per il server (sì o no) |  |
| `appello` | no | No: tempban senza possibilità di appello (niente bottone nel messaggio privato) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non sono riuscito a bannare questo utente: controlla i miei permessi e la posizione del mio ruolo.
- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.
- Non sono riuscito a preparare ruolo e canale di isolamento: controlla i miei permessi.
- Non posso creare un invito di rientro (nessun canale me lo permette) e l'utente non ha autorizzato il rientro automatico: non banno. Dammi «Creare invito» su un canale, oppure usa un'altra modalità.
- Non riesco a verificare i tuoi permessi in questo server.

### /mod-ban unban

Rimuove il ban da un utente.

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Si scrive:** `/mod-ban unban user_id:testo`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `user_id` | sì | ID Discord dell'utente da sbannare (scrivi il nome per cercarlo tra i ban) (testo) | da 1 a 25 caratteri |
| `reason` | no | Motivo dello sblocco (testo) | da 3 a 512 caratteri |

**Quando dice di no, o avvisa:**

- ID utente non valido.
- Questo utente non risulta bannato.
- Utente `…` liberato dall'isolamento.
- Non sono riuscito a sbannare questo utente: controlla i miei permessi.
- Non sono riuscito a liberare l'utente: controlla i miei permessi.
- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.

## mod-casi

### /mod-casi avvisi azzera

Toglie tutti i warn attivi di un membro (serve «Gestire il server»).

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi avvisi azzera member:@utente`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro a cui azzerare i warn (membro) |  |

### /mod-casi avvisi azzera-tutti

Toglie i warn attivi di tutto il server (serve «Gestire il server»).

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi avvisi azzera-tutti conferma:10`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `conferma` | sì | Scrivi quanti warn attivi ha il server adesso (lo vedi con /mod-casi avvisi elenco) (numero intero) | da 0 a 2147483647 |

**Quando dice di no, o avvisa:**

- Il numero non è giusto: il server ha … warn attivi. Riscrivilo per confermare.

### /mod-casi avvisi classifica

I membri con più warn attivi.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi avvisi classifica`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessun warn attivo sul server.

### /mod-casi avvisi elenco

Tutti i warn attivi del server, a pagine.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi avvisi elenco`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessun warn attivo sul server.

### /mod-casi avvisi togli

Toglie un singolo warn (per numero di caso).

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi avvisi togli case_number:10`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `case_number` | sì | Il numero del caso di tipo warn (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Il caso #… non esiste o non è un warn.
- Non puoi togliere i warn dati a te stesso: chiedi a un altro moderatore.
- Questo warn è già stato tolto.

### /mod-casi carico

Carico dello staff e turni proposti. Solo amministratori, mai pubblico.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi carico`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `giorni` | no | Quanti giorni guardare, da 1 a 90 (di base 30) (numero intero) | da 1 a 90 |

### /mod-casi caso attive

Sanzioni ancora in corso: tempban, timeout, mute, lock a tempo.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi caso attive`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

### /mod-casi caso chat

Manda il registro degli ultimi messaggi del canale salvato con un caso.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi caso chat numero:10`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero del caso (numero intero) | da 1 a 2147483647 |
| `archivio` | no | Sì: l'archivio dei messaggi dell'utente (3 giorni) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Per questo caso non c'è un registro della chat (spento, scaduto dopo 30 giorni o caso senza canale).
- Per questo caso non c'è un archivio dei messaggi (nessun messaggio cancellato o modificato dall'utente nei 3 giorni prima).

### /mod-casi caso classifica-staff

Classifica dei moderatori per numero di azioni, o casi di uno solo.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi caso classifica-staff`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `moderatore` | no | Se indicato, mostra i suoi ultimi casi invece della classifica (membro) |  |
| `tipo` | no | Con un moderatore: solo questo tipo di caso (testo) | scegli tra: Warn, Kick, Ban, Tempban, Softban, Timeout, Mute (ruolo), Isolamento |

**Quando dice di no, o avvisa:**

- Nessun caso fatto da ….
- Ancora nessun caso registrato.

### /mod-casi caso durata

Cambia la durata di un tempban, di un timeout o di un mute ancora in corso.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi caso durata case_number:10 durata:testo`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `case_number` | sì | Il numero del caso (numero intero) | da 1 a 2147483647 |
| `durata` | sì | La nuova durata, contata da adesso (es. 2h, 7d) (testo) | da 2 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Nessun caso #… trovato su questo server.
- Per cambiare questa durata ti serve lo stesso permesso della sanzione (bannare, timeout o gestire i ruoli).
- Il membro non è nel server: il timeout non si può cambiare.
- Non sono riuscito a cambiare la durata: controlla i miei permessi e la posizione del mio ruolo.
- Non riesco a verificare i tuoi permessi in questo server.

### /mod-casi caso elimina

Elimina un caso (serve «Gestire il server»).

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi caso elimina case_number:10`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `case_number` | sì | Il numero del caso da eliminare (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Nessun caso #… trovato su questo server.

### /mod-casi caso esporta

Manda in un file di testo i casi e le note di un membro.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi caso esporta utente:@utente`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | Il membro (anche se ha lasciato il server) (membro) |  |

**Quando dice di no, o avvisa:**

- Questo utente non ha casi né note.

### /mod-casi caso motivo

Cambia il motivo di un caso già registrato.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi caso motivo case_number:10 reason:testo`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `case_number` | sì | Il numero del caso (numero intero) | da 1 a 2147483647 |
| `reason` | sì | Il nuovo motivo (anche un motivo pronto) (testo) | da 3 a 512 caratteri |

**Quando dice di no, o avvisa:**

- Nessun caso #… trovato su questo server.
- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.

### /mod-casi caso nascondi

Nasconde un caso (non conta in classifiche e avvisi) o lo riattiva.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi caso nascondi case_number:10`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `case_number` | sì | Il numero del caso (numero intero) | da 1 a 2147483647 |
| `nascosto` | no | Sì per nascondere, no per riattivare (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nessun caso #… trovato su questo server.

### /mod-casi caso prova

Allega una prova (immagine, PDF o TXT) a un caso; senza file mostra quelle già allegate.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi caso prova numero:10`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero del caso (numero intero) | da 1 a 2147483647 |
| `file` | no | La prova: immagine, PDF o TXT fino a 10 MiB (al massimo 5 per caso) (file) |  |

**Quando dice di no, o avvisa:**

- Nessun caso #… trovato su questo server.
- Il caso #… non ha prove.

### /mod-casi caso registra

Registra un caso senza eseguire l'azione (sanzione data fuori dal bot).

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi caso registra utente:@utente tipo:Warn reason:testo`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | L'utente sanzionato (anche fuori dal server) (membro) |  |
| `tipo` | sì | Che sanzione è stata data (testo) | scegli tra: Warn, Kick, Ban, Tempban, Softban, Timeout, Mute (ruolo), Isolamento |
| `reason` | sì | Motivo della sanzione (testo) | da 3 a 512 caratteri |
| `a_nome_di` | no | Il moderatore che l'ha data, se non sei tu (serve «Gestire il server») (membro) |  |

**Quando dice di no, o avvisa:**

- Il motivo deve avere almeno 3 caratteri significativi.
- Non riesco a verificare i tuoi permessi in questo server.

### /mod-casi caso storico

Mostra lo storico casi di un membro.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi caso storico member:@utente`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro di cui vedere lo storico (membro) |  |
| `tipo` | no | Mostra solo un tipo di caso (warn, ban, kick...) (testo) | scegli tra: Warn, Kick, Ban, Tempban, Softban, Timeout, Mute (ruolo), Isolamento |

**Quando dice di no, o avvisa:**

- Nessun caso registrato per ….

### /mod-casi caso vedi

Mostra i dettagli di un singolo caso.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi caso vedi case_number:10`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `case_number` | sì | Il numero del caso da visualizzare (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Nessun caso #… trovato su questo server.

### /mod-casi invito

Mostra cosa c'è dietro un invito: server, canale, chi l'ha creato.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi invito codice:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | sì | Il codice o il link dell'invito (testo) | da 2 a 120 caratteri |

**Quando dice di no, o avvisa:**

- Questo non sembra un codice o un link di invito.
- Questo invito non esiste o è scaduto.
- Discord non risponde per questo invito. Riprova tra poco.

### /mod-casi membri

Cerca tra i membri del server con dei filtri.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi membri`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | no | Parte del nome, oppure re:espressione per un'espressione regolare (testo) | da 1 a 105 caratteri |
| `ruolo` | no | Solo chi ha questo ruolo (ruolo) |  |
| `in_vocale` | no | Solo chi è (o non è) in un canale vocale (sì o no) |  |
| `bot` | no | Solo bot (sì) o solo persone (no) (sì o no) |  |
| `entrato_dopo` | no | Entrati dopo questa data (AAAA-MM-GG) (testo) | da 8 a 10 caratteri |
| `account_piu_giovane_di` | no | Account creati da meno di questo tempo, es. 7d, 12h (testo) | da 2 a 12 caratteri |
| `esporta` | no | Manda anche un file CSV con tutti i risultati (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nessun membro corrisponde ai filtri.
- Un filtro non è valido: la data va scritta AAAA-MM-GG, il tempo come 7d o 12h.

### /mod-casi motivi aggiungi

Aggiunge un motivo pronto, da richiamare nel campo «motivo» (serve «Gestire il server»).

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi motivi aggiungi nome:testo testo:testo`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome breve del motivo (fino a 32 caratteri) (testo) | da 1 a 32 caratteri |
| `testo` | sì | Il testo del motivo (da 3 a 512 caratteri) (testo) | da 3 a 512 caratteri |
| `severita` | no | Quanto è grave (D68) (testo) | scegli tra: Lieve, Media, Grave, Gravissima |
| `azione` | no | La sanzione che il bot propone (testo) | scegli tra: Avviso (warn), Timeout, Espulsione (kick), Ban |
| `durata` | no | Durata del timeout proposto, es. 1h, 24h, 7d (max 28 giorni) (testo) | da 1 a 20 caratteri |

### /mod-casi motivi elenco

Mostra i motivi pronti del server.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi motivi elenco`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessun motivo pronto. Aggiungine uno con `/mod-casi motivi aggiungi`.

### /mod-casi motivi modifica

Cambia testo, severità o sanzione di un motivo pronto (serve «Gestire il server»).

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi motivi modifica nome:testo`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il motivo da cambiare (testo) | da 1 a 32 caratteri |
| `testo` | no | Il nuovo testo (da 3 a 512 caratteri) (testo) | da 3 a 512 caratteri |
| `severita` | no | La nuova severità (testo) | scegli tra: Lieve, Media, Grave, Gravissima |
| `azione` | no | La nuova sanzione proposta (testo) | scegli tra: Avviso (warn), Timeout, Espulsione (kick), Ban |
| `durata` | no | Nuova durata del timeout, es. 1h, 24h, 7d (max 28 giorni) (testo) | da 1 a 20 caratteri |

### /mod-casi motivi togli

Toglie un motivo pronto (serve «Gestire il server»).

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi motivi togli nome:testo`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il nome del motivo da togliere (testo) | da 1 a 32 caratteri |

### /mod-casi nomi

Mostra i nomi e i soprannomi che un membro ha avuto.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi nomi utente:@utente`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | Di chi (anche fuori dal server) (membro) |  |

**Quando dice di no, o avvisa:**

- Lo storico dei nomi è spento: si accende con `/mod-sanzioni opzioni memoria`.
- Nessun cambio di nome registrato per questa persona.

### /mod-casi nota aggiungi

Aggiunge una nota su un utente.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi nota aggiungi member:@utente note:testo`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro a cui aggiungere la nota (membro) |  |
| `note` | sì | Testo della nota (testo) | da 1 a 1000 caratteri |
| `file` | no | Una prova: immagine, PDF o TXT fino a 10 MiB (file) |  |

### /mod-casi nota elenca

Elenca le note su un utente.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi nota elenca member:@utente`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro di cui vedere le note (membro) |  |

**Quando dice di no, o avvisa:**

- Nessuna nota per ….

### /mod-casi nota modifica

Cambia il testo di una nota.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi nota modifica nota_id:10 note:testo`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nota_id` | sì | Il numero della nota (numero intero) | da 1 a 2147483647 |
| `note` | sì | Il nuovo testo (testo) | da 1 a 1000 caratteri |

**Quando dice di no, o avvisa:**

- Nessuna nota #… su questo server.

### /mod-casi nota rimuovi

Toglie una nota (il numero è nell'elenco delle note).

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi nota rimuovi nota_id:10`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nota_id` | sì | Il numero della nota (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Nessuna nota #… su questo server.

### /mod-casi nota svuota

Cancella tutte le note di un membro (serve «Gestire il server»).

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi nota svuota member:@utente`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro di cui cancellare le note (membro) |  |

### /mod-casi rischio

Punteggio di rischio di un membro, con i motivi. Solo un aiuto per decidere.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi rischio member:@utente`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da valutare (membro) |  |

### /mod-casi scheda

La scheda di un utente: date, casi, note e rischio (anche fuori dal server).

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi scheda utente:@utente`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | L'utente, anche se non è nel server (membro) |  |

## mod-canali

### /mod-canali blocco attiva

Blocca tutti i canali, gli inviti e gli ingressi del server.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali blocco attiva`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `motivo` | no | Perche' si blocca il server (testo) | da 3 a 512 caratteri |
| `minuti` | no | Il server si riapre da solo dopo questi minuti (al massimo 1440, un giorno) (numero intero) | da 1 a 1440 |
| `nascondi` | no | Nasconde i canali ai membri e crea #server-bloccato con l'avviso (si toglie con lo sblocco) (sì o no) |  |
| `ingressi` | no | Durante il blocco, chi entra viene espulso o bannato (testo) | scegli tra: Espelli, Banna |
| `ruoli` | no | Toglie i permessi pericolosi ai ruoli sotto il bot (si rimettono con lo sblocco) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Per questa scelta serve il permesso «…» a te e a me.
- Errore imprevisto: il blocco potrebbe essere rimasto a meta'. Usa «togli» per riaprire tutto com'era.

### /mod-canali blocco canali

Blocca solo alcuni canali (scelti da un menu) o il gruppo salvato.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali blocco canali`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `gruppo` | no | Sì: blocca il gruppo di canali salvato (senza menu) (sì o no) |  |
| `motivo` | no | Perche' si bloccano (testo) | da 3 a 512 caratteri |
| `minuti` | no | Si riaprono da soli dopo questi minuti (al massimo 1440) (numero intero) | da 1 a 1440 |
| `nascondi` | no | Nasconde i canali invece di chiuderli (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non c'è un gruppo salvato (o i suoi canali non esistono più): scegli i canali dal menu e premi «Salva come gruppo».
- Errore imprevisto: il blocco potrebbe essere rimasto a meta'. Usa «togli» per riaprire tutto com'era.

### /mod-canali blocco stato

Mostra se c'e' un blocco attivo, da quando e quando finisce.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali blocco stato`

### /mod-canali blocco togli

Riapre il server com'era prima del blocco.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali blocco togli`

**Quando dice di no, o avvisa:**

- Errore imprevisto durante la riapertura. Rilancia «togli»: riprende da dove si e' fermato.

### /mod-canali clear

Cancella un numero di messaggi, con filtri opzionali.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali clear amount:10`
- **Modulo da accendere:** Moderazione — Clear avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `amount` | sì | Quanti messaggi controllare (max 1000) (numero intero) | da 1 a 1000 |
| `member` | no | Cancella solo i messaggi di questo utente (membro) |  |
| `bots_only` | no | Cancella solo i messaggi inviati da bot o webhook (sì o no) |  |
| `attachments_only` | no | Cancella solo i messaggi con allegati (sì o no) |  |
| `channel` | no | Il canale da pulire (default: quello attuale) (canale) | tipo: testo, annunci |
| `humans_only` | no | Cancella solo i messaggi di persone (non bot) (sì o no) |  |
| `contains` | no | Cancella solo i messaggi che contengono questo testo (testo) | da 1 a 100 caratteri |
| `not_contains` | no | Cancella solo i messaggi che NON contengono questo testo (testo) | da 1 a 100 caratteri |
| `links_only` | no | Cancella solo i messaggi con link (sì o no) |  |
| `invites_only` | no | Cancella solo i messaggi con inviti Discord (sì o no) |  |
| `embeds_only` | no | Cancella solo i messaggi con embed (sì o no) |  |
| `mentions_only` | no | Cancella solo i messaggi con menzioni (sì o no) |  |
| `role` | no | Cancella solo i messaggi di chi ha questo ruolo (ruolo) |  |
| `skip_pinned` | no | Salta i messaggi fissati (sì o no) |  |
| `tipo` | no | Cancella solo un tipo di messaggi (webhook, iYokai, solo emoji, solo testo, sospetti) (testo) | scegli tra: webhook, iyokai, emoji, solo-testo, sospetti |
| `modo` | no | Come cercare il testo di «contains» (default: contiene) (testo) | scegli tra: contiene, inizia, finisce, uguale, regex |
| `dopo` | no | Solo i messaggi dopo questo (ID o link, dello stesso canale) (testo) | da 1 a 100 caratteri |
| `prima` | no | Solo i messaggi prima di questo (ID o link, dello stesso canale) (testo) | da 1 a 100 caratteri |
| `piu_vecchi_di` | no | Solo i messaggi più vecchi di questa durata (es. 2h, 3d) (testo) | da 1 a 20 caratteri |
| `piu_nuovi_di` | no | Solo i messaggi più nuovi di questa durata (es. 30m) (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Questo comando funziona solo su canali testuali.
- Non hai il permesso «Gestire i messaggi» in ….
- «Solo bot» e «solo persone» insieme non cancellano niente.
- Non sono riuscito a cancellare i messaggi: controlla i miei permessi in questo canale.

### /mod-canali esporta-chat

Manda in un file di testo gli ultimi messaggi di un canale (solo a te).

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali esporta-chat quanti:10`
- **Modulo da accendere:** Moderazione — Clear avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `quanti` | sì | Quanti messaggi salvare (da 1 a 1000) (numero intero) | da 1 a 1000 |
| `canale` | no | Il canale da salvare (default: quello attuale) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Questo comando funziona solo su canali testuali.
- Non hai il permesso «Gestire i messaggi» in ….
- Mi manca il permesso di leggere i messaggi di ….

### /mod-canali espressione

Aggiungi un'emoji o uno sticker al server da un file o da un'emoji.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali espressione tipo:emoji nome:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tipo` | sì | Emoji o sticker (testo) | scegli tra: emoji, sticker |
| `nome` | sì | Il nome (emoji: lettere, numeri e _, da 2 a 32; sticker: da 2 a 30 caratteri) (testo) | da 2 a 32 caratteri |
| `file` | no | L'immagine (PNG, JPG o GIF) (file) |  |
| `emoji` | no | Oppure un'emoji di un altro server, scritta qui (testo) | da 1 a 100 caratteri |
| `emoji_associata` | no | Solo sticker: l'emoji che lo richiama (di base 🙂) (testo) | da 1 a 8 caratteri |

### /mod-canali lock

Blocca la possibilità di scrivere in un canale.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali lock`
- **Modulo da accendere:** Moderazione — Controllo canale (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | no | Il canale da bloccare (default: quello attuale) (canale) | tipo: testo, annunci |
| `reason` | no | Motivo del blocco (testo) | da 3 a 512 caratteri |
| `durata` | no | Si sblocca da solo dopo, es. 30m, 2h, 1d (max 30 giorni). Vuoto: finché non lo sblocchi (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Questo comando funziona solo su canali testuali.
- Un lock a tempo dura al massimo 30 giorni.
- Non ho i permessi per modificare questo canale.
- Non hai il permesso «Gestire i canali» in ….

### /mod-canali reazioni

Toglie le reazioni dagli ultimi messaggi di un canale, senza cancellarli.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali reazioni quanti:10`
- **Modulo da accendere:** Moderazione — Clear avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `quanti` | sì | Quanti messaggi controllare (da 1 a 100) (numero intero) | da 1 a 100 |
| `canale` | no | Il canale da pulire (default: quello attuale) (canale) | tipo: testo, annunci |
| `emoji` | no | Toglie solo questa emoji (default: tutte) (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Questo comando funziona solo su canali testuali.
- Non hai il permesso «Gestire i messaggi» in ….
- Mi servono «Gestire i messaggi» e «Leggere la cronologia» in ….

### /mod-canali slowmode

Slowmode di un canale o di una categoria. Senza valori: mostra i canali con slowmode.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali slowmode`
- **Modulo da accendere:** Moderazione — Controllo canale (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `seconds` | no | Secondi di attesa tra un messaggio e l'altro (0 per disattivare, max 21600) (numero intero) | da 0 a 21600 |
| `channel` | no | Il canale su cui applicare lo slowmode (default: quello attuale) (canale) | tipo: testo, annunci |
| `categoria` | no | Applica lo slowmode a tutti i canali di testo di questa categoria (al massimo 50) (canale) | tipo: categoria |
| `lunga` | no | Slowmode oltre le 6 ore, gestito dal bot (da 7h a 7d, es. 2d) (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Scegli «seconds» oppure «lunga», non tutti e due.
- Scegli un canale oppure una categoria, non tutti e due.
- Questa categoria non ha canali di testo.
- Non ho i permessi per modificare questo canale.
- Questo comando funziona solo su canali testuali.
- Un server può avere al massimo … canali con slowmode lungo.
- Lo slowmode lungo va da oltre 6 ore a 7 giorni (es. 2d). Fino a 6 ore usa «seconds».
- Non hai il permesso «Gestire i canali» in ….
- Nessun canale ha lo slowmode.

### /mod-canali thread

Crea, archivia o elimina un thread.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali thread azione:crea`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: crea, archivia, elimina |
| `nome` | no | Il nome del nuovo thread (solo «crea») (testo) | da 1 a 100 caratteri |
| `canale` | no | Il canale dove crearlo (di base quello attuale) (canale) | tipo: testo, annunci |
| `thread` | no | Il thread da archiviare o eliminare (di base quello attuale) (canale) | tipo: thread |

### /mod-canali unlock

Sblocca la possibilità di scrivere in un canale.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali unlock`
- **Modulo da accendere:** Moderazione — Controllo canale (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | no | Il canale da sbloccare (default: quello attuale) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Questo comando funziona solo su canali testuali.
- Non ho i permessi per modificare questo canale.
- Non hai il permesso «Gestire i canali» in ….

### /mod-canali vocale dove

Mostra in quale vocale è un membro, e chiedi un avviso quando entra.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali vocale dove membro:@utente`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | membro (membro) |  |
| `avvisa` | no | sì o no (sì o no) |  |

### /mod-canali vocale muta

Silenzia o riattiva il microfono di un membro in vocale.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali vocale muta membro:@utente`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | membro (membro) |  |
| `attivo` | no | sì o no (sì o no) |  |

**Quando dice di no, o avvisa:**

- Discord non ha accettato la modifica.

### /mod-canali vocale scollega

Scollega un membro dal vocale.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali vocale scollega membro:@utente`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | membro (membro) |  |

**Quando dice di no, o avvisa:**

- Discord non ha accettato la modifica.

### /mod-canali vocale sordina

Sordina o riattiva l'audio di un membro in vocale.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali vocale sordina membro:@utente`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | membro (membro) |  |
| `attivo` | no | sì o no (sì o no) |  |

**Quando dice di no, o avvisa:**

- Discord non ha accettato la modifica.

### /mod-canali vocale sposta

Sposta un membro in un altro vocale.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali vocale sposta membro:@utente canale:#canale`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | membro (membro) |  |
| `canale` | sì | canale (canale) | tipo: vocale, palco |

**Quando dice di no, o avvisa:**

- Discord non ha accettato la modifica.

### /mod-canali vocale sposta-tutti

Sposta tutti i membri di un vocale in un altro.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali vocale sposta-tutti da:#canale a:#canale`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `da` | sì | canale (canale) | tipo: vocale, palco |
| `a` | sì | canale (canale) | tipo: vocale, palco |

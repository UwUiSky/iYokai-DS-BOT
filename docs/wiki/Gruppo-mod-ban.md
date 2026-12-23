<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-mod-ban.md)

# /mod-ban

Tutto ciò che **fa uscire** una persona dal server, i ban a tempo e i ricorsi. Prima di ogni sanzione il bot prova ad avvisare in privato; se la persona ha i messaggi chiusi, la sanzione parte lo stesso e la risposta lo dice.

14 comandi · Categoria: [Moderazione](Comandi-Moderazione.md) · Guida: [Moderazione](Moderazione.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Espellere e bannare](#espellere-e-bannare)**

- [`/mod-ban kick`](#mod-ban-kick): Espelle un membro dal server.
- [`/mod-ban softban`](#mod-ban-softban): Banna e sbanna subito un membro, per cancellarne i messaggi recenti.
- [`/mod-ban tempban`](#mod-ban-tempban): Banna un membro per una durata definita.
- [`/mod-ban ban`](#mod-ban-ban): Banna permanentemente un membro.
- [`/mod-ban unban`](#mod-ban-unban): Rimuove il ban da un utente.
- [`/mod-ban cerca`](#mod-ban-cerca): Cerca tra i ban del server per nome, ID o motivo.

**[Molte persone insieme](#molte-persone-insieme)**

- [`/mod-ban massa ban`](#mod-ban-massa-ban): Banna più utenti insieme, anche fuori dal server (ID o menzioni).
- [`/mod-ban massa kick`](#mod-ban-massa-kick): Espelle più membri insieme (ID o menzioni).
- [`/mod-ban massa unban`](#mod-ban-massa-unban): Toglie il ban a più utenti insieme (ID).
- [`/mod-ban massa entrati`](#mod-ban-massa-entrati): Banna o espelle chi è entrato negli ultimi minuti (dopo una conferma).
- [`/mod-ban massa invito`](#mod-ban-massa-invito): Banna o espelle chi è entrato con un certo invito (dopo una conferma).

**[Ricorsi (appelli)](#ricorsi-appelli)**

- [`/mod-ban appelli canale`](#mod-ban-appelli-canale): Sceglie il canale staff per gli appelli (vuoto per spegnerli).
- [`/mod-ban appelli timeout`](#mod-ban-appelli-timeout): Accende o spegne gli appelli anche per i timeout.
- [`/mod-ban appelli elenco`](#mod-ban-appelli-elenco): Mostra gli ultimi appelli del server.

## Espellere e bannare

Dal più leggero al più pesante: il kick lascia rientrare subito, il softban anche ma pulisce i messaggi, il tempban scade da solo, il ban no.

### /mod-ban kick

**Espelle un membro dal server.**

Fa uscire la persona, che può rientrare con un invito. Se vuoi, cancella anche i suoi messaggi recenti.

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Esempio:** `/mod-ban kick member:@Luca reason:account doppio`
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

### /mod-ban softban

**Banna e sbanna subito un membro, per cancellarne i messaggi recenti.**

Banna e sbanna subito: serve a cancellare in un colpo i messaggi recenti (di base l'ultimo giorno) senza tenere la persona fuori. Se lo sblocco automatico non riesce il bot te lo dice, e si fa a mano con `/mod-ban unban`.

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Esempio:** `/mod-ban softban member:@Luca delete_message_days:3 reason:spam in tutti i canali`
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

**Banna un membro per una durata definita.**

Ban che finisce da solo, anche se nel frattempo il bot si riavvia. Tre modi: **fuori dal server**; **fuori, con invito e ruoli al rientro**; **isolamento**, cioè resta ma vede un canale solo. Per allungarlo o accorciarlo: `/mod-casi caso durata`.

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Esempio:** `/mod-ban tempban member:@Luca duration:7d reason:recidivo`
- **Esempio:** `/mod-ban tempban member:@Luca duration:12h modo:Isolamento: resta, vede un solo canale`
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

### /mod-ban ban

**Banna permanentemente un membro.**

Ban senza scadenza. Puoi scegliere quanti giorni di messaggi cancellare (0-7) e se lasciare la possibilità di ricorso.

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Esempio:** `/mod-ban ban member:@Luca reason:truffa delete_message_days:7`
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

### /mod-ban unban

**Rimuove il ban da un utente.**

Toglie il ban, anche quello a tempo o l'isolamento. Serve l'ID, perché la persona non è nel server: lo trovi con `/mod-ban cerca`. Se il ban era arrivato ad altri server della rete, lo toglie anche lì.

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Esempio:** `/mod-ban unban user_id:123456789012345678 reason:ricorso accolto`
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

### /mod-ban cerca

**Cerca tra i ban del server per nome, ID o motivo.**

Cerca tra i ban per pezzo di nome, ID o parola del motivo. Usa l'elenco letto negli ultimi 5 minuti; con `aggiorna:True` lo rilegge da Discord. Nei server con tantissimi ban la ricerca può non essere completa, e il bot lo scrive.

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Esempio:** `/mod-ban cerca testo:truffa`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | sì | Parte del nome, l'ID o una parola del motivo (testo) | da 1 a 100 caratteri |
| `aggiorna` | no | Rilegge i ban da Discord (di base si usa l'elenco di 5 minuti fa) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nessun ban corrisponde a «…».
- Non riesco a leggere l'elenco dei ban da Discord. Riprova tra poco.

## Molte persone insieme

Per un'ondata di account falsi. Ogni comando ha un tetto e salta sempre lo staff e chi sta sopra il bot.

### /mod-ban massa ban

**Banna più utenti insieme, anche fuori dal server (ID o menzioni).**

Fino a 50 persone per volta, con menzioni o ID: funziona anche su chi non è (o non è più) nel server.

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Esempio:** `/mod-ban massa ban utenti:123456789012345678 876543210987654321 reason:raid`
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

### /mod-ban massa kick

**Espelle più membri insieme (ID o menzioni).**

Come sopra, ma le fa solo uscire.

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Esempio:** `/mod-ban massa kick utenti:@Luca @Sara reason:account doppi`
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

**Toglie il ban a più utenti insieme (ID).**

Toglie il ban a più ID. Chi è in isolamento va liberato uno per uno con `/mod-ban unban`.

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Esempio:** `/mod-ban massa unban utenti:123456789012345678 876543210987654321`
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

### /mod-ban massa entrati

**Banna o espelle chi è entrato negli ultimi minuti (dopo una conferma).**

Il più rapido dopo un raid: prende tutti quelli entrati negli ultimi minuti, dice quanti sono e chiede conferma. Al massimo 200 per volta; se ne restano, ripeti.

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Esempio:** `/mod-ban massa entrati minuti:10 azione:Banna reason:raid`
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

**Banna o espelle chi è entrato con un certo invito (dopo una conferma).**

Come `entrati`, ma sceglie chi è arrivato con un certo invito. Mentre scrivi, il campo propone gli inviti che il bot ha visto usare, con quante persone sono entrate. Al massimo 200 per volta.

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Esempio:** `/mod-ban massa invito codice:abc123 azione:Espelli`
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

## Ricorsi (appelli)

Chi è bannato trova nel messaggio privato il bottone **Fai appello**. Il testo arriva nel canale scelto, con **Accetta** e **Rifiuta**.

### /mod-ban appelli canale

**Sceglie il canale staff per gli appelli (vuoto per spegnerli).**

Sceglie il canale dello staff e accende i ricorsi; senza canale li spegne. Il bottone compare solo nei ban dati **da adesso in poi**.

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Esempio:** `/mod-ban appelli canale channel:#ricorsi`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | no | Il canale dove arrivano gli appelli; vuoto = appelli spenti (canale) | tipo: testo, annunci |

### /mod-ban appelli timeout

**Accende o spegne gli appelli anche per i timeout.**

Permette il ricorso anche contro i timeout. Prima serve il canale.

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Esempio:** `/mod-ban appelli timeout attivo:True`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | sì | Sì: il messaggio privato di un timeout porta il bottone «Fai appello» (sì o no) |  |

### /mod-ban appelli elenco

**Mostra gli ultimi appelli del server.**

Gli ultimi ricorsi con stato e numero di caso. Puoi filtrare, per esempio solo quelli ancora aperti.

- **Chi:** chi ha il permesso «Bannare i membri» o il ruolo ban del bot
- **Dove:** nel server
- **Si scrive:** `/mod-ban appelli elenco`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `stato` | no | Solo gli appelli in questo stato (testo) | scegli tra: Aperti, Accettati, Rifiutati |

**Quando dice di no, o avvisa:**

- Nessun appello.

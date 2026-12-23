<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-ticket-options.md)

# /admin-ticket-opzioni

Le regolazioni fini di **ogni pannello**. Nessuna è obbligatoria: si cambiano quando serve. Dove si può scrivere «nessuno», quella parola toglie la scelta.

12 comandi · Categoria: [Ticket](Comandi-Ticket.md) · Guida: [Ticket](Ticket.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Vedere tutto](#vedere-tutto)**

- [`/admin-ticket-opzioni mostra`](#admin-ticket-opzioni-mostra): Tutte le opzioni di un pannello.

**[Chi può aprire e quando](#chi-può-aprire-e-quando)**

- [`/admin-ticket-opzioni accesso`](#admin-ticket-opzioni-accesso): Chi può aprire: regole per ruolo, lette dall'alto.
- [`/admin-ticket-opzioni orari`](#admin-ticket-opzioni-orari): Orari di apertura e cosa succede fuori orario.
- [`/admin-ticket-opzioni limiti`](#admin-ticket-opzioni-limiti): Tetto di ticket aperti, pausa e ruoli esenti.

**[Il canale del ticket](#il-canale-del-ticket)**

- [`/admin-ticket-opzioni canale`](#admin-ticket-opzioni-canale): Nome del canale, categorie di riserva e ticket come thread privati.
- [`/admin-ticket-opzioni permessi`](#admin-ticket-opzioni-permessi): Permessi dell'utente, osservatori, ruoli durante, squadra.

**[Avvisi e messaggi](#avvisi-e-messaggi)**

- [`/admin-ticket-opzioni avvisi`](#admin-ticket-opzioni-avvisi): Chi avvisare all'apertura e primo messaggio fissato.
- [`/admin-ticket-opzioni messaggi`](#admin-ticket-opzioni-messaggi): DM all'utente e testi di presa e rilascio.

**[Presa in carico](#presa-in-carico)**

- [`/admin-ticket-opzioni presa`](#admin-ticket-opzioni-presa): Presa in carico: categoria, esclusiva, assegnazione automatica.
- [`/admin-ticket-opzioni attesa`](#admin-ticket-opzioni-attesa): Sposta in una categoria i ticket che aspettano l'utente.

**[Chiusura e automatismi](#chiusura-e-automatismi)**

- [`/admin-ticket-opzioni chiusura`](#admin-ticket-opzioni-chiusura): Conferma, chiusura in due passi, chiusi, nomi.
- [`/admin-ticket-opzioni regole`](#admin-ticket-opzioni-regole): Regole: se nessuno scrive da N minuti, chiudi, elimina o scrivi.

## Vedere tutto

### /admin-ticket-opzioni mostra

**Tutte le opzioni di un pannello.**

Tutte le opzioni di un pannello in una schermata.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-opzioni mostra pannello:Aiuto`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |

## Chi può aprire e quando

### /admin-ticket-opzioni accesso

**Chi può aprire: regole per ruolo, lette dall'alto.**

Regole per ruolo, lette dall'alto: vince la prima che tocca un ruolo della persona. Senza regole possono aprire tutti. `solo_admin` fa nascere i ticket visibili solo agli admin dei ticket.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket-opzioni accesso pannello:Aiuto VIP ruolo:@VIP regola:permetti`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `ruolo` | no | Il ruolo (ruolo) |  |
| `regola` | no | Permetti, nega o togli la regola (testo) | scegli tra: permetti, nega, togli |
| `solo_admin` | no | Il ticket nasce visibile solo agli admin dei ticket (sì o no) |  |

### /admin-ticket-opzioni orari

**Orari di apertura e cosa succede fuori orario.**

Quando è aperto, in che fuso, e cosa leggere fuori orario. Si può anche lasciare aprire lo stesso, con un avviso.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket-opzioni orari pannello:Aiuto orari:lun-ven 09:00-18:00; sab 10:00-12:00 fuso:Europe/Rome`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `orari` | no | Es. «lun-ven 09:00-18:00; sab 10:00-12:00» (o «nessuno») (testo) | da 1 a 300 caratteri |
| `fuso` | no | Fuso orario, es. Europe/Rome (testo) | da 1 a 50 caratteri |
| `messaggio` | no | Cosa leggere fuori orario (o «nessuno») (testo) | da 1 a 1500 caratteri |
| `apri_lo_stesso` | no | Fuori orario il ticket si apre con un avviso (sì o no) |  |

### /admin-ticket-opzioni limiti

**Tetto di ticket aperti, pausa e ruoli esenti.**

Quanti ticket aperti in tutto il pannello, quanto aspettare tra due, chi salta le regole. `riserva` tiene pronti alcuni canali vuoti, così il ticket si apre all'istante.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket-opzioni limiti pannello:Aiuto massimo:50 pausa_minuti:30`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `massimo` | no | Ticket aperti nel pannello (0 = senza tetto) (numero intero) | da 0 a 500 |
| `pausa_minuti` | no | Minuti tra due aperture dello stesso utente (0 = nessuna) (numero intero) | da 0 a 10080 |
| `esenti` | no | Ruoli che saltano limiti, orari e sospensione (o «nessuno») (testo) | da 1 a 500 caratteri |
| `riserva` | no | Canali vuoti già pronti per aprire i ticket subito (0-5, 0 = nessuno) (numero intero) | da 0 a 5 |

**Quando dice di no, o avvisa:**

- Il ruolo … non esiste in questo server (o è @everyone).

## Il canale del ticket

### /admin-ticket-opzioni canale

**Nome del canale, categorie di riserva e ticket come thread privati.**

Il nome dei canali (`{numero}`, `{utente}`), le categorie di riserva quando la prima è piena (Discord ne tiene 50 per categoria), oppure i ticket come thread privati.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket-opzioni canale pannello:Aiuto nome:aiuto-{numero}`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `nome` | no | Modello: {numero} {num} {utente} {nickname} (o «nessuno») (testo) | da 1 a 100 caratteri |
| `riserva` | no | Fino a 5 categorie se la principale è piena (o «nessuno») (testo) | da 1 a 300 caratteri |
| `thread` | no | Apri i ticket come thread privati (serve il canale dei thread) (sì o no) |  |
| `canale_thread` | no | Canale dove nascono i thread privati dei ticket (canale) | tipo: testo, annunci |
| `canale_avvisi` | no | Canale degli avvisi con il bottone «Entra» per lo staff (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- … non è una categoria di questo server.

### /admin-ticket-opzioni permessi

**Permessi dell'utente, osservatori, ruoli durante, squadra.**

Cosa la persona **non** può fare nel ticket, chi può solo guardare, quale ruolo ha finché è aperto, e quale squadra risponde al posto del supporto generale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket-opzioni permessi pannello:Aiuto togli:link, vocali osservatori:@Mod in prova`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `togli` | no | Tolti all'utente: allegati, link, reazioni, emoji, vocali (o «nessuno») (testo) | da 1 a 100 caratteri |
| `osservatori` | no | Ruoli che vedono e non scrivono (o «nessuno») (testo) | da 1 a 500 caratteri |
| `durante` | no | Ruoli dati all'utente finché il ticket è aperto (o «nessuno») (testo) | da 1 a 500 caratteri |
| `squadra` | no | Staff di questo pannello al posto del supporto (o «nessuno») (testo) | da 1 a 500 caratteri |

**Quando dice di no, o avvisa:**

- Il ruolo … non esiste in questo server (o è @everyone).

## Avvisi e messaggi

### /admin-ticket-opzioni avvisi

**Chi avvisare all'apertura e primo messaggio fissato.**

Chi menzionare all'apertura, se cancellare subito il ping e se fissare il primo messaggio.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket-opzioni avvisi pannello:Aiuto ruoli:@Supporto cancella:True`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `ruoli` | no | Ruoli da chiamare (o «nessuno») (testo) | da 1 a 500 caratteri |
| `here` | no | Chiama anche @here (sì o no) |  |
| `cancella` | no | Cancella il ping subito dopo (sì o no) |  |
| `fissa` | no | Fissa il primo messaggio del ticket (sì o no) |  |

**Quando dice di no, o avvisa:**

- Il ruolo … non esiste in questo server (o è @everyone).

### /admin-ticket-opzioni messaggi

**DM all'utente e testi di presa e rilascio.**

I testi in privato all'apertura e alla chiusura, e quelli di quando lo staff prende o lascia il ticket.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket-opzioni messaggi pannello:Aiuto dm_chiusura:Grazie {utente}, il ticket {numero} è chiuso. transcript_dm:True`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `dm_apertura` | no | DM all'apertura: {utente} {server} {numero} (o «nessuno») (testo) | da 1 a 1500 caratteri |
| `dm_chiusura` | no | DM alla chiusura (o «nessuno») (testo) | da 1 a 1500 caratteri |
| `presa` | no | Testo alla presa in carico, anche {staff} (o «nessuno») (testo) | da 1 a 1500 caratteri |
| `rilascio` | no | Testo al rilascio (o «nessuno») (testo) | da 1 a 1500 caratteri |
| `transcript_dm` | no | Manda il transcript in DM all'utente (sì o no) |  |

## Presa in carico

### /admin-ticket-opzioni presa

**Presa in carico: categoria, esclusiva, assegnazione automatica.**

Cosa succede quando uno dello staff se ne occupa: spostare il canale, lasciare agli altri solo la lettura, o assegnarlo da solo a chi risponde per primo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket-opzioni presa pannello:Aiuto automatica:True esclusiva:vedono ma non scrivono`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `categoria` | no | Dove spostare i ticket presi in carico (canale) | tipo: categoria |
| `togli_categoria` | no | Non spostarli più (sì o no) |  |
| `esclusiva` | no | Dopo la presa gli altri dello staff… (testo) | scegli tra: scrivono e vedono, vedono ma non scrivono, non vedono |
| `automatica` | no | Il primo dello staff che risponde lo prende in carico (sì o no) |  |

### /admin-ticket-opzioni attesa

**Sposta in una categoria i ticket che aspettano l'utente.**

Dopo la risposta dello staff, se la persona tace, il ticket passa nella categoria «in attesa»: si vede subito cosa resta da fare.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket-opzioni attesa pannello:Aiuto categoria:In attesa dopo_minuti:120`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `categoria` | no | Categoria «in attesa dell'utente» (canale) | tipo: categoria |
| `dopo_minuti` | no | Minuti dalla risposta dello staff (0 = spento) (numero intero) | da 0 a 43200 |

## Chiusura e automatismi

### /admin-ticket-opzioni chiusura

**Conferma, chiusura in due passi, chiusi, nomi.**

Conferma, chi può chiudere, formato della conversazione salvata. Con `due_passi` il canale chiuso **non** sparisce: restano i bottoni Riapri, Elimina e Transcript, ed eventualmente si elimina da solo dopo ore.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket-opzioni chiusura pannello:Aiuto due_passi:True elimina_dopo_ore:72 formato:html`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `conferma` | no | Chiedi conferma prima di chiudere (sì o no) |  |
| `utente_chiude` | no | Chi ha aperto il ticket può chiuderlo (sì o no) |  |
| `due_passi` | no | Chiudere non elimina il canale: resta chiuso con Riapri, Elimina e Transcript (sì o no) |  |
| `elimina_dopo_ore` | no | Con i due passi: elimina il canale chiuso dopo N ore (0 = mai) (numero intero) | da 0 a 720 |
| `categoria_chiusi` | no | Con i due passi: sposta qui i ticket chiusi (canale) | tipo: categoria |
| `senza_categoria_chiusi` | no | Non spostare più i ticket chiusi (sì o no) |  |
| `nome_chiuso` | no | Prefisso del nome del canale quando si chiude (o «nessuno») (testo) | da 1 a 20 caratteri |
| `nome_preso` | no | Prefisso del nome del canale quando lo staff lo prende (o «nessuno») (testo) | da 1 a 20 caratteri |
| `formato` | no | Formato del transcript: testo, html o entrambi (testo) | scegli tra: testo, html, entrambi |
| `allegati_zip` | no | Aggiungi uno ZIP con le immagini controllate (mai gli originali) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Scegli una categoria dei chiusi oppure toglila, non tutte e due.

### /admin-ticket-opzioni regole

**Regole: se nessuno scrive da N minuti, chiudi, elimina o scrivi.**

«Se l'utente non scrive da un giorno, manda un messaggio; dopo tre, chiudi». Se ne possono aggiungere più di una.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket-opzioni regole pannello:Aiuto operazione:aggiungi chi:utente minuti:1440 azione:messaggio testo:Ci sei ancora, {utente}?`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `operazione` | sì | Aggiungi una regola, toglila o guarda l'elenco (testo) | scegli tra: aggiungi, togli, elenco |
| `chi` | no | Chi non scrive: utente, staff o chiunque (testo) | scegli tra: utente, staff, chiunque |
| `minuti` | no | Minuti senza messaggi (da 5) (numero intero) | da 5 a 43200 |
| `azione` | no | Cosa fare: chiudi, elimina o messaggio (testo) | scegli tra: chiudi, elimina, messaggio |
| `testo` | no | Il messaggio da scrivere ({utente} = chi ha aperto il ticket) (testo) | da 1 a 1000 caratteri |
| `ripeti` | no | Ripeti il messaggio ogni N minuti (al massimo 3 volte senza risposta) (sì o no) |  |
| `numero` | no | Numero della regola da togliere (lo trovi nell'elenco) (numero intero) | da 1 a 2000000000 |

**Quando dice di no, o avvisa:**

- Un pannello può avere al massimo … regole: toglierne una.
- Regola #… aggiunta.
- Regola #… tolta.
- Nessuna regola con questo numero in questo pannello.
- Per aggiungere servono «chi», «minuti» e «azione».
- Per togliere serve il «numero» della regola.

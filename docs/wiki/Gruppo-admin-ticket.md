<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-tickets.md)

# /admin-ticket

Le impostazioni generali dei ticket: dove nascono, chi risponde, archivio, risposte pronte, ModMail. Per creare i bottoni: [`/admin-ticket-pannelli`](Gruppo-admin-ticket-pannelli.md). Passo per passo: [Ticket](Ticket.md).

30 comandi · Categoria: [Ticket](Comandi-Ticket.md) · Guida: [Ticket](Ticket.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Partire](#partire)**

- [`/admin-ticket setup`](#admin-ticket-setup): Configura la categoria (e opzionalmente il ruolo di supporto) per i ticket.
- [`/admin-ticket panel`](#admin-ticket-panel): Pubblica il pannello per l'apertura dei ticket in questo canale.
- [`/admin-ticket limite`](#admin-ticket-limite): Quanti ticket aperti alla volta può avere ogni utente (predefinito 1).
- [`/admin-ticket categoria aggiungi`](#admin-ticket-categoria-aggiungi): Aggiungi (o aggiorna) una categoria di ticket.
- [`/admin-ticket categoria togli`](#admin-ticket-categoria-togli): Rimuovi una categoria di ticket.
- [`/admin-ticket categoria elenco`](#admin-ticket-categoria-elenco): Elenca le categorie di ticket configurate.

**[Chi risponde](#chi-risponde)**

- [`/admin-ticket ruolo aggiungi`](#admin-ticket-ruolo-aggiungi): Aggiungi un ruolo di supporto.
- [`/admin-ticket ruolo togli`](#admin-ticket-ruolo-togli): Rimuovi un ruolo di supporto.
- [`/admin-ticket ruolo elenco`](#admin-ticket-ruolo-elenco): Elenca i ruoli di supporto configurati.

**[Tenere in ordine](#tenere-in-ordine)**

- [`/admin-ticket etichette aggiungi`](#admin-ticket-etichette-aggiungi): Crea un'etichetta colorata per i ticket (max 25).
- [`/admin-ticket etichette togli`](#admin-ticket-etichette-togli): Togli un'etichetta (sparisce dai ticket che la hanno).
- [`/admin-ticket etichette elenco`](#admin-ticket-etichette-elenco): Elenca le etichette dei ticket.
- [`/admin-ticket chiusura-auto`](#admin-ticket-chiusura-auto): Chiudi i ticket fermi da N minuti (0 = spenta).
- [`/admin-ticket sollecito`](#admin-ticket-sollecito): Sollecito dopo N minuti senza staff (0 = spento).
- [`/admin-ticket chiudi-tutti`](#admin-ticket-chiudi-tutti): Chiudi i ticket aperti (fino a 25 alla volta).

**[Fermare gli abusi](#fermare-gli-abusi)**

- [`/admin-ticket lista-nera`](#admin-ticket-lista-nera): Utenti e ruoli che non possono aprire ticket.
- [`/admin-ticket sospendi`](#admin-ticket-sospendi): Sospendi l'apertura dei ticket (senza motivo: riprendi).

**[Archivio, voti e numeri](#archivio-voti-e-numeri)**

- [`/admin-ticket archivio`](#admin-ticket-archivio): Canale dove il bot archivia il transcript di ogni ticket chiuso.
- [`/admin-ticket log`](#admin-ticket-log): Quali azioni sui ticket finiscono nel log, e in quale canale.
- [`/admin-ticket voto`](#admin-ticket-voto): Voto a stelle in DM alla chiusura.
- [`/admin-ticket stats`](#admin-ticket-stats): Statistiche del sistema di ticket.

**[Risposte pronte](#risposte-pronte)**

- [`/admin-ticket risposte articolo`](#admin-ticket-risposte-articolo): Base di conoscenza: nuovo articolo, correggilo o eliminalo.
- [`/admin-ticket risposte standard`](#admin-ticket-risposte-standard): Risposte standard imparate dallo staff.
- [`/admin-ticket risposte elenco`](#admin-ticket-risposte-elenco): Elenca le risposte standard del server.
- [`/admin-ticket risposte modifica`](#admin-ticket-risposte-modifica): Correggi una risposta standard.
- [`/admin-ticket risposte elimina`](#admin-ticket-risposte-elimina): Elimina una risposta standard.

**[ModMail](#modmail)**

- [`/admin-ticket modmail attiva`](#admin-ticket-modmail-attiva): Accendi o spegni il ModMail (ticket in DM).
- [`/admin-ticket modmail opzioni`](#admin-ticket-modmail-opzioni): Opzioni del ModMail: risposte anonime, inoltro, conferma.
- [`/admin-ticket modmail blocca`](#admin-ticket-modmail-blocca): Blocca o sblocca un utente dal ModMail.

**[Roblox](#roblox)**

- [`/admin-ticket bloxlink`](#admin-ticket-bloxlink): Inserisci o togli la chiave Bloxlink del server (per il profilo Roblox nei ticket).

## Partire

### /admin-ticket setup

**Configura la categoria (e opzionalmente il ruolo di supporto) per i ticket.**

Il minimo per cominciare: la categoria dove nascono i canali e il ruolo che risponde.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket setup category:Assistenza support_role:@Supporto`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `category` | sì | La categoria dove verranno creati i canali dei ticket (canale) | tipo: categoria |
| `support_role` | no | Ruolo che vedrà automaticamente ogni ticket (facoltativo) (ruolo) |  |
| `roblox` | no | Mostra nel ticket il profilo Roblox di chi lo apre (prima: /admin-ticket bloxlink) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Prima inserisci la chiave Bloxlink del server con `/admin-ticket bloxlink`.

### /admin-ticket panel

**Pubblica il pannello per l'apertura dei ticket in questo canale.**

Pubblica nel canale in cui sei il pannello **semplice**, con un solo bottone. Per averne più di uno, con domande e testi tuoi, usa i pannelli.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket panel`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

### /admin-ticket limite

**Quanti ticket aperti alla volta può avere ogni utente (predefinito 1).**

Quanti ticket aperti insieme può avere una persona, da 1 a 5.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket limite massimo:2`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `massimo` | sì | Da 1 a 5 ticket aperti per utente (numero intero) | da 1 a 5 |

### /admin-ticket categoria aggiungi

**Aggiungi (o aggiorna) una categoria di ticket.**

Nel pannello semplice aggiunge una scelta («Supporto tecnico», «Segnalazioni»), ognuna nella sua categoria di Discord.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket categoria aggiungi label:Supporto tecnico category:Assistenza emoji:🔧`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `label` | sì | Nome mostrato nel select menu (es. 'Supporto tecnico') (testo) | da 1 a 100 caratteri |
| `category` | sì | La categoria Discord dove creare i canali di questa categoria (canale) | tipo: categoria |
| `emoji` | no | Emoji da mostrare accanto al nome (facoltativo) (testo) | da 1 a 64 caratteri |
| `descrizione` | no | Riga grigia sotto il nome, nel menu (max 100 caratteri) (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Il nome della categoria non può essere vuoto.
- Quella non sembra un'emoji. Usa un'emoji standard (es. 🎫) oppure un'emoji personalizzata di questo server.
- Hai già … categorie, il massimo che un menu di Discord può mostrare. Rimuovine una con `/admin-ticket categoria togli`.

### /admin-ticket categoria togli

**Rimuovi una categoria di ticket.**

Toglie una scelta, scritta con il nome esatto.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket categoria togli label:Supporto tecnico`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `label` | sì | Il nome esatto della categoria da rimuovere (testo) | da 1 a 100 caratteri |

### /admin-ticket categoria elenco

**Elenca le categorie di ticket configurate.**

Le scelte attuali e dove portano.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket categoria elenco`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessuna categoria configurata: il pannello mostra il bottone unico.

## Chi risponde

### /admin-ticket ruolo aggiungi

**Aggiungi un ruolo di supporto.**

Un ruolo dello staff. **Addetto** vede e risponde; **admin** può anche forzare la chiusura e vedere i ticket riservati.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket ruolo aggiungi role:@Supporto livello:addetto`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `role` | sì | Il ruolo da aggiungere (ruolo) |  |
| `livello` | no | Addetto: vede e risponde. Admin: chiude, forza la chiusura, «solo admin» (testo) | scegli tra: addetto, admin |

**Quando dice di no, o avvisa:**

- Ci sono già … ruoli di supporto: toglierne uno prima.
- … aggiunto allo staff dei ticket come ….

### /admin-ticket ruolo togli

**Rimuovi un ruolo di supporto.**

Non vedrà i ticket nuovi. Quelli già aperti restano visibili fino alla chiusura.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket ruolo togli role:@Supporto`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `role` | sì | Il ruolo da rimuovere (ruolo) |  |

**Quando dice di no, o avvisa:**

- … non è tra i ruoli di supporto.

### /admin-ticket ruolo elenco

**Elenca i ruoli di supporto configurati.**

I ruoli dello staff dei ticket, con il livello.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket ruolo elenco`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessun ruolo di supporto configurato.

## Tenere in ordine

### /admin-ticket etichette aggiungi

**Crea un'etichetta colorata per i ticket (max 25).**

Un'etichetta colorata da mettere ai ticket: «in attesa», «bug», «pagamenti». Al massimo 25.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket etichette aggiungi nome:bug colore:#C24A3A emoji:🐛`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome dell'etichetta (max 32 caratteri) (testo) | da 1 a 32 caratteri |
| `colore` | no | Colore come #RRGGBB (di base blu) (testo) | da 1 a 7 caratteri |
| `emoji` | no | Emoji accanto al nome (testo) | da 1 a 64 caratteri |

**Quando dice di no, o avvisa:**

- Il server ha già … etichette.
- Esiste già un'etichetta chiamata «…».

### /admin-ticket etichette togli

**Togli un'etichetta (sparisce dai ticket che la hanno).**

La toglie, anche dai ticket che ce l'hanno.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket etichette togli nome:bug`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il nome dell'etichetta (testo) | da 1 a 32 caratteri |

### /admin-ticket etichette elenco

**Elenca le etichette dei ticket.**

Tutte le etichette.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket etichette elenco`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Il server non ha etichette.

### /admin-ticket chiusura-auto

**Chiudi i ticket fermi da N minuti (0 = spenta).**

Chiude da soli i ticket in cui nessuno scrive da un po'. `0` la spegne. Vale per quelli aperti da adesso.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket chiusura-auto pannello:Aiuto minuti:2880`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `minuti` | sì | Minuti senza messaggi (5-43200) (numero intero) | da 0 a 43200 |

### /admin-ticket sollecito

**Sollecito dopo N minuti senza staff (0 = spento).**

Se lo staff non risponde entro i minuti scelti, il bot chiede alla persona di cosa ha bisogno, prova con una risposta pronta e, se non basta, chiama il ruolo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket sollecito pannello:Aiuto minuti:30 ruolo:@Supporto`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `minuti` | sì | Minuti di attesa (1-1440) (numero intero) | da 0 a 1440 |
| `ruolo` | no | Chi chiamare (predefinito: il supporto) (ruolo) |  |

### /admin-ticket chiudi-tutti

**Chiudi i ticket aperti (fino a 25 alla volta).**

Chiude i ticket aperti, 25 per volta; se ne restano, ripeti.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket chiudi-tutti motivo:pulizia di fine mese`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `motivo` | no | Il motivo, salvato in ogni ticket (testo) | da 1 a 500 caratteri |

## Fermare gli abusi

### /admin-ticket lista-nera

**Utenti e ruoli che non possono aprire ticket.**

Chi non può aprire ticket, persona o ruolo. Lo staff non è mai bloccato.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket lista-nera azione:aggiungi utente:@Luca motivo:ticket finti`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Aggiungi, togli o mostra (testo) | scegli tra: aggiungi, togli, mostra |
| `utente` | no | L'utente (anche uscito: scrivi il suo ID) (membro) |  |
| `ruolo` | no | Oppure un ruolo (ruolo) |  |
| `motivo` | no | Perché (facoltativo) (testo) | da 1 a 200 caratteri |

**Quando dice di no, o avvisa:**

- Lista nera dei ticket (le 25 più recenti): …
- La lista nera è vuota.
- Scegli un utente oppure un ruolo (non @everyone).
- Non puoi mettere in lista nera te stesso o un bot.
- La lista nera ha già … voci: togline qualcuna.

### /admin-ticket sospendi

**Sospendi l'apertura dei ticket (senza motivo: riprendi).**

Chiude l'apertura a tutti, con un motivo, per esempio di notte o durante un problema. Usato **senza motivo** riapre.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket sospendi motivo:stiamo aggiornando il server ore:3`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `motivo` | no | Il motivo mostrato a chi prova ad aprire (testo) | da 1 a 300 caratteri |
| `ore` | no | Per quante ore (vuoto = finché non riprendi) (numero intero) | da 1 a 720 |

**Quando dice di no, o avvisa:**

- Apertura dei ticket ripresa.
- L'apertura dei ticket non era sospesa.

## Archivio, voti e numeri

### /admin-ticket archivio

**Canale dove il bot archivia il transcript di ogni ticket chiuso.**

Dove finisce la conversazione di ogni ticket chiuso: un canale e, se lo colleghi dal pannello web, anche Google Drive.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket archivio canale:#archivio-ticket`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Il canale di testo dell'archivio (vuoto: mostra quello attuale) (canale) | tipo: testo, annunci |
| `togli` | no | Sì: non archiviare più in un canale (sì o no) |  |
| `drive` | no | Google Drive: mostra lo stato o scollega (si collega dal pannello web) (testo) | scegli tra: stato, scollega |

**Quando dice di no, o avvisa:**

- Archivio dei transcript spento: non si copiano più nel canale.
- Scegli un canale di testo (non un forum né un canale vocale).
- Nel canale … mi servono i permessi: vedere il canale, scrivere e allegare file.
- Google Drive non è disponibile: il proprietario del bot non lo ha ancora attivato.
- Google Drive: collegato. I transcript vanno nella cartella «iYokai ticket». Per scollegare usa `drive:scollega`.

### /admin-ticket log

**Quali azioni sui ticket finiscono nel log, e in quale canale.**

Quali azioni sui ticket scrivere nel log. Sono **tutte spente** finché non le accendi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket log azione:tutte acceso:True canale:#log-ticket`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | no | Quale azione (o tutte) (testo) | scegli tra: creato, chiuso, riaperto, rinominato, eliminato, preso, passato, priorita, voto, tutte |
| `acceso` | no | Sì: scrivila nel log; no: non scriverla (sì o no) |  |
| `canale` | no | Canale di testo dei log dei ticket (predefinito: il canale dei log del server) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Non posso scrivere in quel canale: servono «Vedere il canale», «Inviare messaggi» e «Incorporare link».

### /admin-ticket voto

**Voto a stelle in DM alla chiusura.**

Alla chiusura chiede in privato un voto da 1 a 5 stelle, più una domanda tua se vuoi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket voto pannello:Aiuto attivo:True questionario:Cosa possiamo migliorare?`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `attivo` | sì | Chiedi il voto (sì o no) |  |
| `questionario` | no | Domanda dopo il voto (max 45 caratteri; «nessuno» la toglie) (testo) | da 1 a 45 caratteri |

### /admin-ticket stats

**Statistiche del sistema di ticket.**

Ticket aperti e chiusi, tempo della prima risposta, voti; anche di un solo operatore. Con `dettagli:True` ore di punta, arretrato e motivi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket stats operator:@Sara dettagli:True`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `operator` | no | Mostra le statistiche di questo operatore invece di quelle del server (membro) |  |
| `dettagli` | no | Aggiungi giorni, arretrato, ore di punta, tempo di soluzione, motivi e voti per operatore (sì o no) |  |

## Risposte pronte

Una piccola base di conoscenza: le domande che arrivano sempre, con la risposta scritta una volta.

### /admin-ticket risposte articolo

**Base di conoscenza: nuovo articolo, correggilo o eliminalo.**

Scrive un articolo in una finestra, ne corregge uno o lo elimina.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket risposte articolo numero:4`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | no | Articolo da correggere o eliminare (vuoto = nuovo) (numero intero) | da 1 a 2147483647 |
| `elimina` | no | Elimina l'articolo scelto (sì o no) |  |

**Quando dice di no, o avvisa:**

- Articolo #… eliminato.
- Nessun articolo con questo numero.

### /admin-ticket risposte standard

**Risposte standard imparate dallo staff.**

Per un pannello, il bot impara le risposte ripetute dallo staff e le propone: valgono solo dopo l'approvazione di una persona.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket risposte standard pannello:Aiuto attive:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `attive` | sì | Accese o spente (sì o no) |  |

### /admin-ticket risposte elenco

**Elenca le risposte standard del server.**

Quelle approvate, o quelle in attesa.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket risposte elenco stato:in attesa`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `stato` | no | Quali mostrare (testo) | scegli tra: approvate, in attesa |

**Quando dice di no, o avvisa:**

- Nessuna risposta standard.

### /admin-ticket risposte modifica

**Correggi una risposta standard.**

Corregge il testo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket risposte modifica numero:4`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Numero della risposta (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Nessuna risposta con questo numero.

### /admin-ticket risposte elimina

**Elimina una risposta standard.**

La cancella.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket risposte elimina numero:4`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Numero della risposta (numero intero) | da 1 a 2147483647 |

## ModMail

I ticket in privato: comodo per chi non vuole aprire un canale. Ha senso in un server dove lo staff preferisce scrivere tutto da un posto solo.

### /admin-ticket modmail attiva

**Accendi o spegni il ModMail (ticket in DM).**

Lo accende e sceglie la categoria dei canali dello staff. Spegnerlo non chiude le conversazioni in corso.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket modmail attiva attivo:True categoria:ModMail`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | sì | Acceso o spento (sì o no) |  |
| `categoria` | no | Categoria dei canali dello staff (canale) | tipo: categoria |

**Quando dice di no, o avvisa:**

- ModMail acceso: i messaggi privati al bot aprono un canale in **…**. Lo staff risponde con `/ticket rispondi`.
- Per accendere il ModMail scegli la categoria dei canali dello staff.

### /admin-ticket modmail opzioni

**Opzioni del ModMail: risposte anonime, inoltro, conferma.**

Risposte anonime o firmate; ogni messaggio dello staff inoltrato da solo (quelli che iniziano con `//` restano interni); conferma prima dell'invio.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket modmail opzioni anonimo:True inoltra_tutto:True`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `anonimo` | no | Sì: le risposte dello staff non mostrano il nome (predefinito) (sì o no) |  |
| `inoltra_tutto` | no | Sì: ogni messaggio dello staff nel canale arriva all'utente (// = nota interna) (sì o no) |  |
| `conferma` | no | Sì: con un solo server l'utente conferma prima dell'invio (sì o no) |  |

**Quando dice di no, o avvisa:**

- Il ModMail è spento: accendilo prima con `/admin-ticket modmail attiva`.

### /admin-ticket modmail blocca

**Blocca o sblocca un utente dal ModMail.**

Una persona non può più usare il ModMail. La conversazione aperta si chiude. `bloccato:False` la riammette.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket modmail blocca utente:@Luca`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | L'utente (membro) |  |
| `bloccato` | no | Sì per bloccarlo (sì o no) |  |

**Quando dice di no, o avvisa:**

- … può usare di nuovo il ModMail.
- … non era bloccato.

## Roblox

### /admin-ticket bloxlink

**Inserisci o togli la chiave Bloxlink del server (per il profilo Roblox nei ticket).**

Salva la chiave Bloxlink del server, che serve a mostrare nel ticket il profilo Roblox di chi scrive. Si incolla in una finestra privata; vuota la toglie. Poi si accende con `roblox` in `/admin-ticket setup`.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket bloxlink`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Solo chi può gestire il server inserisce la chiave Bloxlink.

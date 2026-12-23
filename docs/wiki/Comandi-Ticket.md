<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

# Comandi: Ticket

76 comandi. Come si configura e si usa: [Ticket](Ticket.md). Come leggere le schede: [Come si leggono i comandi](Come-si-leggono-i-comandi.md).

| Comando | Cosa fa |
|---|---|
| [`/ticket add`](#ticket-add) | Aggiungi un utente o un ruolo a questo ticket. |
| [`/ticket apri`](#ticket-apri) | Apri un ticket (lo staff anche per un utente o da un messaggio). |
| [`/ticket assistente`](#ticket-assistente) | Risposta dell'assistente AI (per lo staff: bozza e smistamento). |
| [`/ticket azzera-pausa`](#ticket-azzera-pausa) | Togli la pausa tra due ticket a un utente. |
| [`/ticket chiedi-chiusura`](#ticket-chiedi-chiusura) | Chiedi all'utente se il ticket si può chiudere. |
| [`/ticket claim`](#ticket-claim) | Prendi in carico questo ticket. |
| [`/ticket close`](#ticket-close) | Chiudi questo ticket. |
| [`/ticket dm-chiudi`](#ticket-dm-chiudi) | Chiudi questa conversazione ModMail. |
| [`/ticket forceclose`](#ticket-forceclose) | Chiudi immediatamente questo ticket, senza attesa. |
| [`/ticket note`](#ticket-note) | Thread privato dello staff per parlare del ticket. |
| [`/ticket passa`](#ticket-passa) | Passa la presa in carico a un collega. |
| [`/ticket priority`](#ticket-priority) | Imposta la priorità di questo ticket. |
| [`/ticket pronta`](#ticket-pronta) | Scrivi nel ticket una risposta pronta (articolo approvato). |
| [`/ticket remove`](#ticket-remove) | Rimuovi un utente o un ruolo da questo ticket. |
| [`/ticket rename`](#ticket-rename) | Rinomina questo ticket. |
| [`/ticket reperibile`](#ticket-reperibile) | Entra o esci dallo staff avvisato a ogni nuovo ticket. |
| [`/ticket riapri`](#ticket-riapri) | Riapri questo ticket chiuso (se il pannello tiene il canale). |
| [`/ticket rilascia`](#ticket-rilascia) | Lascia la presa in carico di questo ticket. |
| [`/ticket rispondi`](#ticket-rispondi) | Rispondi all'utente di questa conversazione ModMail. |
| [`/ticket tieni-aperto`](#ticket-tieni-aperto) | Escludi questo ticket dalla chiusura automatica (o rimettilo). |
| [`/ticket transcript`](#ticket-transcript) | Ricevi il transcript senza chiudere il ticket. |
| [`/admin-ticket archivio`](#admin-ticket-archivio) | Canale dove il bot archivia il transcript di ogni ticket chiuso. |
| [`/admin-ticket bloxlink`](#admin-ticket-bloxlink) | Inserisci o togli la chiave Bloxlink del server (per il profilo Roblox nei ticket). |
| [`/admin-ticket categoria aggiungi`](#admin-ticket-categoria-aggiungi) | Aggiungi (o aggiorna) una categoria di ticket. |
| [`/admin-ticket categoria elenco`](#admin-ticket-categoria-elenco) | Elenca le categorie di ticket configurate. |
| [`/admin-ticket categoria togli`](#admin-ticket-categoria-togli) | Rimuovi una categoria di ticket. |
| [`/admin-ticket chiudi-tutti`](#admin-ticket-chiudi-tutti) | Chiudi i ticket aperti (fino a 25 alla volta). |
| [`/admin-ticket chiusura-auto`](#admin-ticket-chiusura-auto) | Chiudi i ticket fermi da N minuti (0 = spenta). |
| [`/admin-ticket etichette aggiungi`](#admin-ticket-etichette-aggiungi) | Crea un'etichetta colorata per i ticket (max 25). |
| [`/admin-ticket etichette elenco`](#admin-ticket-etichette-elenco) | Elenca le etichette dei ticket. |
| [`/admin-ticket etichette togli`](#admin-ticket-etichette-togli) | Togli un'etichetta (sparisce dai ticket che la hanno). |
| [`/admin-ticket limite`](#admin-ticket-limite) | Quanti ticket aperti alla volta può avere ogni utente (predefinito 1). |
| [`/admin-ticket lista-nera`](#admin-ticket-lista-nera) | Utenti e ruoli che non possono aprire ticket. |
| [`/admin-ticket log`](#admin-ticket-log) | Quali azioni sui ticket finiscono nel log, e in quale canale. |
| [`/admin-ticket modmail attiva`](#admin-ticket-modmail-attiva) | Accendi o spegni il ModMail (ticket in DM). |
| [`/admin-ticket modmail blocca`](#admin-ticket-modmail-blocca) | Blocca o sblocca un utente dal ModMail. |
| [`/admin-ticket modmail opzioni`](#admin-ticket-modmail-opzioni) | Opzioni del ModMail: risposte anonime, inoltro, conferma. |
| [`/admin-ticket panel`](#admin-ticket-panel) | Pubblica il pannello per l'apertura dei ticket in questo canale. |
| [`/admin-ticket risposte articolo`](#admin-ticket-risposte-articolo) | Base di conoscenza: nuovo articolo, correggilo o eliminalo. |
| [`/admin-ticket risposte elenco`](#admin-ticket-risposte-elenco) | Elenca le risposte standard del server. |
| [`/admin-ticket risposte elimina`](#admin-ticket-risposte-elimina) | Elimina una risposta standard. |
| [`/admin-ticket risposte modifica`](#admin-ticket-risposte-modifica) | Correggi una risposta standard. |
| [`/admin-ticket risposte standard`](#admin-ticket-risposte-standard) | Risposte standard imparate dallo staff. |
| [`/admin-ticket ruolo aggiungi`](#admin-ticket-ruolo-aggiungi) | Aggiungi un ruolo di supporto. |
| [`/admin-ticket ruolo elenco`](#admin-ticket-ruolo-elenco) | Elenca i ruoli di supporto configurati. |
| [`/admin-ticket ruolo togli`](#admin-ticket-ruolo-togli) | Rimuovi un ruolo di supporto. |
| [`/admin-ticket setup`](#admin-ticket-setup) | Configura la categoria (e opzionalmente il ruolo di supporto) per i ticket. |
| [`/admin-ticket sollecito`](#admin-ticket-sollecito) | Sollecito dopo N minuti senza staff (0 = spento). |
| [`/admin-ticket sospendi`](#admin-ticket-sospendi) | Sospendi l'apertura dei ticket (senza motivo: riprendi). |
| [`/admin-ticket stats`](#admin-ticket-stats) | Statistiche del sistema di ticket. |
| [`/admin-ticket voto`](#admin-ticket-voto) | Voto a stelle in DM alla chiusura. |
| [`/admin-ticket-pannelli aspetto`](#admin-ticket-pannelli-aspetto) | Colore del bottone, testo del menu e messaggio di apertura di un pannello. |
| [`/admin-ticket-pannelli crea`](#admin-ticket-pannelli-crea) | Crea un pannello di ticket. |
| [`/admin-ticket-pannelli duplica`](#admin-ticket-pannelli-duplica) | Duplica un pannello già configurato, o copia una risposta pronta su un altro pannello. |
| [`/admin-ticket-pannelli elenco`](#admin-ticket-pannelli-elenco) | Elenca i pannelli di ticket del server. |
| [`/admin-ticket-pannelli modello`](#admin-ticket-pannelli-modello) | Importa un modello pronto di pannello (modulo, motivi, risposte). |
| [`/admin-ticket-pannelli modulo-aggiungi`](#admin-ticket-pannelli-modulo-aggiungi) | Aggiungi una domanda al modulo (max 5). |
| [`/admin-ticket-pannelli modulo-copia`](#admin-ticket-pannelli-modulo-copia) | Copia il modulo di un pannello su un altro (sostituisce le sue domande). |
| [`/admin-ticket-pannelli modulo-mostra`](#admin-ticket-pannelli-modulo-mostra) | Mostra le domande del modulo di un pannello. |
| [`/admin-ticket-pannelli modulo-togli`](#admin-ticket-pannelli-modulo-togli) | Togli una domanda dal modulo. |
| [`/admin-ticket-pannelli motivo-aggiungi`](#admin-ticket-pannelli-motivo-aggiungi) | Aggiungi un motivo pronto al pannello (max 24). |
| [`/admin-ticket-pannelli motivo-togli`](#admin-ticket-pannelli-motivo-togli) | Togli un motivo pronto dal pannello (senza numero: li elenca). |
| [`/admin-ticket-pannelli pubblica`](#admin-ticket-pannelli-pubblica) | Pubblica qui i bottoni di uno o più pannelli. |
| [`/admin-ticket-pannelli rimuovi`](#admin-ticket-pannelli-rimuovi) | Elimina un pannello e il suo modulo. |
| [`/admin-ticket-opzioni accesso`](#admin-ticket-opzioni-accesso) | Chi può aprire: regole per ruolo, lette dall'alto. |
| [`/admin-ticket-opzioni attesa`](#admin-ticket-opzioni-attesa) | Sposta in una categoria i ticket che aspettano l'utente. |
| [`/admin-ticket-opzioni avvisi`](#admin-ticket-opzioni-avvisi) | Chi avvisare all'apertura e primo messaggio fissato. |
| [`/admin-ticket-opzioni canale`](#admin-ticket-opzioni-canale) | Nome del canale, categorie di riserva e ticket come thread privati. |
| [`/admin-ticket-opzioni chiusura`](#admin-ticket-opzioni-chiusura) | Conferma, chiusura in due passi, chiusi, nomi. |
| [`/admin-ticket-opzioni limiti`](#admin-ticket-opzioni-limiti) | Tetto di ticket aperti, pausa e ruoli esenti. |
| [`/admin-ticket-opzioni messaggi`](#admin-ticket-opzioni-messaggi) | DM all'utente e testi di presa e rilascio. |
| [`/admin-ticket-opzioni mostra`](#admin-ticket-opzioni-mostra) | Tutte le opzioni di un pannello. |
| [`/admin-ticket-opzioni orari`](#admin-ticket-opzioni-orari) | Orari di apertura e cosa succede fuori orario. |
| [`/admin-ticket-opzioni permessi`](#admin-ticket-opzioni-permessi) | Permessi dell'utente, osservatori, ruoli durante, squadra. |
| [`/admin-ticket-opzioni presa`](#admin-ticket-opzioni-presa) | Presa in carico: categoria, esclusiva, assegnazione automatica. |
| [`/admin-ticket-opzioni regole`](#admin-ticket-opzioni-regole) | Regole: se nessuno scrive da N minuti, chiudi, elimina o scrivi. |

## ticket

### /ticket add

Aggiungi un utente o un ruolo a questo ticket.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket add`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | no | L'utente da aggiungere (membro) |  |
| `ruolo` | no | Oppure un ruolo intero (ruolo) |  |

**Quando dice di no, o avvisa:**

- Non sono riuscito ad aggiungere il destinatario: controlla i miei permessi sul canale.
- Nei ticket a thread questa azione non c'è: il thread privato lo vede solo chi ci è dentro.
- Solo lo staff (permesso Manage Server o un ruolo di supporto configurato) può usare questo comando.
- Scegli un utente oppure un ruolo.
- everyone non si può aggiungere o togliere: aprirebbe il ticket a tutti.

### /ticket apri

Apri un ticket (lo staff anche per un utente o da un messaggio).

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket apri`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | no | Il pannello (vuoto = ticket classico) (testo) | da 1 a 50 caratteri |
| `motivo` | no | Di cosa hai bisogno (testo) | da 1 a 512 caratteri |
| `utente` | no | Solo staff: apri il ticket per questo utente (membro) |  |
| `messaggio` | no | Link di un messaggio da citare nel ticket (testo) | da 1 a 200 caratteri |
| `aggiungi_autore` | no | Solo staff: aggiungi al ticket l'autore del messaggio (sì o no) |  |

**Quando dice di no, o avvisa:**

- Il sistema di ticket non è attivo su questo server.
- Manca la categoria dei ticket: scegli un pannello o chiedi a un amministratore.
- Solo lo staff dei ticket può aprire per un altro utente o aggiungere l'autore del messaggio.
- Non si apre un ticket per un bot.

### /ticket assistente

Risposta dell'assistente AI (per lo staff: bozza e smistamento).

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/ticket assistente`

**Quando dice di no, o avvisa:**

- Questo comando si usa dentro un ticket aperto.
- Nel ticket non c'è ancora testo da leggere.

### /ticket azzera-pausa

Togli la pausa tra due ticket a un utente.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket azzera-pausa utente:@utente`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | L'utente (membro) |  |

**Quando dice di no, o avvisa:**

- Solo lo staff dei ticket può farlo.

### /ticket chiedi-chiusura

Chiedi all'utente se il ticket si può chiudere.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket chiedi-chiusura`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ore` | no | Senza risposta il ticket si chiude dopo queste ore (numero intero) | da 1 a 168 |

**Quando dice di no, o avvisa:**

- Questo ticket non è più aperto.
- Solo lo staff (permesso Manage Server o un ruolo di supporto configurato) può usare questo comando.

### /ticket claim

Prendi in carico questo ticket.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket claim`

**Quando dice di no, o avvisa:**

- Il ticket è già di <@…>: deve lasciarlo con `/ticket rilascia` (o passartelo con `/ticket passa`) prima che tu lo prenda.
- Un altro dello staff ha appena preso questo ticket.
- Solo lo staff (permesso Manage Server o un ruolo di supporto configurato) può usare questo comando.

### /ticket close

Chiudi questo ticket.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/ticket close`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `motivo` | no | Perché lo chiudi (si salva col ticket) (testo) | da 1 a 500 caratteri |

**Quando dice di no, o avvisa:**

- Questo ticket è già stato chiuso.
- Questo comando funziona solo dentro un canale ticket aperto.
- Chi osserva il ticket non può chiuderlo.
- In questo pannello i ticket li chiude lo staff: scrivi qui se hai finito.
- Vuoi davvero chiudere questo ticket?

### /ticket dm-chiudi

Chiudi questa conversazione ModMail.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket dm-chiudi`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `motivo` | no | Il motivo (l'utente lo legge) (testo) | da 1 a 500 caratteri |

**Quando dice di no, o avvisa:**

- Questa conversazione era già stata chiusa.
- Solo lo staff (permesso Manage Server o un ruolo di supporto) può usare questo comando.

### /ticket forceclose

Chiudi immediatamente questo ticket, senza attesa.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket forceclose`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `motivo` | no | Perché lo chiudi (si salva col ticket) (testo) | da 1 a 500 caratteri |

**Quando dice di no, o avvisa:**

- Solo lo staff (permesso Manage Server o un ruolo di supporto configurato) può forzare la chiusura.
- Questo comando funziona solo dentro un canale ticket.
- Solo gli admin dei ticket possono farlo.

### /ticket note

Thread privato dello staff per parlare del ticket.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket note`

**Quando dice di no, o avvisa:**

- Non riesco a creare il thread: mi serve il permesso «Crea thread privati».
- Solo lo staff (permesso Manage Server o un ruolo di supporto configurato) può usare questo comando.

### /ticket passa

Passa la presa in carico a un collega.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket passa collega:@utente`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `collega` | sì | Il collega dello staff (membro) |  |

**Quando dice di no, o avvisa:**

- … non fa parte dello staff dei ticket.
- Il ticket è di <@…>: lo passa solo lui (o chi ha Manage Server).
- Solo lo staff (permesso Manage Server o un ruolo di supporto configurato) può usare questo comando.

### /ticket priority

Imposta la priorità di questo ticket.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket priority level:normal`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `level` | sì | Livello di priorità (testo) | scegli tra: normal, high, urgent |

**Quando dice di no, o avvisa:**

- Solo lo staff (permesso Manage Server o un ruolo di supporto configurato) può usare questo comando.

### /ticket pronta

Scrivi nel ticket una risposta pronta (articolo approvato).

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket pronta articolo:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `articolo` | sì | La risposta pronta (articolo approvato della base di conoscenza) (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Questo comando funziona solo in un ticket chiuso il cui canale è rimasto.
- Solo lo staff dei ticket può riaprire un ticket.
- Nessun articolo con questo numero.

### /ticket remove

Rimuovi un utente o un ruolo da questo ticket.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket remove`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | no | L'utente da rimuovere (membro) |  |
| `ruolo` | no | Oppure un ruolo intero (ruolo) |  |

**Quando dice di no, o avvisa:**

- Non puoi rimuovere il bot da questo ticket: gli serve per leggere il canale.
- Questo ruolo è dello staff dei ticket o del bot: toglierlo bloccherebbe chi deve rispondere.
- Non sono riuscito a rimuovere il destinatario: controlla i miei permessi sul canale.
- Nei ticket a thread questa azione non c'è: il thread privato lo vede solo chi ci è dentro.
- Solo lo staff (permesso Manage Server o un ruolo di supporto configurato) può usare questo comando.
- Scegli un utente oppure un ruolo.
- everyone non si può aggiungere o togliere: aprirebbe il ticket a tutti.

### /ticket rename

Rinomina questo ticket.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/ticket rename name:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `name` | sì | Il nuovo nome del canale (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Non sono riuscito a rinominare il canale: controlla i miei permessi e che il nome sia valido.
- Questo comando funziona solo dentro un canale ticket aperto.

### /ticket reperibile

Entra o esci dallo staff avvisato a ogni nuovo ticket.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket reperibile`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Solo lo staff dei ticket può farlo.

### /ticket riapri

Riapri questo ticket chiuso (se il pannello tiene il canale).

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket riapri`

**Quando dice di no, o avvisa:**

- Questo comando funziona solo in un ticket chiuso il cui canale è rimasto.
- Solo lo staff dei ticket può riaprire un ticket.
- Questo ticket è già aperto.
- Chi lo aveva aperto ha già il massimo di ticket aperti: riaprire questo li supererebbe.
- Questo ticket è già stato riaperto.

### /ticket rilascia

Lascia la presa in carico di questo ticket.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket rilascia`

**Quando dice di no, o avvisa:**

- Nessuno ha preso in carico questo ticket.
- Solo chi lo ha preso in carico (o chi ha Manage Server) può rilasciarlo.
- Solo lo staff (permesso Manage Server o un ruolo di supporto configurato) può usare questo comando.

### /ticket rispondi

Rispondi all'utente di questa conversazione ModMail.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket rispondi testo:testo`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | sì | La risposta (l'utente la riceve in privato), o scegli un articolo (testo) | da 1 a 2000 caratteri |
| `anonimo` | no | Sì per non mostrare il tuo nome all'utente (vuoto: come impostato nel server) (sì o no) |  |
| `allegato` | no | Un file da inviare (facoltativo) (file) |  |

**Quando dice di no, o avvisa:**

- Nessun articolo con questo numero.
- File non inviabile: … L'utente non ha ricevuto nulla.
- Questo utente non esiste più.
- Non riesco a scrivere all'utente: ha i messaggi privati chiusi o ha bloccato il bot.
- Solo lo staff (permesso Manage Server o un ruolo di supporto) può usare questo comando.

### /ticket tieni-aperto

Escludi questo ticket dalla chiusura automatica (o rimettilo).

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket tieni-aperto`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | no | Sì: il ticket non si chiude da solo; no: torna come gli altri (sì o no) |  |

**Quando dice di no, o avvisa:**

- Questo comando vale solo dentro un ticket aperto.
- Solo lo staff (permesso Manage Server o un ruolo di supporto configurato) può usare questo comando.

### /ticket transcript

Ricevi il transcript senza chiudere il ticket.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket transcript`

**Quando dice di no, o avvisa:**

- Non riesco a leggere i messaggi del canale: controlla i miei permessi.
- Solo lo staff (permesso Manage Server o un ruolo di supporto configurato) può usare questo comando.

## admin-ticket

### /admin-ticket archivio

Canale dove il bot archivia il transcript di ogni ticket chiuso.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket archivio`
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

### /admin-ticket bloxlink

Inserisci o togli la chiave Bloxlink del server (per il profilo Roblox nei ticket).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket bloxlink`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Solo chi può gestire il server inserisce la chiave Bloxlink.

### /admin-ticket categoria aggiungi

Aggiungi (o aggiorna) una categoria di ticket.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket categoria aggiungi label:testo category:#canale`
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

### /admin-ticket categoria elenco

Elenca le categorie di ticket configurate.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket categoria elenco`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessuna categoria configurata: il pannello mostra il bottone unico.

### /admin-ticket categoria togli

Rimuovi una categoria di ticket.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket categoria togli label:testo`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `label` | sì | Il nome esatto della categoria da rimuovere (testo) | da 1 a 100 caratteri |

### /admin-ticket chiudi-tutti

Chiudi i ticket aperti (fino a 25 alla volta).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket chiudi-tutti`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `motivo` | no | Il motivo, salvato in ogni ticket (testo) | da 1 a 500 caratteri |

### /admin-ticket chiusura-auto

Chiudi i ticket fermi da N minuti (0 = spenta).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket chiusura-auto pannello:testo minuti:10`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `minuti` | sì | Minuti senza messaggi (5-43200) (numero intero) | da 0 a 43200 |

### /admin-ticket etichette aggiungi

Crea un'etichetta colorata per i ticket (max 25).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket etichette aggiungi nome:testo`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome dell'etichetta (max 32 caratteri) (testo) | da 1 a 32 caratteri |
| `colore` | no | Colore come #RRGGBB (di base blu) (testo) | da 1 a 7 caratteri |
| `emoji` | no | Emoji accanto al nome (testo) | da 1 a 64 caratteri |

**Quando dice di no, o avvisa:**

- Il server ha già … etichette.
- Esiste già un'etichetta chiamata «…».

### /admin-ticket etichette elenco

Elenca le etichette dei ticket.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket etichette elenco`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Il server non ha etichette.

### /admin-ticket etichette togli

Togli un'etichetta (sparisce dai ticket che la hanno).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket etichette togli nome:testo`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il nome dell'etichetta (testo) | da 1 a 32 caratteri |

### /admin-ticket limite

Quanti ticket aperti alla volta può avere ogni utente (predefinito 1).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket limite massimo:10`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `massimo` | sì | Da 1 a 5 ticket aperti per utente (numero intero) | da 1 a 5 |

### /admin-ticket lista-nera

Utenti e ruoli che non possono aprire ticket.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket lista-nera azione:aggiungi`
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

### /admin-ticket log

Quali azioni sui ticket finiscono nel log, e in quale canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket log`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | no | Quale azione (o tutte) (testo) | scegli tra: creato, chiuso, riaperto, rinominato, eliminato, preso, passato, priorita, voto, tutte |
| `acceso` | no | Sì: scrivila nel log; no: non scriverla (sì o no) |  |
| `canale` | no | Canale di testo dei log dei ticket (predefinito: il canale dei log del server) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Non posso scrivere in quel canale: servono «Vedere il canale», «Inviare messaggi» e «Incorporare link».

### /admin-ticket modmail attiva

Accendi o spegni il ModMail (ticket in DM).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket modmail attiva attivo:True`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | sì | Acceso o spento (sì o no) |  |
| `categoria` | no | Categoria dei canali dello staff (canale) | tipo: categoria |

**Quando dice di no, o avvisa:**

- ModMail acceso: i messaggi privati al bot aprono un canale in **…**. Lo staff risponde con `/ticket rispondi`.
- Per accendere il ModMail scegli la categoria dei canali dello staff.

### /admin-ticket modmail blocca

Blocca o sblocca un utente dal ModMail.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket modmail blocca utente:@utente`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | L'utente (membro) |  |
| `bloccato` | no | Sì per bloccarlo (sì o no) |  |

**Quando dice di no, o avvisa:**

- … può usare di nuovo il ModMail.
- … non era bloccato.

### /admin-ticket modmail opzioni

Opzioni del ModMail: risposte anonime, inoltro, conferma.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket modmail opzioni`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `anonimo` | no | Sì: le risposte dello staff non mostrano il nome (predefinito) (sì o no) |  |
| `inoltra_tutto` | no | Sì: ogni messaggio dello staff nel canale arriva all'utente (// = nota interna) (sì o no) |  |
| `conferma` | no | Sì: con un solo server l'utente conferma prima dell'invio (sì o no) |  |

**Quando dice di no, o avvisa:**

- Il ModMail è spento: accendilo prima con `/admin-ticket modmail attiva`.

### /admin-ticket panel

Pubblica il pannello per l'apertura dei ticket in questo canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket panel`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

### /admin-ticket risposte articolo

Base di conoscenza: nuovo articolo, correggilo o eliminalo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket risposte articolo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | no | Articolo da correggere o eliminare (vuoto = nuovo) (numero intero) | da 1 a 2147483647 |
| `elimina` | no | Elimina l'articolo scelto (sì o no) |  |

**Quando dice di no, o avvisa:**

- Articolo #… eliminato.
- Nessun articolo con questo numero.

### /admin-ticket risposte elenco

Elenca le risposte standard del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket risposte elenco`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `stato` | no | Quali mostrare (testo) | scegli tra: approvate, in attesa |

**Quando dice di no, o avvisa:**

- Nessuna risposta standard.

### /admin-ticket risposte elimina

Elimina una risposta standard.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket risposte elimina numero:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Numero della risposta (numero intero) | da 1 a 2147483647 |

### /admin-ticket risposte modifica

Correggi una risposta standard.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket risposte modifica numero:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Numero della risposta (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Nessuna risposta con questo numero.

### /admin-ticket risposte standard

Risposte standard imparate dallo staff.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket risposte standard pannello:testo attive:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `attive` | sì | Accese o spente (sì o no) |  |

### /admin-ticket ruolo aggiungi

Aggiungi un ruolo di supporto.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket ruolo aggiungi role:@ruolo`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `role` | sì | Il ruolo da aggiungere (ruolo) |  |
| `livello` | no | Addetto: vede e risponde. Admin: chiude, forza la chiusura, «solo admin» (testo) | scegli tra: addetto, admin |

**Quando dice di no, o avvisa:**

- Ci sono già … ruoli di supporto: toglierne uno prima.
- … aggiunto allo staff dei ticket come ….

### /admin-ticket ruolo elenco

Elenca i ruoli di supporto configurati.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket ruolo elenco`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessun ruolo di supporto configurato.

### /admin-ticket ruolo togli

Rimuovi un ruolo di supporto.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket ruolo togli role:@ruolo`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `role` | sì | Il ruolo da rimuovere (ruolo) |  |

**Quando dice di no, o avvisa:**

- … non è tra i ruoli di supporto.

### /admin-ticket setup

Configura la categoria (e opzionalmente il ruolo di supporto) per i ticket.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket setup category:#canale`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `category` | sì | La categoria dove verranno creati i canali dei ticket (canale) | tipo: categoria |
| `support_role` | no | Ruolo che vedrà automaticamente ogni ticket (facoltativo) (ruolo) |  |
| `roblox` | no | Mostra nel ticket il profilo Roblox di chi lo apre (prima: /admin-ticket bloxlink) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Prima inserisci la chiave Bloxlink del server con `/admin-ticket bloxlink`.

### /admin-ticket sollecito

Sollecito dopo N minuti senza staff (0 = spento).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket sollecito pannello:testo minuti:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `minuti` | sì | Minuti di attesa (1-1440) (numero intero) | da 0 a 1440 |
| `ruolo` | no | Chi chiamare (predefinito: il supporto) (ruolo) |  |

### /admin-ticket sospendi

Sospendi l'apertura dei ticket (senza motivo: riprendi).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket sospendi`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `motivo` | no | Il motivo mostrato a chi prova ad aprire (testo) | da 1 a 300 caratteri |
| `ore` | no | Per quante ore (vuoto = finché non riprendi) (numero intero) | da 1 a 720 |

**Quando dice di no, o avvisa:**

- Apertura dei ticket ripresa.
- L'apertura dei ticket non era sospesa.

### /admin-ticket stats

Statistiche del sistema di ticket.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket stats`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `operator` | no | Mostra le statistiche di questo operatore invece di quelle del server (membro) |  |
| `dettagli` | no | Aggiungi giorni, arretrato, ore di punta, tempo di soluzione, motivi e voti per operatore (sì o no) |  |

### /admin-ticket voto

Voto a stelle in DM alla chiusura.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket voto pannello:testo attivo:True`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `attivo` | sì | Chiedi il voto (sì o no) |  |
| `questionario` | no | Domanda dopo il voto (max 45 caratteri; «nessuno» la toglie) (testo) | da 1 a 45 caratteri |

## admin-ticket-pannelli

### /admin-ticket-pannelli aspetto

Colore del bottone, testo del menu e messaggio di apertura di un pannello.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-pannelli aspetto pannello:testo`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `colore_bottone` | no | Colore del bottone: blu, grigio, verde o rosso (testo) | scegli tra: blu, grigio, verde, rosso |
| `segnaposto_menu` | no | Testo del menu dei motivi prima della scelta (max 150) (testo) | da 1 a 150 caratteri |
| `embed_apertura` | no | Nome di un embed salvato da usare come messaggio di apertura («nessuno» lo toglie) (testo) | da 1 a 32 caratteri |

### /admin-ticket-pannelli crea

Crea un pannello di ticket.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-pannelli crea nome:testo categoria:#canale`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome del pannello (testo) | da 1 a 50 caratteri |
| `categoria` | sì | Categoria dei canali (canale) | tipo: categoria |
| `etichetta` | no | Testo del bottone (testo) | da 1 a 80 caratteri |
| `emoji` | no | Emoji del bottone (testo) | da 1 a 64 caratteri |
| `benvenuto` | no | Benvenuto ({utente} = menzione) (testo) | da 1 a 1000 caratteri |

**Quando dice di no, o avvisa:**

- Quella non sembra un'emoji valida: usa un'emoji normale o una personalizzata del server.
- Esiste già un pannello chiamato **…**.
- Un server può avere al massimo … pannelli.

### /admin-ticket-pannelli duplica

Duplica un pannello già configurato, o copia una risposta pronta su un altro pannello.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-pannelli duplica da:testo`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `da` | sì | Il pannello da copiare (testo) | da 1 a 50 caratteri |
| `nome` | no | Nome del nuovo pannello (per duplicare tutto il pannello) (testo) | da 1 a 50 caratteri |
| `categoria` | no | Categoria dei canali del nuovo pannello (di base quella dell'originale) (canale) | tipo: categoria |
| `risposta` | no | Una risposta pronta di «da» da copiare (con «a»), invece di duplicare il pannello (testo) | da 1 a 100 caratteri |
| `a` | no | Il pannello che riceve la risposta pronta (testo) | da 1 a 50 caratteri |

**Quando dice di no, o avvisa:**

- Per duplicare un pannello indica `da` e `nome`. Per copiare una risposta pronta indica `da`, `risposta` e `a`. Non le due cose insieme.
- Esiste già un pannello chiamato **…**.
- Un server può avere al massimo … pannelli.

### /admin-ticket-pannelli elenco

Elenca i pannelli di ticket del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-pannelli elenco`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessun pannello. Creane uno con `/admin-ticket-pannelli crea`.

### /admin-ticket-pannelli modello

Importa un modello pronto di pannello (modulo, motivi, risposte).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-pannelli modello`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `modello` | no | Il modello da importare (vuoto: l'elenco dei modelli) (testo) | scegli tra: supporto, candidature, segnalazioni, partnership |
| `categoria` | no | Categoria Discord dove nascono i ticket (canale) | tipo: categoria |
| `nome` | no | Nome del pannello (predefinito: quello del modello) (testo) | da 1 a 50 caratteri |

**Quando dice di no, o avvisa:**

- Scegli un modello dall'elenco e la categoria Discord dove far nascere i ticket.
- Esiste già un pannello chiamato **…**.
- Un server può avere al massimo … pannelli.

### /admin-ticket-pannelli modulo-aggiungi

Aggiungi una domanda al modulo (max 5).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-pannelli modulo-aggiungi pannello:testo domanda:testo`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `domanda` | sì | La domanda (max 45 caratteri) (testo) | da 1 a 45 caratteri |
| `suggerimento` | no | Testo grigio nel campo (testo) | da 1 a 100 caratteri |
| `obbligatoria` | no | Risposta obbligatoria (sì o no) |  |
| `lunga` | no | Risposta su più righe (sì o no) |  |
| `minimo` | no | Caratteri minimi della risposta (0-4000) (numero intero) | da 0 a 4000 |
| `massimo` | no | Caratteri massimi della risposta (1-4000) (numero intero) | da 1 a 4000 |
| `tipo` | no | Testo libero (predefinito), menu a scelta, utente, ruolo o canale (testo) | scegli tra: testo, scelta, utente, ruolo, canale |
| `voci` | no | Per il menu a scelta: le voci separate da punto e virgola (da 2 a 25) (testo) | da 1 a 2600 caratteri |
| `scelte_max` | no | Per i campi a scelta: quante voci si possono scegliere (1-25) (numero intero) | da 1 a 25 |

### /admin-ticket-pannelli modulo-copia

Copia il modulo di un pannello su un altro (sostituisce le sue domande).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-pannelli modulo-copia da:testo a:testo`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `da` | sì | Il pannello da cui copiare le domande (testo) | da 1 a 50 caratteri |
| `a` | sì | Il pannello che le riceve (testo) | da 1 a 50 caratteri |

**Quando dice di no, o avvisa:**

- Scegli due pannelli diversi.

### /admin-ticket-pannelli modulo-mostra

Mostra le domande del modulo di un pannello.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-pannelli modulo-mostra pannello:testo`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |

**Quando dice di no, o avvisa:**

- Il pannello **…** non ha domande: il ticket si apre subito.

### /admin-ticket-pannelli modulo-togli

Togli una domanda dal modulo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-pannelli modulo-togli pannello:testo numero:10`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `numero` | sì | Numero della domanda (numero intero) | da 1 a 5 |

### /admin-ticket-pannelli motivo-aggiungi

Aggiungi un motivo pronto al pannello (max 24).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-pannelli motivo-aggiungi pannello:testo etichetta:testo`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `etichetta` | sì | Nome del motivo nel menu (max 80 caratteri) (testo) | da 1 a 80 caratteri |
| `testo` | no | Testo scritto nel ticket (se vuoto: l'etichetta) (testo) | da 1 a 512 caratteri |
| `emoji` | no | Emoji accanto al nome (testo) | da 1 a 64 caratteri |
| `descrizione` | no | Riga grigia sotto il nome, nel menu (max 100 caratteri) (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Il pannello ha già … motivi pronti (più «Altro» fanno le 25 voci di un menu).

### /admin-ticket-pannelli motivo-togli

Togli un motivo pronto dal pannello (senza numero: li elenca).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-pannelli motivo-togli pannello:testo`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `numero` | no | Numero del motivo (vuoto = elenco) (numero intero) | da 1 a 24 |

**Quando dice di no, o avvisa:**

- Il pannello … non ha motivi pronti.

### /admin-ticket-pannelli pubblica

Pubblica qui i bottoni di uno o più pannelli.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-pannelli pubblica pannelli:testo`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannelli` | sì | Nomi separati da virgola (testo) | da 1 a 500 caratteri |
| `titolo` | no | Titolo del messaggio (testo) | da 1 a 256 caratteri |
| `testo` | no | Testo del messaggio (testo) | da 1 a 2000 caratteri |
| `per_riga` | no | Bottoni per riga (da 1 a 5) (numero intero) | da 1 a 5 |
| `colore` | no | Colore dell'embed, come #RRGGBB (testo) | da 1 a 7 caratteri |
| `miniatura` | no | Indirizzo (https) della miniatura (testo) | da 1 a 2000 caratteri |
| `immagine` | no | Indirizzo (https) dell'immagine grande (testo) | da 1 a 2000 caratteri |
| `embed` | no | Un embed salvato col costruttore, al posto di titolo e testo (testo) | da 1 a 32 caratteri |

**Quando dice di no, o avvisa:**

- Indica almeno un pannello.
- Nessun pannello chiamato **…**.
- Non trovo nessun embed salvato chiamato «…». Lo crei col costruttore di embed.

### /admin-ticket-pannelli rimuovi

Elimina un pannello e il suo modulo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-pannelli rimuovi nome:testo`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il pannello da eliminare (testo) | da 1 a 50 caratteri |

## admin-ticket-opzioni

### /admin-ticket-opzioni accesso

Chi può aprire: regole per ruolo, lette dall'alto.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-opzioni accesso pannello:testo`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `ruolo` | no | Il ruolo (ruolo) |  |
| `regola` | no | Permetti, nega o togli la regola (testo) | scegli tra: permetti, nega, togli |
| `solo_admin` | no | Il ticket nasce visibile solo agli admin dei ticket (sì o no) |  |

### /admin-ticket-opzioni attesa

Sposta in una categoria i ticket che aspettano l'utente.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-opzioni attesa pannello:testo`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `categoria` | no | Categoria «in attesa dell'utente» (canale) | tipo: categoria |
| `dopo_minuti` | no | Minuti dalla risposta dello staff (0 = spento) (numero intero) | da 0 a 43200 |

### /admin-ticket-opzioni avvisi

Chi avvisare all'apertura e primo messaggio fissato.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-opzioni avvisi pannello:testo`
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

### /admin-ticket-opzioni canale

Nome del canale, categorie di riserva e ticket come thread privati.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-opzioni canale pannello:testo`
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

### /admin-ticket-opzioni chiusura

Conferma, chiusura in due passi, chiusi, nomi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-opzioni chiusura pannello:testo`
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

### /admin-ticket-opzioni limiti

Tetto di ticket aperti, pausa e ruoli esenti.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-opzioni limiti pannello:testo`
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

### /admin-ticket-opzioni messaggi

DM all'utente e testi di presa e rilascio.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-opzioni messaggi pannello:testo`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `dm_apertura` | no | DM all'apertura: {utente} {server} {numero} (o «nessuno») (testo) | da 1 a 1500 caratteri |
| `dm_chiusura` | no | DM alla chiusura (o «nessuno») (testo) | da 1 a 1500 caratteri |
| `presa` | no | Testo alla presa in carico, anche {staff} (o «nessuno») (testo) | da 1 a 1500 caratteri |
| `rilascio` | no | Testo al rilascio (o «nessuno») (testo) | da 1 a 1500 caratteri |
| `transcript_dm` | no | Manda il transcript in DM all'utente (sì o no) |  |

### /admin-ticket-opzioni mostra

Tutte le opzioni di un pannello.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-opzioni mostra pannello:testo`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |

### /admin-ticket-opzioni orari

Orari di apertura e cosa succede fuori orario.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-opzioni orari pannello:testo`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `orari` | no | Es. «lun-ven 09:00-18:00; sab 10:00-12:00» (o «nessuno») (testo) | da 1 a 300 caratteri |
| `fuso` | no | Fuso orario, es. Europe/Rome (testo) | da 1 a 50 caratteri |
| `messaggio` | no | Cosa leggere fuori orario (o «nessuno») (testo) | da 1 a 1500 caratteri |
| `apri_lo_stesso` | no | Fuori orario il ticket si apre con un avviso (sì o no) |  |

### /admin-ticket-opzioni permessi

Permessi dell'utente, osservatori, ruoli durante, squadra.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-opzioni permessi pannello:testo`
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

### /admin-ticket-opzioni presa

Presa in carico: categoria, esclusiva, assegnazione automatica.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-opzioni presa pannello:testo`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `categoria` | no | Dove spostare i ticket presi in carico (canale) | tipo: categoria |
| `togli_categoria` | no | Non spostarli più (sì o no) |  |
| `esclusiva` | no | Dopo la presa gli altri dello staff… (testo) | scegli tra: scrivono e vedono, vedono ma non scrivono, non vedono |
| `automatica` | no | Il primo dello staff che risponde lo prende in carico (sì o no) |  |

### /admin-ticket-opzioni regole

Regole: se nessuno scrive da N minuti, chiudi, elimina o scrivi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-opzioni regole pannello:testo operazione:aggiungi`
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

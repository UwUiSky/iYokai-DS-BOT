<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-ticket.md)

# /ticket

I comandi che si usano **dentro** un ticket: chi ha chiesto aiuto e lo staff. Come si prepara il sistema è in [`/admin-ticket`](Gruppo-admin-ticket.md) e [`/admin-ticket-pannelli`](Gruppo-admin-ticket-pannelli.md).

21 comandi · Categoria: [Ticket](Comandi-Ticket.md) · Guida: [Ticket](Ticket.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Aprire e chiudere](#aprire-e-chiudere)**

- [`/ticket apri`](#ticket-apri): Apri un ticket (lo staff anche per un utente o da un messaggio).
- [`/ticket close`](#ticket-close): Chiudi questo ticket.
- [`/ticket chiedi-chiusura`](#ticket-chiedi-chiusura): Chiedi all'utente se il ticket si può chiudere.
- [`/ticket forceclose`](#ticket-forceclose): Chiudi immediatamente questo ticket, senza attesa.
- [`/ticket riapri`](#ticket-riapri): Riapri questo ticket chiuso (se il pannello tiene il canale).
- [`/ticket tieni-aperto`](#ticket-tieni-aperto): Escludi questo ticket dalla chiusura automatica (o rimettilo).
- [`/ticket transcript`](#ticket-transcript): Ricevi il transcript senza chiudere il ticket.

**[Chi se ne occupa](#chi-se-ne-occupa)**

- [`/ticket claim`](#ticket-claim): Prendi in carico questo ticket.
- [`/ticket rilascia`](#ticket-rilascia): Lascia la presa in carico di questo ticket.
- [`/ticket passa`](#ticket-passa): Passa la presa in carico a un collega.
- [`/ticket reperibile`](#ticket-reperibile): Entra o esci dallo staff avvisato a ogni nuovo ticket.
- [`/ticket priority`](#ticket-priority): Imposta la priorità di questo ticket.
- [`/ticket note`](#ticket-note): Thread privato dello staff per parlare del ticket.

**[Persone e nome](#persone-e-nome)**

- [`/ticket add`](#ticket-add): Aggiungi un utente o un ruolo a questo ticket.
- [`/ticket remove`](#ticket-remove): Rimuovi un utente o un ruolo da questo ticket.
- [`/ticket rename`](#ticket-rename): Rinomina questo ticket.
- [`/ticket azzera-pausa`](#ticket-azzera-pausa): Togli la pausa tra due ticket a un utente.

**[Risposte veloci](#risposte-veloci)**

- [`/ticket pronta`](#ticket-pronta): Scrivi nel ticket una risposta pronta (articolo approvato).
- [`/ticket assistente`](#ticket-assistente): Risposta dell'assistente AI (per lo staff: bozza e smistamento).

**[ModMail (ticket in privato)](#modmail-ticket-in-privato)**

- [`/ticket rispondi`](#ticket-rispondi): Rispondi all'utente di questa conversazione ModMail.
- [`/ticket dm-chiudi`](#ticket-dm-chiudi): Chiudi questa conversazione ModMail.

## Aprire e chiudere

### /ticket apri

**Apri un ticket (lo staff anche per un utente o da un messaggio).**

Apre un ticket senza cercare il pannello. Lo staff può aprirlo **per** un'altra persona, o partendo da un messaggio da citare, aggiungendo anche il suo autore.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/ticket apri motivo:non riesco a entrare in vocale`
- **Esempio:** `/ticket apri utente:@Luca motivo:parliamo del ban`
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

### /ticket close

**Chiudi questo ticket.**

Chiude il ticket e, se è acceso, salva la conversazione. Il motivo resta scritto con il ticket. In certi pannelli può farlo anche chi l'ha aperto.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/ticket close motivo:risolto`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `motivo` | no | Perché lo chiudi (si salva col ticket) (testo) | da 1 a 500 caratteri |

**Quando dice di no, o avvisa:**

- Questo ticket è già stato chiuso.
- Questo comando funziona solo dentro un canale ticket aperto.
- Chi osserva il ticket non può chiuderlo.
- In questo pannello i ticket li chiude lo staff: scrivi qui se hai finito.
- Vuoi davvero chiudere questo ticket?

### /ticket chiedi-chiusura

**Chiedi all'utente se il ticket si può chiudere.**

Chiede alla persona «è risolto?» con due bottoni: **Accetta** chiude, **Rifiuta** tiene aperto. Senza risposta il ticket si chiude dopo le ore indicate.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/ticket chiedi-chiusura ore:48`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ore` | no | Senza risposta il ticket si chiude dopo queste ore (numero intero) | da 1 a 168 |

**Quando dice di no, o avvisa:**

- Questo ticket non è più aperto.
- Solo lo staff (permesso Manage Server o un ruolo di supporto configurato) può usare questo comando.

### /ticket forceclose

**Chiudi immediatamente questo ticket, senza attesa.**

Solo staff: chiude ed **elimina subito** il canale, senza attesa né conferma. Per ticket di spam.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/ticket forceclose motivo:spam`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `motivo` | no | Perché lo chiudi (si salva col ticket) (testo) | da 1 a 500 caratteri |

**Quando dice di no, o avvisa:**

- Solo lo staff (permesso Manage Server o un ruolo di supporto configurato) può forzare la chiusura.
- Questo comando funziona solo dentro un canale ticket.
- Solo gli admin dei ticket possono farlo.

### /ticket riapri

**Riapri questo ticket chiuso (se il pannello tiene il canale).**

Riapre un ticket chiuso, se il pannello conserva i canali chiusi.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket riapri`

**Quando dice di no, o avvisa:**

- Questo comando funziona solo in un ticket chiuso il cui canale è rimasto.
- Solo lo staff dei ticket può riaprire un ticket.
- Questo ticket è già aperto.
- Chi lo aveva aperto ha già il massimo di ticket aperti: riaprire questo li supererebbe.
- Questo ticket è già stato riaperto.

### /ticket tieni-aperto

**Escludi questo ticket dalla chiusura automatica (o rimettilo).**

Questo ticket non si chiude più da solo, anche se nessuno scrive. Con `attivo:False` torna normale.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket tieni-aperto`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | no | Sì: il ticket non si chiude da solo; no: torna come gli altri (sì o no) |  |

**Quando dice di no, o avvisa:**

- Questo comando vale solo dentro un ticket aperto.
- Solo lo staff (permesso Manage Server o un ruolo di supporto configurato) può usare questo comando.

### /ticket transcript

**Ricevi il transcript senza chiudere il ticket.**

Ricevi subito la conversazione in un file, senza chiudere.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket transcript`

**Quando dice di no, o avvisa:**

- Non riesco a leggere i messaggi del canale: controlla i miei permessi.
- Solo lo staff (permesso Manage Server o un ruolo di supporto configurato) può usare questo comando.

## Chi se ne occupa

### /ticket claim

**Prendi in carico questo ticket.**

Prendi in carico il ticket: gli altri dello staff vedono che ci pensi tu.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket claim`

**Quando dice di no, o avvisa:**

- Il ticket è già di <@…>: deve lasciarlo con `/ticket rilascia` (o passartelo con `/ticket passa`) prima che tu lo prenda.
- Un altro dello staff ha appena preso questo ticket.
- Solo lo staff (permesso Manage Server o un ruolo di supporto configurato) può usare questo comando.

### /ticket rilascia

**Lascia la presa in carico di questo ticket.**

Lo lasci libero per un altro.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket rilascia`

**Quando dice di no, o avvisa:**

- Nessuno ha preso in carico questo ticket.
- Solo chi lo ha preso in carico (o chi ha Manage Server) può rilasciarlo.
- Solo lo staff (permesso Manage Server o un ruolo di supporto configurato) può usare questo comando.

### /ticket passa

**Passa la presa in carico a un collega.**

Lo affidi a un collega preciso.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/ticket passa collega:@Sara`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `collega` | sì | Il collega dello staff (membro) |  |

**Quando dice di no, o avvisa:**

- … non fa parte dello staff dei ticket.
- Il ticket è di <@…>: lo passa solo lui (o chi ha Manage Server).
- Solo lo staff (permesso Manage Server o un ruolo di supporto configurato) può usare questo comando.

### /ticket reperibile

**Entra o esci dallo staff avvisato a ogni nuovo ticket.**

Entri o esci dall'elenco di chi viene avvisato a ogni nuovo ticket. Da usare a inizio e fine turno.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket reperibile`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Solo lo staff dei ticket può farlo.

### /ticket priority

**Imposta la priorità di questo ticket.**

Segna quanto è urgente: normale, alta, urgente.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/ticket priority level:urgent`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `level` | sì | Livello di priorità (testo) | scegli tra: normal, high, urgent |

**Quando dice di no, o avvisa:**

- Solo lo staff (permesso Manage Server o un ruolo di supporto configurato) può usare questo comando.

### /ticket note

**Thread privato dello staff per parlare del ticket.**

Apre un thread privato dello staff attaccato al ticket: la persona non lo vede.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Si scrive:** `/ticket note`

**Quando dice di no, o avvisa:**

- Non riesco a creare il thread: mi serve il permesso «Crea thread privati».
- Solo lo staff (permesso Manage Server o un ruolo di supporto configurato) può usare questo comando.

## Persone e nome

### /ticket add

**Aggiungi un utente o un ruolo a questo ticket.**

Fa entrare nel ticket un'altra persona o un ruolo intero.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/ticket add member:@Sara`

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

### /ticket remove

**Rimuovi un utente o un ruolo da questo ticket.**

La toglie.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/ticket remove member:@Sara`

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

**Rinomina questo ticket.**

Cambia il nome del canale, per riconoscerlo a colpo d'occhio.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/ticket rename name:rimborso-luca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `name` | sì | Il nuovo nome del canale (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Non sono riuscito a rinominare il canale: controlla i miei permessi e che il nome sia valido.
- Questo comando funziona solo dentro un canale ticket aperto.

### /ticket azzera-pausa

**Togli la pausa tra due ticket a un utente.**

Se il pannello obbliga ad aspettare tra un ticket e l'altro, toglie l'attesa a questa persona.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/ticket azzera-pausa utente:@Luca`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | L'utente (membro) |  |

**Quando dice di no, o avvisa:**

- Solo lo staff dei ticket può farlo.

## Risposte veloci

### /ticket pronta

**Scrivi nel ticket una risposta pronta (articolo approvato).**

Scrive una risposta già preparata, con nome e numero del ticket messi al posto giusto.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/ticket pronta articolo:Come cambiare nome`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `articolo` | sì | La risposta pronta (articolo approvato della base di conoscenza) (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Questo comando funziona solo in un ticket chiuso il cui canale è rimasto.
- Solo lo staff dei ticket può riaprire un ticket.
- Nessun articolo con questo numero.

### /ticket assistente

**Risposta dell'assistente AI (per lo staff: bozza e smistamento).**

L'AI prepara una risposta. Allo staff la mostra come **bozza da controllare**, con un'idea di chi dovrebbe occuparsene.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/ticket assistente`

**Quando dice di no, o avvisa:**

- Questo comando si usa dentro un ticket aperto.
- Nel ticket non c'è ancora testo da leggere.

## ModMail (ticket in privato)

La persona scrive al bot in privato e lo staff risponde da un canale. Valgono solo dentro un canale ModMail.

### /ticket rispondi

**Rispondi all'utente di questa conversazione ModMail.**

Manda la risposta alla persona, con nome o anonima, anche con un file.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/ticket rispondi testo:Ciao, abbiamo risolto! anonimo:True`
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

### /ticket dm-chiudi

**Chiudi questa conversazione ModMail.**

Chiude la conversazione. Il motivo lo legge anche la persona.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/ticket dm-chiudi motivo:risolto`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `motivo` | no | Il motivo (l'utente lo legge) (testo) | da 1 a 500 caratteri |

**Quando dice di no, o avvisa:**

- Questa conversazione era già stata chiusa.
- Solo lo staff (permesso Manage Server o un ruolo di supporto) può usare questo comando.

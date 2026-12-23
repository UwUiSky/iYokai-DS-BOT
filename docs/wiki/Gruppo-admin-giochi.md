<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-games.md)

# /admin-giochi

Regole dei giochi: quiz, conteggio, tela, carte, telefono, e chi non può giocare.

25 comandi · Categoria: [Giochi e divertimento](Comandi-Giochi.md) · Guida: [Giochi](Giochi.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Conteggio](#conteggio)**

- [`/admin-giochi conteggio canale`](#admin-giochi-conteggio-canale): Scegli i canali dove si conta (fino a 10) e come.
- [`/admin-giochi conteggio regole`](#admin-giochi-conteggio-regole): Punizione dopo uno sbaglio e ruolo di chi ha contato per ultimo.
- [`/admin-giochi conteggio traguardo`](#admin-giochi-conteggio-traguardo): Ruolo o messaggio quando il conteggio tocca un numero.
- [`/admin-giochi conteggio importa`](#admin-giochi-conteggio-importa): Porta in un canale i punteggi di un file CSV o JSON.

**[Quiz e battitura](#quiz-e-battitura)**

- [`/admin-giochi quiz regole`](#admin-giochi-quiz-regole): Regole del quiz: punti, tempo, risposta mostrata, il bot gioca.
- [`/admin-giochi quiz carica`](#admin-giochi-quiz-carica): Carica domande per il quiz da un file CSV o JSON.
- [`/admin-giochi quiz elenca`](#admin-giochi-quiz-elenca): Le domande del quiz caricate dal server.
- [`/admin-giochi quiz rimuovi`](#admin-giochi-quiz-rimuovi): Toglie una domanda caricata dal server.
- [`/admin-giochi battitura aggiungi`](#admin-giochi-battitura-aggiungi): Aggiunge un testo per la battitura (finestra).
- [`/admin-giochi battitura elenca`](#admin-giochi-battitura-elenca): I testi di battitura del server.
- [`/admin-giochi battitura rimuovi`](#admin-giochi-battitura-rimuovi): Toglie un testo di battitura.

**[Carte e servizi esterni](#carte-e-servizi-esterni)**

- [`/admin-giochi carte pacchetti`](#admin-giochi-carte-pacchetti): Quali pacchetti di carte sono accesi nel server.
- [`/admin-giochi servizi`](#admin-giochi-servizi): Accende o spegne i servizi esterni: immagini Lemmy e ricerca di GIF.

**[Tela di pixel](#tela-di-pixel)**

- [`/admin-giochi tela impostazioni`](#admin-giochi-tela-impostazioni): Pausa, costo per saltarla e pagina pubblica della tela.
- [`/admin-giochi tela togli-utente`](#admin-giochi-tela-togli-utente): Toglie dalla tela tutti i pixel messi da una persona.
- [`/admin-giochi tela blocca`](#admin-giochi-tela-blocca): Blocca una persona dalla tela di pixel.
- [`/admin-giochi tela sblocca`](#admin-giochi-tela-sblocca): Toglie il blocco dalla tela di pixel a una persona.
- [`/admin-giochi tela azzera`](#admin-giochi-tela-azzera): Svuota tutta la tela di pixel del server.

**[Telefono tra server](#telefono-tra-server)**

- [`/admin-giochi telefono consenso`](#admin-giochi-telefono-consenso): Accende o spegne il telefono: spento di base.
- [`/admin-giochi telefono canale`](#admin-giochi-telefono-canale): Il canale del telefono del server.
- [`/admin-giochi telefono blocca`](#admin-giochi-telefono-blocca): Blocca o sblocca una persona o un altro server dal telefono.
- [`/admin-giochi telefono registro`](#admin-giochi-telefono-registro): Le ultime chiamate del server: solo server, ora e durata.

**[Giocatori](#giocatori)**

- [`/admin-giochi sospensione`](#admin-giochi-sospensione): Sospendi una persona dal gioco, riabilitala o decidi sulla sua richiesta di revisione.
- [`/admin-giochi punteggi azzera`](#admin-giochi-punteggi-azzera): Azzera i punteggi di una gara (con conferma).
- [`/admin-giochi auto togli-foto`](#admin-giochi-auto-togli-foto): Toglie la foto di un'auto di un membro (una o tutte).

## Conteggio

### /admin-giochi conteggio canale

**Scegli i canali dove si conta (fino a 10) e come.**

Il canale dove si conta (fino a 10), come si scrivono i numeri — normali, binari, romani, lettere — e se si può aggiungere un commento.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giochi conteggio canale azione:aggiungi o cambia canale:#conteggio modo:decimale`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: aggiungi o cambia, togli, elenco |
| `canale` | no | Il canale (canale) | tipo: testo, annunci |
| `modo` | no | Come si scrivono i numeri (testo) | scegli tra: decimale, binario, romani, lettere |
| `filtro` | no | Il messaggio è solo il numero, oppure il numero e poi un commento (testo) | scegli tra: solo il numero, numero e commento |

**Quando dice di no, o avvisa:**

- Indica il canale.
- Togli il canale
- Togliendo … cancello anche punteggi, traguardi, avvisi e blocchi di quel canale. Non si torna indietro. Confermi?
- Non posso far giocare in …: ….
- Il gioco non è attivo.
- Questo canale non è un canale del conteggio.
- Il server conta già in 10 canali: toglierne uno prima.

### /admin-giochi conteggio regole

**Punizione dopo uno sbaglio e ruolo di chi ha contato per ultimo.**

Per quanti minuti chi sbaglia non può contare, e un ruolo per l'ultimo che ha contato.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giochi conteggio regole canale:#conteggio punizione_minuti:10`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Il canale del conteggio (canale) | tipo: testo, annunci |
| `punizione_minuti` | no | Minuti senza poter contare dopo uno sbaglio (0 = nessuna, al massimo 1440) (numero intero) | da 0 a 1440 |
| `ruolo_ultimo` | no | Ruolo di chi ha contato per ultimo (ruolo) |  |
| `senza_ruolo` | no | Togli il ruolo dell'ultimo (sì o no) |  |

**Quando dice di no, o avvisa:**

- Questo canale non è un canale del conteggio.

### /admin-giochi conteggio traguardo

**Ruolo o messaggio quando il conteggio tocca un numero.**

Un messaggio o un ruolo quando si arriva a un numero, o ogni tanti.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giochi conteggio traguardo azione:aggiungi canale:#conteggio ogni:100 messaggio:{utente} ha scritto {numero}!`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: aggiungi, togli, elenco |
| `canale` | no | Il canale del conteggio (canale) | tipo: testo, annunci |
| `numero` | no | Un numero preciso (numero intero) | da 1 a 999999999 |
| `ogni` | no | Oppure ogni tanti numeri (numero intero) | da 1 a 999999999 |
| `ruolo` | no | Ruolo dato a chi lo raggiunge (ruolo) |  |
| `messaggio` | no | Messaggio nel canale ({utente} e {numero}, al massimo 300 caratteri) (testo) | da 1 a 300 caratteri |
| `traguardo` | no | Il numero d'ordine, per toglierlo (lo vedi nell'elenco) (numero intero) | da 1 a 2000000000 |

**Quando dice di no, o avvisa:**

- … · … · ruolo … · …
- Nessun traguardo in questo canale.
- Servono il canale, un numero preciso oppure «ogni», e un ruolo o un messaggio.
- Questo canale non è un canale del conteggio.
- Indica il canale.
- Dimmi il numero d'ordine del traguardo (lo vedi con l'elenco).
- Questo canale ha già 25 traguardi: toglierne uno prima.

### /admin-giochi conteggio importa

**Porta in un canale i punteggi di un file CSV o JSON.**

Porta i punteggi da un altro bot, con un file.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giochi conteggio importa canale:#conteggio file:(file)`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Il canale del conteggio (canale) | tipo: testo, annunci |
| `file` | sì | CSV (user_id,giusti,sbagliati) o JSON, al massimo 1 MiB e 5.000 membri (file) |  |

**Quando dice di no, o avvisa:**

- Il file è troppo grande (al massimo 1 MiB).
- Questo canale non è un canale del conteggio.
- Non riesco a leggere il file. Servono le colonne user_id, giusti e sbagliati (CSV) o una lista JSON.

## Quiz e battitura

### /admin-giochi quiz regole

**Regole del quiz: punti, tempo, risposta mostrata, il bot gioca.**

Punti, secondi, se mostrare la risposta giusta, se il bot gioca anche lui.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giochi quiz regole punti:10 secondi:20 mostra_risposta:True`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `punti` | no | Punti per risposta giusta, da 1 a 50 (numero intero) | da 1 a 50 |
| `secondi` | no | Secondi per domanda, da 10 a 120 (numero intero) | da 10 a 120 |
| `mostra_risposta` | no | Mostrare la risposta giusta a fine domanda (sì o no) |  |
| `bot_gioca` | no | Il bot gioca e compare in classifica (sì o no) |  |

### /admin-giochi quiz carica

**Carica domande per il quiz da un file CSV o JSON.**

Aggiunge domande tue da un file CSV (`domanda, giusta, 3 sbagliate, tema`) o JSON. Fino a 300 per server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giochi quiz carica file:(file)`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `file` | sì | CSV (domanda, giusta, 3 sbagliate, tema) o JSON, al massimo 100 KB e 300 domande per server (file) |  |

**Quando dice di no, o avvisa:**

- Il file è troppo grande: al massimo 100 KB.
- Troppe domande: il server può averne al massimo ….
- Non riesco a leggere il file. Usa un CSV o un JSON in UTF-8.

### /admin-giochi quiz elenca

**Le domande del quiz caricate dal server.**

Le domande caricate, con il numero.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-giochi quiz elenca`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Il server non ha domande sue. Caricale con `/admin-giochi quiz carica`.

### /admin-giochi quiz rimuovi

**Toglie una domanda caricata dal server.**

Ne toglie una.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giochi quiz rimuovi numero:12`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero della domanda (lo vedi in elenca) (numero intero) | da 1 a 2000000000 |

### /admin-giochi battitura aggiungi

**Aggiunge un testo per la battitura (finestra).**

Apre una finestra per scrivere un testo da copiare in gara.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-giochi battitura aggiungi`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

### /admin-giochi battitura elenca

**I testi di battitura del server.**

I testi del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-giochi battitura elenca`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Il server non ha testi suoi: si usano quelli del bot.

### /admin-giochi battitura rimuovi

**Toglie un testo di battitura.**

Ne toglie uno.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giochi battitura rimuovi numero:2`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero del testo (lo vedi in elenca) (numero intero) | da 1 a 2000000000 |

## Carte e servizi esterni

### /admin-giochi carte pacchetti

**Quali pacchetti di carte sono accesi nel server.**

Quali pacchetti di carte si possono usare. Quello per adulti parte solo nei canali con limite d'età.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giochi carte pacchetti gamer:True adulti:False`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `base` | no | Pacchetto base (sì o no) |  |
| `nerd` | no | Pacchetto nerd (sì o no) |  |
| `gamer` | no | Pacchetto gamer (sì o no) |  |
| `adulti` | no | Pacchetto adulti (spento di base, parte solo in un canale con limite d'età) (sì o no) |  |

### /admin-giochi servizi

**Accende o spegne i servizi esterni: immagini Lemmy e ricerca di GIF.**

Accende le immagini di Lemmy e la ricerca di GIF, spente di base perché il contenuto viene da fuori.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giochi servizi gif_cerca:True`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `immagini_post` | no | Il comando /immagini post (spento di base) (sì o no) |  |
| `gif_cerca` | no | Il comando /immagini gif cerca (spento di base, serve una chiave del bot) (sì o no) |  |

## Tela di pixel

### /admin-giochi tela impostazioni

**Pausa, costo per saltarla e pagina pubblica della tela.**

Quanto aspettare tra un pixel e l'altro, quanto costa saltare l'attesa, e se mostrare la tela su una pagina web che tutti possono guardare.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giochi tela impostazioni pausa:300 costo_minuto:5 pubblica:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pausa` | no | Secondi tra un pixel e l'altro (30-3600) (numero intero) | da 30 a 3600 |
| `costo_minuto` | no | Monete per ogni minuto di pausa saltato (0 = non si può) (numero intero) | da 0 a 10000 |
| `pubblica` | no | Accende o spegne la pagina web pubblica in sola lettura (sì o no) |  |

### /admin-giochi tela togli-utente

**Toglie dalla tela tutti i pixel messi da una persona.**

Cancella tutti i pixel di una persona: per rimediare a un disegno offensivo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giochi tela togli-utente utente:@Luca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | Di chi sono i pixel da togliere (membro) |  |

### /admin-giochi tela blocca

**Blocca una persona dalla tela di pixel.**

Non potrà più colorare.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giochi tela blocca utente:@Luca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | Chi non potrà più colorare pixel (membro) |  |

### /admin-giochi tela sblocca

**Toglie il blocco dalla tela di pixel a una persona.**

Può tornare a colorare.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giochi tela sblocca utente:@Luca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | Chi può tornare a colorare pixel (membro) |  |

### /admin-giochi tela azzera

**Svuota tutta la tela di pixel del server.**

Svuota tutta la tela. Va confermato.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giochi tela azzera conferma:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `conferma` | no | Metti «sì» per svuotare davvero la tela (sì o no) |  |

**Quando dice di no, o avvisa:**

- Questo svuota tutta la tela del server. Per farlo davvero ripeti il comando con `conferma: sì`.

## Telefono tra server

### /admin-giochi telefono consenso

**Accende o spegne il telefono: spento di base.**

Lo accende o lo spegne. Ogni chiamata va comunque accettata.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giochi telefono consenso attivo:True`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | sì | Sì: il server può chiamare e ricevere chiamate (ogni chiamata va accettata) (sì o no) |  |

### /admin-giochi telefono canale

**Il canale del telefono del server.**

Dove si parla: conviene un canale fatto apposta.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giochi telefono canale canale:#telefono`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Il canale dove parla il telefono (canale) | tipo: testo, annunci |

### /admin-giochi telefono blocca

**Blocca o sblocca una persona o un altro server dal telefono.**

Blocca una persona tua, o un altro server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giochi telefono blocca utente:@Luca`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | no | La persona da bloccare (membro) |  |
| `server_id` | no | L'ID dell'altro server da bloccare (testo) | da 5 a 25 caratteri |
| `sblocca` | no | Sì: toglie il blocco (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nessun blocco.
- L'ID del server deve essere un numero.

### /admin-giochi telefono registro

**Le ultime chiamate del server: solo server, ora e durata.**

Le ultime chiamate: con quale server, quando, quanto. **Mai** il testo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-giochi telefono registro`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

## Giocatori

### /admin-giochi sospensione

**Sospendi una persona dal gioco, riabilitala o decidi sulla sua richiesta di revisione.**

Ferma una persona da tutti i giochi, per un po' o finché non la riabiliti. La persona può chiedere una revisione, che qui si accoglie o si respinge.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giochi sospensione azione:sospendi utente:@Luca durata:7d motivo:account doppio`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Che cosa fare (testo) | scegli tra: sospendi, riabilita, accogli, respingi, elenco |
| `utente` | no | La persona (non serve per l'elenco) (membro) |  |
| `motivo` | no | Perché (massimo 200 caratteri), per «sospendi» (testo) | da 1 a 200 caratteri |
| `durata` | no | Per quanto tempo: 12h, 7d, 4w (al massimo 365 giorni); vuoto = finché non la togli (testo) | da 2 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Indica l'utente.
- Per … non c'è una richiesta di revisione aperta.
- Nessuno è sospeso dal gioco.
- Non puoi sospendere chi ha poteri di moderazione, un bot o te stesso.

### /admin-giochi punteggi azzera

**Azzera i punteggi di una gara (con conferma).**

Riporta a zero la classifica di una gara, con conferma.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giochi punteggi azzera gara:Quiz`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `gara` | sì | Quale gara azzerare (testo) | scegli tra: Dado, Spinner, Quiz, Battitura, Acronimi, Carte, Tutte |

### /admin-giochi auto togli-foto

**Toglie la foto di un'auto di un membro (una o tutte).**

Toglie una foto d'auto non adatta.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giochi auto togli-foto utente:@Luca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | Di chi (membro) |  |
| `auto` | no | Quale auto (vuoto = tutte le sue foto) (testo) | da 1 a 60 caratteri |

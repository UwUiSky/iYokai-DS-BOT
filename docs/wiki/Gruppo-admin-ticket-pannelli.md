<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-ticket-panels.md)

# /admin-ticket-pannelli

Un **pannello** è un tipo di ticket con il suo bottone, le sue domande e la sua categoria: «Aiuto», «Candidature», «Segnalazioni». Si crea, si riempie e si pubblica.

13 comandi · Categoria: [Ticket](Comandi-Ticket.md) · Guida: [Ticket](Ticket.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Creare un pannello](#creare-un-pannello)**

- [`/admin-ticket-pannelli modello`](#admin-ticket-pannelli-modello): Importa un modello pronto di pannello (modulo, motivi, risposte).
- [`/admin-ticket-pannelli crea`](#admin-ticket-pannelli-crea): Crea un pannello di ticket.
- [`/admin-ticket-pannelli duplica`](#admin-ticket-pannelli-duplica): Duplica un pannello già configurato, o copia una risposta pronta su un altro pannello.
- [`/admin-ticket-pannelli elenco`](#admin-ticket-pannelli-elenco): Elenca i pannelli di ticket del server.
- [`/admin-ticket-pannelli rimuovi`](#admin-ticket-pannelli-rimuovi): Elimina un pannello e il suo modulo.

**[Le domande all'apertura](#le-domande-allapertura)**

- [`/admin-ticket-pannelli modulo-aggiungi`](#admin-ticket-pannelli-modulo-aggiungi): Aggiungi una domanda al modulo (max 5).
- [`/admin-ticket-pannelli modulo-mostra`](#admin-ticket-pannelli-modulo-mostra): Mostra le domande del modulo di un pannello.
- [`/admin-ticket-pannelli modulo-togli`](#admin-ticket-pannelli-modulo-togli): Togli una domanda dal modulo.
- [`/admin-ticket-pannelli modulo-copia`](#admin-ticket-pannelli-modulo-copia): Copia il modulo di un pannello su un altro (sostituisce le sue domande).

**[I motivi](#i-motivi)**

- [`/admin-ticket-pannelli motivo-aggiungi`](#admin-ticket-pannelli-motivo-aggiungi): Aggiungi un motivo pronto al pannello (max 24).
- [`/admin-ticket-pannelli motivo-togli`](#admin-ticket-pannelli-motivo-togli): Togli un motivo pronto dal pannello (senza numero: li elenca).

**[Aspetto e pubblicazione](#aspetto-e-pubblicazione)**

- [`/admin-ticket-pannelli aspetto`](#admin-ticket-pannelli-aspetto): Colore del bottone, testo del menu e messaggio di apertura di un pannello.
- [`/admin-ticket-pannelli pubblica`](#admin-ticket-pannelli-pubblica): Pubblica qui i bottoni di uno o più pannelli.

## Creare un pannello

### /admin-ticket-pannelli modello

**Importa un modello pronto di pannello (modulo, motivi, risposte).**

La strada più corta: un pannello già pronto con domande, motivi e risposte. Senza opzioni mostra i modelli.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket-pannelli modello modello:supporto categoria:Assistenza`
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

### /admin-ticket-pannelli crea

**Crea un pannello di ticket.**

Un pannello vuoto, tutto da riempire. `{utente}` nel benvenuto diventa una menzione.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket-pannelli crea nome:Aiuto categoria:Assistenza etichetta:Chiedi aiuto emoji:🎫 benvenuto:Ciao {utente}, dicci tutto!`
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

**Duplica un pannello già configurato, o copia una risposta pronta su un altro pannello.**

Copia un pannello intero con un nome nuovo, oppure solo una sua risposta pronta su un altro.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket-pannelli duplica da:Aiuto nome:Aiuto VIP`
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

**Elenca i pannelli di ticket del server.**

Tutti i pannelli del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-pannelli elenco`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessun pannello. Creane uno con `/admin-ticket-pannelli crea`.

### /admin-ticket-pannelli rimuovi

**Elimina un pannello e il suo modulo.**

Lo elimina con domande e risposte. I bottoni già pubblicati diranno che non è più disponibile.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket-pannelli rimuovi nome:Aiuto`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il pannello da eliminare (testo) | da 1 a 50 caratteri |

## Le domande all'apertura

Una finestra che la persona compila prima di aprire: lo staff sa già di cosa si parla. Al massimo 5 domande.

### /admin-ticket-pannelli modulo-aggiungi

**Aggiungi una domanda al modulo (max 5).**

Aggiunge una domanda: testo libero, scelta da un elenco, oppure un utente, ruolo o canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket-pannelli modulo-aggiungi pannello:Aiuto domanda:Cosa succede? lunga:True`
- **Esempio:** `/admin-ticket-pannelli modulo-aggiungi pannello:Aiuto domanda:Dove? tipo:scelta voci:Chat; Vocale; Altro`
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

### /admin-ticket-pannelli modulo-mostra

**Mostra le domande del modulo di un pannello.**

Le domande con il loro numero.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ticket-pannelli modulo-mostra pannello:Aiuto`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |

**Quando dice di no, o avvisa:**

- Il pannello **…** non ha domande: il ticket si apre subito.

### /admin-ticket-pannelli modulo-togli

**Togli una domanda dal modulo.**

Toglie una domanda, con il numero.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket-pannelli modulo-togli pannello:Aiuto numero:2`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `numero` | sì | Numero della domanda (numero intero) | da 1 a 5 |

### /admin-ticket-pannelli modulo-copia

**Copia il modulo di un pannello su un altro (sostituisce le sue domande).**

Copia le domande su un altro pannello, **sostituendo** le sue. Poi restano separate.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket-pannelli modulo-copia da:Aiuto a:Aiuto VIP`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `da` | sì | Il pannello da cui copiare le domande (testo) | da 1 a 50 caratteri |
| `a` | sì | Il pannello che le riceve (testo) | da 1 a 50 caratteri |

**Quando dice di no, o avvisa:**

- Scegli due pannelli diversi.

## I motivi

Un menu a tendina: chi apre sceglie il motivo con un clic.

### /admin-ticket-pannelli motivo-aggiungi

**Aggiungi un motivo pronto al pannello (max 24).**

Aggiunge una voce, fino a 24.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket-pannelli motivo-aggiungi pannello:Aiuto etichetta:Problema con un ruolo emoji:🎭`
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

**Togli un motivo pronto dal pannello (senza numero: li elenca).**

Toglie una voce. Senza numero le elenca.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket-pannelli motivo-togli pannello:Aiuto numero:1`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `numero` | no | Numero del motivo (vuoto = elenco) (numero intero) | da 1 a 24 |

**Quando dice di no, o avvisa:**

- Il pannello … non ha motivi pronti.

## Aspetto e pubblicazione

### /admin-ticket-pannelli aspetto

**Colore del bottone, testo del menu e messaggio di apertura di un pannello.**

Colore del bottone, testo del menu e messaggio d'apertura, anche un embed salvato.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket-pannelli aspetto pannello:Aiuto colore_bottone:verde`
- **Modulo da accendere:** Ticket System (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello (testo) | da 1 a 50 caratteri |
| `colore_bottone` | no | Colore del bottone: blu, grigio, verde o rosso (testo) | scegli tra: blu, grigio, verde, rosso |
| `segnaposto_menu` | no | Testo del menu dei motivi prima della scelta (max 150) (testo) | da 1 a 150 caratteri |
| `embed_apertura` | no | Nome di un embed salvato da usare come messaggio di apertura («nessuno» lo toglie) (testo) | da 1 a 32 caratteri |

### /admin-ticket-pannelli pubblica

**Pubblica qui i bottoni di uno o più pannelli.**

Manda il messaggio con i bottoni **nel canale dove sei**. Più pannelli insieme si separano con una virgola.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ticket-pannelli pubblica pannelli:Aiuto, Segnalazioni titolo:Serve una mano? testo:Scegli qui sotto`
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

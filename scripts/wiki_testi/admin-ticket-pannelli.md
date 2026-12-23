Un **pannello** è un tipo di ticket con il suo bottone, le sue domande e la sua categoria: «Aiuto», «Candidature», «Segnalazioni». Si crea, si riempie e si pubblica.

## Creare un pannello

### modello
La strada più corta: un pannello già pronto con domande, motivi e risposte. Senza opzioni mostra i modelli.
> /admin-ticket-pannelli modello modello:supporto categoria:Assistenza

### crea
Un pannello vuoto, tutto da riempire. `{utente}` nel benvenuto diventa una menzione.
> /admin-ticket-pannelli crea nome:Aiuto categoria:Assistenza etichetta:Chiedi aiuto emoji:🎫 benvenuto:Ciao {utente}, dicci tutto!

### duplica
Copia un pannello intero con un nome nuovo, oppure solo una sua risposta pronta su un altro.
> /admin-ticket-pannelli duplica da:Aiuto nome:Aiuto VIP

### elenco
Tutti i pannelli del server.

### rimuovi
Lo elimina con domande e risposte. I bottoni già pubblicati diranno che non è più disponibile.
> /admin-ticket-pannelli rimuovi nome:Aiuto

## Le domande all'apertura

Una finestra che la persona compila prima di aprire: lo staff sa già di cosa si parla. Al massimo 5 domande.

### modulo-aggiungi
Aggiunge una domanda: testo libero, scelta da un elenco, oppure un utente, ruolo o canale.
> /admin-ticket-pannelli modulo-aggiungi pannello:Aiuto domanda:Cosa succede? lunga:True
> /admin-ticket-pannelli modulo-aggiungi pannello:Aiuto domanda:Dove? tipo:scelta voci:Chat; Vocale; Altro

### modulo-mostra
Le domande con il loro numero.

### modulo-togli
Toglie una domanda, con il numero.
> /admin-ticket-pannelli modulo-togli pannello:Aiuto numero:2

### modulo-copia
Copia le domande su un altro pannello, **sostituendo** le sue. Poi restano separate.
> /admin-ticket-pannelli modulo-copia da:Aiuto a:Aiuto VIP

## I motivi

Un menu a tendina: chi apre sceglie il motivo con un clic.

### motivo-aggiungi
Aggiunge una voce, fino a 24.
> /admin-ticket-pannelli motivo-aggiungi pannello:Aiuto etichetta:Problema con un ruolo emoji:🎭

### motivo-togli
Toglie una voce. Senza numero le elenca.
> /admin-ticket-pannelli motivo-togli pannello:Aiuto numero:1

## Aspetto e pubblicazione

### aspetto
Colore del bottone, testo del menu e messaggio d'apertura, anche un embed salvato.
> /admin-ticket-pannelli aspetto pannello:Aiuto colore_bottone:verde

### pubblica
Manda il messaggio con i bottoni **nel canale dove sei**. Più pannelli insieme si separano con una virgola.
> /admin-ticket-pannelli pubblica pannelli:Aiuto, Segnalazioni titolo:Serve una mano? testo:Scegli qui sotto

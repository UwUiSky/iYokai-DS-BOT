La radio e le fonti della musica. **Solo per il proprietario del bot**, con il codice a 6 cifre dove serve.

## La radio

### start
La fa partire nel tuo canale, nel punto in cui è per tutti.

### stop
Esce dalla radio in questo server.

### list-tracks
I brani, con il numero.

### add-track
Aggiunge un brano da un link o da una ricerca.
> /owner-radio add-track query:shiki no uta codice:123456

### add-local
Aggiunge un file dalla cartella degli inediti.
> /owner-radio add-local filename:brano.mp3 label:Inedito codice:123456

### remove-track
Lo toglie.
> /owner-radio remove-track track_id:7 codice:123456

### cartella
Rilegge la cartella dei tuoi brani, e accende o spegne le anteprime per tutti.
> /owner-radio cartella azione:Rileggi

## Fonti e ricerche

### fonti
Quali fonti sono accese. Le chiavi non si vedono mai.

### sorgente
Ne accende o spegne una senza riavviare.
> /owner-radio sorgente fonte:SoundCloud stato:Spenta codice:123456

### genere
Le playlist del menu `/music genere`.
> /owner-radio genere azione:Elenco

### blocca-parola
Parole vietate nei titoli, ovunque.
> /owner-radio blocca-parola azione:Elenco

### paese
Da che paese risultano le ricerche. `-` toglie il limite.
> /owner-radio paese codice:IT

## Se la musica non va

### stato
Quanti canali stanno suonando.

### nodi
I collegamenti ai motori della musica.

### riconnetti
Ricollega quelli caduti.

### log
Le ultime righe del registro del motore, senza chiavi.

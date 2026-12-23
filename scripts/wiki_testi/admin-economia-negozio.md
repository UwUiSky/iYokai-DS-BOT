Tenere viva l'economia: eventi, offerte, ricette, stipendi.

## Eventi

### evento avvia
In un canale ogni messaggio dà monete, una volta ogni 30 secondi, fino a un tetto totale.
> /admin-economia-negozio evento avvia canale:#evento monete:10 tetto:5000

### evento chiudi
Lo ferma e dice quante monete sono andate a chi.

### evento codice
Lancia un codice: vince chi lo scrive per primo.
> /admin-economia-negozio evento codice codice:KITSUNE monete:500 minuti:5

### evento riffa
Un premio dalla cassa: si partecipa con un clic, poi si estrae.
> /admin-economia-negozio evento riffa premio:1000 minuti:10

### evento bonus
Un bonus in chat: chi lo prende per primo guadagna di più per un po'.
> /admin-economia-negozio evento bonus percento:50 durata:60

### evento server
Il bonus vale subito per **tutti**.
> /admin-economia-negozio evento server percento:25 minuti:120

### evento casuali
Ogni tanto il bot fa partire un piccolo evento da solo.
> /admin-economia-negozio evento casuali canale:#generale attivi:True

## Offerte e vetrina

### offerta lampo
Un oggetto scontato per poco tempo, con il bottone per comprarlo.
> /admin-economia-negozio offerta lampo oggetto:4 sconto:30 minuti:60 usi:10

### offerta chiudi
La chiude prima.
> /admin-economia-negozio offerta chiudi oggetto:4

### rotazione oggetto
Mette un oggetto tra quelli che compaiono a turno.
> /admin-economia-negozio rotazione oggetto oggetto:4 ruota:True

### rotazione quanti
Quanti ne compaiono ogni giorno. `0` spegne la rotazione.
> /admin-economia-negozio rotazione quanti quanti:3

## Oggetti speciali e ricette

### oggetto-azione
Cosa succede quando si **usa** un oggetto: monete, un ruolo dato o tolto, una creatura.
> /admin-economia-negozio oggetto-azione item_id:4 azione:Dà monete monete:200

### ricetta crea
Più oggetti ne diventano un altro. Gli ingredienti si scrivono `numero:quantità`.
> /admin-economia-negozio ricetta crea nome:spada risultato:9 ingredienti:4:2, 5:1 costo:50

### ricetta elimina
La cancella.
> /admin-economia-negozio ricetta elimina nome:spada

### fondo dai
Consegna un oggetto che i membri hanno donato al fondo premi.
> /admin-economia-negozio fondo dai membro:@Sara oggetto:4

## Stipendi e tasse

### stipendi imposta
Una somma per chi ha un ruolo. Un numero **negativo** è una tassa.
> /admin-economia-negozio stipendi imposta ruolo:@Staff importo:300

### stipendi elenco
Tutti gli stipendi, le tasse e la paga per messaggio.

### stipendi auto
Li paga da solo ogni giorno a un'ora (UTC). Qui si imposta anche quante monete dà un messaggio nei canali scelti.
> /admin-economia-negozio stipendi auto attivo:True ora:18

### stipendi toglie
Toglie quello di un ruolo.
> /admin-economia-negozio stipendi toglie ruolo:@Staff

### stipendi lotteria
Il prezzo del biglietto (`0` la spegne) e quanta parte delle perdite nei giochi torna indietro.
> /admin-economia-negozio stipendi lotteria prezzo:20 rimborso:5

## Guadagni inventati da te

### guadagno crea
Un modo di guadagnare con nome, cifre, pausa e frase tue. I membri lo usano con `/monete rischio guadagna`.
> /admin-economia-negozio guadagno crea nome:pesca-lune minimo:10 massimo:60 pausa_minuti:30 testo:Hai pescato {monete} lune!

### guadagno elimina
Lo cancella.
> /admin-economia-negozio guadagno elimina nome:pesca-lune

### voto
Il premio a chi vota il bot: monete, XP, un bonus a tempo. Senza valori mostra com'è impostato.
> /admin-economia-negozio voto attivo:True monete:500 xp:200

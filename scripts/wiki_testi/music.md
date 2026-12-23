Musica nei canali vocali, da YouTube, Spotify, SoundCloud e altri. Entra in un vocale e scrivi `/music play`. Più bot musicali possono suonare in canali diversi nello stesso momento.

## Ascoltare

### play
Un titolo, un link o un file audio. Anche una playlist intera. `in_cima:True` lo mette subito dopo il brano in corso; `fonte` sceglie dove cercare.
> /music play query:lofi hip hop
> /music play query:https://open.spotify.com/playlist/… in_cima:True

### brano cerca
Mostra 10 risultati e scegli tu: per quando `play` prende la versione sbagliata.
> /music brano cerca testo:shiki no uta

### genere
Scegli un genere dal menu e parte una playlist già pronta.

### radio
Una stazione da tutto il mondo.
> /music radio nome:jazz

### join
Fa entrare il bot senza suonare.

### nowplaying
Cosa sta suonando, a che punto e chi l'ha messo.

### history
Gli ultimi brani suonati, per ritrovarne uno.

### disconnect
Fa uscire il bot dal canale.

## Comandi del lettore

Gli stessi tasti sono sotto il messaggio del brano in corso.

### pause
Mette in pausa.

### resume
Riprende.

### skip
Passa al prossimo.

### previous
Torna al brano di prima.

### stop
Ferma tutto **e svuota la coda**.

### volume set
Il volume, da 0 a 200. Il server può mettere un massimo.
> /music volume set level:60

### volume up
Lo alza, di 10 se non dici quanto.

### volume down
Lo abbassa, di 10 se non dici quanto.

## Dentro il brano

### brano testo
Il testo della canzone.

### brano karaoke
Le righe si accendono a tempo mentre suona. Non tutte le canzoni ce l'hanno.

### brano vai-a
Salta a un punto preciso, o avanti e indietro.
> /music brano vai-a punto:1:30
> /music brano vai-a punto:+0:30

### brano ricomincia
Dall'inizio.

## La coda

### coda mostra
I brani in attesa. Con `file:True` un file con i titoli e i link.

### coda cerca
Trova un brano nella coda e la sua posizione.
> /music coda cerca testo:shiki

### coda sposta
Cambia il posto di un brano.
> /music coda sposta da:8 a:2

### coda cima
Lo mette per primo.
> /music coda cima posizione:8

### coda subito
Lo fa partire **adesso**, saltando quello in corso.
> /music coda subito posizione:8

### coda salta-a
Va al brano numero N; quelli prima vengono saltati.
> /music coda salta-a numero:5

### coda togli
Toglie un brano.
> /music coda togli posizione:3

### coda ultimo
Toglie l'ultimo che hai messo: «ho sbagliato canzone».

### coda miei
Toglie tutti i tuoi.

### coda salta
Toglie un pezzo di coda, o tutti i brani di una persona.
> /music coda salta da:3 a:10

### coda pulisci
Toglie i brani di chi è uscito dal vocale.

### coda svuota
Svuota tutto; il brano in corso continua.

### coda ripristina
Dopo un riavvio del bot, rimette i brani che c'erano.

### coda anteprime
I brani in anteprima scelti dal proprietario del bot.

## Ripetere e mescolare

### shuffle
Mescola la coda, o solo i tuoi brani. `resta:True` la tiene mescolata anche per quelli nuovi.
> /music shuffle resta:True

### loop track
Ripete la canzone in corso. Rifallo per spegnerlo.

### loop queue
Ripete tutta la coda.

### nonstop on
La coda gira senza fine: per un canale con musica 24 ore su 24.

### nonstop off
Lo spegne.

## Effetti sonori

### suono
Un suono della soundboard, nel tuo canale vocale.
> /music suono nome:quack

### suono-altri
Un suono di altri server, se loro lo condividono e il tuo lo permette.
> /music suono-altri cerca:applauso

### suono-ferma
Lo interrompe.

La vita del server: eventi, sondaggi, inviti, compleanni, comandi personalizzati e bacheca.

## Eventi

### eventi crea
Un evento con iscrizioni a bottoni, posti limitati, lista d'attesa e promemoria. Può creare anche l'evento di Discord.
> /utility-server eventi crea titolo:Torneo di carte quando:24/12/2026 21:00 posti:16
> /utility-server eventi crea titolo:Serata film quando:3d evento_discord:True

### eventi elenco
I prossimi eventi, o gli iscritti di uno.

### eventi modifica
Cambia titolo, data, posti o testo. Se si aggiungono posti, chi è in lista d'attesa entra e viene avvisato.
> /utility-server eventi modifica evento:Serata film posti:30

### eventi annulla
Lo annulla: gli iscritti non possono più cambiare.
> /utility-server eventi annulla evento:Serata film

## Sondaggi

### sondaggi crea
Il sondaggio di Discord, fino a 10 opzioni. In più: una discussione collegata, l'inizio programmato, la chiusura a un numero di voti e un premio per i votanti.
> /utility-server sondaggi crea question:Che giochiamo stasera? option1:Minecraft option2:Among Us

### sondaggi bottoni
La versione del bot, fino a 20 opzioni: voto anonimo, risultati solo alla fine, voto riservato a un ruolo, voto pesato.
> /utility-server sondaggi bottoni domanda:Nuovo logo? opzioni:Volpe | Lanterna | Luna anonimo:True risultati:alla fine

### sondaggi modifica
Cambia domanda, opzioni o durata di un sondaggio a bottoni ancora aperto.
> /utility-server sondaggi modifica sondaggio:Nuovo logo?

### sondaggi gestisci
Elenco, risultati finora, o chiusura anticipata.
> /utility-server sondaggi gestisci azione:elenco

## Inviti

Il bot riconosce quasi sempre quale invito è stato usato, non sempre: con tanti ingressi insieme può sbagliare.

### inviti utente
Quante persone hai portato, e quante sono rimaste.
> /utility-server inviti utente utente:@Luca

### inviti classifica
I 10 che hanno invitato di più.
> /utility-server inviti classifica giorni:30

### inviti storico
Chi ha invitato una persona, e chi ha portato lei.
> /utility-server inviti storico utente:@Luca

### inviti codici
I tuoi inviti attivi.

### inviti link
Il tuo link personale, che resta uguale per sempre. Chi entra da lì conta come tuo.

## Compleanni

### compleanno imposta
Registra il tuo: solo giorno e mese, **mai l'anno**.
> /utility-server compleanno imposta giorno:15 mese:6

### compleanno mostra
Il tuo o quello di un altro.

### compleanno prossimi
Chi festeggia nei prossimi giorni.

### compleanno rimuovi
Cancella il tuo.

## Comandi personalizzati (tag)

Risposte e piccoli comandi creati dal server.

### tag usa
Ne usa uno.
> /utility-server tag usa nome:regole

### tag crea
Ne crei uno tuo, se hai il ruolo scelto dal server.
> /utility-server tag crea nome:orari testo:Siamo attivi dalle 21!

### tag modifica
Cambia il testo di un tag tuo.
> /utility-server tag modifica nome:orari testo:Siamo attivi dalle 20!

### tag elimina
Lo cancella.
> /utility-server tag elimina nome:orari

### tag prendi
Se l'autore ha lasciato il server, il tag diventa tuo.
> /utility-server tag prendi nome:orari

### tag prova
Apre una finestra per provare uno script: non salva e non tocca niente di vero.

## Bacheca

### stelle caso
Un messaggio a caso tra i migliori.

### stelle classifica
Chi ha ricevuto più stelle.

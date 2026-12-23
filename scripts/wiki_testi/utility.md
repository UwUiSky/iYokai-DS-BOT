Gli strumenti per **tutti i membri**: promemoria, schede, segnalazioni, lingua, i propri dati.

## Promemoria

### reminder set
«Ricordami tra…». Arriva in privato o nel canale, e può ripetersi. Nel canale, anche gli altri possono iscriversi con un bottone.
> /utility reminder set duration:2h message:togliere la torta dal forno
> /utility reminder set duration:1d message:compiti ripeti:1d

### reminder list
Quelli in attesa, con il numero.

### reminder cancel
Ne annulla uno, o tutti.
> /utility reminder cancel reminder_id:5

## Parlare con lo staff

### report
Segnala una persona. La vede solo lo staff.
> /utility report member:@Luca reason:insulti in privato categoria:insulti

### suggest
Una proposta per il server: viene pubblicata e gli altri votano.
> /utility suggest text:Una serata film ogni venerdì

### modulo
Compila una candidatura o un altro modulo del server.
> /utility modulo nome:staff

### mie-sanzioni
Le sanzioni che hai ricevuto. Le vedi solo tu, se il server lo permette.

### verifica
Per entrare nel server, se non trovi il messaggio con il bottone.

## Ruoli e nome

### ruolo
Prendi o lasci i ruoli che lo staff ha messo a scelta. Senza nome si apre un menu.
> /utility ruolo ruolo:@Notifiche

### identita colore
Il colore del tuo nome, dalla tavolozza del server.
> /utility identita colore colore:Rosso

### identita ruolo-mio
Se lo staff te ne ha dato uno, cambi nome e colore del tuo ruolo personale.
> /utility identita ruolo-mio nome:Volpe Rossa colore:#C24A3A

### lingua
La lingua delle risposte che vedi solo tu, e il tuo fuso orario.
> /utility lingua lingua:Italiano fuso:Europe/Rome

## Schede informative

### scheda utente
Date, ruoli e ID di una persona.
> /utility scheda utente membro:@Luca

### scheda server
Proprietario, data, numeri, boost.

### scheda canale
Tutto su un canale.

### scheda ruolo
Quanti lo hanno, colore, permessi.
> /utility scheda ruolo ruolo:@Moderatore

### scheda ruoli
Tutti i ruoli del server.

### scheda membri
Chi ha un certo ruolo. Il file completo vuole «Gestire il server».
> /utility scheda membri ruolo:@Moderatore

### scheda permessi
Cosa può fare una persona, o il bot, in un canale: utile per capire perché qualcosa non funziona.
> /utility scheda permessi membro:@Luca canale:#generale

### scheda emoji
ID, data e immagine in grande di un'emoji.
> /utility scheda emoji emoji:🦊

### scheda invito
A quale server porta un invito e quando scade.
> /utility scheda invito codice:abc123

### scheda anzianita
Gli account più vecchi o più nuovi, chi è entrato per primo o per ultimo.
> /utility scheda anzianita tipo:Entrati per primi

### serverstats
Grafici del server: crescita, canali e persone più attivi, ore di punta. Anche in file.
> /utility serverstats vista:Canali più attivi days:30

## Messaggi cancellati

Il bot ricorda gli ultimi messaggi per **5 minuti**, poi li dimentica. Lo staff può spegnere la funzione.

### snipe messaggio
L'ultimo messaggio cancellato nel canale.

### snipe modifica
Com'era l'ultimo messaggio modificato.

### snipe reazione
L'ultima reazione tolta.

## Piccoli strumenti

### strumenti avatar
La foto profilo in grande.
> /utility strumenti avatar utente:@Luca

### strumenti cronometro
Un cronometro con giri e stop.

### strumenti caratteri
Che carattere è questo? Nome e codice, utile per i nomi scritti con simboli strani.
> /utility strumenti caratteri testo:ꜱᴀᴋᴜʀᴀ

## I tuoi dati

### privacy esporta
Un file con tutto ciò che il bot sa di te.

### privacy cancella
Chiede di cancellare i tuoi dati.

### privacy statistiche
Compari come «utente anonimo» nelle classifiche, anche per il passato.
> /utility privacy statistiche anonimo:True

## Sul bot

### info
Versione, link per invitarlo e per chiedere aiuto.

### novita
Le ultime cose aggiunte.

### ping
Dice se il bot è acceso e quanto è veloce.

### richiedi-comando
Manca un comando? Lo proponi a chi sviluppa il bot.

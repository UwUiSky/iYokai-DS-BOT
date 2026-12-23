**iYokai App** si installa **sul tuo account**, non su un server: i comandi funzionano ovunque, anche in privato e dove il bot non c'è (tranne `/canale`, vedi sotto). Con `privata:True` la risposta la vedi solo tu.

## Per iniziare

### trova
Non sai che comando usare? Scrivi cosa vuoi fare.
> /trova cosa:tradurre un messaggio

### assistente
Fai una domanda su come si fa una cosa, anche con risposta a voce.
> /assistente domanda:come creo un promemoria?

### profilo
Il tuo profilo globale: livello, clan, medaglie. Con `carta:True` l'immagine.
> /profilo carta:True

## Promemoria e note

### promemoria crea
Ti scrive in privato tra il tempo che scegli.
> /promemoria crea durata:30m testo:spegnere il forno

### promemoria elenco
Quelli in attesa.

### promemoria annulla
Ne toglie uno.
> /promemoria annulla numero:2

### note aggiungi
Una nota, o una voce in una lista.
> /note aggiungi testo:latte lista:spesa

### note elenco
Le tue note, o una lista.
> /note elenco lista:spesa

### note rimuovi
Ne toglie una.
> /note rimuovi numero:3

### segnalibri elenco
I messaggi che hai salvato dal menu del messaggio, «Salva nei segnalibri».

### segnalibri rimuovi
Ne toglie uno.
> /segnalibri rimuovi numero:3

## Nel canale dove sei

Questi quattro sono l'eccezione: funzionano solo nei server dove c'è **anche il bot iYokai**, e solo nei canali che puoi leggere anche tu.

### canale riassumi
Il riassunto degli ultimi messaggi.
> /canale riassumi messaggi:50

### canale traduci
Li traduce nella tua lingua.
> /canale traduci messaggi:10

### canale cerca
Trova una parola negli ultimi messaggi.
> /canale cerca testo:orario

### canale promemoria
Un promemoria **nel canale**, non in privato.
> /canale promemoria durata:1h testo:Si comincia!

## Risposte pronte

Testi che scrivi spesso, richiamati con un nome.

### risposta salva
Ne salva una, anche con titolo e colore.
> /risposta salva nome:orari testo:Sono attivo dalle 18 alle 22

### risposta usa
La scrive nella chat.
> /risposta usa nome:orari

### risposta elenco
Quelle che hai.

### risposta rimuovi
Ne toglie una.
> /risposta rimuovi nome:orari

## Strumenti

### strumenti calcola
Una calcolatrice.
> /strumenti calcola espressione:(2+3)*4

### strumenti converti
Chilometri, chili, gradi e altre misure.
> /strumenti converti valore:10 da:km a:mi

### strumenti fuso
Che ora è da un'altra parte.
> /strumenti fuso a:Asia/Tokyo

### strumenti colore
Fa vedere un colore e i suoi codici.
> /strumenti colore codice:#C24A3A

### strumenti qr
Crea un codice QR.
> /strumenti qr testo:https://esempio.it

## Svago

### divertimento dado
Un dado o una formula.
> /divertimento dado formula:3d6+2

### divertimento moneta
Testa o croce.

### divertimento numero
Un numero a caso.
> /divertimento numero minimo:1 massimo:50

### divertimento scegli
Sceglie tra le tue opzioni.
> /divertimento scegli opzioni:pizza, sushi

### divertimento palla8
La palla magica.
> /divertimento palla8 domanda:Pioverà?

### divertimento forbici
Sasso, carta, forbici contro il bot.

### divertimento barzelletta
Una barzelletta.

### divertimento curiosita
Una curiosità.

### divertimento citazione
Una citazione.

### divertimento casuale
Un argomento, un consiglio, un «preferiresti».

### divertimento ship
La compatibilità tra due persone, per ridere.
> /divertimento ship utente1:@Luca utente2:@Sara

### divertimento valuta
Un voto da 0 a 10.
> /divertimento valuta cosa:la pizza con l'ananas

### divertimento testo
Riscrive una frase con caratteri speciali.

### divertimento meme
Un meme con le tue scritte.
> /divertimento meme alto:quando il bot basso:funziona immagine:(file)

### divertimento effetto
Un effetto su una foto profilo.

### divertimento animale
La foto di un animale.

### divertimento immagine
Cerca una foto adatta a tutti.
> /divertimento immagine cerca:volpe nella neve

## Musica

### playlist crea
Una playlist tua, la stessa di `/music-playlist`.
> /playlist crea nome:studio

### playlist aggiungi
Aggiunge un brano.
> /playlist aggiungi nome:studio brano:shiki no uta

### playlist mostra
I suoi brani.
> /playlist mostra nome:studio

### playlist elenco
Tutte le tue.

### playlist togli
Toglie un brano.
> /playlist togli nome:studio posizione:4

### playlist elimina
La cancella.
> /playlist elimina nome:studio

### radio ora
Cosa suona adesso la radio iYokai.

## iYokai Desktop e Android

### desktop collega
Collega il programma al tuo account. **Non usare mai un codice dato da qualcun altro**: vedrebbe i tuoi avvisi.
> /desktop collega codice:AB12CD34

### desktop stato
Com'è collegato e quali avvisi hai.

### desktop avvisi
Accende o spegne gli avvisi sul computer.
> /desktop avvisi acceso:True

### desktop parole
Parole che ti fanno arrivare un avviso.
> /desktop parole parole:torneo, iyokai

### desktop dispositivi
I tuoi dispositivi, per scollegarne uno.

### desktop staff
Permette a un dispositivo di agire nei server dove sei staff. A ogni azione il bot ricontrolla i tuoi permessi.

### desktop scollega
Toglie il codice: il programma non entra più.

## Le tue impostazioni

### impostazioni mostra
Come sono adesso.

### impostazioni lingua
La lingua delle risposte che vedi solo tu.

### impostazioni risposte
Se le risposte le vedi solo tu o tutti.
> /impostazioni risposte private:True

### impostazioni dm
Se l'app può scriverti in privato. Serve per i promemoria.
> /impostazioni dm attivi:True

### impostazioni profilo
Se gli altri possono vedere il tuo profilo.
> /impostazioni profilo visibile:False

### impostazioni storico
Se ricordare i tuoi ultimi comandi. Spegnerlo cancella anche quelli già salvati.
> /impostazioni storico attivo:False

### storico elenco
I tuoi ultimi comandi, tenuti al massimo 90 giorni.

### storico azzera
Li cancella.

## Chiedere aiuto

### supporto apri
Una richiesta allo staff di iYokai. Ti rispondono in privato.
> /supporto apri oggetto:Desktop non si collega testo:Mi dice codice scaduto

### supporto rispondi
Aggiunge qualcosa a una richiesta aperta.
> /supporto rispondi numero:8 testo:Ora funziona, grazie!

### supporto elenco
Le tue richieste.

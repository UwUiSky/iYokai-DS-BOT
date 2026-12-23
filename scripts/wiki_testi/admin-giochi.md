Regole dei giochi: quiz, conteggio, tela, carte, telefono, e chi non può giocare.

## Conteggio

### conteggio canale
Il canale dove si conta (fino a 10), come si scrivono i numeri — normali, binari, romani, lettere — e se si può aggiungere un commento.
> /admin-giochi conteggio canale azione:aggiungi o cambia canale:#conteggio modo:decimale

### conteggio regole
Per quanti minuti chi sbaglia non può contare, e un ruolo per l'ultimo che ha contato.
> /admin-giochi conteggio regole canale:#conteggio punizione_minuti:10

### conteggio traguardo
Un messaggio o un ruolo quando si arriva a un numero, o ogni tanti.
> /admin-giochi conteggio traguardo azione:aggiungi canale:#conteggio ogni:100 messaggio:{utente} ha scritto {numero}!

### conteggio importa
Porta i punteggi da un altro bot, con un file.
> /admin-giochi conteggio importa canale:#conteggio file:(file)

## Quiz e battitura

### quiz regole
Punti, secondi, se mostrare la risposta giusta, se il bot gioca anche lui.
> /admin-giochi quiz regole punti:10 secondi:20 mostra_risposta:True

### quiz carica
Aggiunge domande tue da un file CSV (`domanda, giusta, 3 sbagliate, tema`) o JSON. Fino a 300 per server.
> /admin-giochi quiz carica file:(file)

### quiz elenca
Le domande caricate, con il numero.

### quiz rimuovi
Ne toglie una.
> /admin-giochi quiz rimuovi numero:12

### battitura aggiungi
Apre una finestra per scrivere un testo da copiare in gara.

### battitura elenca
I testi del server.

### battitura rimuovi
Ne toglie uno.
> /admin-giochi battitura rimuovi numero:2

## Carte e servizi esterni

### carte pacchetti
Quali pacchetti di carte si possono usare. Quello per adulti parte solo nei canali con limite d'età.
> /admin-giochi carte pacchetti gamer:True adulti:False

### servizi
Accende le immagini di Lemmy e la ricerca di GIF, spente di base perché il contenuto viene da fuori.
> /admin-giochi servizi gif_cerca:True

## Tela di pixel

### tela impostazioni
Quanto aspettare tra un pixel e l'altro, quanto costa saltare l'attesa, e se mostrare la tela su una pagina web che tutti possono guardare.
> /admin-giochi tela impostazioni pausa:300 costo_minuto:5 pubblica:True

### tela togli-utente
Cancella tutti i pixel di una persona: per rimediare a un disegno offensivo.
> /admin-giochi tela togli-utente utente:@Luca

### tela blocca
Non potrà più colorare.
> /admin-giochi tela blocca utente:@Luca

### tela sblocca
Può tornare a colorare.
> /admin-giochi tela sblocca utente:@Luca

### tela azzera
Svuota tutta la tela. Va confermato.
> /admin-giochi tela azzera conferma:True

## Telefono tra server

### telefono consenso
Lo accende o lo spegne. Ogni chiamata va comunque accettata.
> /admin-giochi telefono consenso attivo:True

### telefono canale
Dove si parla: conviene un canale fatto apposta.
> /admin-giochi telefono canale canale:#telefono

### telefono blocca
Blocca una persona tua, o un altro server.
> /admin-giochi telefono blocca utente:@Luca

### telefono registro
Le ultime chiamate: con quale server, quando, quanto. **Mai** il testo.

## Giocatori

### sospensione
Ferma una persona da tutti i giochi, per un po' o finché non la riabiliti. La persona può chiedere una revisione, che qui si accoglie o si respinge.
> /admin-giochi sospensione azione:sospendi utente:@Luca durata:7d motivo:account doppio

### punteggi azzera
Riporta a zero la classifica di una gara, con conferma.
> /admin-giochi punteggi azzera gara:Quiz

### auto togli-foto
Toglie una foto d'auto non adatta.
> /admin-giochi auto togli-foto utente:@Luca

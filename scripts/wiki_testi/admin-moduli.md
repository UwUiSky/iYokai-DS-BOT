Le funzioni per la comunità: bacheca dei messaggi migliori, compleanni, contatori, candidature, statistiche, citazioni e pesi dei sondaggi.

## Bacheca (starboard)

I messaggi che ricevono abbastanza stelle vengono ripubblicati in un canale: il «meglio di» del server.

### starboard imposta
Scegli il canale, quante stelle servono e, se vuoi, un'altra emoji. Puoi decidere se vale la stella di chi ha scritto, se includere i canali per adulti, se solo il bot può scrivere nella bacheca. Con `canale_auto` ogni messaggio di un canale ci finisce senza voti.
> /admin-moduli starboard imposta canale:#bacheca soglia:5

### starboard soglia
Cambia solo il numero di stelle.
> /admin-moduli starboard soglia numero:8

### starboard esclusi
Canali da cui non si prende mai niente, per esempio quelli dello staff.
> /admin-moduli starboard esclusi canale:#staff

### starboard stato
Come è impostata adesso, tutto in una schermata.

### starboard disattiva
La spegne. I messaggi già pubblicati restano.

## Compleanni

### compleanni canale
Dove fare gli auguri e con quale testo. Un solo messaggio al giorno per tutti; `{users}` diventa l'elenco dei festeggiati. Senza canale si spegne.
> /admin-moduli compleanni canale canale:#generale messaggio:Tanti auguri a {users}!

### compleanni ruolo
Un ruolo dato per 24 ore al festeggiato. Senza ruolo si toglie la funzione.
> /admin-moduli compleanni ruolo ruolo:@Festeggiato

### compleanni membro
Registra il compleanno al posto di una persona. Solo giorno e mese, mai l'anno. La persona può cambiarlo o cancellarlo da sola.
> /admin-moduli compleanni membro membro:@Luca giorno:15 mese:6

### compleanni stato
Canale, ruolo, testo e quanti compleanni sono registrati.

## Contatori

Canali che nel nome mostrano un numero, per esempio «Membri: 1.240». Si aggiornano ogni 10 minuti: è il ritmo che permette Discord.

### contatori categoria
Il modo più veloce: crea una categoria con i contatori più usati, base o completa.
> /admin-moduli contatori categoria modello:Base: membri, bot, online, boost

### contatori crea
Un contatore a scelta: membri, online, chi ha un ruolo, orologio, conto alla rovescia, iscritti a un canale, giocatori di un server di gioco, un obiettivo da raggiungere. `{n}` è il posto del numero nel nome.
> /admin-moduli contatori crea tipo:membri etichetta:Membri: {n}

### contatori modifica
Cambia nome, obiettivo o parametro di un contatore, con il numero preso dall'elenco.
> /admin-moduli contatori modifica numero:3 etichetta:Siamo in {n}

### contatori elenco
Tutti i contatori, con il loro numero.

### contatori elimina
Smette di aggiornarne uno. Il canale resta: si cancella a mano.
> /admin-moduli contatori elimina numero:3

### contatori azzera
Smette di aggiornarli tutti, dopo una conferma. I canali restano.

## Candidature e moduli da compilare

Una finestra con le tue domande: per entrare nello staff, chiedere un ruolo, iscriversi a qualcosa. I membri la aprono con `/utility modulo`.

### candidature crea
Fino a 5 domande separate da `|`; un `+` davanti vuol dire risposta lunga. Le risposte arrivano nel canale scelto, con i bottoni per accettare o rifiutare; chi è accettato può ricevere un ruolo.
> /admin-moduli candidature crea nome:staff titolo:Candidatura staff canale:#candidature domande:Quanti anni hai?|+Perché vuoi entrare? ruolo:@Mod in prova

### candidature elenco
I moduli di questo server.

### candidature elimina
Cancella un modulo **e tutte le risposte ricevute**.
> /admin-moduli candidature elimina nome:staff

## Statistiche

Messaggi, minuti in vocale e membri, conservati 90 giorni. Si guardano con `/utility-server`. Bot e webhook non si contano, e il testo dei messaggi non viene salvato.

### statistiche impostazioni
Quali canali, ruoli e persone contare o escludere, e chi può vedere i numeri. Ripetere la stessa scelta la toglie. Con `online:True` ogni ora si salva quanti sono online.
> /admin-moduli statistiche impostazioni canale:#staff modo_canali:Escludi questi

### statistiche elenco
Regole ed esclusioni attive.

### statistiche ruolo-aggiungi
Dà un ruolo a chi è attivo e lo toglie a chi smette. Si può chiedere una seconda condizione. Il controllo passa ogni 30 minuti.
> /admin-moduli statistiche ruolo-aggiungi ruolo:@Attivo metrica:Messaggi soglia:100 giorni:7

### statistiche ruolo-elimina
Toglie una regola, con il numero preso dall'elenco.
> /admin-moduli statistiche ruolo-elimina regola:2

### statistiche diagnosi
Se i numeri non tornano: dice se il modulo è acceso, cosa è escluso, quali canali il bot non può leggere e quanti messaggi ha contato oggi.

### statistiche esporta
Un file ZIP con statistiche, contatori e regole.

## Altro

### citazioni azione
Scarica le citazioni salvate, le ricarica da un file, o le cancella tutte (con conferma).
> /admin-moduli citazioni azione azione:esporta

### sondaggi pesi
Il voto di un ruolo vale di più nei sondaggi. Fino a 25 ruoli, peso da 1 a 100.
> /admin-moduli sondaggi pesi azione:imposta ruolo:@Staff peso:2

Far succedere le cose da sole: rispondere a una parola, far partire un tag a un orario, creare comandi del server.

## Risposte automatiche

Il bot legge una parola e risponde.

### risposte crea
Una parola, una risposta. Si può limitare a un canale o a un ruolo.
> /admin-automazioni risposte crea parola:quando si gioca risposta:Ogni venerdì alle 21!

### risposte elenco
Tutte, con il numero.

### risposte mostra
Una sola nel dettaglio, con chi è escluso.
> /admin-automazioni risposte mostra numero:3

### risposte modifica
La cambia. `ovunque:True` toglie il limite di canale e di ruolo.
> /admin-automazioni risposte modifica numero:3 risposta:Ogni sabato alle 21!

### risposte escludi
Persone, canali o ruoli che non la fanno scattare.
> /admin-automazioni risposte escludi numero:3 canale:#annunci

### risposte elimina
Ne cancella una.
> /admin-automazioni risposte elimina numero:3

### risposte svuota
Le cancella tutte, con conferma. Non si torna indietro.

### risposte globali
Usa o no anche le risposte comuni a tutti i server, scritte dal proprietario del bot.
> /admin-automazioni risposte globali accese:False

## Inneschi

Fanno partire un tag senza che nessuno lo chiami.

### inneschi aggiungi
Quando: qualcuno mette una reazione, ogni tanto, a un orario, su un bottone, quando si dà o si toglie un ruolo, o a ogni messaggio in un canale.
> /admin-automazioni inneschi aggiungi tag:saluto tipo:intervallo (ogni tanto, da 10 minuti) valore:2h canale:#generale

### inneschi elenco
Quelli attivi.

### inneschi avvia-ora
Lo fa partire subito, per provarlo.
> /admin-automazioni inneschi avvia-ora numero:2

### inneschi togli
Lo toglie.
> /admin-automazioni inneschi togli numero:2

### programma
Un'azione tra un po': dare o togliere un ruolo, un messaggio, riaprire un canale. Al massimo 5 in attesa. Quando scatta, il bot ricontrolla che tu ne abbia ancora il permesso.
> /admin-automazioni programma operazione:aggiungi tipo:togli ruolo tra:7d ruolo:@Ospite utente:@Luca

## Comandi e menu tuoi

### slash pubblica
Crea un vero comando `/` del server, che risponde con un tag.
> /admin-automazioni slash pubblica nome:orari tag:orari descrizione:Quando siamo attivi

### slash menu
Aggiunge una voce al menu che si apre col **tasto destro** (o tenendo premuto) su una persona o un messaggio.
> /admin-automazioni slash menu azione:aggiungi o cambia tipo:su un utente nome:Dai il benvenuto tag:saluto

### slash elenco
Comandi e voci creati.

### slash togli
Toglie un comando.
> /admin-automazioni slash togli nome:orari

## Quando qualcosa non va

### script errori
Gli ultimi 10 errori dello script di un tag: dicono dove correggere.
> /admin-automazioni script errori nome:saluto

Le regolazioni fini di **ogni pannello**. Nessuna è obbligatoria: si cambiano quando serve. Dove si può scrivere «nessuno», quella parola toglie la scelta.

## Vedere tutto

### mostra
Tutte le opzioni di un pannello in una schermata.

## Chi può aprire e quando

### accesso
Regole per ruolo, lette dall'alto: vince la prima che tocca un ruolo della persona. Senza regole possono aprire tutti. `solo_admin` fa nascere i ticket visibili solo agli admin dei ticket.
> /admin-ticket-opzioni accesso pannello:Aiuto VIP ruolo:@VIP regola:permetti

### orari
Quando è aperto, in che fuso, e cosa leggere fuori orario. Si può anche lasciare aprire lo stesso, con un avviso.
> /admin-ticket-opzioni orari pannello:Aiuto orari:lun-ven 09:00-18:00; sab 10:00-12:00 fuso:Europe/Rome

### limiti
Quanti ticket aperti in tutto il pannello, quanto aspettare tra due, chi salta le regole. `riserva` tiene pronti alcuni canali vuoti, così il ticket si apre all'istante.
> /admin-ticket-opzioni limiti pannello:Aiuto massimo:50 pausa_minuti:30

## Il canale del ticket

### canale
Il nome dei canali (`{numero}`, `{utente}`), le categorie di riserva quando la prima è piena (Discord ne tiene 50 per categoria), oppure i ticket come thread privati.
> /admin-ticket-opzioni canale pannello:Aiuto nome:aiuto-{numero}

### permessi
Cosa la persona **non** può fare nel ticket, chi può solo guardare, quale ruolo ha finché è aperto, e quale squadra risponde al posto del supporto generale.
> /admin-ticket-opzioni permessi pannello:Aiuto togli:link, vocali osservatori:@Mod in prova

## Avvisi e messaggi

### avvisi
Chi menzionare all'apertura, se cancellare subito il ping e se fissare il primo messaggio.
> /admin-ticket-opzioni avvisi pannello:Aiuto ruoli:@Supporto cancella:True

### messaggi
I testi in privato all'apertura e alla chiusura, e quelli di quando lo staff prende o lascia il ticket.
> /admin-ticket-opzioni messaggi pannello:Aiuto dm_chiusura:Grazie {utente}, il ticket {numero} è chiuso. transcript_dm:True

## Presa in carico

### presa
Cosa succede quando uno dello staff se ne occupa: spostare il canale, lasciare agli altri solo la lettura, o assegnarlo da solo a chi risponde per primo.
> /admin-ticket-opzioni presa pannello:Aiuto automatica:True esclusiva:vedono ma non scrivono

### attesa
Dopo la risposta dello staff, se la persona tace, il ticket passa nella categoria «in attesa»: si vede subito cosa resta da fare.
> /admin-ticket-opzioni attesa pannello:Aiuto categoria:In attesa dopo_minuti:120

## Chiusura e automatismi

### chiusura
Conferma, chi può chiudere, formato della conversazione salvata. Con `due_passi` il canale chiuso **non** sparisce: restano i bottoni Riapri, Elimina e Transcript, ed eventualmente si elimina da solo dopo ore.
> /admin-ticket-opzioni chiusura pannello:Aiuto due_passi:True elimina_dopo_ore:72 formato:html

### regole
«Se l'utente non scrive da un giorno, manda un messaggio; dopo tre, chiudi». Se ne possono aggiungere più di una.
> /admin-ticket-opzioni regole pannello:Aiuto operazione:aggiungi chi:utente minuti:1440 azione:messaggio testo:Ci sei ancora, {utente}?

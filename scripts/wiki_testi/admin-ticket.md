Le impostazioni generali dei ticket: dove nascono, chi risponde, archivio, risposte pronte, ModMail. Per creare i bottoni: [`/admin-ticket-pannelli`](Gruppo-admin-ticket-pannelli.md). Passo per passo: [Ticket](Ticket.md).

## Partire

### setup
Il minimo per cominciare: la categoria dove nascono i canali e il ruolo che risponde.
> /admin-ticket setup category:Assistenza support_role:@Supporto

### panel
Pubblica nel canale in cui sei il pannello **semplice**, con un solo bottone. Per averne più di uno, con domande e testi tuoi, usa i pannelli.

### limite
Quanti ticket aperti insieme può avere una persona, da 1 a 5.
> /admin-ticket limite massimo:2

### categoria aggiungi
Nel pannello semplice aggiunge una scelta («Supporto tecnico», «Segnalazioni»), ognuna nella sua categoria di Discord.
> /admin-ticket categoria aggiungi label:Supporto tecnico category:Assistenza emoji:🔧

### categoria togli
Toglie una scelta, scritta con il nome esatto.
> /admin-ticket categoria togli label:Supporto tecnico

### categoria elenco
Le scelte attuali e dove portano.

## Chi risponde

### ruolo aggiungi
Un ruolo dello staff. **Addetto** vede e risponde; **admin** può anche forzare la chiusura e vedere i ticket riservati.
> /admin-ticket ruolo aggiungi role:@Supporto livello:addetto

### ruolo togli
Non vedrà i ticket nuovi. Quelli già aperti restano visibili fino alla chiusura.
> /admin-ticket ruolo togli role:@Supporto

### ruolo elenco
I ruoli dello staff dei ticket, con il livello.

## Tenere in ordine

### etichette aggiungi
Un'etichetta colorata da mettere ai ticket: «in attesa», «bug», «pagamenti». Al massimo 25.
> /admin-ticket etichette aggiungi nome:bug colore:#C24A3A emoji:🐛

### etichette togli
La toglie, anche dai ticket che ce l'hanno.
> /admin-ticket etichette togli nome:bug

### etichette elenco
Tutte le etichette.

### chiusura-auto
Chiude da soli i ticket in cui nessuno scrive da un po'. `0` la spegne. Vale per quelli aperti da adesso.
> /admin-ticket chiusura-auto pannello:Aiuto minuti:2880

### sollecito
Se lo staff non risponde entro i minuti scelti, il bot chiede alla persona di cosa ha bisogno, prova con una risposta pronta e, se non basta, chiama il ruolo.
> /admin-ticket sollecito pannello:Aiuto minuti:30 ruolo:@Supporto

### chiudi-tutti
Chiude i ticket aperti, 25 per volta; se ne restano, ripeti.
> /admin-ticket chiudi-tutti motivo:pulizia di fine mese

## Fermare gli abusi

### lista-nera
Chi non può aprire ticket, persona o ruolo. Lo staff non è mai bloccato.
> /admin-ticket lista-nera azione:aggiungi utente:@Luca motivo:ticket finti

### sospendi
Chiude l'apertura a tutti, con un motivo, per esempio di notte o durante un problema. Usato **senza motivo** riapre.
> /admin-ticket sospendi motivo:stiamo aggiornando il server ore:3

## Archivio, voti e numeri

### archivio
Dove finisce la conversazione di ogni ticket chiuso: un canale e, se lo colleghi dal pannello web, anche Google Drive.
> /admin-ticket archivio canale:#archivio-ticket

### log
Quali azioni sui ticket scrivere nel log. Sono **tutte spente** finché non le accendi.
> /admin-ticket log azione:tutte acceso:True canale:#log-ticket

### voto
Alla chiusura chiede in privato un voto da 1 a 5 stelle, più una domanda tua se vuoi.
> /admin-ticket voto pannello:Aiuto attivo:True questionario:Cosa possiamo migliorare?

### stats
Ticket aperti e chiusi, tempo della prima risposta, voti; anche di un solo operatore. Con `dettagli:True` ore di punta, arretrato e motivi.
> /admin-ticket stats operator:@Sara dettagli:True

## Risposte pronte

Una piccola base di conoscenza: le domande che arrivano sempre, con la risposta scritta una volta.

### risposte articolo
Scrive un articolo in una finestra, ne corregge uno o lo elimina.
> /admin-ticket risposte articolo numero:4

### risposte standard
Per un pannello, il bot impara le risposte ripetute dallo staff e le propone: valgono solo dopo l'approvazione di una persona.
> /admin-ticket risposte standard pannello:Aiuto attive:True

### risposte elenco
Quelle approvate, o quelle in attesa.
> /admin-ticket risposte elenco stato:in attesa

### risposte modifica
Corregge il testo.
> /admin-ticket risposte modifica numero:4

### risposte elimina
La cancella.
> /admin-ticket risposte elimina numero:4

## ModMail

I ticket in privato: comodo per chi non vuole aprire un canale. Ha senso in un server dove lo staff preferisce scrivere tutto da un posto solo.

### modmail attiva
Lo accende e sceglie la categoria dei canali dello staff. Spegnerlo non chiude le conversazioni in corso.
> /admin-ticket modmail attiva attivo:True categoria:ModMail

### modmail opzioni
Risposte anonime o firmate; ogni messaggio dello staff inoltrato da solo (quelli che iniziano con `//` restano interni); conferma prima dell'invio.
> /admin-ticket modmail opzioni anonimo:True inoltra_tutto:True

### modmail blocca
Una persona non può più usare il ModMail. La conversazione aperta si chiude. `bloccato:False` la riammette.
> /admin-ticket modmail blocca utente:@Luca

## Roblox

### bloxlink
Salva la chiave Bloxlink del server, che serve a mostrare nel ticket il profilo Roblox di chi scrive. Si incolla in una finestra privata; vuota la toglie. Poi si accende con `roblox` in `/admin-ticket setup`.

Tutto ciò che **fa uscire** una persona dal server, i ban a tempo e i ricorsi. Prima di ogni sanzione il bot prova ad avvisare in privato; se la persona ha i messaggi chiusi, la sanzione parte lo stesso e la risposta lo dice.

## Espellere e bannare

Dal più leggero al più pesante: il kick lascia rientrare subito, il softban anche ma pulisce i messaggi, il tempban scade da solo, il ban no.

### kick
Fa uscire la persona, che può rientrare con un invito. Se vuoi, cancella anche i suoi messaggi recenti.
> /mod-ban kick member:@Luca reason:account doppio

### softban
Banna e sbanna subito: serve a cancellare in un colpo i messaggi recenti (di base l'ultimo giorno) senza tenere la persona fuori. Se lo sblocco automatico non riesce il bot te lo dice, e si fa a mano con `/mod-ban unban`.
> /mod-ban softban member:@Luca delete_message_days:3 reason:spam in tutti i canali

### tempban
Ban che finisce da solo, anche se nel frattempo il bot si riavvia. Tre modi: **fuori dal server**; **fuori, con invito e ruoli al rientro**; **isolamento**, cioè resta ma vede un canale solo. Per allungarlo o accorciarlo: `/mod-casi caso durata`.
> /mod-ban tempban member:@Luca duration:7d reason:recidivo
> /mod-ban tempban member:@Luca duration:12h modo:Isolamento: resta, vede un solo canale

### ban
Ban senza scadenza. Puoi scegliere quanti giorni di messaggi cancellare (0-7) e se lasciare la possibilità di ricorso.
> /mod-ban ban member:@Luca reason:truffa delete_message_days:7

### unban
Toglie il ban, anche quello a tempo o l'isolamento. Serve l'ID, perché la persona non è nel server: lo trovi con `/mod-ban cerca`. Se il ban era arrivato ad altri server della rete, lo toglie anche lì.
> /mod-ban unban user_id:123456789012345678 reason:ricorso accolto

### cerca
Cerca tra i ban per pezzo di nome, ID o parola del motivo. Usa l'elenco letto negli ultimi 5 minuti; con `aggiorna:True` lo rilegge da Discord. Nei server con tantissimi ban la ricerca può non essere completa, e il bot lo scrive.
> /mod-ban cerca testo:truffa

## Molte persone insieme

Per un'ondata di account falsi. Ogni comando ha un tetto e salta sempre lo staff e chi sta sopra il bot.

### massa ban
Fino a 50 persone per volta, con menzioni o ID: funziona anche su chi non è (o non è più) nel server.
> /mod-ban massa ban utenti:123456789012345678 876543210987654321 reason:raid

### massa kick
Come sopra, ma le fa solo uscire.
> /mod-ban massa kick utenti:@Luca @Sara reason:account doppi

### massa unban
Toglie il ban a più ID. Chi è in isolamento va liberato uno per uno con `/mod-ban unban`.
> /mod-ban massa unban utenti:123456789012345678 876543210987654321

### massa entrati
Il più rapido dopo un raid: prende tutti quelli entrati negli ultimi minuti, dice quanti sono e chiede conferma. Al massimo 200 per volta; se ne restano, ripeti.
> /mod-ban massa entrati minuti:10 azione:Banna reason:raid

### massa invito
Come `entrati`, ma sceglie chi è arrivato con un certo invito. Mentre scrivi, il campo propone gli inviti che il bot ha visto usare, con quante persone sono entrate. Al massimo 200 per volta.
> /mod-ban massa invito codice:abc123 azione:Espelli

## Ricorsi (appelli)

Chi è bannato trova nel messaggio privato il bottone **Fai appello**. Il testo arriva nel canale scelto, con **Accetta** e **Rifiuta**.

### appelli canale
Sceglie il canale dello staff e accende i ricorsi; senza canale li spegne. Il bottone compare solo nei ban dati **da adesso in poi**.
> /mod-ban appelli canale channel:#ricorsi

### appelli timeout
Permette il ricorso anche contro i timeout. Prima serve il canale.
> /mod-ban appelli timeout attivo:True

### appelli elenco
Gli ultimi ricorsi con stato e numero di caso. Puoi filtrare, per esempio solo quelli ancora aperti.

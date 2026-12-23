I comandi che si usano **dentro** un ticket: chi ha chiesto aiuto e lo staff. Come si prepara il sistema è in [`/admin-ticket`](Gruppo-admin-ticket.md) e [`/admin-ticket-pannelli`](Gruppo-admin-ticket-pannelli.md).

## Aprire e chiudere

### apri
Apre un ticket senza cercare il pannello. Lo staff può aprirlo **per** un'altra persona, o partendo da un messaggio da citare, aggiungendo anche il suo autore.
> /ticket apri motivo:non riesco a entrare in vocale
> /ticket apri utente:@Luca motivo:parliamo del ban

### close
Chiude il ticket e, se è acceso, salva la conversazione. Il motivo resta scritto con il ticket. In certi pannelli può farlo anche chi l'ha aperto.
> /ticket close motivo:risolto

### chiedi-chiusura
Chiede alla persona «è risolto?» con due bottoni: **Accetta** chiude, **Rifiuta** tiene aperto. Senza risposta il ticket si chiude dopo le ore indicate.
> /ticket chiedi-chiusura ore:48

### forceclose
Solo staff: chiude ed **elimina subito** il canale, senza attesa né conferma. Per ticket di spam.
> /ticket forceclose motivo:spam

### riapri
Riapre un ticket chiuso, se il pannello conserva i canali chiusi.

### tieni-aperto
Questo ticket non si chiude più da solo, anche se nessuno scrive. Con `attivo:False` torna normale.

### transcript
Ricevi subito la conversazione in un file, senza chiudere.

## Chi se ne occupa

### claim
Prendi in carico il ticket: gli altri dello staff vedono che ci pensi tu.

### rilascia
Lo lasci libero per un altro.

### passa
Lo affidi a un collega preciso.
> /ticket passa collega:@Sara

### reperibile
Entri o esci dall'elenco di chi viene avvisato a ogni nuovo ticket. Da usare a inizio e fine turno.

### priority
Segna quanto è urgente: normale, alta, urgente.
> /ticket priority level:urgent

### note
Apre un thread privato dello staff attaccato al ticket: la persona non lo vede.

## Persone e nome

### add
Fa entrare nel ticket un'altra persona o un ruolo intero.
> /ticket add member:@Sara

### remove
La toglie.
> /ticket remove member:@Sara

### rename
Cambia il nome del canale, per riconoscerlo a colpo d'occhio.
> /ticket rename name:rimborso-luca

### azzera-pausa
Se il pannello obbliga ad aspettare tra un ticket e l'altro, toglie l'attesa a questa persona.
> /ticket azzera-pausa utente:@Luca

## Risposte veloci

### pronta
Scrive una risposta già preparata, con nome e numero del ticket messi al posto giusto.
> /ticket pronta articolo:Come cambiare nome

### assistente
L'AI prepara una risposta. Allo staff la mostra come **bozza da controllare**, con un'idea di chi dovrebbe occuparsene.

## ModMail (ticket in privato)

La persona scrive al bot in privato e lo staff risponde da un canale. Valgono solo dentro un canale ModMail.

### rispondi
Manda la risposta alla persona, con nome o anonima, anche con un file.
> /ticket rispondi testo:Ciao, abbiamo risolto! anonimo:True

### dm-chiudi
Chiude la conversazione. Il motivo lo legge anche la persona.
> /ticket dm-chiudi motivo:risolto

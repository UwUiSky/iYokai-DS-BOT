Organizzare un torneo dall'inizio alla fine. L'ordine normale è: `crea` → `apri` → `match genera` → `match inizia` → `match fine` → `chiudi`.

## Creare il torneo

### crea
Lo prepara in **bozza**: ancora nessuno lo vede. Gli orari sono in UTC.
> /admin-torneo crea nome:Coppa d'inverno gioco:Rocket League inizio:2026-12-28 18:30 anticheat:True

### impostazioni
Regola del microfono, orari, per quanti giorni tenere le registrazioni.
> /admin-torneo impostazioni torneo:3 microfono:facoltativo revisione_giorni:30

### piattaforme
Da dove si può giocare. L'anticheat esiste solo per PC.
> /admin-torneo piattaforme torneo:3 pc:True playstation:True

### documento
Regolamento, privacy, contratti. Se lo cambi, chi aveva accettato deve accettare di nuovo.
> /admin-torneo documento torneo:3 tipo:regolamento testo:Si gioca al meglio di tre partite.

### staff
Il canale per gli avvisi dell'anticheat: tienilo **privato**.
> /admin-torneo staff torneo:3 canale:#staff-torneo

### regola
La regola per chi gioca senza anticheat, come le console. Si vede all'iscrizione.
> /admin-torneo regola torneo:3 testo:Foto della schermata a fine partita

### apri
Apre le iscrizioni.
> /admin-torneo apri torneo:3

### elenco
Tutti i tornei del server.

## Iscritti

### iscritti
Chi c'è, e se l'anticheat è pronto.
> /admin-torneo iscritti torneo:3

### ammetti
Aggiunge a mano chi è arrivato tardi.
> /admin-torneo ammetti torneo:3 utente:@Luca piattaforma:pc

### piattaforma
Corregge la piattaforma di un iscritto.
> /admin-torneo piattaforma torneo:3 utente:@Luca piattaforma:xbox

### codice
Un codice da dire ai giocatori prima di iniziare. Si vede una volta sola.
> /admin-torneo codice torneo:3 ore:24

## Partite

### match genera
Crea tutte le partite dagli iscritti: tutti contro tutti, o a eliminazione.
> /admin-torneo match genera torneo:3 formato:girone

### match crea
Una partita a mano. Le squadre si separano con `|`.
> /admin-torneo match crea torneo:3 nome:Finale giocatori:@Luca | @Sara

### match inizia
Parte **solo se** tutti hanno dato il consenso. Da qui l'anticheat controlla.
> /admin-torneo match inizia match:12

### match fine
La chiude, e l'anticheat si ferma.
> /admin-torneo match fine match:12

### match decidi
Scrivi tu il risultato, con il motivo: per le contestazioni.
> /admin-torneo match decidi match:12 giocatore:@Luca punti_giocatore:3 punti_avversario:1 motivo:visto dalla registrazione

### classifica
Pubblica una classifica che si aggiorna da sola.
> /admin-torneo classifica torneo:3

### chiudi
Finisce il torneo.
> /admin-torneo chiudi torneo:3

## Controllo delle partite

I verdetti sono **indizi**, non condanne: guarda sempre la partita prima di decidere.

### match verdetti
I verdetti di una partita, prima i più sospetti.
> /admin-torneo match verdetti match:12

### match visione
Un collegamento, valido 15 minuti, alla registrazione di un giocatore.
> /admin-torneo match visione match:12 giocatore:@Luca

### whitelist-ac
Fa giocare **nel tuo server** una persona bannata dai tornei. Il proprietario del bot viene avvisato, e negli altri server il ban resta.
> /admin-torneo whitelist-ac azione:aggiungi utente:@Luca

### spazio
Lo spazio (S3) dove salvare le registrazioni. Le chiavi si scrivono in una finestra, sono cifrate e non si possono più rileggere.
> /admin-torneo spazio azione:stato

### variante aggiungi
Per esperti: accetta anche un'altra versione del programma, riconosciuta dalla sua impronta.
> /admin-torneo variante aggiungi torneo:3 impronta:(64 cifre) ore:168

### variante elenco
Le versioni accettate.
> /admin-torneo variante elenco torneo:3

### variante togli
Ne toglie una.
> /admin-torneo variante togli torneo:3 impronta:(64 cifre)

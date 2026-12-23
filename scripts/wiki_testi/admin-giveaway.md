Estrazioni a premi. I membri partecipano con un bottone e alla fine il bot sceglie i vincitori.

## Creare

### guidato
Il modo più facile: un passo alla volta, premio, durata, canale e requisiti.

### avvia
Tutto in un comando. Requisiti possibili: livello, ruolo, messaggi scritti. Alcuni ruoli possono saltarli o avere più probabilità.
> /admin-giveaway avvia prize:Nitro duration_minutes:1440 winners:2
> /admin-giveaway avvia prize:Skin duration_minutes:4320 min_level:5 ruolo_extra:@Booster ingressi_extra:2

### modello
Salva un giveaway tipo e lo rilancia quando vuoi.
> /admin-giveaway modello azione:Salva (o aggiorna) nome:nitro premio:Nitro durata_minuti:1440 vincitori:1
> /admin-giveaway modello azione:Avvia un giveaway dal modello nome:nitro

## Mentre è in corso

### elenco
Quelli aperti, con il numero.

### partecipanti
Chi si è iscritto.
> /admin-giveaway partecipanti id:12

### modifica
Cambia durata, vincitori, premio o immagine.
> /admin-giveaway modifica id:12 vincitori:3

### programmati
Quelli che devono ancora partire, anche per annullarne uno.
> /admin-giveaway programmati azione:Elenca

## Finire

### chiudi
Lo chiude **adesso ed estrae** i vincitori.
> /admin-giveaway chiudi id:12

### annulla
Lo ferma **senza** vincitori.
> /admin-giveaway annulla id:12

## Aspetto

### opzioni
Colore, scritta sul bottone, messaggio ai vincitori, ruoli esclusi, canale del registro.
> /admin-giveaway opzioni canale_log:#log

Le monete del server: quanto se ne guadagna, cosa si vende, come si premiano le persone. Eventi, ricette, stipendi e offerte sono in [`/admin-economia-negozio`](Gruppo-admin-economia-negozio.md).

## Regole

### stato
Tutte le regole in una schermata.

### statistiche
Quante monete girano e come sono divise. Se pochi hanno tutto, alza le tasse o le spese.

### premi
Premio giornaliero e sua serie, settimanale, mensile, paga del lavoro e pause.
> /admin-economia premi daily:200 bonus_serie:10 settimanale:1000

### limiti
Monete all'ingresso, saldo massimo, puntate dei giochi, furti sì o no, cosa succede alle monete di chi esce.
> /admin-economia limiti saldo_iniziale:100 puntata_max:500 furto:False

### drop
Monete che compaiono in chat ogni tanto. La probabilità è in millesimi: `5` vuol dire una volta ogni 200 messaggi circa.
> /admin-economia drop per_mille:5 minimo:10 massimo:50 canale:#generale

## Il negozio

### shop-add
Mette in vendita qualcosa: un ruolo (anche a tempo), un testo o un codice. Scorte, categoria e ruolo richiesto sono facoltativi.
> /admin-economia shop-add name:VIP per una settimana price:2000 role:@VIP durata_ruolo_ore:168

### shop-edit
Cambia solo ciò che scrivi di un oggetto.
> /admin-economia shop-edit item_id:4 price:1500

### shop-remove
Lo toglie dalla vendita.
> /admin-economia shop-remove item_id:4

### regalabile
Se i membri possono passarselo.
> /admin-economia regalabile item_id:4 regalabile:False

## Dare e togliere monete

### monete
Aggiunge, toglie, imposta o azzera il saldo di una persona.
> /admin-economia monete azione:Aggiungi coin membro:@Luca importo:500

### ruolo
Lo stesso per tutti quelli che hanno un ruolo.
> /admin-economia ruolo ruolo:@Staff azione:Aggiungi importo:200

### assegna-winner
Premia il vincitore di un evento **con le monete della cassa**.
> /admin-economia assegna-winner membro:@Sara importo:1000

### assegna-lobby
Premia chi è in vocale in questo momento, dalla cassa.
> /admin-economia assegna-lobby importo:50

### forziere
Fa comparire forzieri da aprire con un clic.
> /admin-economia forziere quanti:3 canale:#generale

### cassa-premium
Usa la cassa per sbloccare un mese di Premium. I tre mesi disponibili si aprono dopo 6 mesi, un anno e due anni dall'arrivo del bot.
> /admin-economia cassa-premium tier:1

## Annunci

### annunci vincitori-set
Annuncia i primi del mese, oppure la top 10 di ogni lunedì. Con `registro:True` il canale riceve ogni minuto il riepilogo dei movimenti di monete.
> /admin-economia annunci vincitori-set channel:#classifica

### annunci vincitori-off
Spegne uno di questi annunci.

### annunci clan-set
Annuncia ogni mese i tre migliori clan.
> /admin-economia annunci clan-set channel:#clan

### annunci clan-off
Lo spegne.

## Azzerare

### azzera
Tutti i saldi a zero. Va scritto il nome esatto del server. XP e livelli non cambiano.
> /admin-economia azzera conferma:Nome del tuo server

### azzera-inventari
Svuota gli inventari di tutti. Anche qui serve il nome.
> /admin-economia azzera-inventari conferma:Nome del tuo server

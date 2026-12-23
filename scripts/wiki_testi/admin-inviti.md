Sapere chi porta persone nel server, e gestire i link d'invito.

## Impostare

### impostazioni
Dove scrivere chi entra e con quale link, chi può avere il link personale, quanti giorni deve avere un account per contare, se chi esce e rientra conta.
> /admin-inviti impostazioni canale:#log-inviti eta_minima_giorni:7 rientri_finti:True

### escludi
Nasconde persone o ruoli dalla classifica, per esempio lo staff.
> /admin-inviti escludi azione:aggiungi ruolo:@Staff

### bonus
Aggiunge o toglie punti a mano.
> /admin-inviti bonus membro:@Luca quanti:5

## Gestire i link

### crea
Un invito che non scade, con un nome e un ruolo per chi entra da lì: così sai che un ospite viene da un certo posto.
> /admin-inviti crea canale:#benvenuto etichetta:instagram ruolo:@DaInstagram

### etichetta
Dà un nome a un invito che c'è già.
> /admin-inviti etichetta codice:abc123 testo:tiktok

### codici
Gli inviti di una persona.
> /admin-inviti codici membro:@Luca

### cancella
Uno, quelli usati poco, o tutti quelli di un canale. Prima dice quanti sono.
> /admin-inviti cancella usi_sotto:1

## Controllare

### statistiche
Quanti di quelli arrivati restano e scrivono davvero.

### esporta
Un file con ingressi, classifica o codici.
> /admin-inviti esporta cosa:classifica formato:csv

### riallinea
Rilegge gli inviti da Discord: da usare se il bot è stato spento e i numeri non tornano.

### azzera
Cancella tutto lo storico e i bonus, con conferma. Non si torna indietro.

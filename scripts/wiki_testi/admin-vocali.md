Prepara i vocali che nascono e muoiono da soli: niente più venti canali vuoti.

## Preparare

### crea
Fa tutto: crea la categoria e il canale generatore e li collega. Al bot serve «Gestire i canali».
> /admin-vocali crea nome_categoria:Stanze nome_generatore:➕ Crea la tua stanza

### setup
Come sopra, ma con un canale e una categoria che hai già.
> /admin-vocali setup generator:#Crea stanza category:Stanze

### generatore
Altri generatori con regole proprie: uno per i giochi con 5 posti, uno per lo studio…
> /admin-vocali generatore azione:Aggiungi canale:#Crea squadra categoria:Giochi nome:Squadra {numero} limite:5

### panel
Pubblica un bottone per crearsi un vocale senza entrare nel generatore.

## Regole

### opzioni
Nome dei nuovi canali, se nascono chiusi, dove registrare le azioni, se copiare i permessi del generatore, se tenere una stanza vuota sempre pronta. Si può anche togliere a un ruolo una singola azione, per esempio rinominare.
> /admin-vocali opzioni nome:Stanza di {utente} scorta:True

### cap
Quante stanze possono esistere insieme nella categoria. Discord ne permette 50.
> /admin-vocali cap cap:20

### piattaforme
Ruoli PC, Console e Mobile mostrati nella stanza, per sapere con chi giochi. Sono solo un'informazione, non chiudono niente.
> /admin-vocali piattaforme pc:@PC console:@Console mobile:@Mobile

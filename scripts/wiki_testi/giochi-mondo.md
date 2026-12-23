I giochi che continuano nel tempo: auto da collezione, borsa finta, orto, casa, storie. Un po' ogni giorno.

## Auto

### auto catalogo
Le auto in vendita, con prezzo, velocità, accelerazione e tenuta.

### auto compra
Ne compri una con le monete.
> /giochi-mondo auto compra auto:Kitsune GT

### auto garage
Le tue auto, o quelle di un altro.

### auto vedi
La scheda di un'auto, con la foto e le gare vinte.
> /giochi-mondo auto vedi auto:Kitsune GT

### auto potenzia
Migliora motore, assetto o gomme.
> /giochi-mondo auto potenzia auto:Kitsune GT parte:Motore

### auto gara
Contro il banco, o contro un membro anche con una puntata. L'avversario corre con la sua auto più forte.
> /giochi-mondo auto gara auto:Kitsune GT membro:@Luca puntata:100

### auto foto
Mette una tua immagine sull'auto. Il bot ne conserva solo una copia ripulita.
> /giochi-mondo auto foto auto:Kitsune GT immagine:(file)

### auto foto-togli
La toglie.
> /giochi-mondo auto foto-togli auto:Kitsune GT

## Borsa finta

Cinque titoli inventati, con prezzi che cambiano ogni ora. Nessun legame con la borsa vera.

### borsa prezzi
I prezzi di adesso e quello che possiedi.

### borsa scambia
Compra o vendi al prezzo del momento, con una commissione del 3%.
> /giochi-mondo borsa scambia titolo:KITSU lato:compra quote:5

### borsa ordine
Compra da solo se il prezzo **scende** a una soglia, o vende se **sale**.
> /giochi-mondo borsa ordine titolo:KITSU lato:vendi quote:5 soglia:150

### borsa ordini
Gli ordini in attesa; con un numero ne annulli uno.

## Ogni giorno

### diretta
Fai la «diretta» del giorno: più giorni di fila, più monete.

### fattoria
Un orto con 3 posti: pianti, aspetti, raccogli.
> /giochi-mondo fattoria posto:1 coltura:zucca
> /giochi-mondo fattoria raccogli:True

### personaggio
Un abitante ti fa una domanda al giorno: se rispondi bene, un regalo.
> /giochi-mondo personaggio chi:Kuro il gatto del tempio

### avventura
Una storia a scelte: il finale decide il premio. Una ogni 6 ore.

### vacanza
Parti? Mette in pausa la serie del premio giornaliero, per 20 monete al giorno, così non la perdi.
> /giochi-mondo vacanza giorni:7

## Casa e vendite

### casa
La tua casa, arredata con i **gettoni**: valgono in tutti i server e non si cambiano in monete.
> /giochi-mondo casa compra:bonsai

### autovendita
Il prezzo di rivendita cambia ogni giorno: qui decidi a quale valore vendere da solo un oggetto. Soglia `0` toglie la regola.
> /giochi-mondo autovendita oggetto:4 soglia:55

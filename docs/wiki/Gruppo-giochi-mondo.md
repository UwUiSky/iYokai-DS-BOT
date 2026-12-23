<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-games-world.md)

# /giochi-mondo

I giochi che continuano nel tempo: auto da collezione, borsa finta, orto, casa, storie. Un po' ogni giorno.

19 comandi · Categoria: [Giochi e divertimento](Comandi-Giochi.md) · Guida: [Giochi](Giochi.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Auto](#auto)**

- [`/giochi-mondo auto catalogo`](#giochi-mondo-auto-catalogo): Le auto da collezione che puoi comprare.
- [`/giochi-mondo auto compra`](#giochi-mondo-auto-compra): Compra un'auto da collezione per il tuo garage.
- [`/giochi-mondo auto garage`](#giochi-mondo-auto-garage): Le auto del tuo garage (o di un altro membro).
- [`/giochi-mondo auto vedi`](#giochi-mondo-auto-vedi): La scheda di un'auto del garage, con la sua foto.
- [`/giochi-mondo auto potenzia`](#giochi-mondo-auto-potenzia): Potenzia una parte della tua auto con le monete.
- [`/giochi-mondo auto gara`](#giochi-mondo-auto-gara): Gara con una tua auto contro il banco o contro un membro, anche con una puntata.
- [`/giochi-mondo auto foto`](#giochi-mondo-auto-foto): Metti la foto della tua auto (solo l'immagine ricodificata si conserva).
- [`/giochi-mondo auto foto-togli`](#giochi-mondo-auto-foto-togli): Toglie la foto di una tua auto.

**[Borsa finta](#borsa-finta)**

- [`/giochi-mondo borsa prezzi`](#giochi-mondo-borsa-prezzi): I prezzi della borsa finta e i tuoi titoli.
- [`/giochi-mondo borsa scambia`](#giochi-mondo-borsa-scambia): Compra o vendi titoli della borsa finta al prezzo di adesso.
- [`/giochi-mondo borsa ordine`](#giochi-mondo-borsa-ordine): Un ordine automatico: compra o vendi quando il prezzo arriva alla soglia.
- [`/giochi-mondo borsa ordini`](#giochi-mondo-borsa-ordini): I tuoi ordini automatici (con un numero lo annulli).

**[Ogni giorno](#ogni-giorno)**

- [`/giochi-mondo diretta`](#giochi-mondo-diretta): La tua diretta di oggi: più giorni di fila, più monete.
- [`/giochi-mondo fattoria`](#giochi-mondo-fattoria): Pianta nel tuo orto e raccogli quando è maturo (3 posti).
- [`/giochi-mondo personaggio`](#giochi-mondo-personaggio): Parla con un personaggio: una domanda al giorno, un regalo se rispondi bene.
- [`/giochi-mondo avventura`](#giochi-mondo-avventura): Una storia a scelte: il finale dà monete (una volta ogni 6 ore).
- [`/giochi-mondo vacanza`](#giochi-mondo-vacanza): Ferma la serie del premio giornaliero mentre sei via.

**[Casa e vendite](#casa-e-vendite)**

- [`/giochi-mondo casa`](#giochi-mondo-casa): La tua casa: arredala con i gettoni (la moneta di tutti i server).
- [`/giochi-mondo autovendita`](#giochi-mondo-autovendita): Vendi un oggetto da solo quando il cambio del giorno arriva alla soglia.

## Auto

### /giochi-mondo auto catalogo

**Le auto da collezione che puoi comprare.**

Le auto in vendita, con prezzo, velocità, accelerazione e tenuta.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi-mondo auto catalogo`

### /giochi-mondo auto compra

**Compra un'auto da collezione per il tuo garage.**

Ne compri una con le monete.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-mondo auto compra auto:Kitsune GT`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `auto` | sì | Quale auto (testo) | da 1 a 60 caratteri |

### /giochi-mondo auto garage

**Le auto del tuo garage (o di un altro membro).**

Le tue auto, o quelle di un altro.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi-mondo auto garage`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | no | Di chi vuoi il garage (di base il tuo) (membro) |  |

**Quando dice di no, o avvisa:**

- … non ha ancora auto: `/giochi-mondo auto catalogo` e `/giochi-mondo auto compra`.

### /giochi-mondo auto vedi

**La scheda di un'auto del garage, con la sua foto.**

La scheda di un'auto, con la foto e le gare vinte.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-mondo auto vedi auto:Kitsune GT`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `auto` | sì | Quale auto (testo) | da 1 a 60 caratteri |
| `membro` | no | Di chi (di base la tua) (membro) |  |

**Quando dice di no, o avvisa:**

- Quest'auto non è nel garage.

### /giochi-mondo auto potenzia

**Potenzia una parte della tua auto con le monete.**

Migliora motore, assetto o gomme.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-mondo auto potenzia auto:Kitsune GT parte:Motore`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `auto` | sì | Quale auto (testo) | da 1 a 60 caratteri |
| `parte` | sì | Motore (velocità), assetto (tenuta) o gomme (accelerazione) (testo) | scegli tra: Motore, Assetto, Gomme |

### /giochi-mondo auto gara

**Gara con una tua auto contro il banco o contro un membro, anche con una puntata.**

Contro il banco, o contro un membro anche con una puntata. L'avversario corre con la sua auto più forte.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-mondo auto gara auto:Kitsune GT membro:@Luca puntata:100`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `auto` | sì | Con quale auto corri (testo) | da 1 a 60 caratteri |
| `membro` | no | Chi sfidi (vuoto = contro il banco) (membro) |  |
| `puntata` | no | Monete in palio (solo contro un membro) (numero intero) | da 0 a 100000 |

**Quando dice di no, o avvisa:**

- Quest'auto non è nel garage.
- Contro il banco non si punta: per giocarti monete sfida un membro.
- Aspetta ancora … secondi tra una gara e l'altra.
- Non puoi sfidare te stesso né un bot.
- Questa persona non accetta niente da te.
- Quel membro non ha ancora auto nel garage.

### /giochi-mondo auto foto

**Metti la foto della tua auto (solo l'immagine ricodificata si conserva).**

Mette una tua immagine sull'auto. Il bot ne conserva solo una copia ripulita.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-mondo auto foto auto:Kitsune GT immagine:(file)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `auto` | sì | Di quale auto è la foto (testo) | da 1 a 60 caratteri |
| `immagine` | sì | La foto (PNG, JPEG, GIF, WebP o BMP, fino a 8 MB) (file) |  |

**Quando dice di no, o avvisa:**

- Quest'auto non è nel garage.
- La foto pesa troppo: il massimo è 8 MB.
- Non posso usare questo file: serve una foto vera (PNG, JPEG, GIF, WebP o BMP) e sicura.
- Questa foto non va bene: il controllo automatico ha trovato contenuti per adulti. Scegline un'altra.
- Il controllo sicuro dei file non è disponibile in questo momento: l'immagine non è stata elaborata. Riprova più tardi.

### /giochi-mondo auto foto-togli

**Toglie la foto di una tua auto.**

La toglie.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-mondo auto foto-togli auto:Kitsune GT`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `auto` | sì | Di quale auto (testo) | da 1 a 60 caratteri |

## Borsa finta

Cinque titoli inventati, con prezzi che cambiano ogni ora. Nessun legame con la borsa vera.

### /giochi-mondo borsa prezzi

**I prezzi della borsa finta e i tuoi titoli.**

I prezzi di adesso e quello che possiedi.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi-mondo borsa prezzi`

### /giochi-mondo borsa scambia

**Compra o vendi titoli della borsa finta al prezzo di adesso.**

Compra o vendi al prezzo del momento, con una commissione del 3%.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-mondo borsa scambia titolo:KITSU lato:compra quote:5`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `titolo` | sì | Il titolo (testo) | scegli tra: KITSU, TANUK, YOKAI, SAKUR, ONIGI |
| `lato` | sì | Compra o vendi (testo) | scegli tra: compra, vendi |
| `quote` | sì | Quante quote (1-100) (numero intero) | da 1 a 100 |

### /giochi-mondo borsa ordine

**Un ordine automatico: compra o vendi quando il prezzo arriva alla soglia.**

Compra da solo se il prezzo **scende** a una soglia, o vende se **sale**.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-mondo borsa ordine titolo:KITSU lato:vendi quote:5 soglia:150`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `titolo` | sì | Il titolo (testo) | scegli tra: KITSU, TANUK, YOKAI, SAKUR, ONIGI |
| `lato` | sì | Compra (scatta se il prezzo scende) o vendi (se sale) (testo) | scegli tra: compra, vendi |
| `quote` | sì | Quante quote (numero intero) | da 1 a 100 |
| `soglia` | sì | Il prezzo di soglia (numero intero) | da 1 a 100000 |

### /giochi-mondo borsa ordini

**I tuoi ordini automatici (con un numero lo annulli).**

Gli ordini in attesa; con un numero ne annulli uno.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi-mondo borsa ordini`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `annulla` | no | Numero dell'ordine da annullare (numero intero) | da 1 a 9000000000000000 |

## Ogni giorno

### /giochi-mondo diretta

**La tua diretta di oggi: più giorni di fila, più monete.**

Fai la «diretta» del giorno: più giorni di fila, più monete.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi-mondo diretta`

**Quando dice di no, o avvisa:**

- Hai già fatto la diretta di oggi: torna domani.

### /giochi-mondo fattoria

**Pianta nel tuo orto e raccogli quando è maturo (3 posti).**

Un orto con 3 posti: pianti, aspetti, raccogli.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-mondo fattoria posto:1 coltura:zucca`
- **Esempio:** `/giochi-mondo fattoria raccogli:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `posto` | no | Il posto dove piantare (1-3) (numero intero) | da 1 a 3 |
| `coltura` | no | Cosa piantare (testo) | scegli tra: fiore, grano, zucca |
| `raccogli` | no | Raccogli quello che è maturo (sì o no) |  |

**Quando dice di no, o avvisa:**

- Hai raccolto … piante: +… ….
- Non c'è niente di maturo.

### /giochi-mondo personaggio

**Parla con un personaggio: una domanda al giorno, un regalo se rispondi bene.**

Un abitante ti fa una domanda al giorno: se rispondi bene, un regalo.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-mondo personaggio chi:Kuro il gatto del tempio`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `chi` | sì | Con chi parli (testo) | scegli tra: Haru il pescatore, Obaa la tessitrice, Kuro il gatto del tempio, Sora la viaggiatrice, Mamoru il custode, Yuki la cuoca |

### /giochi-mondo avventura

**Una storia a scelte: il finale dà monete (una volta ogni 6 ore).**

Una storia a scelte: il finale decide il premio. Una ogni 6 ore.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi-mondo avventura`

### /giochi-mondo vacanza

**Ferma la serie del premio giornaliero mentre sei via.**

Parti? Mette in pausa la serie del premio giornaliero, per 20 monete al giorno, così non la perdi.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-mondo vacanza giorni:7`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `giorni` | sì | Giorni (1-90), 20 monete al giorno (numero intero) | da 1 a 90 |

## Casa e vendite

### /giochi-mondo casa

**La tua casa: arredala con i gettoni (la moneta di tutti i server).**

La tua casa, arredata con i **gettoni**: valgono in tutti i server e non si cambiano in monete.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-mondo casa compra:bonsai`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `compra` | no | Il mobile da comprare (senza scelta vedi la casa) (testo) | scegli tra: letto, scrivania, lampada, finestra, tatami, tavolino, pianta, libreria, tv, gatto, bonsai, specchio |

### /giochi-mondo autovendita

**Vendi un oggetto da solo quando il cambio del giorno arriva alla soglia.**

Il prezzo di rivendita cambia ogni giorno: qui decidi a quale valore vendere da solo un oggetto. Soglia `0` toglie la regola.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-mondo autovendita oggetto:4 soglia:55`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `oggetto` | no | ID dell'oggetto (senza: elenco) (numero intero) | da 1 a 2147483647 |
| `soglia` | no | Cambio minimo, da 40 a 60 (0 = togli la regola) (numero intero) | da 0 a 60 |

**Quando dice di no, o avvisa:**

- Nessuna regola di vendita automatica.
- La soglia va da 40 a 60.

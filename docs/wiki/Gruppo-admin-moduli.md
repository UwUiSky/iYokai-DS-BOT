<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-modules.md)

# /admin-moduli

Le funzioni per la comunità: bacheca dei messaggi migliori, compleanni, contatori, candidature, statistiche, citazioni e pesi dei sondaggi.

26 comandi · Categoria: [Configurazione del bot](Comandi-Configurazione.md) · Guida: [Primi passi](Primi-passi.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Bacheca (starboard)](#bacheca-starboard)**

- [`/admin-moduli starboard imposta`](#admin-moduli-starboard-imposta): Scegli il canale della bacheca e la soglia di stelle.
- [`/admin-moduli starboard soglia`](#admin-moduli-starboard-soglia): Cambia quante stelle servono per finire in bacheca.
- [`/admin-moduli starboard esclusi`](#admin-moduli-starboard-esclusi): Canali che non finiscono mai in bacheca (al massimo 25).
- [`/admin-moduli starboard stato`](#admin-moduli-starboard-stato): Come è impostata la bacheca.
- [`/admin-moduli starboard disattiva`](#admin-moduli-starboard-disattiva): Spegni la bacheca.

**[Compleanni](#compleanni)**

- [`/admin-moduli compleanni canale`](#admin-moduli-compleanni-canale): Scegli il canale degli auguri (vuoto per spegnerli).
- [`/admin-moduli compleanni ruolo`](#admin-moduli-compleanni-ruolo): Un ruolo per 24 ore a chi compie gli anni (vuoto per toglierlo).
- [`/admin-moduli compleanni membro`](#admin-moduli-compleanni-membro): Registra il compleanno di un membro (solo giorno e mese).
- [`/admin-moduli compleanni stato`](#admin-moduli-compleanni-stato): Come sono impostati gli auguri di compleanno.

**[Contatori](#contatori)**

- [`/admin-moduli contatori categoria`](#admin-moduli-contatori-categoria): Crea una categoria con i contatori più usati.
- [`/admin-moduli contatori crea`](#admin-moduli-contatori-crea): Crea un canale che mostra un numero.
- [`/admin-moduli contatori modifica`](#admin-moduli-contatori-modifica): Cambia l'etichetta o l'obiettivo di un contatore.
- [`/admin-moduli contatori elenco`](#admin-moduli-contatori-elenco): Mostra i contatori del server.
- [`/admin-moduli contatori elimina`](#admin-moduli-contatori-elimina): Smetti di aggiornare un contatore (il canale resta).
- [`/admin-moduli contatori azzera`](#admin-moduli-contatori-azzera): Smetti di aggiornare tutti i contatori (i canali restano).

**[Candidature e moduli da compilare](#candidature-e-moduli-da-compilare)**

- [`/admin-moduli candidature crea`](#admin-moduli-candidature-crea): Crea un modulo o una candidatura.
- [`/admin-moduli candidature elenco`](#admin-moduli-candidature-elenco): I moduli di questo server.
- [`/admin-moduli candidature elimina`](#admin-moduli-candidature-elimina): Elimina un modulo e le sue risposte.

**[Statistiche](#statistiche)**

- [`/admin-moduli statistiche impostazioni`](#admin-moduli-statistiche-impostazioni): Filtri delle statistiche: canali, membri, ruoli, chi le vede.
- [`/admin-moduli statistiche elenco`](#admin-moduli-statistiche-elenco): Mostra regole ed esclusioni delle statistiche.
- [`/admin-moduli statistiche ruolo-aggiungi`](#admin-moduli-statistiche-ruolo-aggiungi): Dai un ruolo a chi è attivo e toglilo a chi smette.
- [`/admin-moduli statistiche ruolo-elimina`](#admin-moduli-statistiche-ruolo-elimina): Elimina una regola dei ruoli per attività.
- [`/admin-moduli statistiche diagnosi`](#admin-moduli-statistiche-diagnosi): Perché le statistiche non si contano?
- [`/admin-moduli statistiche esporta`](#admin-moduli-statistiche-esporta): Esporta in un file ZIP le statistiche, i contatori e le regole del server.

**[Altro](#altro)**

- [`/admin-moduli citazioni azione`](#admin-moduli-citazioni-azione): Esporta, importa o elimina le citazioni (JSON).
- [`/admin-moduli sondaggi pesi`](#admin-moduli-sondaggi-pesi): Dai un peso al voto di un ruolo nei sondaggi (max 25 ruoli).

## Bacheca (starboard)

I messaggi che ricevono abbastanza stelle vengono ripubblicati in un canale: il «meglio di» del server.

### /admin-moduli starboard imposta

**Scegli il canale della bacheca e la soglia di stelle.**

Scegli il canale, quante stelle servono e, se vuoi, un'altra emoji. Puoi decidere se vale la stella di chi ha scritto, se includere i canali per adulti, se solo il bot può scrivere nella bacheca. Con `canale_auto` ogni messaggio di un canale ci finisce senza voti.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-moduli starboard imposta canale:#bacheca soglia:5`
- **Modulo da accendere:** Starboard (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Il canale dove finiscono i messaggi più votati (canale) | tipo: testo, annunci |
| `soglia` | no | Quante stelle servono (predefinito 3) (numero intero) | da 1 a 25 |
| `emoji` | no | L'emoji da contare (predefinita ⭐) (testo) | da 1 a 64 caratteri |
| `nsfw` | no | Includere anche i canali vietati ai minori? (non cambia se vuoto) (sì o no) |  |
| `voto_autore` | no | Conta anche la stella dell'autore? (non cambia se vuoto) (sì o no) |  |
| `blocca` | no | Solo il bot scrive nella bacheca? (non cambia se vuoto) (sì o no) |  |
| `canale_auto` | no | Ogni messaggio di questo canale va in bacheca, senza stelle (canale) | tipo: testo, annunci |
| `senza_auto` | no | Spegni il canale che manda tutto in bacheca (sì o no) |  |

**Quando dice di no, o avvisa:**

- L'emoji non è valida: serve una sola emoji.
- Nel canale … al bot servono i permessi per scrivere e incorporare link.
- Il canale che manda tutto in bacheca non può essere la bacheca stessa.
- Per bloccare la bacheca al bot serve «Gestire i permessi» in ….
- Non sono riuscito a cambiare i permessi di ….

### /admin-moduli starboard soglia

**Cambia quante stelle servono per finire in bacheca.**

Cambia solo il numero di stelle.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-moduli starboard soglia numero:8`
- **Modulo da accendere:** Starboard (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Stelle necessarie (numero intero) | da 1 a 25 |

### /admin-moduli starboard esclusi

**Canali che non finiscono mai in bacheca (al massimo 25).**

Canali da cui non si prende mai niente, per esempio quelli dello staff.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-moduli starboard esclusi canale:#staff`
- **Modulo da accendere:** Starboard (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Il canale da escludere o riammettere (canale) | tipo: palco, vocale, testo, annunci, categoria, forum, thread |
| `togli` | no | Riammette il canale (sì o no) |  |

### /admin-moduli starboard stato

**Come è impostata la bacheca.**

Come è impostata adesso, tutto in una schermata.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli starboard stato`
- **Modulo da accendere:** Starboard (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- La bacheca non era impostata.

### /admin-moduli starboard disattiva

**Spegni la bacheca.**

La spegne. I messaggi già pubblicati restano.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli starboard disattiva`
- **Modulo da accendere:** Starboard (`/admin-bot setup attiva`)

## Compleanni

### /admin-moduli compleanni canale

**Scegli il canale degli auguri (vuoto per spegnerli).**

Dove fare gli auguri e con quale testo. Un solo messaggio al giorno per tutti; `{users}` diventa l'elenco dei festeggiati. Senza canale si spegne.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-moduli compleanni canale canale:#generale messaggio:Tanti auguri a {users}!`
- **Modulo da accendere:** Compleanni (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Dove fare gli auguri (canale) | tipo: testo, annunci |
| `messaggio` | no | Il testo, con {users} al posto dei festeggiati (massimo 500 caratteri) (testo) | da 1 a 500 caratteri |

**Quando dice di no, o avvisa:**

- Auguri di compleanno spenti.
- In … al bot servono i permessi per vedere e scrivere.

### /admin-moduli compleanni ruolo

**Un ruolo per 24 ore a chi compie gli anni (vuoto per toglierlo).**

Un ruolo dato per 24 ore al festeggiato. Senza ruolo si toglie la funzione.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-moduli compleanni ruolo ruolo:@Festeggiato`
- **Modulo da accendere:** Compleanni (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | no | Il ruolo del compleanno (ruolo) |  |

### /admin-moduli compleanni membro

**Registra il compleanno di un membro (solo giorno e mese).**

Registra il compleanno al posto di una persona. Solo giorno e mese, mai l'anno. La persona può cambiarlo o cancellarlo da sola.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-moduli compleanni membro membro:@Luca giorno:15 mese:6`
- **Modulo da accendere:** Compleanni (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Di chi (membro) |  |
| `giorno` | sì | Il giorno (numero intero) | da 1 a 31 |
| `mese` | sì | Il mese (1-12) (numero intero) | da 1 a 12 |

**Quando dice di no, o avvisa:**

- I bot non hanno il compleanno.
- Il … … non esiste.

### /admin-moduli compleanni stato

**Come sono impostati gli auguri di compleanno.**

Canale, ruolo, testo e quanti compleanni sono registrati.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli compleanni stato`
- **Modulo da accendere:** Compleanni (`/admin-bot setup attiva`)

## Contatori

Canali che nel nome mostrano un numero, per esempio «Membri: 1.240». Si aggiornano ogni 10 minuti: è il ritmo che permette Discord.

### /admin-moduli contatori categoria

**Crea una categoria con i contatori più usati.**

Il modo più veloce: crea una categoria con i contatori più usati, base o completa.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-moduli contatori categoria modello:Base: membri, bot, online, boost`
- **Modulo da accendere:** Contatori (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `modello` | sì | Quali contatori creare (testo) | scegli tra: Base: membri, bot, online, boost, Completo: base più ruoli, canali, emoji |
| `nome` | no | Il nome della categoria (testo) | da 1 a 60 caratteri |

**Quando dice di no, o avvisa:**

- Per creare la categoria serve il permesso «Gestisci canali», a te e a me.
- Mancano i posti: servono … contatori e il massimo per server è …. Eliminane qualcuno.
- Non riesco a creare il canale: al bot serve il permesso «Gestire i canali».

### /admin-moduli contatori crea

**Crea un canale che mostra un numero.**

Un contatore a scelta: membri, online, chi ha un ruolo, orologio, conto alla rovescia, iscritti a un canale, giocatori di un server di gioco, un obiettivo da raggiungere. `{n}` è il posto del numero nel nome.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-moduli contatori crea tipo:membri etichetta:Membri: {n}`
- **Modulo da accendere:** Contatori (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tipo` | sì | Cosa mostrare (scrivi per cercare) (testo) | da 1 a 20 caratteri |
| `canale` | no | Un canale vocale tuo; se non lo scegli ne creo uno chiuso a tutti (canale) | tipo: vocale |
| `etichetta` | no | Nome del canale: {n} numero, {breve} come 1,2K; {membri} {bot} {online}... per più numeri (testo) | da 1 a 80 caratteri |
| `obiettivo` | no | Il numero da raggiungere (solo per il tipo obiettivo) (numero intero) | da 1 a 10000000 |
| `ruolo` | no | Il ruolo (per i tipi «con» e «senza» ruolo) (ruolo) |  |
| `parametro` | no | Fuso o data (orologio, conto alla rovescia), canale YouTube o Twitch, indirizzo del gioco (testo) | da 1 a 200 caratteri |
| `traguardi` | no | Obiettivi uno dopo l'altro, separati da virgola: 1000,2000,5000 (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Tipo di contatore sconosciuto: scrivi nel campo per cercarlo tra quelli proposti.
- Per l'obiettivo indica il numero da raggiungere.
- Quel canale è già un contatore.
- Questo server ha già … contatori: eliminane uno.
- I traguardi sono da 1 a 10 numeri separati da virgola (da 1 a 10.000.000), e valgono solo per il tipo obiettivo.
- Per rinominare … al bot serve il permesso «Gestire i canali» su quel canale.
- Per collegare un contatore a … serve il permesso «Gestire i canali» anche a te su quel canale: il bot lo rinominerebbe al tuo posto.
- Non riesco a creare il canale: al bot serve il permesso «Gestire i canali».

### /admin-moduli contatori modifica

**Cambia l'etichetta o l'obiettivo di un contatore.**

Cambia nome, obiettivo o parametro di un contatore, con il numero preso dall'elenco.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-moduli contatori modifica numero:3 etichetta:Siamo in {n}`
- **Modulo da accendere:** Contatori (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero mostrato da /admin-moduli contatori elenco (numero intero) | da 1 a 2000000000 |
| `etichetta` | no | Il nuovo nome del canale (con il posto del numero) (testo) | da 1 a 80 caratteri |
| `obiettivo` | no | Il nuovo obiettivo (numero intero) | da 1 a 10000000 |
| `traguardi` | no | Nuovi traguardi uno dopo l'altro: 1000,2000,5000 (testo) | da 1 a 100 caratteri |
| `parametro` | no | Il nuovo fuso, data, canale o indirizzo (testo) | da 1 a 200 caratteri |

**Quando dice di no, o avvisa:**

- Non c'è un contatore con quel numero.
- Dimmi cosa cambiare: etichetta, obiettivo, traguardi o parametro.
- I traguardi sono da 1 a 10 numeri separati da virgola (da 1 a 10.000.000), e valgono solo per il tipo obiettivo.

### /admin-moduli contatori elenco

**Mostra i contatori del server.**

Tutti i contatori, con il loro numero.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli contatori elenco`
- **Modulo da accendere:** Contatori (`/admin-bot setup attiva`)

### /admin-moduli contatori elimina

**Smetti di aggiornare un contatore (il canale resta).**

Smette di aggiornarne uno. Il canale resta: si cancella a mano.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-moduli contatori elimina numero:3`
- **Modulo da accendere:** Contatori (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero mostrato da /admin-moduli contatori elenco (numero intero) | da 1 a 2000000000 |

### /admin-moduli contatori azzera

**Smetti di aggiornare tutti i contatori (i canali restano).**

Smette di aggiornarli tutti, dopo una conferma. I canali restano.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli contatori azzera`
- **Modulo da accendere:** Contatori (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Il server non ha contatori.

## Candidature e moduli da compilare

Una finestra con le tue domande: per entrare nello staff, chiedere un ruolo, iscriversi a qualcosa. I membri la aprono con `/utility modulo`.

### /admin-moduli candidature crea

**Crea un modulo o una candidatura.**

Fino a 5 domande separate da `|`; un `+` davanti vuol dire risposta lunga. Le risposte arrivano nel canale scelto, con i bottoni per accettare o rifiutare; chi è accettato può ricevere un ruolo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-moduli candidature crea nome:staff titolo:Candidatura staff canale:#candidature domande:Quanti anni hai?|+Perché vuoi entrare? ruolo:@Mod in prova`
- **Modulo da accendere:** Moduli e candidature (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome corto, senza spazi (testo) | da 1 a 32 caratteri |
| `titolo` | sì | Titolo della finestra (massimo 45 caratteri) (testo) | da 1 a 45 caratteri |
| `canale` | sì | Dove arrivano le candidature (solo staff) (canale) | tipo: testo, annunci |
| `domande` | sì | Fino a 5 domande separate da \|; un + davanti vuol dire risposta lunga (testo) | da 1 a 1000 caratteri |
| `ruolo` | no | Ruolo dato a chi viene accettato (facoltativo) (ruolo) |  |

**Quando dice di no, o avvisa:**

- Il nome può avere solo lettere minuscole (a-z), cifre, - e _, senza spazi.
- In … al bot servono i permessi per vedere, scrivere e incorporare link.

### /admin-moduli candidature elenco

**I moduli di questo server.**

I moduli di questo server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli candidature elenco`
- **Modulo da accendere:** Moduli e candidature (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessun modulo: creane uno con `/admin-moduli candidature crea`.

### /admin-moduli candidature elimina

**Elimina un modulo e le sue risposte.**

Cancella un modulo **e tutte le risposte ricevute**.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-moduli candidature elimina nome:staff`
- **Modulo da accendere:** Moduli e candidature (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il modulo da eliminare (testo) | da 1 a 32 caratteri |

## Statistiche

Messaggi, minuti in vocale e membri, conservati 90 giorni. Si guardano con `/utility-server`. Bot e webhook non si contano, e il testo dei messaggi non viene salvato.

### /admin-moduli statistiche impostazioni

**Filtri delle statistiche: canali, membri, ruoli, chi le vede.**

Quali canali, ruoli e persone contare o escludere, e chi può vedere i numeri. Ripetere la stessa scelta la toglie. Con `online:True` ogni ora si salva quanti sono online.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-moduli statistiche impostazioni canale:#staff modo_canali:Escludi questi`
- **Modulo da accendere:** Server Stats (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Canale o categoria da escludere (o da rimettere se già nell'elenco) (canale) | tipo: palco, vocale, testo, annunci, categoria, forum, thread |
| `ruolo` | no | Ruolo da escludere (o da rimettere se già nell'elenco) (ruolo) |  |
| `membro` | no | Membro da escludere dalle statistiche (o da rimettere) (membro) |  |
| `modo_canali` | no | Elenco dei canali: «escludi» li toglie, «solo» conta soltanto quelli (testo) | scegli tra: Escludi questi, Conta solo questi |
| `modo_ruoli` | no | Elenco dei ruoli: «escludi» li toglie, «solo» conta soltanto chi li ha (testo) | scegli tra: Escludi questi, Conta solo questi |
| `ruolo_vista` | no | Ruolo che può guardare le statistiche (o da togliere); vuoto = tutti (ruolo) |  |
| `online` | no | Salva ogni ora quanti membri sono online (stima, per il grafico) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non puoi usare @everyone: scegli un ruolo vero.
- Il modulo Server Stats non è attivo su questo server. Un amministratore può attivarlo con `/admin-bot setup attiva`.

### /admin-moduli statistiche elenco

**Mostra regole ed esclusioni delle statistiche.**

Regole ed esclusioni attive.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli statistiche elenco`
- **Modulo da accendere:** Server Stats (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Il modulo Server Stats non è attivo su questo server. Un amministratore può attivarlo con `/admin-bot setup attiva`.

### /admin-moduli statistiche ruolo-aggiungi

**Dai un ruolo a chi è attivo e toglilo a chi smette.**

Dà un ruolo a chi è attivo e lo toglie a chi smette. Si può chiedere una seconda condizione. Il controllo passa ogni 30 minuti.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-moduli statistiche ruolo-aggiungi ruolo:@Attivo metrica:Messaggi soglia:100 giorni:7`
- **Modulo da accendere:** Server Stats (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | sì | Il ruolo da dare (ruolo) |  |
| `metrica` | sì | Cosa contare (testo) | scegli tra: Messaggi, Minuti in vocale |
| `soglia` | sì | Quanto serve nel periodo (numero intero) | da 1 a 1000000 |
| `giorni` | no | Periodo in giorni (da 1 a 90) (numero intero) | da 1 a 90 |
| `togli` | no | Togli il ruolo a chi scende sotto la soglia (sì) (sì o no) |  |
| `metrica2` | no | Seconda condizione: cosa contare (facoltativa) (testo) | scegli tra: Messaggi, Minuti in vocale |
| `soglia2` | no | Quanto serve per la seconda condizione (numero intero) | da 1 a 1000000 |
| `unione` | no | Servono tutte e due le condizioni, o basta una (testo) | scegli tra: Tutte e due, Basta una |

**Quando dice di no, o avvisa:**

- Questo ruolo non si può assegnare.
- La seconda condizione ha bisogno di tutte e due le opzioni: metrica2 e soglia2.
- Non puoi scegliere un ruolo uguale o superiore al tuo.
- Il mio ruolo più alto è sotto quello scelto: spostami più in alto e riprova.
- Hai già … regole: eliminane una prima.
- Il modulo Server Stats non è attivo su questo server. Un amministratore può attivarlo con `/admin-bot setup attiva`.

### /admin-moduli statistiche ruolo-elimina

**Elimina una regola dei ruoli per attività.**

Toglie una regola, con il numero preso dall'elenco.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-moduli statistiche ruolo-elimina regola:2`
- **Modulo da accendere:** Server Stats (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `regola` | sì | Il numero della regola (lo trovi in /admin-moduli statistiche elenco) (numero intero) | da 1 a 2000000000 |

**Quando dice di no, o avvisa:**

- Il modulo Server Stats non è attivo su questo server. Un amministratore può attivarlo con `/admin-bot setup attiva`.

### /admin-moduli statistiche diagnosi

**Perché le statistiche non si contano?**

Se i numeri non tornano: dice se il modulo è acceso, cosa è escluso, quali canali il bot non può leggere e quanti messaggi ha contato oggi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli statistiche diagnosi`
- **Modulo da accendere:** Server Stats (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Il modulo Server Stats non è attivo su questo server. Un amministratore può attivarlo con `/admin-bot setup attiva`.

### /admin-moduli statistiche esporta

**Esporta in un file ZIP le statistiche, i contatori e le regole del server.**

Un file ZIP con statistiche, contatori e regole.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli statistiche esporta`
- **Modulo da accendere:** Server Stats (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Il file è troppo grande per Discord: riprova con meno giorni di dati (si tengono 90 giorni) o scrivi al supporto.
- Il modulo Server Stats non è attivo su questo server. Un amministratore può attivarlo con `/admin-bot setup attiva`.

## Altro

### /admin-moduli citazioni azione

**Esporta, importa o elimina le citazioni (JSON).**

Scarica le citazioni salvate, le ricarica da un file, o le cancella tutte (con conferma).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-moduli citazioni azione azione:esporta`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: esporta, importa, elimina tutte |
| `file` | no | Il file JSON da importare (solo per «importa») (file) |  |

**Quando dice di no, o avvisa:**

- Ecco le citazioni del server.
- Allega un file JSON esportato da questo comando (massimo 1 MiB).

### /admin-moduli sondaggi pesi

**Dai un peso al voto di un ruolo nei sondaggi (max 25 ruoli).**

Il voto di un ruolo vale di più nei sondaggi. Fino a 25 ruoli, peso da 1 a 100.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-moduli sondaggi pesi azione:imposta ruolo:@Staff peso:2`
- **Modulo da accendere:** Poll (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: imposta, togli, elenco |
| `ruolo` | no | Il ruolo (serve per imposta e togli) (ruolo) |  |
| `peso` | no | Quanto vale il voto di chi ha il ruolo, da 1 a 100 (numero intero) | da 1 a 100 |

**Quando dice di no, o avvisa:**

- Nessun peso impostato: ogni voto vale 1.
- Servono il ruolo e, per imposta, anche il peso.
- Peso tolto.

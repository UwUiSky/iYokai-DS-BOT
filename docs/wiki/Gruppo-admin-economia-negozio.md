<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-economy-shop.md)

# /admin-economia-negozio

Tenere viva l'economia: eventi, offerte, ricette, stipendi.

23 comandi · Categoria: [Livelli, monete e clan](Comandi-Livelli-ed-economia.md) · Guida: [Livelli, monete e clan](Livelli-ed-economia.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Eventi](#eventi)**

- [`/admin-economia-negozio evento avvia`](#admin-economia-negozio-evento-avvia): Avvia l'evento: chi scrive nel canale riceve monete.
- [`/admin-economia-negozio evento chiudi`](#admin-economia-negozio-evento-chiudi): Chiudi l'evento di monete in corso.
- [`/admin-economia-negozio evento codice`](#admin-economia-negozio-evento-codice): Lancia un codice in chat: chi lo scrive per primo vince le monete.
- [`/admin-economia-negozio evento riffa`](#admin-economia-negozio-evento-riffa): Una riffa pagata dalla cassa del server: chi clicca può vincere il premio.
- [`/admin-economia-negozio evento bonus`](#admin-economia-negozio-evento-bonus): Lascia in chat un bonus a tempo: il primo che lo prende guadagna di più per un po'.
- [`/admin-economia-negozio evento server`](#admin-economia-negozio-evento-server): Bonus a tempo per tutto il server, subito (lavoro e premio).
- [`/admin-economia-negozio evento casuali`](#admin-economia-negozio-evento-casuali): Accendi o spegni gli eventi casuali del server in un canale.

**[Offerte e vetrina](#offerte-e-vetrina)**

- [`/admin-economia-negozio offerta lampo`](#admin-economia-negozio-offerta-lampo): Lancia un'offerta lampo a tempo con il bottone per comprare.
- [`/admin-economia-negozio offerta chiudi`](#admin-economia-negozio-offerta-chiudi): Chiude subito l'offerta lampo di un oggetto.
- [`/admin-economia-negozio rotazione oggetto`](#admin-economia-negozio-rotazione-oggetto): Mette un oggetto tra quelli che ruotano (o lo toglie).
- [`/admin-economia-negozio rotazione quanti`](#admin-economia-negozio-rotazione-quanti): Quanti oggetti a rotazione sono in vetrina ogni giorno (0 = spenta).

**[Oggetti speciali e ricette](#oggetti-speciali-e-ricette)**

- [`/admin-economia-negozio oggetto-azione`](#admin-economia-negozio-oggetto-azione): Cosa fa un oggetto del negozio quando lo si usa: monete, un ruolo o una creatura.
- [`/admin-economia-negozio ricetta crea`](#admin-economia-negozio-ricetta-crea): Crea una ricetta: certi oggetti diventano un altro oggetto.
- [`/admin-economia-negozio ricetta elimina`](#admin-economia-negozio-ricetta-elimina): Elimina una ricetta.
- [`/admin-economia-negozio fondo dai`](#admin-economia-negozio-fondo-dai): Dai a un membro un oggetto donato al fondo premi.

**[Stipendi e tasse](#stipendi-e-tasse)**

- [`/admin-economia-negozio stipendi imposta`](#admin-economia-negozio-stipendi-imposta): Stipendio (positivo) o tassa (negativo) per un ruolo.
- [`/admin-economia-negozio stipendi elenco`](#admin-economia-negozio-stipendi-elenco): Gli stipendi e le tasse per ruolo, e le regole dei messaggi.
- [`/admin-economia-negozio stipendi auto`](#admin-economia-negozio-stipendi-auto): Paga gli stipendi da solo a un'ora (UTC) e scegli le monete per messaggio.
- [`/admin-economia-negozio stipendi toglie`](#admin-economia-negozio-stipendi-toglie): Toglie lo stipendio o la tassa di un ruolo.
- [`/admin-economia-negozio stipendi lotteria`](#admin-economia-negozio-stipendi-lotteria): Prezzo della lotteria e quota di perdite rimborsata.

**[Guadagni inventati da te](#guadagni-inventati-da-te)**

- [`/admin-economia-negozio guadagno crea`](#admin-economia-negozio-guadagno-crea): Crea un comando di guadagno: chi lo usa riceve monete, con una pausa.
- [`/admin-economia-negozio guadagno elimina`](#admin-economia-negozio-guadagno-elimina): Elimina un comando di guadagno del server.
- [`/admin-economia-negozio voto`](#admin-economia-negozio-voto): Il premio che il server dà a chi vota il bot (senza valori: lo stato).

## Eventi

### /admin-economia-negozio evento avvia

**Avvia l'evento: chi scrive nel canale riceve monete.**

In un canale ogni messaggio dà monete, una volta ogni 30 secondi, fino a un tetto totale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia-negozio evento avvia canale:#evento monete:10 tetto:5000`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Dove si scrive (canale) | tipo: testo, annunci |
| `monete` | sì | Monete per ogni messaggio (1-1000) (numero intero) | da 1 a 1000 |
| `tetto` | sì | Monete totali da distribuire (massimo 1000000) (numero intero) | da 1 a 1000000 |

**Quando dice di no, o avvisa:**

- Il tetto deve essere almeno quanto le monete per messaggio.
- C'è già un evento attivo: chiudilo con `/admin-economia-negozio evento chiudi`.

### /admin-economia-negozio evento chiudi

**Chiudi l'evento di monete in corso.**

Lo ferma e dice quante monete sono andate a chi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio evento chiudi`

**Quando dice di no, o avvisa:**

- Non c'è nessun evento attivo.

### /admin-economia-negozio evento codice

**Lancia un codice in chat: chi lo scrive per primo vince le monete.**

Lancia un codice: vince chi lo scrive per primo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia-negozio evento codice codice:KITSUNE monete:500 minuti:5`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | sì | Il codice da scrivere (lettere e numeri) (testo) | da 3 a 20 caratteri |
| `monete` | sì | Monete in palio (numero intero) | da 1 a 100000 |
| `minuti` | no | Quanto dura (numero intero) | da 1 a 60 |
| `canale` | no | Dove lanciarlo (vuoto = qui) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Non posso scrivere in quel canale.

### /admin-economia-negozio evento riffa

**Una riffa pagata dalla cassa del server: chi clicca può vincere il premio.**

Un premio dalla cassa: si partecipa con un clic, poi si estrae.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia-negozio evento riffa premio:1000 minuti:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `premio` | sì | Monete di premio (dalla cassa del server) (numero intero) | da 1 a 100000 |
| `minuti` | no | Quanto dura (1-60 minuti) (numero intero) | da 1 a 60 |

**Quando dice di no, o avvisa:**

- C'è già una riffa in corso in questo server.
- La cassa del server non ha … monete.

### /admin-economia-negozio evento bonus

**Lascia in chat un bonus a tempo: il primo che lo prende guadagna di più per un po'.**

Un bonus in chat: chi lo prende per primo guadagna di più per un po'.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia-negozio evento bonus percento:50 durata:60`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `percento` | sì | Bonus a lavoro e premio (1-100) (numero intero) | da 1 a 100 |
| `durata` | no | Minuti di bonus (1-1440) (numero intero) | da 1 a 1440 |
| `scade` | no | Minuti per prenderlo (1-60) (numero intero) | da 1 a 60 |
| `canale` | no | Dove (vuoto = qui) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Non posso scrivere in quel canale.

### /admin-economia-negozio evento server

**Bonus a tempo per tutto il server, subito (lavoro e premio).**

Il bonus vale subito per **tutti**.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia-negozio evento server percento:25 minuti:120`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `percento` | sì | Bonus (1-100) (numero intero) | da 1 a 100 |
| `minuti` | sì | Durata in minuti (1-1440) (numero intero) | da 1 a 1440 |

### /admin-economia-negozio evento casuali

**Accendi o spegni gli eventi casuali del server in un canale.**

Ogni tanto il bot fa partire un piccolo evento da solo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia-negozio evento casuali canale:#generale attivi:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Dove annunciarli (canale) | tipo: testo, annunci |
| `attivi` | no | Sì = accesi (sì o no) |  |

## Offerte e vetrina

### /admin-economia-negozio offerta lampo

**Lancia un'offerta lampo a tempo con il bottone per comprare.**

Un oggetto scontato per poco tempo, con il bottone per comprarlo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia-negozio offerta lampo oggetto:4 sconto:30 minuti:60 usi:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `oggetto` | sì | ID dell'oggetto (numero intero) | da 1 a 2147483647 |
| `sconto` | sì | Sconto in percentuale (1-90) (numero intero) | da 1 a 90 |
| `minuti` | sì | Durata in minuti (numero intero) | da 1 a 10080 |
| `usi` | no | Quante volte si può comprare (vuoto = senza limite) (numero intero) | da 1 a 100000 |
| `canale` | no | Dove annunciarla (vuoto = qui) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Non trovo quell'oggetto nel negozio.
- Non posso scrivere in quel canale.

### /admin-economia-negozio offerta chiudi

**Chiude subito l'offerta lampo di un oggetto.**

La chiude prima.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia-negozio offerta chiudi oggetto:4`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `oggetto` | sì | ID dell'oggetto (numero intero) | da 1 a 2147483647 |

### /admin-economia-negozio rotazione oggetto

**Mette un oggetto tra quelli che ruotano (o lo toglie).**

Mette un oggetto tra quelli che compaiono a turno.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia-negozio rotazione oggetto oggetto:4 ruota:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `oggetto` | sì | ID dell'oggetto (numero intero) | da 1 a 2147483647 |
| `ruota` | sì | Sì = ruota, no = sempre in vetrina (sì o no) |  |

### /admin-economia-negozio rotazione quanti

**Quanti oggetti a rotazione sono in vetrina ogni giorno (0 = spenta).**

Quanti ne compaiono ogni giorno. `0` spegne la rotazione.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia-negozio rotazione quanti quanti:3`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `quanti` | sì | Oggetti in vetrina al giorno (0-25) (numero intero) | da 0 a 25 |

## Oggetti speciali e ricette

### /admin-economia-negozio oggetto-azione

**Cosa fa un oggetto del negozio quando lo si usa: monete, un ruolo o una creatura.**

Cosa succede quando si **usa** un oggetto: monete, un ruolo dato o tolto, una creatura.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia-negozio oggetto-azione item_id:4 azione:Dà monete monete:200`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `item_id` | sì | ID dell'oggetto (numero intero) | da 1 a 2147483647 |
| `azione` | sì | Cosa succede (testo) | scegli tra: Niente, Dà monete, Dà un ruolo, Toglie un ruolo, Evoca una creatura |
| `monete` | no | Monete (solo per «Dà monete») (numero intero) | da 1 a 100000 |
| `ruolo` | no | Il ruolo (per «Dà un ruolo» o «Toglie un ruolo») (ruolo) |  |
| `specie` | no | Specie 1-8 (per «Evoca una creatura») (numero intero) | da 1 a 8 |

### /admin-economia-negozio ricetta crea

**Crea una ricetta: certi oggetti diventano un altro oggetto.**

Più oggetti ne diventano un altro. Gli ingredienti si scrivono `numero:quantità`.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia-negozio ricetta crea nome:spada risultato:9 ingredienti:4:2, 5:1 costo:50`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della ricetta (testo) | da 1 a 40 caratteri |
| `risultato` | sì | ID dell'oggetto che si ottiene (numero intero) | da 1 a 2147483647 |
| `ingredienti` | sì | Ingredienti come ID:quantità, separati da virgola (massimo 5) (testo) | da 3 a 120 caratteri |
| `quantita` | no | Quanti pezzi si ottengono (1-100) (numero intero) | da 1 a 100 |
| `costo` | no | Monete da pagare per crearlo (0 = niente) (numero intero) | da 0 a 1000000 |

**Quando dice di no, o avvisa:**

- Gli ingredienti vanno scritti come ID:quantità separati da virgola (da 1 a …), per esempio 3:2, 5:1.

### /admin-economia-negozio ricetta elimina

**Elimina una ricetta.**

La cancella.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia-negozio ricetta elimina nome:spada`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della ricetta (testo) | da 1 a 40 caratteri |

### /admin-economia-negozio fondo dai

**Dai a un membro un oggetto donato al fondo premi.**

Consegna un oggetto che i membri hanno donato al fondo premi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia-negozio fondo dai membro:@Sara oggetto:4`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Chi lo riceve (membro) |  |
| `oggetto` | sì | ID dell'oggetto (vedi /monete mercato fondo) (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Dati non validi: il nome usa solo lettere minuscole, numeri e trattini, e il minimo non supera il massimo.

## Stipendi e tasse

### /admin-economia-negozio stipendi imposta

**Stipendio (positivo) o tassa (negativo) per un ruolo.**

Una somma per chi ha un ruolo. Un numero **negativo** è una tassa.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia-negozio stipendi imposta ruolo:@Staff importo:300`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | sì | Il ruolo (ruolo) |  |
| `importo` | sì | Monete a ogni riscossione (da -100000 a 100000, non zero) (numero intero) | da -100000 a 100000 |
| `in_banca` | no | Sì = lo stipendio va in banca (sì o no) |  |

**Quando dice di no, o avvisa:**

- Valore o ruolo non valido.
- Troppe voci: togline una prima (massimo 10 ruoli, 25 canali).

### /admin-economia-negozio stipendi elenco

**Gli stipendi e le tasse per ruolo, e le regole dei messaggi.**

Tutti gli stipendi, le tasse e la paga per messaggio.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio stipendi elenco`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

### /admin-economia-negozio stipendi auto

**Paga gli stipendi da solo a un'ora (UTC) e scegli le monete per messaggio.**

Li paga da solo ogni giorno a un'ora (UTC). Qui si imposta anche quante monete dà un messaggio nei canali scelti.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia-negozio stipendi auto attivo:True ora:18`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | no | Sì = paga gli stipendi da solo ogni giorno (sì o no) |  |
| `ora` | no | Ora UTC del pagamento (0-23) (numero intero) | da 0 a 23 |
| `monete_messaggio` | no | Monete per messaggio nei canali scelti (0 = spento) (numero intero) | da 0 a 100 |
| `pausa` | no | Secondi tra due messaggi che pagano (numero intero) | da 10 a 3600 |
| `tetto_giorno` | no | Monete al giorno per persona (numero intero) | da 1 a 10000 |
| `aggiungi_canale` | no | Un canale dove i messaggi pagano (canale) | tipo: testo, annunci |
| `togli_canale` | no | Un canale da togliere (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Scegli almeno un valore da cambiare.
- Troppe voci: togline una prima (massimo 10 ruoli, 25 canali).

### /admin-economia-negozio stipendi toglie

**Toglie lo stipendio o la tassa di un ruolo.**

Toglie quello di un ruolo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia-negozio stipendi toglie ruolo:@Staff`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | sì | Il ruolo (ruolo) |  |

### /admin-economia-negozio stipendi lotteria

**Prezzo della lotteria e quota di perdite rimborsata.**

Il prezzo del biglietto (`0` la spegne) e quanta parte delle perdite nei giochi torna indietro.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia-negozio stipendi lotteria prezzo:20 rimborso:5`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `prezzo` | no | Prezzo di un biglietto (0 = lotteria spenta) (numero intero) | da 0 a 10000 |
| `rimborso` | no | Quota delle perdite nette che torna indietro, in % (0-20) (numero intero) | da 0 a 20 |

**Quando dice di no, o avvisa:**

- Scegli almeno un valore da cambiare.

## Guadagni inventati da te

### /admin-economia-negozio guadagno crea

**Crea un comando di guadagno: chi lo usa riceve monete, con una pausa.**

Un modo di guadagnare con nome, cifre, pausa e frase tue. I membri lo usano con `/monete rischio guadagna`.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia-negozio guadagno crea nome:pesca-lune minimo:10 massimo:60 pausa_minuti:30 testo:Hai pescato {monete} lune!`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome (lettere minuscole, numeri e trattini) (testo) | da 1 a 20 caratteri |
| `minimo` | sì | Monete minime (numero intero) | da 0 a 10000 |
| `massimo` | sì | Monete massime (fino a 10000) (numero intero) | da 1 a 10000 |
| `pausa_minuti` | sì | Minuti di pausa per persona (1-10080) (numero intero) | da 1 a 10080 |
| `testo` | sì | Frase mostrata; {monete} diventa l'importo (testo) | da 1 a 200 caratteri |

**Quando dice di no, o avvisa:**

- Dati non validi: il nome usa solo lettere minuscole, numeri e trattini, e il minimo non supera il massimo.

### /admin-economia-negozio guadagno elimina

**Elimina un comando di guadagno del server.**

Lo cancella.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia-negozio guadagno elimina nome:pesca-lune`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome del comando (testo) | da 1 a 20 caratteri |

### /admin-economia-negozio voto

**Il premio che il server dà a chi vota il bot (senza valori: lo stato).**

Il premio a chi vota il bot: monete, XP, un bonus a tempo. Senza valori mostra com'è impostato.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia-negozio voto attivo:True monete:500 xp:200`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | no | Accendi o spegni il premio (sì o no) |  |
| `monete` | no | Monete per voto (0-100000) (numero intero) | da 0 a 100000 |
| `xp` | no | XP per voto (0-100000) (numero intero) | da 0 a 100000 |
| `bonus_xp` | no | Bonus XP in % dopo il voto (0-100, 0 = nessuno) (numero intero) | da 0 a 100 |
| `bonus_ore` | no | Ore di durata del bonus XP (1-48) (numero intero) | da 1 a 48 |
| `premium_giorni` | no | Giorni di premium per voto (0-30, 0 = nessuno) (numero intero) | da 0 a 30 |

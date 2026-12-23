<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-automations.md)

# /admin-automazioni

Far succedere le cose da sole: rispondere a una parola, far partire un tag a un orario, creare comandi del server.

18 comandi · Categoria: [Messaggi, benvenuti, inviti e automazioni](Comandi-Messaggi.md) · Guida: [Messaggi e automazioni](Messaggi-e-automazioni.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Risposte automatiche](#risposte-automatiche)**

- [`/admin-automazioni risposte crea`](#admin-automazioni-risposte-crea): Crea una risposta automatica.
- [`/admin-automazioni risposte elenco`](#admin-automazioni-risposte-elenco): Mostra le risposte automatiche del server.
- [`/admin-automazioni risposte mostra`](#admin-automazioni-risposte-mostra): Dettaglio di una risposta automatica, anche il testo grezzo.
- [`/admin-automazioni risposte modifica`](#admin-automazioni-risposte-modifica): Cambia risposta, modo o limiti di una risposta automatica.
- [`/admin-automazioni risposte escludi`](#admin-automazioni-risposte-escludi): Utenti, canali e ruoli che non fanno scattare una risposta (10 per elenco).
- [`/admin-automazioni risposte elimina`](#admin-automazioni-risposte-elimina): Elimina una risposta automatica.
- [`/admin-automazioni risposte svuota`](#admin-automazioni-risposte-svuota): Elimina tutte le risposte automatiche del server.
- [`/admin-automazioni risposte globali`](#admin-automazioni-risposte-globali): Accendi o spegni le risposte automatiche dell'owner in questo server.

**[Inneschi](#inneschi)**

- [`/admin-automazioni inneschi aggiungi`](#admin-automazioni-inneschi-aggiungi): Fa partire un tag da solo: reazione, intervallo, orario, bottone, ruolo.
- [`/admin-automazioni inneschi elenco`](#admin-automazioni-inneschi-elenco): Gli inneschi del server.
- [`/admin-automazioni inneschi avvia-ora`](#admin-automazioni-inneschi-avvia-ora): Fa partire un innesco subito, per provarlo.
- [`/admin-automazioni inneschi togli`](#admin-automazioni-inneschi-togli): Toglie un innesco.
- [`/admin-automazioni programma`](#admin-automazioni-programma): Programma un'azione sicura per più tardi (ruolo, messaggio, sblocco canale): fino a 5.

**[Comandi e menu tuoi](#comandi-e-menu-tuoi)**

- [`/admin-automazioni slash pubblica`](#admin-automazioni-slash-pubblica): Crea un comando del server che risponde con un tag.
- [`/admin-automazioni slash menu`](#admin-automazioni-slash-menu): Voci del menu col tasto destro (su un utente o un messaggio) che rispondono con un tag.
- [`/admin-automazioni slash elenco`](#admin-automazioni-slash-elenco): I comandi e i menu del server.
- [`/admin-automazioni slash togli`](#admin-automazioni-slash-togli): Toglie un comando del server.

**[Quando qualcosa non va](#quando-qualcosa-non-va)**

- [`/admin-automazioni script errori`](#admin-automazioni-script-errori): Gli ultimi 10 errori dello script di un tag.

## Risposte automatiche

Il bot legge una parola e risponde.

### /admin-automazioni risposte crea

**Crea una risposta automatica.**

Una parola, una risposta. Si può limitare a un canale o a un ruolo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automazioni risposte crea parola:quando si gioca risposta:Ogni venerdì alle 21!`
- **Modulo da accendere:** Risposte automatiche (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `parola` | sì | La parola o frase che fa scattare la risposta (* = pezzo di parola) (testo) | da 1 a 200 caratteri |
| `risposta` | sì | Cosa risponde il bot. Segnaposto: {user} {username} {server} {channel} {resto} (testo) | da 1 a 2000 caratteri |
| `modalita` | no | Come cercare la parola nel messaggio (testo) | scegli tra: parola o frase intera nel messaggio, tutto il messaggio uguale, il messaggio inizia così (il resto è {resto}), il messaggio finisce così, espressione regolare (RE2) |
| `canale` | no | Solo in questo canale (vuoto = ovunque) (canale) | tipo: testo, annunci |
| `ruolo` | no | Solo per chi ha questo ruolo (vuoto = tutti) (ruolo) |  |
| `maiuscole` | no | Le maiuscole contano (di base no) (sì o no) |  |

**Quando dice di no, o avvisa:**

- La parola e la risposta non possono essere vuote o fatte di soli spazi.
- Il segnaposto … funziona solo con «il messaggio inizia così».
- Con il jolly * servono lettere vere e al massimo … asterischi.
- La parola può essere lunga al massimo … caratteri (solo l'espressione regolare arriva a 200).

### /admin-automazioni risposte elenco

**Mostra le risposte automatiche del server.**

Tutte, con il numero.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automazioni risposte elenco`
- **Modulo da accendere:** Risposte automatiche (`/admin-bot setup attiva`)

### /admin-automazioni risposte mostra

**Dettaglio di una risposta automatica, anche il testo grezzo.**

Una sola nel dettaglio, con chi è escluso.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automazioni risposte mostra numero:3`
- **Modulo da accendere:** Risposte automatiche (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero mostrato da /admin-automazioni risposte elenco (numero intero) | da 1 a 2000000000 |

**Quando dice di no, o avvisa:**

- Non esiste una risposta con quel numero.

### /admin-automazioni risposte modifica

**Cambia risposta, modo o limiti di una risposta automatica.**

La cambia. `ovunque:True` toglie il limite di canale e di ruolo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automazioni risposte modifica numero:3 risposta:Ogni sabato alle 21!`
- **Modulo da accendere:** Risposte automatiche (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero mostrato da /admin-automazioni risposte elenco (numero intero) | da 1 a 2000000000 |
| `risposta` | no | Nuova risposta (testo) | da 1 a 2000 caratteri |
| `modalita` | no | Nuovo modo di cercare la parola (testo) | scegli tra: parola o frase intera nel messaggio, tutto il messaggio uguale, il messaggio inizia così (il resto è {resto}), il messaggio finisce così, espressione regolare (RE2) |
| `maiuscole` | no | Le maiuscole contano? (sì o no) |  |
| `canale` | no | Solo in questo canale (canale) | tipo: testo, annunci |
| `ruolo` | no | Solo per chi ha questo ruolo (ruolo) |  |
| `ovunque` | no | Toglie il limite di canale e di ruolo (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non esiste una risposta con quel numero.
- Non hai indicato nulla da cambiare.
- Quel modo non va con la parola di questa risposta: eliminala e creala di nuovo.
- Il segnaposto … funziona solo con «il messaggio inizia così».
- La parola e la risposta non possono essere vuote o fatte di soli spazi.

### /admin-automazioni risposte escludi

**Utenti, canali e ruoli che non fanno scattare una risposta (10 per elenco).**

Persone, canali o ruoli che non la fanno scattare.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automazioni risposte escludi numero:3 canale:#annunci`
- **Modulo da accendere:** Risposte automatiche (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero della risposta (numero intero) | da 1 a 2000000000 |
| `ruolo` | no | Ruolo escluso (ruolo) |  |
| `canale` | no | Canale escluso (canale) | tipo: palco, vocale, testo, annunci, categoria, forum, thread |
| `utente` | no | Utente escluso (membro) |  |
| `togli` | no | Toglie l'esclusione invece di metterla (sì o no) |  |

**Quando dice di no, o avvisa:**

- Scegli un ruolo, un canale o un utente.
- Non esiste una risposta con quel numero.

### /admin-automazioni risposte elimina

**Elimina una risposta automatica.**

Ne cancella una.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automazioni risposte elimina numero:3`
- **Modulo da accendere:** Risposte automatiche (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero mostrato da /admin-automazioni risposte elenco (numero intero) | da 1 a 2000000000 |

### /admin-automazioni risposte svuota

**Elimina tutte le risposte automatiche del server.**

Le cancella tutte, con conferma. Non si torna indietro.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automazioni risposte svuota`
- **Modulo da accendere:** Risposte automatiche (`/admin-bot setup attiva`)

### /admin-automazioni risposte globali

**Accendi o spegni le risposte automatiche dell'owner in questo server.**

Usa o no anche le risposte comuni a tutti i server, scritte dal proprietario del bot.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automazioni risposte globali accese:False`
- **Modulo da accendere:** Risposte automatiche (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `accese` | sì | Sì: il bot usa anche le risposte comuni a tutti i server. No: solo le tue (sì o no) |  |

## Inneschi

Fanno partire un tag senza che nessuno lo chiami.

### /admin-automazioni inneschi aggiungi

**Fa partire un tag da solo: reazione, intervallo, orario, bottone, ruolo.**

Quando: qualcuno mette una reazione, ogni tanto, a un orario, su un bottone, quando si dà o si toglie un ruolo, o a ogni messaggio in un canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automazioni inneschi aggiungi tag:saluto tipo:intervallo (ogni tanto, da 10 minuti) valore:2h canale:#generale`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tag` | sì | Il tag da far partire (testo) | da 1 a 32 caratteri |
| `tipo` | sì | Cosa lo fa partire (testo) | scegli tra: reazione (un'emoji sotto un messaggio), intervallo (ogni tanto, da 10 minuti), orario (cron a 5 campi), bottone di un embed, ruolo dato, ruolo tolto, canale scorciatoia (ogni messaggio è l'argomento) |
| `valore` | no | Emoji, 30m, orario (ogni giorno 09:30, lun gio 18:00), cron o embed:posizione (testo) | da 0 a 100 caratteri |
| `ruolo` | no | Il ruolo (per ruolo dato o tolto) (ruolo) |  |
| `canale` | no | Dove scrive (serve a tempo e a ruolo) (canale) | tipo: testo, annunci |
| `escludi` | no | Ore e giorni da saltare, per esempio 23-7 sab dom (testo) | da 0 a 100 caratteri |

### /admin-automazioni inneschi elenco

**Gli inneschi del server.**

Quelli attivi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automazioni inneschi elenco`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

### /admin-automazioni inneschi avvia-ora

**Fa partire un innesco subito, per provarlo.**

Lo fa partire subito, per provarlo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automazioni inneschi avvia-ora numero:2`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | L'innesco (scegli dall'elenco) (numero intero) | da 1 a 2147483648 |

### /admin-automazioni inneschi togli

**Toglie un innesco.**

Lo toglie.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automazioni inneschi togli numero:2`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | L'innesco (scegli dall'elenco) (numero intero) | da 1 a 2147483648 |

### /admin-automazioni programma

**Programma un'azione sicura per più tardi (ruolo, messaggio, sblocco canale): fino a 5.**

Un'azione tra un po': dare o togliere un ruolo, un messaggio, riaprire un canale. Al massimo 5 in attesa. Quando scatta, il bot ricontrolla che tu ne abbia ancora il permesso.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automazioni programma operazione:aggiungi tipo:togli ruolo tra:7d ruolo:@Ospite utente:@Luca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `operazione` | sì | Aggiungi, elenco o togli (testo) | scegli tra: aggiungi, elenco, togli |
| `tipo` | no | Che azione (per «aggiungi») (testo) | scegli tra: dai ruolo, togli ruolo, messaggio, sblocca canale |
| `tra` | no | Fra quanto: 30m, 12h, 7d (da 1 minuto a 30 giorni) (testo) | da 2 a 6 caratteri |
| `ruolo` | no | Il ruolo da dare o togliere (ruolo) |  |
| `utente` | no | A chi dare o togliere il ruolo (membro) |  |
| `canale` | no | Il canale (messaggio o sblocco) (canale) | tipo: testo, annunci |
| `testo` | no | Il testo del messaggio (massimo 200, senza menzioni) (testo) | da 1 a 200 caratteri |
| `numero` | no | L'azione da togliere (il numero dell'elenco) (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Indica fra quanto, per esempio `2h`.
- Azione non valida: …
- Nessuna azione programmata.
- Ci sono già … azioni programmate: togline una.
- L'attesa va da 1 minuto a 30 giorni.

## Comandi e menu tuoi

### /admin-automazioni slash pubblica

**Crea un comando del server che risponde con un tag.**

Crea un vero comando `/` del server, che risponde con un tag.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automazioni slash pubblica nome:orari tag:orari descrizione:Quando siamo attivi`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il nome del comando (minuscole, cifre, - e _) (testo) | da 1 a 32 caratteri |
| `tag` | sì | Il tag che risponde (testo) | da 1 a 32 caratteri |
| `sotto` | no | Un sotto-comando: il nome diventa un gruppo (testo) | da 0 a 32 caratteri |
| `descrizione` | no | Cosa fa, come lo vedono gli altri (max 100) (testo) | da 0 a 100 caratteri |

### /admin-automazioni slash menu

**Voci del menu col tasto destro (su un utente o un messaggio) che rispondono con un tag.**

Aggiunge una voce al menu che si apre col **tasto destro** (o tenendo premuto) su una persona o un messaggio.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automazioni slash menu azione:aggiungi o cambia tipo:su un utente nome:Dai il benvenuto tag:saluto`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: aggiungi o cambia, togli, elenco |
| `tipo` | sì | Dove compare la voce (testo) | scegli tra: su un utente, su un messaggio |
| `nome` | sì | Il nome della voce (max 32) (testo) | da 1 a 32 caratteri |
| `tag` | no | Il tag che risponde (per aggiungere) (testo) | da 0 a 32 caratteri |

### /admin-automazioni slash elenco

**I comandi e i menu del server.**

Comandi e voci creati.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automazioni slash elenco`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

### /admin-automazioni slash togli

**Toglie un comando del server.**

Toglie un comando.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automazioni slash togli nome:orari`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il comando (testo) | da 1 a 32 caratteri |
| `sotto` | no | Il sotto-comando, se ce l'ha (testo) | da 0 a 32 caratteri |

## Quando qualcosa non va

### /admin-automazioni script errori

**Gli ultimi 10 errori dello script di un tag.**

Gli ultimi 10 errori dello script di un tag: dicono dove correggere.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automazioni script errori nome:saluto`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il tag (testo) | da 1 a 32 caratteri |

**Quando dice di no, o avvisa:**

- Il tag «…» non ha errori registrati.

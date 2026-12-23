<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-mod-sanctions.md)

# /mod-sanzioni

Tutto ciò che si dà a una persona che **resta nel server**: avvisi, timeout, mute, quarantena, shadowban. Per farla uscire c'è [`/mod-ban`](Gruppo-mod-ban.md). Ogni sanzione crea un caso numerato, che poi si legge e si corregge con [`/mod-casi`](Gruppo-mod-casi.md).

21 comandi · Categoria: [Moderazione](Comandi-Moderazione.md) · Guida: [Moderazione](Moderazione.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Avvisi](#avvisi)**

- [`/mod-sanzioni warn`](#mod-sanzioni-warn): Assegna un warn a un membro.
- [`/mod-sanzioni massa warn`](#mod-sanzioni-massa-warn): Assegna un warn a più membri insieme.
- [`/mod-sanzioni applica`](#mod-sanzioni-applica): Dà la sanzione di un motivo pronto, che puoi cambiare prima di confermare.

**[Togliere la parola](#togliere-la-parola)**

- [`/mod-sanzioni timeout`](#mod-sanzioni-timeout): Mette in timeout un membro (max 28 giorni).
- [`/mod-sanzioni untimeout`](#mod-sanzioni-untimeout): Rimuove il timeout da un membro.
- [`/mod-sanzioni massa timeout`](#mod-sanzioni-massa-timeout): Mette in timeout più membri insieme (max 28 giorni).
- [`/mod-sanzioni mute`](#mod-sanzioni-mute): Silenzia un membro con un ruolo dedicato (alternativa al timeout).
- [`/mod-sanzioni unmute`](#mod-sanzioni-unmute): Rimuove il ruolo mute da un membro.

**[Isolare una persona](#isolare-una-persona)**

- [`/mod-sanzioni quarantena`](#mod-sanzioni-quarantena): Toglie i ruoli a un membro e gli dà il ruolo di quarantena (anche a tempo).
- [`/mod-sanzioni libera`](#mod-sanzioni-libera): Toglie la quarantena a un membro e gli ridà i ruoli di prima.
- [`/mod-sanzioni shadowban dai`](#mod-sanzioni-shadowban-dai): Toglie ai membri ogni canale tranne due dedicati (anche a tempo).
- [`/mod-sanzioni shadowban togli`](#mod-sanzioni-shadowban-togli): Toglie lo shadowban e ridà i ruoli di prima.
- [`/mod-sanzioni shadowban canali`](#mod-sanzioni-shadowban-canali): Sceglie o crea i due canali dedicati dello shadowban.

**[Soprannomi](#soprannomi)**

- [`/mod-sanzioni nick`](#mod-sanzioni-nick): Cambia o azzera il soprannome di un membro.

**[Opzioni delle sanzioni](#opzioni-delle-sanzioni)**

- [`/mod-sanzioni opzioni imposta`](#mod-sanzioni-opzioni-imposta): Messaggi al ban, timeout, casi esterni, avvisi. Vuoto: mostra le opzioni.
- [`/mod-sanzioni opzioni dm`](#mod-sanzioni-opzioni-dm): Sceglie se l'utente riceve un DM per un tipo di azione.
- [`/mod-sanzioni opzioni avvisi`](#mod-sanzioni-opzioni-avvisi): Scrive l'avviso delle sanzioni in un canale invece che nel messaggio privato.
- [`/mod-sanzioni opzioni azioni`](#mod-sanzioni-opzioni-azioni): Dà a un ruolo il permesso di una sola azione di moderazione (o lo toglie).
- [`/mod-sanzioni opzioni muto`](#mod-sanzioni-opzioni-muto): Sceglie o crea il ruolo del mute e rimette il blocco su tutti i canali.
- [`/mod-sanzioni opzioni memoria`](#mod-sanzioni-opzioni-memoria): Accende lo storico dei nomi e il soprannome e il mute vocale ridati a chi rientra.
- [`/mod-sanzioni opzioni aspetto`](#mod-sanzioni-opzioni-aspetto): Sceglie colore e icona di un tipo di caso nel log di moderazione.

## Avvisi

Il primo passo: un richiamo scritto che resta contato. Se hai impostato la scala delle punizioni, arrivare a un certo numero di avvisi fa partire da sola la sanzione successiva.

### /mod-sanzioni warn

**Assegna un warn a un membro.**

Registra l'avviso, prova a mandarlo in privato alla persona e dice quanti ne ha adesso. Con la scala accesa, la risposta dice anche quale punizione è scattata e perché, oppure perché non è potuta partire.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-sanzioni warn member:@Luca reason:insulti in chat generale`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da avvisare (membro) |  |
| `reason` | no | Motivo del warn (anche un motivo pronto) (testo) | da 3 a 512 caratteri |
| `dm` | no | Mandare il DM all'utente? Vuoto: come impostato per il server (sì o no) |  |

**Quando dice di no, o avvisa:**

- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.
- … dai warn in massa kick e ban non partono: decidi tu.
- … non l'ho applicato: ….
- … c'è già un timeout più lungo: resta quello.
- … non ci sono riuscito: controlla i miei permessi.
- Non riesco a verificare i tuoi permessi in questo server.

### /mod-sanzioni massa warn

**Assegna un warn a più membri insieme.**

Lo stesso avviso a più persone in un colpo solo. Scrivi menzioni o ID separati da spazi; se l'elenco è troppo lungo agisce sui primi e te lo dice. Ognuno ha il suo caso e la sua scala.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-sanzioni massa warn utenti:@Luca @Sara reason:spam di link`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utenti` | sì | ID o menzioni separati da spazi (al massimo 50) (testo) | da 1 a 1500 caratteri |
| `reason` | no | Motivo del warn (testo) | da 3 a 512 caratteri |

**Quando dice di no, o avvisa:**

- Non ho trovato utenti: scrivi ID o menzioni separati da spazi.
- Hai già usato questo comando … volte nell'ultima ora: riprova più tardi.
- non riesco a leggere il membro da Discord
- proprietario del server
- non riesco a verificare i tuoi permessi
- … dai warn in massa kick e ban non partono: decidi tu.
- … non l'ho applicato: ….
- … c'è già un timeout più lungo: resta quello.
- … non ci sono riuscito: controlla i miei permessi.

### /mod-sanzioni applica

**Dà la sanzione di un motivo pronto, che puoi cambiare prima di confermare.**

Scegli uno dei motivi pronti del server e il bot propone la sanzione collegata. Prima di confermare puoi cambiarla. Serve a punire tutti allo stesso modo per la stessa cosa. I motivi si preparano con `/mod-casi motivi aggiungi`.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-sanzioni applica membro:@Luca motivo:spam`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Il membro da sanzionare (membro) |  |
| `motivo` | sì | Un motivo pronto del server (scegli dal completamento) (testo) | da 3 a 512 caratteri |

**Quando dice di no, o avvisa:**

- Scegli un motivo pronto con una sanzione di base dal completamento. Puoi darla con `/mod-casi motivi modifica`.
- Kick e ban li dà chi ha il ruolo di `/mod-ban`. Scegli un'altra sanzione o chiedi a chi può.

## Togliere la parola

Il **timeout** è quello di Discord: semplice, ma al massimo 28 giorni. Il **mute** usa un ruolo: può durare fino a un anno o senza fine, e può anche togliere gli altri ruoli.

### /mod-sanzioni timeout

**Mette in timeout un membro (max 28 giorni).**

La persona non scrive, non reagisce e non parla fino alla scadenza. Se non scrivi la durata vale quella di `/mod-sanzioni opzioni imposta`; se non c'è nemmeno quella, il comando te la chiede. Con `appello:False` il messaggio privato non ha il bottone per fare ricorso.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-sanzioni timeout member:@Luca duration:2h reason:litigio in vocale`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da mettere in timeout (membro) |  |
| `reason` | no | Motivo del timeout (anche un motivo pronto) (testo) | da 3 a 512 caratteri |
| `duration` | no | Durata, es. 10m, 1h, 7d (max 28 giorni). Vuoto: quella di /mod-sanzioni opzioni (testo) | da 1 a 20 caratteri |
| `dm` | no | Mandare il DM all'utente? Vuoto: come impostato per il server (sì o no) |  |
| `appello` | no | No: timeout senza possibilità di appello (vale se il server accetta appelli per i timeout) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Il timeout nativo di Discord non può superare i 28 giorni. Per durate più lunghe usa `/mod-ban tempban` se l'intento è allontanare l'utente dal server.
- Scrivi una durata, oppure impostane una predefinita con `/mod-sanzioni opzioni imposta` `durata_timeout:`.
- Non sono riuscito a mettere in timeout questo utente: controlla i miei permessi e la posizione del mio ruolo.
- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.
- Non riesco a verificare i tuoi permessi in questo server.

### /mod-sanzioni untimeout

**Rimuove il timeout da un membro.**

Toglie subito il timeout, senza aspettare la scadenza. Il caso resta nello storico.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni untimeout member:@utente`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da cui rimuovere il timeout (membro) |  |

**Quando dice di no, o avvisa:**

- Non sono riuscito a rimuovere il timeout da questo utente: controlla i miei permessi.
- Non riesco a verificare i tuoi permessi in questo server.

### /mod-sanzioni massa timeout

**Mette in timeout più membri insieme (max 28 giorni).**

Timeout uguale per più persone, utile durante una lite o uno spam di gruppo. Vale il limite di 28 giorni.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-sanzioni massa timeout utenti:@Luca @Sara duration:30m reason:rissa in chat`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utenti` | sì | ID o menzioni separati da spazi (al massimo 50) (testo) | da 1 a 1500 caratteri |
| `duration` | sì | Durata, es. 10m, 2h, 1d (max 28d) (testo) | da 1 a 20 caratteri |
| `reason` | no | Motivo del timeout (testo) | da 3 a 512 caratteri |

**Quando dice di no, o avvisa:**

- Il timeout nativo di Discord non può superare i 28 giorni.
- `…`: Discord ha rifiutato
- Non ho trovato utenti: scrivi ID o menzioni separati da spazi.
- Hai già usato questo comando … volte nell'ultima ora: riprova più tardi.
- non riesco a leggere il membro da Discord
- proprietario del server
- non riesco a verificare i tuoi permessi

### /mod-sanzioni mute

**Silenzia un membro con un ruolo dedicato (alternativa al timeout).**

Dà il ruolo del mute. Senza durata resta finché non lo togli. Con `hardmute:True` toglie anche tutti gli altri ruoli e li ridà alla fine. Se la persona è in vocale puoi scollegarla o spostarla in un canale scelto da te.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-sanzioni mute member:@Luca durata:3d reason:spam ripetuto`
- **Esempio:** `/mod-sanzioni mute member:@Luca hardmute:True vocale:scollega`
- **Scorciatoia:** `/mute`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da silenziare (membro) |  |
| `reason` | no | Motivo del mute (testo) | da 3 a 512 caratteri |
| `durata` | no | Per quanto tempo (es. 2h, 3d). Vuoto: finché non lo togli (max 1 anno) (testo) | da 1 a 20 caratteri |
| `hardmute` | no | Toglie anche tutti gli altri ruoli e li ridà alla fine del mute (sì o no) |  |
| `vocale` | no | Se è in vocale: lascialo, scollegalo o spostalo (default: niente) (testo) | scegli tra: niente, scollega, sposta |
| `canale_vocale` | no | Il vocale dove spostarlo (serve con «sposta») (canale) | tipo: vocale, palco |
| `dm` | no | Mandare il DM all'utente? Vuoto: come impostato per il server (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non sono riuscito a creare il ruolo mute: controlla i miei permessi e che il server non abbia già 250 ruoli.
- Un mute a tempo dura al massimo un anno. Per un mute senza fine lascia la durata vuota.
- Non sono riuscito ad assegnare il ruolo mute: controlla i miei permessi e la posizione del mio ruolo.
- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.
- Il mute c'è, ma non sono riuscito a scollegare o spostare il membro dal vocale.
- Non riesco a verificare i tuoi permessi in questo server.
- Con «sposta» devi scegliere il vocale di arrivo.
- Per scollegare o spostare serve il permesso «Spostare i membri», a te e al bot.

### /mod-sanzioni unmute

**Rimuove il ruolo mute da un membro.**

Toglie il ruolo del mute; se era un hardmute, ridà i ruoli tolti.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni unmute member:@utente`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da cui rimuovere il mute (membro) |  |
| `reason` | no | Motivo (testo) | da 3 a 512 caratteri |

**Quando dice di no, o avvisa:**

- Nessun ruolo mute configurato su questo server.
- … non ha il ruolo mute.
- Non sono riuscito a sistemare i ruoli: controlla i miei permessi e la posizione del mio ruolo.
- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.
- Non riesco a verificare i tuoi permessi in questo server.

## Isolare una persona

Servono quando vuoi fermare qualcuno **prima** di decidere, senza farlo uscire.

### /mod-sanzioni quarantena

**Toglie i ruoli a un membro e gli dà il ruolo di quarantena (anche a tempo).**

Mette da parte i ruoli della persona e le dà solo quello di quarantena: resta nel server ma non può fare niente. A tempo o senza fine. Se qualche ruolo è più in alto di quello del bot, non può toglierlo e lo scrive nella risposta. Il ruolo di quarantena lo crea il bot da solo la prima volta.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-sanzioni quarantena member:@Luca durata:1d reason:account forse rubato`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da mettere in quarantena (membro) |  |
| `reason` | no | Motivo della quarantena (testo) | da 3 a 512 caratteri |
| `durata` | no | Per quanto tempo (es. 2h, 3d). Vuoto: finché non lo liberi (max 1 anno) (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Mi manca il permesso «Gestire i ruoli».
- Non sono riuscito a mettere in quarantena: controlla i miei permessi e il mio ruolo. Non è cambiato niente.
- La durata va da 1 minuto a 1 anno.
- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.
- Non riesco a verificare i tuoi permessi in questo server.

### /mod-sanzioni libera

**Toglie la quarantena a un membro e gli ridà i ruoli di prima.**

Fine della quarantena: toglie il ruolo e rimette quelli di prima.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni libera member:@utente`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da liberare (membro) |  |
| `reason` | no | Motivo (testo) | da 3 a 512 caratteri |

**Quando dice di no, o avvisa:**

- … non è in quarantena a mano.
- Non sono riuscito a sistemare i ruoli: controlla i miei permessi e la posizione del mio ruolo.
- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.
- Non riesco a verificare i tuoi permessi in questo server.

### /mod-sanzioni shadowban dai

**Toglie ai membri ogni canale tranne due dedicati (anche a tempo).**

La persona non vede più nessun canale tranne due dedicati, uno di testo e uno vocale: crede di essere nel server, ma parla con nessuno. A tempo o senza fine. Prima vanno scelti i due canali.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-sanzioni shadowban dai member:@Luca durata:7d reason:troll`
- **Scorciatoia:** `/shadowban`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da mettere in shadowban (membro) |  |
| `reason` | no | Motivo dello shadowban (testo) | da 3 a 512 caratteri |
| `durata` | no | Per quanto tempo (es. 2h, 3d). Vuoto: finché non lo togli (max 1 anno) (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Mi mancano i permessi «Gestire i ruoli» e «Gestire i canali».
- … è già in shadowban.
- Non sono riuscito a mettere in shadowban: controlla i miei permessi e il mio ruolo. Non è cambiato niente.
- La durata va da 1 minuto a 1 anno.
- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.
- Non riesco a verificare i tuoi permessi in questo server.

### /mod-sanzioni shadowban togli

**Toglie lo shadowban e ridà i ruoli di prima.**

Le ridà i ruoli e i canali di prima.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-sanzioni shadowban togli member:@utente`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da liberare (membro) |  |
| `reason` | no | Motivo (testo) | da 3 a 512 caratteri |

**Quando dice di no, o avvisa:**

- … non è in shadowban.
- Non sono riuscito a sistemare i ruoli: controlla i miei permessi e la posizione del mio ruolo.
- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.
- Non riesco a verificare i tuoi permessi in questo server.

### /mod-sanzioni shadowban canali

**Sceglie o crea i due canali dedicati dello shadowban.**

Sceglie i due canali dedicati, o li crea se non indichi niente. Se il canale scelto oggi è visibile a tutti, il bot avvisa e chiede conferma: da quel momento `@everyone` non lo vedrà più.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-sanzioni shadowban canali testo:#sala-vuota`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | no | Il canale di testo dedicato. Vuoto: quello già scelto, o ne creo uno (canale) | tipo: testo, annunci |
| `vocale` | no | Il canale vocale dedicato. Vuoto: quello già scelto, o ne creo uno (canale) | tipo: vocale, palco |

**Quando dice di no, o avvisa:**

- Mi mancano i permessi «Gestire i ruoli» e «Gestire i canali».
- Non sono riuscito a preparare il ruolo e i canali dello shadowban: controlla i miei permessi.
- Non puoi scegliere questo canale: ti serve «Gestisci canali» su ciascun canale che scegli.

## Soprannomi

### /mod-sanzioni nick

**Cambia o azzera il soprannome di un membro.**

Cambia il soprannome di un membro; senza `nuovo` lo riporta al nome vero. Utile per nomi offensivi o illeggibili. Non funziona su chi ha un ruolo più alto del bot, né sul proprietario del server.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-sanzioni nick membro:@Luca nuovo:Luca`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Il membro (membro) |  |
| `nuovo` | no | Il nuovo soprannome (da 1 a 32 caratteri). Vuoto: torna al nome normale (testo) | da 1 a 32 caratteri |

**Quando dice di no, o avvisa:**

- Ti serve il permesso «Gestire i soprannomi».
- Al bot serve il permesso «Gestire i soprannomi».
- Discord non ha accettato il cambio di soprannome.
- Non riesco a verificare i tuoi permessi in questo server.

## Opzioni delle sanzioni

Le impostazioni valgono per tutto il server. Si guardano una volta, all'inizio.

### /mod-sanzioni opzioni imposta

**Messaggi al ban, timeout, casi esterni, avvisi. Vuoto: mostra le opzioni.**

Il pannello generale. Senza opzioni mostra come è impostato adesso. Qui decidi quanti giorni di messaggi cancella un ban, la durata del timeout quando non la scrivi, se il motivo è obbligatorio, se nel messaggio privato compare «Staff» al posto del tuo nome, se chiedere conferma prima di punire, se creare un caso anche per ban e timeout fatti dal menu di Discord, e quando avvisare lo staff.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-sanzioni opzioni imposta motivo_obbligatorio:True conferma:True`
- **Esempio:** `/mod-sanzioni opzioni imposta durata_timeout:1h avviso_warn:3`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `giorni_ban` | no | Giorni di messaggi cancellati quando il ban non li dice (0-7) (numero intero) | da 0 a 7 |
| `durata_timeout` | no | Durata del timeout quando non la scrivi, es. 10m, 1h; «no» per toglierla (testo) | da 1 a 20 caratteri |
| `casi_esterni` | no | Crea un caso anche per ban, kick e timeout fatti dal menu di Discord o da altri bot (sì o no) |  |
| `avviso_warn` | no | Avvisa lo staff quando chi riceve un warn ne ha già questi (0 = spento) (numero intero) | da 0 a 200 |
| `avviso_rientro` | no | Avvisa lo staff quando rientra nel server chi ha dei casi (sì o no) |  |
| `scadenza_automod` | no | Dopo quanti giorni i casi dell'AutoMod non contano più (0 = mai) (numero intero) | da 0 a 200 |
| `motivo_obbligatorio` | no | Il motivo delle sanzioni è obbligatorio (sì) o si può omettere (no) (sì o no) |  |
| `anonimo` | no | Nei messaggi privati delle sanzioni scrivi «Staff di <server>» invece del nome del moderatore (sì o no) |  |
| `utente_vede_casi` | no | Ogni utente vede i propri casi con /utility mie-sanzioni (sì o no) |  |
| `conferma` | no | Prima di sanzionare chiede «Conferma» o «Annulla» (solo a chi comanda) (sì o no) |  |
| `risposte` | no | Come risponde il bot dopo una sanzione: normale, compatta o cancellata dopo qualche secondo (testo) | scegli tra: Normale, Compatta (una riga), Cancella dopo qualche secondo |
| `risposte_secondi` | no | Se cancellata dopo: dopo quanti secondi (5-300) (numero intero) | da 5 a 300 |

**Quando dice di no, o avvisa:**

- La durata del timeout va da 1 minuto a 28 giorni.
- Le opzioni le cambia chi ha «Gestire il server».

### /mod-sanzioni opzioni dm

**Sceglie se l'utente riceve un DM per un tipo di azione.**

Per ogni tipo di sanzione decide se la persona riceve il messaggio privato. Con `testo:True` si apre una finestra per scrivere il testo; lasciarla vuota rimette quello di base.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-sanzioni opzioni dm azione:Ban attivo:True testo:True`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Il tipo di azione (testo) | scegli tra: Warn, Kick, Ban, Tempban, Softban, Timeout, Mute con ruolo |
| `attivo` | sì | Mandare il DM? (sì o no) |  |
| `testo` | no | Sì: apre una finestra per scrivere il testo del DM di questa azione (vuoto: messaggio di base) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Le opzioni le cambia chi ha «Gestire il server».

### /mod-sanzioni opzioni avvisi

**Scrive l'avviso delle sanzioni in un canale invece che nel messaggio privato.**

Manda gli avvisi in un canale invece che in privato: comodo se tanti hanno i messaggi privati chiusi. Senza canale si torna al privato. Il bot deve poter scrivere e mettere embed lì.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-sanzioni opzioni avvisi canale:#avvisi-sanzioni`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Il canale degli avvisi (vuoto: si torna al messaggio privato) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Nel canale … mi servono i permessi di vedere, scrivere e mettere embed.
- Le opzioni le cambia chi ha «Gestire il server».

### /mod-sanzioni opzioni azioni

**Dà a un ruolo il permesso di una sola azione di moderazione (o lo toglie).**

Dà a un ruolo **una sola** azione, per esempio solo il timeout ai moderatori in prova. Senza opzioni mostra chi ha già cosa. Restano sempre i controlli di gerarchia. Con `togli:True` e senza azione gliele toglie tutte.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-sanzioni opzioni azioni ruolo:@Mod in prova azione:timeout`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | no | Il ruolo. Vuoto: mostra chi ha già permessi (ruolo) |  |
| `azione` | no | L'azione. Vuoto con «togli»: le toglie tutte a quel ruolo (testo) | scegli tra: warn, timeout, mute, quarantena, shadowban, kick, ban, tempban, softban, unban, verifica |
| `togli` | no | Sì: toglie il permesso invece di darlo (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nessun ruolo ha permessi per singola azione.
- Permessi tolti: ….
- Scegli quale azione dare a questo ruolo.
- Le opzioni le cambia chi ha «Gestire il server».

### /mod-sanzioni opzioni muto

**Sceglie o crea il ruolo del mute e rimette il blocco su tutti i canali.**

Sceglie il ruolo del mute o ne crea uno. Con `aggiorna:True` rimette il blocco su tutti i canali: da fare quando ne hai creati di nuovi. Alla fine dice quanti canali ha sistemato e quanti no.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-sanzioni opzioni muto aggiorna:True`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | no | Un ruolo che c'è già, da usare per il mute (ruolo) |  |
| `nome_nuovo` | no | Oppure crea un ruolo nuovo con questo nome (testo) | da 1 a 100 caratteri |
| `aggiorna` | no | Rimette il blocco del mute sui canali che non l'hanno (fino a 500) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Scegli un ruolo che c'è già oppure un nome per crearne uno nuovo, non tutti e due.
- Mi manca il permesso «Gestire i ruoli».
- Mi manca il permesso «Gestire i canali».
- Nessun ruolo mute scelto. Il primo mute ne crea uno, oppure indicane uno qui.
- Non sono riuscito a creare il ruolo: controlla i miei permessi e il numero di ruoli.
- Le opzioni le cambia chi ha «Gestire il server».

### /mod-sanzioni opzioni memoria

**Accende lo storico dei nomi e il soprannome e il mute vocale ridati a chi rientra.**

Tre registri, **spenti di base** perché sono dati personali: i nomi usati negli ultimi 90 giorni; soprannome e mute vocale ridati a chi esce e rientra entro 30 giorni; gli ultimi 100 messaggi del canale salvati insieme a una sanzione (30 giorni).

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-sanzioni opzioni memoria nomi:True persistenza:True`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nomi` | no | Tiene i nomi e i soprannomi di ogni membro per 90 giorni (si legge con /mod-casi nomi) (sì o no) |  |
| `persistenza` | no | Chi esce e rientra entro 30 giorni riprende il soprannome e il mute vocale (sì o no) |  |
| `registro_chat` | no | Con warn, timeout, kick e ban salva gli ultimi 100 messaggi del canale (30 giorni) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Le opzioni le cambia chi ha «Gestire il server».

### /mod-sanzioni opzioni aspetto

**Sceglie colore e icona di un tipo di caso nel log di moderazione.**

Cambia colore e icona con cui un tipo di caso appare nel log. È solo estetica.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-sanzioni opzioni aspetto tipo:ban colore:#C24A3A`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tipo` | sì | Il tipo di caso (testo) | scegli tra: warn, timeout, mute, kick, ban, tempban, softban, isolamento, quarantena |
| `colore` | no | Colore, per esempio #c24a3a; «nessuno» toglie la scelta (testo) | da 1 a 7 caratteri |
| `icona` | no | Emoji davanti al titolo; «nessuno» toglie la scelta (testo) | da 1 a 60 caratteri |

**Quando dice di no, o avvisa:**

- Le opzioni le cambia chi ha «Gestire il server».

<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-utility.md)

# /utility

Gli strumenti per **tutti i membri**: promemoria, schede, segnalazioni, lingua, i propri dati.

36 comandi · Categoria: [Utilità](Comandi-Utility.md) · Guida: [Utilità](Utilita.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Promemoria](#promemoria)**

- [`/utility reminder set`](#utility-reminder-set): Imposta un promemoria.
- [`/utility reminder list`](#utility-reminder-list): Mostra i tuoi promemoria in sospeso.
- [`/utility reminder cancel`](#utility-reminder-cancel): Annulla un promemoria, o tutti i tuoi.

**[Parlare con lo staff](#parlare-con-lo-staff)**

- [`/utility report`](#utility-report): Segnala un utente allo staff del server.
- [`/utility suggest`](#utility-suggest): Proponi un'idea per questo server.
- [`/utility modulo`](#utility-modulo): Compila un modulo o una candidatura di questo server.
- [`/utility mie-sanzioni`](#utility-mie-sanzioni): Le sanzioni che hai ricevuto in questo server (solo tu le vedi).
- [`/utility verifica`](#utility-verifica): Verificati in questo server (come il bottone del pannello).

**[Ruoli e nome](#ruoli-e-nome)**

- [`/utility ruolo`](#utility-ruolo): Prendi o lascia i ruoli a scelta del server.
- [`/utility identita colore`](#utility-identita-colore): Scegli il colore del tuo nome dalla tavolozza del server.
- [`/utility identita ruolo-mio`](#utility-identita-ruolo-mio): Cambia nome e colore del tuo ruolo personale (se lo staff te l'ha concesso).
- [`/utility lingua`](#utility-lingua): Mostra o cambia la tua lingua personale.

**[Schede informative](#schede-informative)**

- [`/utility scheda utente`](#utility-scheda-utente): Scheda di un membro: ID, date e ruoli.
- [`/utility scheda server`](#utility-scheda-server): Scheda del server: proprietario, data, numeri, boost.
- [`/utility scheda canale`](#utility-scheda-canale): Scheda di un canale.
- [`/utility scheda ruolo`](#utility-scheda-ruolo): Scheda di un ruolo: membri, colore, data, permessi.
- [`/utility scheda ruoli`](#utility-scheda-ruoli): Tutti i ruoli con ID, membri e colore.
- [`/utility scheda membri`](#utility-scheda-membri): I membri che hanno un ruolo, o tutti in un file.
- [`/utility scheda permessi`](#utility-scheda-permessi): Permessi di un membro o del bot in un canale.
- [`/utility scheda emoji`](#utility-scheda-emoji): Scheda di un'emoji: ID, data, animata, immagine.
- [`/utility scheda invito`](#utility-scheda-invito): Scheda di un invito: server, canale, membri, scadenza.
- [`/utility scheda anzianita`](#utility-scheda-anzianita): Account più vecchi o nuovi, primi o ultimi entrati.
- [`/utility serverstats`](#utility-serverstats): Statistiche del server: crescita, attività dei canali e dei membri.

**[Messaggi cancellati](#messaggi-cancellati)**

- [`/utility snipe messaggio`](#utility-snipe-messaggio): Mostra l'ultimo messaggio cancellato in questo canale.
- [`/utility snipe modifica`](#utility-snipe-modifica): Mostra l'ultimo messaggio modificato in questo canale.
- [`/utility snipe reazione`](#utility-snipe-reazione): Mostra l'ultima reazione rimossa in questo canale.

**[Piccoli strumenti](#piccoli-strumenti)**

- [`/utility strumenti avatar`](#utility-strumenti-avatar): L'avatar di un membro in grande, del server o globale.
- [`/utility strumenti cronometro`](#utility-strumenti-cronometro): Un cronometro con i bottoni Giro e Ferma.
- [`/utility strumenti caratteri`](#utility-strumenti-caratteri): Nome, codice e categoria Unicode dei caratteri di un testo.

**[I tuoi dati](#i-tuoi-dati)**

- [`/utility privacy esporta`](#utility-privacy-esporta): Ricevi una copia dei dati che il bot conserva su di te.
- [`/utility privacy cancella`](#utility-privacy-cancella): Chiedi la cancellazione dei tuoi dati personali.
- [`/utility privacy statistiche`](#utility-privacy-statistiche): Mostra il tuo nome nelle classifiche delle statistiche, o resta anonimo.

**[Sul bot](#sul-bot)**

- [`/utility info`](#utility-info): Informazioni sul bot: versione, invito e supporto.
- [`/utility novita`](#utility-novita): Le ultime novità del bot.
- [`/utility ping`](#utility-ping): Controlla se iYokai Main è online e la sua latenza.
- [`/utility richiedi-comando`](#utility-richiedi-comando): Proponi un nuovo comando per il bot.

## Promemoria

### /utility reminder set

**Imposta un promemoria.**

«Ricordami tra…». Arriva in privato o nel canale, e può ripetersi. Nel canale, anche gli altri possono iscriversi con un bottone.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility reminder set duration:2h message:togliere la torta dal forno`
- **Esempio:** `/utility reminder set duration:1d message:compiti ripeti:1d`
- **Modulo da accendere:** Reminders (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `duration` | sì | Tra quanto tempo, es. 30m, 2h, 7d (testo) | da 2 a 10 caratteri |
| `message` | sì | Il testo del promemoria (testo) | da 1 a 1800 caratteri |
| `ripeti` | no | Ripeti ogni..., es. 1d o 1w (minimo 30m) (testo) | da 2 a 10 caratteri |
| `nel_canale` | no | Scrivilo in questo canale invece che in privato (sì o no) |  |

**Quando dice di no, o avvisa:**

- Un promemoria si può ripetere al massimo ogni 30 minuti.
- Non puoi scrivere in questo canale: il promemoria nel canale non si può impostare qui.
- Puoi avere al massimo … promemoria in sospeso: annullane qualcuno con `/utility reminder cancel`.

### /utility reminder list

**Mostra i tuoi promemoria in sospeso.**

Quelli in attesa, con il numero.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/utility reminder list`
- **Modulo da accendere:** Reminders (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non hai promemoria in sospeso.

### /utility reminder cancel

**Annulla un promemoria, o tutti i tuoi.**

Ne annulla uno, o tutti.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility reminder cancel reminder_id:5`
- **Modulo da accendere:** Reminders (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `reminder_id` | no | ID del promemoria (mostrato da /utility reminder list) (numero intero) |  |
| `tutti` | no | Annulla tutti i tuoi promemoria (sì o no) |  |

**Quando dice di no, o avvisa:**

- Annullati … promemoria.
- Indica l'ID del promemoria oppure scegli «tutti».
- Nessun promemoria trovato con questo ID.
- Puoi annullare solo i tuoi promemoria.

## Parlare con lo staff

### /utility report

**Segnala un utente allo staff del server.**

Segnala una persona. La vede solo lo staff.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility report member:@Luca reason:insulti in privato categoria:insulti`
- **Modulo da accendere:** Moderazione — Report (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | L'utente da segnalare (membro) |  |
| `reason` | sì | Descrizione della segnalazione (da 3 a 1000 caratteri) (testo) | da 3 a 1000 caratteri |
| `categoria` | no | Di che tipo è (se non lo scegli, la propone l'AI quando è accesa) (testo) | scegli tra: spam, insulti, truffa, altro |

**Quando dice di no, o avvisa:**

- Il sistema di segnalazioni non è ancora stato configurato su questo server. Un amministratore deve usare `/admin-bot-config canale-report`.
- Il canale delle segnalazioni configurato non esiste più. Un amministratore deve riconfigurarlo con `/admin-bot-config canale-report`.
- Hai già mandato … segnalazioni negli ultimi 10 minuti: riprova più tardi.
- Non riesco a inviare la segnalazione nel canale configurato (permessi mancanti). Contatta un amministratore.
- Non riesco a inviare la segnalazione nel canale configurato (errore di Discord). Riprova tra poco o contatta un amministratore.

### /utility suggest

**Proponi un'idea per questo server.**

Una proposta per il server: viene pubblicata e gli altri votano.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility suggest text:Una serata film ogni venerdì`
- **Modulo da accendere:** Suggestions (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `text` | sì | Il tuo suggerimento (massimo 2000 caratteri) (testo) | da 1 a 2000 caratteri |

**Quando dice di no, o avvisa:**

- Il canale dei suggerimenti non è ancora stato configurato (un amministratore deve usare `/admin-bot-config canale-suggerimenti`).
- Il canale dei suggerimenti configurato non è più raggiungibile.
- In questo server i suggerimenti si scrivono solo in ….
- … Il suggerimento non è stato inviato.

### /utility modulo

**Compila un modulo o una candidatura di questo server.**

Compila una candidatura o un altro modulo del server.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility modulo nome:staff`
- **Modulo da accendere:** Moduli e candidature (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il modulo da compilare (testo) | da 1 a 32 caratteri |

**Quando dice di no, o avvisa:**

- Non c'è nessun modulo con questo nome.

### /utility mie-sanzioni

**Le sanzioni che hai ricevuto in questo server (solo tu le vedi).**

Le sanzioni che hai ricevuto. Le vedi solo tu, se il server lo permette.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/utility mie-sanzioni`

**Quando dice di no, o avvisa:**

- Non hai sanzioni in questo server.
- Questo server non mostra le sanzioni ai membri.

### /utility verifica

**Verificati in questo server (come il bottone del pannello).**

Per entrare nel server, se non trovi il messaggio con il bottone.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/utility verifica`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- La verifica funziona solo dentro un server.
- Verify non è attivo su questo server.
- La verifica non è disponibile in questo momento. Riprova tra poco.
- Sei già verificato.
- La verifica dalla pagina web non è disponibile: il pannello web del bot è spento. Avvisa lo staff del server.

## Ruoli e nome

### /utility ruolo

**Prendi o lascia i ruoli a scelta del server.**

Prendi o lasci i ruoli che lo staff ha messo a scelta. Senza nome si apre un menu.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility ruolo ruolo:@Notifiche`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | no | Un ruolo da prendere o lasciare (vuoto = menu con tutti) (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Questo server non ha ruoli a scelta.
- Segna i ruoli che vuoi avere; togli il segno per lasciarli.
- Questo ruolo non è a scelta: sceglilo dall'elenco.
- Nessun cambio.
- Discord ha rifiutato il cambio: avvisa lo staff (`/admin-ruoli diagnosi`).

### /utility identita colore

**Scegli il colore del tuo nome dalla tavolozza del server.**

Il colore del tuo nome, dalla tavolozza del server.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility identita colore colore:Rosso`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `colore` | no | Un colore della tavolozza (testo) | da 0 a 30 caratteri |
| `togli` | no | Togli il tuo colore (sì o no) |  |

**Quando dice di no, o avvisa:**

- Il server non ha ancora una tavolozza di colori.
- Scegli un colore dall'elenco dei suggerimenti.
- Funzione non disponibile adesso.

### /utility identita ruolo-mio

**Cambia nome e colore del tuo ruolo personale (se lo staff te l'ha concesso).**

Se lo staff te ne ha dato uno, cambi nome e colore del tuo ruolo personale.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility identita ruolo-mio nome:Volpe Rossa colore:#C24A3A`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | no | Il nome del ruolo (massimo 100 caratteri) (testo) | da 0 a 100 caratteri |
| `colore` | no | Il colore, per esempio #C24A3A (testo) | da 0 a 7 caratteri |
| `elimina` | no | Cancella il tuo ruolo (sì o no) |  |

**Quando dice di no, o avvisa:**

- Lo staff non ti ha concesso un ruolo personale.
- Il tuo ruolo personale è stato cancellato.
- Il nome non è valido: niente menzioni o caratteri invisibili.
- Il colore non è valido: scrivilo come #C24A3A.
- Per creare il ruolo serve un nome.
- Puoi cambiare il ruolo di nuovo tra … secondi.
- Non ho il permesso di gestire quel ruolo.
- Discord ha dato un errore: riprova tra poco.
- Non posso modificare quel ruolo: sta sopra il mio.

### /utility lingua

**Mostra o cambia la tua lingua personale.**

La lingua delle risposte che vedi solo tu, e il tuo fuso orario.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility lingua lingua:Italiano fuso:Europe/Rome`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `lingua` | no | Lingua per le risposte che vedi solo tu; vuoto = mostra quella attuale (testo) | scegli tra: Italiano, English, Deutsch, Español, Français, 日本語, 한국어, Русский, Українська, 简体中文, Lingua del server / Server language |
| `fuso` | no | Il tuo fuso orario (scrivi per cercare, es. Europe/Rome); «nessuno» lo toglie (testo) | da 1 a 60 caratteri |

## Schede informative

### /utility scheda utente

**Scheda di un membro: ID, date e ruoli.**

Date, ruoli e ID di una persona.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility scheda utente membro:@Luca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | no | Di chi (vuoto = tu) (membro) |  |

### /utility scheda server

**Scheda del server: proprietario, data, numeri, boost.**

Proprietario, data, numeri, boost.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/utility scheda server`

### /utility scheda canale

**Scheda di un canale.**

Tutto su un canale.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/utility scheda canale`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Quale canale (vuoto = questo) (canale) | tipo: palco, vocale, testo, annunci, categoria, forum, thread |

### /utility scheda ruolo

**Scheda di un ruolo: membri, colore, data, permessi.**

Quanti lo hanno, colore, permessi.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility scheda ruolo ruolo:@Moderatore`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | sì | Quale ruolo (ruolo) |  |

### /utility scheda ruoli

**Tutti i ruoli con ID, membri e colore.**

Tutti i ruoli del server.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/utility scheda ruoli`

### /utility scheda membri

**I membri che hanno un ruolo, o tutti in un file.**

Chi ha un certo ruolo. Il file completo vuole «Gestire il server».

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility scheda membri ruolo:@Moderatore`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | no | Quale ruolo (vuoto: tutti, solo con il file) (ruolo) |  |
| `file` | no | Mandalo come file CSV (serve «Gestisci server») (sì o no) |  |

**Quando dice di no, o avvisa:**

- Il file con tutti i membri lo può chiedere solo chi ha il permesso «Gestisci server».
- Scegli un ruolo, oppure metti `file` su sì per tutti i membri.

### /utility scheda permessi

**Permessi di un membro o del bot in un canale.**

Cosa può fare una persona, o il bot, in un canale: utile per capire perché qualcosa non funziona.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility scheda permessi membro:@Luca canale:#generale`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | no | Di chi (vuoto = il bot) (membro) |  |
| `canale` | no | Dove (vuoto = questo canale) (canale) | tipo: palco, vocale, testo, annunci, categoria, forum, thread |

### /utility scheda emoji

**Scheda di un'emoji: ID, data, animata, immagine.**

ID, data e immagine in grande di un'emoji.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility scheda emoji emoji:🦊`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `emoji` | sì | L'emoji (anche personalizzata) o il suo ID (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Scrivi un'emoji, per esempio 😀 o <:nome:123456789012345678>, oppure il suo ID.

### /utility scheda invito

**Scheda di un invito: server, canale, membri, scadenza.**

A quale server porta un invito e quando scade.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility scheda invito codice:abc123`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | sì | Il codice o il link dell'invito (testo) | da 2 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Questo non sembra un codice d'invito.
- Invito non trovato o scaduto.
- Discord non risponde: riprova tra poco.

### /utility scheda anzianita

**Account più vecchi o nuovi, primi o ultimi entrati.**

Gli account più vecchi o più nuovi, chi è entrato per primo o per ultimo.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility scheda anzianita tipo:Entrati per primi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tipo` | sì | Quale classifica (testo) | scegli tra: Account più vecchi, Account più nuovi, Entrati per primi, Entrati per ultimi |

### /utility serverstats

**Statistiche del server: crescita, attività dei canali e dei membri.**

Grafici del server: crescita, canali e persone più attivi, ore di punta. Anche in file.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility serverstats vista:Canali più attivi days:30`
- **Modulo da accendere:** Server Stats (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `days` | no | Quanti giorni indietro (default 14, massimo 90) (numero intero) | da 1 a 90 |
| `vista` | no | Cosa mostrare (default: crescita) (testo) | scegli tra: Crescita netta dei membri, Ingressi per giorno, Uscite per giorno, Canali più attivi, Membri più attivi, Attività per ora del giorno, Attività per giorno della settimana, Attività di un membro, Panoramica del server, Messaggi per giorno, Minuti in vocale per giorno, Attività di un canale, Numero di membri nel tempo, Ingressi e uscite insieme, Chi resta dopo l'ingresso, Da dove arrivano i nuovi membri, Inviti e invitanti migliori, Membri online nel tempo, A cosa giocano i membri |
| `metrica` | no | Messaggi o minuti in vocale (per le viste di attività) (testo) | scegli tra: Messaggi, Minuti in vocale, Comandi usati |
| `ruolo` | no | Limita la classifica ai membri con questo ruolo, o conta chi lo ha (ruolo) |  |
| `utente` | no | Il membro, per la vista «Attività di un membro» (vuoto: tu) (membro) |  |
| `canale` | no | Il canale, per la vista «Attività di un canale» (canale) | tipo: palco, vocale, testo, annunci, categoria, forum, thread |
| `formato` | no | Grafico (predefinito) o file CSV con i numeri (testo) | scegli tra: Grafico, File CSV |

**Quando dice di no, o avvisa:**

- Questa vista non ha numeri da esportare.
- Gli admin hanno limitato le statistiche ad alcuni ruoli: il tuo non è tra questi.

## Messaggi cancellati

Il bot ricorda gli ultimi messaggi per **5 minuti**, poi li dimentica. Lo staff può spegnere la funzione.

### /utility snipe messaggio

**Mostra l'ultimo messaggio cancellato in questo canale.**

L'ultimo messaggio cancellato nel canale.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/utility snipe messaggio`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | no | L'ultimo messaggio cancellato da questa persona (il tuo, o di chiunque se gestisci i messaggi) (membro) |  |

**Quando dice di no, o avvisa:**

- Puoi vedere solo i tuoi messaggi cancellati, a meno che tu possa gestire i messaggi.
- Snipe non è attivo su questo server: un amministratore lo accende con `/admin-bot setup attiva`.

### /utility snipe modifica

**Mostra l'ultimo messaggio modificato in questo canale.**

Com'era l'ultimo messaggio modificato.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/utility snipe modifica`

**Quando dice di no, o avvisa:**

- Snipe non è attivo su questo server: un amministratore lo accende con `/admin-bot setup attiva`.

### /utility snipe reazione

**Mostra l'ultima reazione rimossa in questo canale.**

L'ultima reazione tolta.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/utility snipe reazione`

**Quando dice di no, o avvisa:**

- Nessuna reazione rimossa recentemente in questo canale.

## Piccoli strumenti

### /utility strumenti avatar

**L'avatar di un membro in grande, del server o globale.**

La foto profilo in grande.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility strumenti avatar utente:@Luca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | no | Di chi (vuoto: il tuo) (membro) |  |
| `globale` | no | Mostra l'avatar globale invece di quello del server (sì o no) |  |

### /utility strumenti cronometro

**Un cronometro con i bottoni Giro e Ferma.**

Un cronometro con giri e stop.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/utility strumenti cronometro`

### /utility strumenti caratteri

**Nome, codice e categoria Unicode dei caratteri di un testo.**

Che carattere è questo? Nome e codice, utile per i nomi scritti con simboli strani.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility strumenti caratteri testo:ꜱᴀᴋᴜʀᴀ`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | sì | Il testo da guardare (massimo 100 caratteri) (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Nel testo non c'è nessun carattere da mostrare.

## I tuoi dati

### /utility privacy esporta

**Ricevi una copia dei dati che il bot conserva su di te.**

Un file con tutto ciò che il bot sa di te.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/utility privacy esporta`

### /utility privacy cancella

**Chiedi la cancellazione dei tuoi dati personali.**

Chiede di cancellare i tuoi dati.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/utility privacy cancella`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `motivo` | no | Perché lo chiedi (facoltativo) (testo) | da 1 a 300 caratteri |

**Quando dice di no, o avvisa:**

- Hai già una richiesta in attesa (numero …). Aspetta la risposta del proprietario.

### /utility privacy statistiche

**Mostra il tuo nome nelle classifiche delle statistiche, o resta anonimo.**

Compari come «utente anonimo» nelle classifiche, anche per il passato.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility privacy statistiche anonimo:True`
- **Modulo da accendere:** Server Stats (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `anonimo` | sì | Sì: compari come «utente anonimo» nelle classifiche di tutti i server (anche per il passato) (sì o no) |  |

## Sul bot

### /utility info

**Informazioni sul bot: versione, invito e supporto.**

Versione, link per invitarlo e per chiedere aiuto.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/utility info`

**Quando dice di no, o avvisa:**

- Non configurato: log e sicurezza li fa il bot principale.
- Attivo in questo server: scrive i log ed esegue AutoMod, anti-raid, anti-nuke e spam-trap.

### /utility novita

**Le ultime novità del bot.**

Le ultime cose aggiunte.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/utility novita`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pagina` | no | Quale pagina (10 voci per pagina) (numero intero) | da 1 a 50 |

**Quando dice di no, o avvisa:**

- Per ora non ci sono novità.

### /utility ping

**Controlla se iYokai Main è online e la sua latenza.**

Dice se il bot è acceso e quanto è veloce.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/utility ping`
- **Modulo da accendere:** Ping (`/admin-bot setup attiva`)

### /utility richiedi-comando

**Proponi un nuovo comando per il bot.**

Manca un comando? Lo proponi a chi sviluppa il bot.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/utility richiedi-comando`

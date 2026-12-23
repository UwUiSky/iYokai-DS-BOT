<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-automod.md)

# /admin-automod

Il controllo automatico dei messaggi: parole vietate, insulti, immagini sospette, punteggi e registro di ciò che è successo. I filtri uno per uno (spam, maiuscole, link…) sono in [`/admin-automod-filtri`](Gruppo-admin-automod-filtri.md).

29 comandi · Categoria: [AutoMod](Comandi-AutoMod.md) · Guida: [AutoMod](AutoMod.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Situazione](#situazione)**

- [`/admin-automod status`](#admin-automod-status): Mostra la configurazione attuale dei filtri AutoMod avanzati.
- [`/admin-automod log-channel`](#admin-automod-log-channel): Imposta il canale dove pubblicare il log delle azioni AutoMod avanzate.
- [`/admin-automod avviso`](#admin-automod-avviso): Avvisa chi si vede cancellare un messaggio dall'AutoMod.
- [`/admin-automod mute-duration`](#admin-automod-mute-duration): Imposta la durata del timeout usato dall'azione 'mute' dell'AutoMod.
- [`/admin-automod sync`](#admin-automod-sync): Forza una sincronizzazione manuale delle regole AutoMod.

**[Parole vietate](#parole-vietate)**

- [`/admin-automod parole add`](#admin-automod-parole-add): Aggiunge una parola vietata.
- [`/admin-automod parole remove`](#admin-automod-parole-remove): Rimuove una parola vietata.
- [`/admin-automod parole list`](#admin-automod-parole-list): Mostra le parole vietate configurate.

**[Insulti d'odio](#insulti-dodio)**

- [`/admin-automod odio stato`](#admin-automod-odio-stato): Mostra come sono impostate le parole vietate.
- [`/admin-automod odio base`](#admin-automod-odio-base): Accende o spegne la lista di base degli insulti d'odio.
- [`/admin-automod odio parola`](#admin-automod-odio-parola): Aggiunge o toglie una parola propria o una parola lecita.
- [`/admin-automod odio prova`](#admin-automod-odio-prova): Prova un testo contro le parole vietate, senza agire.
- [`/admin-automod odio blocco`](#admin-automod-odio-blocco): Blocco preventivo delle frasi d'odio.
- [`/admin-automod odio richiami`](#admin-automod-odio-richiami): Richiami per parole d'odio prima del timeout.
- [`/admin-automod odio nomi`](#admin-automod-odio-nomi): Controlla nickname e nomi visualizzati all'ingresso e al cambio.

**[Regole su misura](#regole-su-misura)**

- [`/admin-automod regole`](#admin-automod-regole): Apre il pannello delle regole AutoMod: condizioni e azioni.
- [`/admin-automod liste`](#admin-automod-liste): Apre il pannello delle liste con nome: parole e domini.
- [`/admin-automod gruppo`](#admin-automod-gruppo): Accende o spegne tutte le regole di un gruppo.
- [`/admin-automod calore`](#admin-automod-calore): Calore: le regole danno punti che calano col tempo; alla soglia scatta una sanzione.

**[Immagini e account rubati](#immagini-e-account-rubati)**

- [`/admin-automod immagini`](#admin-automod-immagini): Impostazioni del filtro per le immagini sospette.

**[Chi è escluso](#chi-è-escluso)**

- [`/admin-automod esenzioni role-add`](#admin-automod-esenzioni-role-add): Esenta un ruolo da tutti i filtri AutoMod avanzati.
- [`/admin-automod esenzioni role-remove`](#admin-automod-esenzioni-role-remove): Rimuove l'esenzione di un ruolo.
- [`/admin-automod esenzioni channel-add`](#admin-automod-esenzioni-channel-add): Esenta un canale da tutti i filtri AutoMod avanzati.
- [`/admin-automod esenzioni channel-remove`](#admin-automod-esenzioni-channel-remove): Rimuove l'esenzione di un canale.

**[Pulizia programmata](#pulizia-programmata)**

- [`/admin-automod pulizia`](#admin-automod-pulizia): Pulisce un canale ogni tanto, per tipo di messaggio.

**[Registro](#registro)**

- [`/admin-automod violazioni`](#admin-automod-violazioni): Mostra le violazioni AutoMod di un utente, a pagine.
- [`/admin-automod riepilogo`](#admin-automod-riepilogo): Riepilogo delle violazioni AutoMod del server, a pagine.
- [`/admin-automod violazione-togli`](#admin-automod-violazione-togli): Toglie una violazione dal registro AutoMod.
- [`/admin-automod azzera`](#admin-automod-azzera): Azzera un contatore delle regole AutoMod.

## Situazione

### /admin-automod status

**Mostra la configurazione attuale dei filtri AutoMod avanzati.**

Tutti i filtri con lo stato e le soglie. Il primo da aprire quando qualcosa non torna.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod status`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

### /admin-automod log-channel

**Imposta il canale dove pubblicare il log delle azioni AutoMod avanzate.**

Il canale dove il bot scrive ogni intervento. **Consigliato**: è lì che ti accorgi se un filtro esagera.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod log-channel channel:#log-automod`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | canale (canale) | tipo: testo, annunci |

### /admin-automod avviso

**Avvisa chi si vede cancellare un messaggio dall'AutoMod.**

Se la persona riceve un messaggio privato quando il suo viene cancellato, e con quale testo. `-` rimette quello di base.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod avviso attivo:True testo:Ciao {utente}, in {canale} hai infranto: {regole}`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | no | Acceso (di base) o spento (sì o no) |  |
| `testo` | no | Testo del DM (max 500): {server} {canale} {regole} {utente}; «-» = predefinito (testo) | da 1 a 500 caratteri |

### /admin-automod mute-duration

**Imposta la durata del timeout usato dall'azione 'mute' dell'AutoMod.**

Quanto dura il timeout quando un filtro ha «mute» tra le azioni.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod mute-duration seconds:600`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `seconds` | sì | Durata in secondi (max 28 giorni, limite di Discord) (numero intero) |  |

**Quando dice di no, o avvisa:**

- La durata deve essere tra 1 secondo e … secondi (28 giorni, limite di Discord).

### /admin-automod sync

**Forza una sincronizzazione manuale delle regole AutoMod.**

Riallinea le regole con l'AutoMod di Discord. Serve se qualcuno le ha toccate a mano dalle impostazioni del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod sync`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non ho i permessi per leggere/gestire le regole AutoMod di questo server (serve Manage Server).
- Discord non mi ha fatto leggere le regole AutoMod: …
- Non riesco a leggere gli inviti del server (serve Gestire server): restano le eccezioni dell'ultimo aggiornamento riuscito.
- Discord ha rifiutato la regola «…»: …

## Parole vietate

Le blocca Discord **prima** che il messaggio compaia. Discord permette al massimo 1000 parole per regola: se si supera, il bot avvisa.

### /admin-automod parole add

**Aggiunge una parola vietata.**

Aggiunge una parola. `modo` decide se vale da sola o anche dentro altre parole: attenzione, «dentro» prende anche parole innocue.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod parole add word:truffa modo:parola intera`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `word` | sì | La parola da vietare (massimo 60 caratteri) (testo) | da 1 a 60 caratteri |
| `modo` | no | Dove vale: parola intera (predefinito), dentro altre parole, a inizio o a fine parola (testo) | scegli tra: parola intera, anche dentro altre parole, a inizio parola, a fine parola |

**Quando dice di no, o avvisa:**

- Non ho i permessi per leggere/gestire le regole AutoMod di questo server (serve Manage Server).
- Discord non mi ha fatto leggere le regole AutoMod: …
- Non riesco a leggere gli inviti del server (serve Gestire server): restano le eccezioni dell'ultimo aggiornamento riuscito.
- Discord ha rifiutato la regola «…»: …

### /admin-automod parole remove

**Rimuove una parola vietata.**

La toglie.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod parole remove word:truffa`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `word` | sì | La parola da rimuovere (massimo 60 caratteri) (testo) | da 1 a 60 caratteri |

**Quando dice di no, o avvisa:**

- Non ho i permessi per leggere/gestire le regole AutoMod di questo server (serve Manage Server).
- Discord non mi ha fatto leggere le regole AutoMod: …
- Non riesco a leggere gli inviti del server (serve Gestire server): restano le eccezioni dell'ultimo aggiornamento riuscito.
- Discord ha rifiutato la regola «…»: …

### /admin-automod parole list

**Mostra le parole vietate configurate.**

Tutte le parole vietate; se sono tante arriva un file.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod parole list`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessuna parola vietata configurata.

## Insulti d'odio

Una lista di base in italiano e inglese, che riconosce anche i trucchi (cifre al posto delle lettere, spazi, accenti).

### /admin-automod odio stato

**Mostra come sono impostate le parole vietate.**

Cosa è acceso e con quali soglie.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod odio stato`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

### /admin-automod odio base

**Accende o spegne la lista di base degli insulti d'odio.**

Accende o spegne la lista di base. Per spegnerla bisogna confermare.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod odio base attiva:True`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attiva` | sì | Accesa o spenta (sì o no) |  |
| `conferma` | no | Serve per spegnerla: scrivi true (sì o no) |  |

**Quando dice di no, o avvisa:**

- … Rilancia il comando con `conferma: true`.

### /admin-automod odio parola

**Aggiunge o toglie una parola propria o una parola lecita.**

Aggiunge una parola tua, o segna come **lecita** una che viene bloccata per sbaglio.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod odio parola lista:parole lecite azione:aggiungi testo:scunthorpe`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `lista` | sì | Quale lista (testo) | scegli tra: parole proprie del server, parole lecite |
| `azione` | sì | Aggiungi o rimuovi (testo) | scegli tra: aggiungi, rimuovi |
| `testo` | sì | La parola (da 3 a 60 caratteri): vale anche con cifre, accenti e lettere separate (testo) | da 3 a 60 caratteri |

### /admin-automod odio prova

**Prova un testo contro le parole vietate, senza agire.**

Scrivi una frase e vedi se scatterebbe, e per quale parola. Non punisce nessuno.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod odio prova testo:questa è una prova`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | sì | Il testo da provare (testo) | da 1 a 400 caratteri |

### /admin-automod odio blocco

**Blocco preventivo delle frasi d'odio.**

Ferma la frase prima della pubblicazione, tramite l'AutoMod di Discord, con un tuo messaggio per chi la scrive.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod odio blocco attivo:True messaggio:Qui non si scrivono insulti.`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | no | Acceso o spento (sì o no) |  |
| `messaggio` | no | Testo del blocco (max 150); «-» = predefinito (testo) | da 1 a 150 caratteri |

### /admin-automod odio richiami

**Richiami per parole d'odio prima del timeout.**

Quanti richiami, in quanti minuti, prima del timeout, e quanto dura.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod odio richiami richiami:3 minuti:60 timeout:60`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `richiami` | no | Quanti (3) (numero intero) | da 1 a 20 |
| `minuti` | no | In quanti minuti (60) (numero intero) | da 1 a 1440 |
| `timeout` | no | Minuti di timeout (60) (numero intero) | da 1 a 40320 |

### /admin-automod odio nomi

**Controlla nickname e nomi visualizzati all'ingresso e al cambio.**

Controlla anche i nomi di chi entra o li cambia. In più può togliere i simboli messi per stare in cima all'elenco e le lettere decorative. Con `applica_ora:True` pulisce chi è già dentro, fino a 1000 per volta.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod odio nomi attiva:True dehoist:True`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attiva` | sì | Controllo delle parole vietate nei nomi: acceso o spento (sì o no) |  |
| `dehoist` | no | Toglie i simboli all'inizio dei nomi (spento di base) (sì o no) |  |
| `simboli` | no | Ripulisce lettere decorative, testo impilato e caratteri invisibili (spento di base) (sì o no) |  |
| `applica_ora` | no | Ripulisce ora anche i membri già nel server (al massimo 1.000 per volta) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Un giro di pulizia dei nomi è già in corso. Aspetta che finisca.

## Regole su misura

### /admin-automod regole

**Apre il pannello delle regole AutoMod: condizioni e azioni.**

Apre il pannello per scrivere regole tue: **se** succede questo (parola, link, ruolo, età dell'account, orario…) **allora** fai quello. Per i casi che i filtri pronti non coprono.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod regole`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `regola` | no | Una regola da aprire subito (vuoto: l'elenco) (testo) | da 1 a 40 caratteri |

**Quando dice di no, o avvisa:**

- Nessuna regola con questo nome.

### /admin-automod liste

**Apre il pannello delle liste con nome: parole e domini.**

Liste di parole o domini con un nome, da riusare in più regole.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod liste`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `lista` | no | Una lista da aprire subito (vuoto: l'elenco) (testo) | da 1 a 32 caratteri |

### /admin-automod gruppo

**Accende o spegne tutte le regole di un gruppo.**

Accende o spegne in un colpo tutte le regole di un gruppo, per esempio solo durante un evento.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod gruppo nome:evento attivo:True`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il nome del gruppo (testo) | da 1 a 32 caratteri |
| `attivo` | sì | Sì: accese, no: spente (sì o no) |  |

### /admin-automod calore

**Calore: le regole danno punti che calano col tempo; alla soglia scatta una sanzione.**

Ogni infrazione dà punti che calano col tempo; alla soglia scatta il timeout. Punisce chi insiste, non chi sbaglia una volta. In un canale fermo da un po' i punti possono pesare di più.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod calore attivo:True soglia:100 calo:10 timeout_minuti:30`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | no | Acceso o spento (sì o no) |  |
| `soglia` | no | Punti a cui scatta la sanzione (1-1000) (numero intero) | da 1 a 1000 |
| `calo` | no | Punti persi ogni minuto (0-100) (numero intero) | da 0 a 100 |
| `fermo_minuti` | no | Canale fermo da questi minuti: i punti pesano di più (0: mai) (numero intero) | da 0 a 1440 |
| `fermo_peso` | no | Di quante volte pesano (1-10) (numero intero) | da 1 a 10 |
| `timeout_minuti` | no | Minuti di timeout alla soglia (0: nessuno) (numero intero) | da 0 a 40320 |
| `avviso` | no | Dai anche un avviso (warn) (sì o no) |  |

## Immagini e account rubati

### /admin-automod immagini

**Impostazioni del filtro per le immagini sospette.**

Riconosce le immagini delle truffe più diffuse e decide se cancellare, avvisare o mettere in timeout. `account_rubato` ferma chi manda all'improvviso lo stesso messaggio in tanti canali: di solito è un account preso da un ladro.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod immagini filtro:True azione:cancella canale_log:#log-automod`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `filtro` | no | Accende o spegne il filtro (sì o no) |  |
| `azione` | no | Cosa fare di un'immagine sospetta (testo) | scegli tra: cancella, avvisa, timeout |
| `timeout_minuti` | no | Minuti di timeout (se l'azione è timeout) (numero intero) | da 1 a 40320 |
| `canale_log` | no | Canale dove scrivere i casi (canale) | tipo: testo, annunci |
| `account_rubato` | no | Difesa dagli account rubati (acceso di base): limita e avvisa lo staff (sì o no) |  |
| `rubato_minuti_uguali` | no | Account rubato: minuti di timeout per lo stesso messaggio in più canali (di base 60) (numero intero) | da 1 a 40320 |
| `rubato_minuti_malevole` | no | Account rubato: minuti di timeout per le immagini malevole (di base 1440) (numero intero) | da 1 a 40320 |

**Quando dice di no, o avvisa:**

- Valore non valido: …
- Impostazioni del filtro immagini aggiornate.

## Chi è escluso

Valgono per i filtri avanzati. Lo staff conviene sempre escluderlo.

### /admin-automod esenzioni role-add

**Esenta un ruolo da tutti i filtri AutoMod avanzati.**

Chi ha questo ruolo non viene controllato.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod esenzioni role-add role:@Staff`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `role` | sì | ruolo (ruolo) |  |

### /admin-automod esenzioni role-remove

**Rimuove l'esenzione di un ruolo.**

Il ruolo torna sotto controllo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod esenzioni role-remove role:@ruolo`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `role` | sì | ruolo (ruolo) |  |

### /admin-automod esenzioni channel-add

**Esenta un canale da tutti i filtri AutoMod avanzati.**

In questo canale i filtri non agiscono, per esempio nel canale dello staff.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod esenzioni channel-add channel:#staff`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | canale (canale) | tipo: testo, annunci |

### /admin-automod esenzioni channel-remove

**Rimuove l'esenzione di un canale.**

Il canale torna sotto controllo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod esenzioni channel-remove channel:#canale`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | canale (canale) | tipo: testo, annunci |

## Pulizia programmata

### /admin-automod pulizia

**Pulisce un canale ogni tanto, per tipo di messaggio.**

Svuota un canale ogni tot tempo: tutto, o solo bot, link, inviti o allegati. I messaggi fissati restano, se non dici il contrario. Il primo giro parte dopo un intero intervallo, non subito.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod pulizia canale:#comandi-bot ogni:6h tipo:bot`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Il canale da pulire (canale) | tipo: testo, annunci |
| `ogni` | no | Ogni quanto, da 1h a 30d (per esempio 6h, 2d, 1h30m) (testo) | da 2 a 10 caratteri |
| `tipo` | no | Quali messaggi cancellare (testo) | scegli tra: persone, bot, link, inviti, allegati, tutti |
| `fissati` | no | Cancella anche i messaggi fissati (di base restano) (sì o no) |  |
| `attiva` | no | Accesa o spenta (sì o no) |  |
| `rimuovi` | no | Toglie la pulizia di questo canale (sì o no) |  |

**Quando dice di no, o avvisa:**

- Serve un intervallo da 1h a 30d (per esempio 6h, 2d, 1h30m) per una pulizia nuova.
- Il server ha già … canali con la pulizia: togline uno prima.

## Registro

### /admin-automod violazioni

**Mostra le violazioni AutoMod di un utente, a pagine.**

Tutte le infrazioni di una persona, con il numero di ognuna.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod violazioni utente:@Luca`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | L'utente (membro) |  |
| `pagina` | no | Numero di pagina (10 violazioni per pagina) (numero intero) | da 1 a 1000 |

**Quando dice di no, o avvisa:**

- Nessuna violazione registrata.
- Non c'è la pagina ….

### /admin-automod riepilogo

**Riepilogo delle violazioni AutoMod del server, a pagine.**

La situazione del server: quante violazioni per tipo, o le più recenti.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod riepilogo vista:violazioni giorni:7`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `vista` | sì | Per tipo di violazione, oppure le più recenti (testo) | scegli tra: violazioni, ultime |
| `giorni` | no | Quanti giorni guardare (solo per tipo) (numero intero) | da 1 a 365 |
| `pagina` | no | Numero di pagina (10 righe) (numero intero) | da 1 a 1000 |

**Quando dice di no, o avvisa:**

- Non c'è niente da mostrare.

### /admin-automod violazione-togli

**Toglie una violazione dal registro AutoMod.**

Toglie una voce sbagliata dal registro. Non cambia la scala delle punizioni: quella si azzera con `/admin-sicurezza escalation reset`.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod violazione-togli numero:57`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero della violazione (quello dopo # in /admin-automod violazioni) (numero intero) | da 1 a 2147483647 |

### /admin-automod azzera

**Azzera un contatore delle regole AutoMod.**

Fa ripartire da zero un contatore delle regole, per tutti o per una persona. Il registro resta.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod azzera contatore:spam utente:@Luca`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `contatore` | sì | Il nome del contatore (testo) | da 1 a 32 caratteri |
| `giorni` | no | Solo le violazioni degli ultimi giorni (vuoto: tutte) (numero intero) | da 1 a 365 |
| `utente` | no | Solo le violazioni di questa persona (membro) |  |

**Quando dice di no, o avvisa:**

- Nessuna violazione nel contatore «…».

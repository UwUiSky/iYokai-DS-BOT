<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

# Comandi: AutoMod

46 comandi. Come si configura e si usa: [AutoMod](AutoMod.md). Come leggere le schede: [Come si leggono i comandi](Come-si-leggono-i-comandi.md).

| Comando | Cosa fa |
|---|---|
| [`/admin-automod avviso`](#admin-automod-avviso) | Avvisa chi si vede cancellare un messaggio dall'AutoMod. |
| [`/admin-automod azzera`](#admin-automod-azzera) | Azzera un contatore delle regole AutoMod. |
| [`/admin-automod calore`](#admin-automod-calore) | Calore: le regole danno punti che calano col tempo; alla soglia scatta una sanzione. |
| [`/admin-automod esenzioni channel-add`](#admin-automod-esenzioni-channel-add) | Esenta un canale da tutti i filtri AutoMod avanzati. |
| [`/admin-automod esenzioni channel-remove`](#admin-automod-esenzioni-channel-remove) | Rimuove l'esenzione di un canale. |
| [`/admin-automod esenzioni role-add`](#admin-automod-esenzioni-role-add) | Esenta un ruolo da tutti i filtri AutoMod avanzati. |
| [`/admin-automod esenzioni role-remove`](#admin-automod-esenzioni-role-remove) | Rimuove l'esenzione di un ruolo. |
| [`/admin-automod gruppo`](#admin-automod-gruppo) | Accende o spegne tutte le regole di un gruppo. |
| [`/admin-automod immagini`](#admin-automod-immagini) | Impostazioni del filtro per le immagini sospette. |
| [`/admin-automod liste`](#admin-automod-liste) | Apre il pannello delle liste con nome: parole e domini. |
| [`/admin-automod log-channel`](#admin-automod-log-channel) | Imposta il canale dove pubblicare il log delle azioni AutoMod avanzate. |
| [`/admin-automod mute-duration`](#admin-automod-mute-duration) | Imposta la durata del timeout usato dall'azione 'mute' dell'AutoMod. |
| [`/admin-automod odio base`](#admin-automod-odio-base) | Accende o spegne la lista di base degli insulti d'odio. |
| [`/admin-automod odio blocco`](#admin-automod-odio-blocco) | Blocco preventivo delle frasi d'odio. |
| [`/admin-automod odio nomi`](#admin-automod-odio-nomi) | Controlla nickname e nomi visualizzati all'ingresso e al cambio. |
| [`/admin-automod odio parola`](#admin-automod-odio-parola) | Aggiunge o toglie una parola propria o una parola lecita. |
| [`/admin-automod odio prova`](#admin-automod-odio-prova) | Prova un testo contro le parole vietate, senza agire. |
| [`/admin-automod odio richiami`](#admin-automod-odio-richiami) | Richiami per parole d'odio prima del timeout. |
| [`/admin-automod odio stato`](#admin-automod-odio-stato) | Mostra come sono impostate le parole vietate. |
| [`/admin-automod parole add`](#admin-automod-parole-add) | Aggiunge una parola vietata. |
| [`/admin-automod parole list`](#admin-automod-parole-list) | Mostra le parole vietate configurate. |
| [`/admin-automod parole remove`](#admin-automod-parole-remove) | Rimuove una parola vietata. |
| [`/admin-automod pulizia`](#admin-automod-pulizia) | Pulisce un canale ogni tanto, per tipo di messaggio. |
| [`/admin-automod regole`](#admin-automod-regole) | Apre il pannello delle regole AutoMod: condizioni e azioni. |
| [`/admin-automod riepilogo`](#admin-automod-riepilogo) | Riepilogo delle violazioni AutoMod del server, a pagine. |
| [`/admin-automod status`](#admin-automod-status) | Mostra la configurazione attuale dei filtri AutoMod avanzati. |
| [`/admin-automod sync`](#admin-automod-sync) | Forza una sincronizzazione manuale delle regole AutoMod. |
| [`/admin-automod violazione-togli`](#admin-automod-violazione-togli) | Toglie una violazione dal registro AutoMod. |
| [`/admin-automod violazioni`](#admin-automod-violazioni) | Mostra le violazioni AutoMod di un utente, a pagine. |
| [`/admin-automod-filtri actions-set`](#admin-automod-filtri-actions-set) | Configura quali azioni eseguire quando un filtro avanzato scatta. |
| [`/admin-automod-filtri anti-attachment`](#admin-automod-filtri-anti-attachment) | Configura l'anti-attachment-spam (troppi allegati in poco tempo). |
| [`/admin-automod-filtri anti-caps`](#admin-automod-filtri-anti-caps) | Configura l'anti-caps (troppo maiuscolo). |
| [`/admin-automod-filtri anti-link-domain`](#admin-automod-filtri-anti-link-domain) | Aggiunge o rimuove un dominio dalla whitelist/blacklist link. |
| [`/admin-automod-filtri anti-link-mode`](#admin-automod-filtri-anti-link-mode) | Imposta la modalità del filtro link. |
| [`/admin-automod-filtri anti-mention`](#admin-automod-filtri-anti-mention) | Configura l'anti-mass-mention (troppi utenti taggati in un messaggio). |
| [`/admin-automod-filtri anti-spam-emoji`](#admin-automod-filtri-anti-spam-emoji) | Configura l'anti-spam emoji (troppe emoji in un messaggio). |
| [`/admin-automod-filtri anti-spam-messages`](#admin-automod-filtri-anti-spam-messages) | Configura l'anti-spam messaggi (troppi messaggi in poco tempo). |
| [`/admin-automod-filtri anti-spam-sticker`](#admin-automod-filtri-anti-spam-sticker) | Configura l'anti-spam sticker (troppi sticker in poco tempo). |
| [`/admin-automod-filtri anti-zalgo`](#admin-automod-filtri-anti-zalgo) | Attiva o disattiva l'anti-zalgo (testo con segni diacritici anomali). |
| [`/admin-automod-filtri canale-media`](#admin-automod-filtri-canale-media) | Canale solo media, senza allegati o normale. |
| [`/admin-automod-filtri contenuto`](#admin-automod-filtri-contenuto) | Embed e inoltri controllati dai filtri; tipi di file vietati. |
| [`/admin-automod-filtri emergenza`](#admin-automod-filtri-emergenza) | Blocco dei canali per troppe menzioni e modalità panico dell'AutoMod. |
| [`/admin-automod-filtri forma-testo`](#admin-automod-filtri-forma-testo) | Limiti sulla forma del messaggio: a-capo, lunghezza, spoiler (0 = spento). |
| [`/admin-automod-filtri invites`](#admin-automod-filtri-invites) | Attiva o disattiva il blocco automatico degli inviti Discord. |
| [`/admin-automod-filtri messaggi`](#admin-automod-filtri-messaggi) | Ripetuti, troppo corti, link e menzioni contati nel tempo (0 = spento). |
| [`/admin-automod-filtri phishing`](#admin-automod-filtri-phishing) | Attiva o disattiva il blocco dei link di phishing (finti regali, finti login). |

## admin-automod

### /admin-automod avviso

Avvisa chi si vede cancellare un messaggio dall'AutoMod.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod avviso`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | no | Acceso (di base) o spento (sì o no) |  |
| `testo` | no | Testo del DM (max 500): {server} {canale} {regole} {utente}; «-» = predefinito (testo) | da 1 a 500 caratteri |

### /admin-automod azzera

Azzera un contatore delle regole AutoMod.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod azzera contatore:testo`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `contatore` | sì | Il nome del contatore (testo) | da 1 a 32 caratteri |
| `giorni` | no | Solo le violazioni degli ultimi giorni (vuoto: tutte) (numero intero) | da 1 a 365 |
| `utente` | no | Solo le violazioni di questa persona (membro) |  |

**Quando dice di no, o avvisa:**

- Nessuna violazione nel contatore «…».

### /admin-automod calore

Calore: le regole danno punti che calano col tempo; alla soglia scatta una sanzione.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod calore`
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

### /admin-automod esenzioni channel-add

Esenta un canale da tutti i filtri AutoMod avanzati.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod esenzioni channel-add channel:#canale`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | canale (canale) | tipo: testo, annunci |

### /admin-automod esenzioni channel-remove

Rimuove l'esenzione di un canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod esenzioni channel-remove channel:#canale`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | canale (canale) | tipo: testo, annunci |

### /admin-automod esenzioni role-add

Esenta un ruolo da tutti i filtri AutoMod avanzati.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod esenzioni role-add role:@ruolo`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `role` | sì | ruolo (ruolo) |  |

### /admin-automod esenzioni role-remove

Rimuove l'esenzione di un ruolo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod esenzioni role-remove role:@ruolo`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `role` | sì | ruolo (ruolo) |  |

### /admin-automod gruppo

Accende o spegne tutte le regole di un gruppo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod gruppo nome:testo attivo:True`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il nome del gruppo (testo) | da 1 a 32 caratteri |
| `attivo` | sì | Sì: accese, no: spente (sì o no) |  |

### /admin-automod immagini

Impostazioni del filtro per le immagini sospette.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod immagini`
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

### /admin-automod liste

Apre il pannello delle liste con nome: parole e domini.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod liste`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `lista` | no | Una lista da aprire subito (vuoto: l'elenco) (testo) | da 1 a 32 caratteri |

### /admin-automod log-channel

Imposta il canale dove pubblicare il log delle azioni AutoMod avanzate.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod log-channel channel:#canale`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | canale (canale) | tipo: testo, annunci |

### /admin-automod mute-duration

Imposta la durata del timeout usato dall'azione 'mute' dell'AutoMod.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod mute-duration seconds:10`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `seconds` | sì | Durata in secondi (max 28 giorni, limite di Discord) (numero intero) |  |

**Quando dice di no, o avvisa:**

- La durata deve essere tra 1 secondo e … secondi (28 giorni, limite di Discord).

### /admin-automod odio base

Accende o spegne la lista di base degli insulti d'odio.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod odio base attiva:True`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attiva` | sì | Accesa o spenta (sì o no) |  |
| `conferma` | no | Serve per spegnerla: scrivi true (sì o no) |  |

**Quando dice di no, o avvisa:**

- … Rilancia il comando con `conferma: true`.

### /admin-automod odio blocco

Blocco preventivo delle frasi d'odio.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod odio blocco`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | no | Acceso o spento (sì o no) |  |
| `messaggio` | no | Testo del blocco (max 150); «-» = predefinito (testo) | da 1 a 150 caratteri |

### /admin-automod odio nomi

Controlla nickname e nomi visualizzati all'ingresso e al cambio.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod odio nomi attiva:True`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attiva` | sì | Controllo delle parole vietate nei nomi: acceso o spento (sì o no) |  |
| `dehoist` | no | Toglie i simboli all'inizio dei nomi (spento di base) (sì o no) |  |
| `simboli` | no | Ripulisce lettere decorative, testo impilato e caratteri invisibili (spento di base) (sì o no) |  |
| `applica_ora` | no | Ripulisce ora anche i membri già nel server (al massimo 1.000 per volta) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Un giro di pulizia dei nomi è già in corso. Aspetta che finisca.

### /admin-automod odio parola

Aggiunge o toglie una parola propria o una parola lecita.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod odio parola lista:parole proprie del server azione:aggiungi testo:testo`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `lista` | sì | Quale lista (testo) | scegli tra: parole proprie del server, parole lecite |
| `azione` | sì | Aggiungi o rimuovi (testo) | scegli tra: aggiungi, rimuovi |
| `testo` | sì | La parola (da 3 a 60 caratteri): vale anche con cifre, accenti e lettere separate (testo) | da 3 a 60 caratteri |

### /admin-automod odio prova

Prova un testo contro le parole vietate, senza agire.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod odio prova testo:testo`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | sì | Il testo da provare (testo) | da 1 a 400 caratteri |

### /admin-automod odio richiami

Richiami per parole d'odio prima del timeout.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod odio richiami`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `richiami` | no | Quanti (3) (numero intero) | da 1 a 20 |
| `minuti` | no | In quanti minuti (60) (numero intero) | da 1 a 1440 |
| `timeout` | no | Minuti di timeout (60) (numero intero) | da 1 a 40320 |

### /admin-automod odio stato

Mostra come sono impostate le parole vietate.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod odio stato`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

### /admin-automod parole add

Aggiunge una parola vietata.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod parole add word:testo`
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

### /admin-automod parole list

Mostra le parole vietate configurate.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod parole list`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessuna parola vietata configurata.

### /admin-automod parole remove

Rimuove una parola vietata.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod parole remove word:testo`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `word` | sì | La parola da rimuovere (massimo 60 caratteri) (testo) | da 1 a 60 caratteri |

**Quando dice di no, o avvisa:**

- Non ho i permessi per leggere/gestire le regole AutoMod di questo server (serve Manage Server).
- Discord non mi ha fatto leggere le regole AutoMod: …
- Non riesco a leggere gli inviti del server (serve Gestire server): restano le eccezioni dell'ultimo aggiornamento riuscito.
- Discord ha rifiutato la regola «…»: …

### /admin-automod pulizia

Pulisce un canale ogni tanto, per tipo di messaggio.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod pulizia canale:#canale`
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

### /admin-automod regole

Apre il pannello delle regole AutoMod: condizioni e azioni.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod regole`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `regola` | no | Una regola da aprire subito (vuoto: l'elenco) (testo) | da 1 a 40 caratteri |

**Quando dice di no, o avvisa:**

- Nessuna regola con questo nome.

### /admin-automod riepilogo

Riepilogo delle violazioni AutoMod del server, a pagine.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod riepilogo vista:violazioni`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `vista` | sì | Per tipo di violazione, oppure le più recenti (testo) | scegli tra: violazioni, ultime |
| `giorni` | no | Quanti giorni guardare (solo per tipo) (numero intero) | da 1 a 365 |
| `pagina` | no | Numero di pagina (10 righe) (numero intero) | da 1 a 1000 |

**Quando dice di no, o avvisa:**

- Non c'è niente da mostrare.

### /admin-automod status

Mostra la configurazione attuale dei filtri AutoMod avanzati.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod status`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

### /admin-automod sync

Forza una sincronizzazione manuale delle regole AutoMod.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod sync`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non ho i permessi per leggere/gestire le regole AutoMod di questo server (serve Manage Server).
- Discord non mi ha fatto leggere le regole AutoMod: …
- Non riesco a leggere gli inviti del server (serve Gestire server): restano le eccezioni dell'ultimo aggiornamento riuscito.
- Discord ha rifiutato la regola «…»: …

### /admin-automod violazione-togli

Toglie una violazione dal registro AutoMod.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod violazione-togli numero:10`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero della violazione (quello dopo # in /admin-automod violazioni) (numero intero) | da 1 a 2147483647 |

### /admin-automod violazioni

Mostra le violazioni AutoMod di un utente, a pagine.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod violazioni utente:@utente`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | L'utente (membro) |  |
| `pagina` | no | Numero di pagina (10 violazioni per pagina) (numero intero) | da 1 a 1000 |

**Quando dice di no, o avvisa:**

- Nessuna violazione registrata.
- Non c'è la pagina ….

## admin-automod-filtri

### /admin-automod-filtri actions-set

Configura quali azioni eseguire quando un filtro avanzato scatta.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod-filtri actions-set violation:Anti-Link`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `violation` | sì | Quale filtro (testo) | scegli tra: Anti-Link, Anti-Spam Messaggi, Anti-Spam Emoji, Anti-Spam Sticker, Anti-Caps, Anti-Zalgo, Anti-Mass-Mention, Anti-Attachment-Spam, Anti-Phishing, Troppi a-capo, Messaggio troppo lungo, Troppi spoiler, Accorciatori di link, Siti pericolosi, Link pericolosi, Inviti a server per adulti, Messaggi ripetuti, Messaggio troppo corto, Troppi link nel tempo, Troppe menzioni nel tempo, Tipo di file vietato, Canale solo media, Canale senza allegati, File pericolosi, Parole vietate |
| `delete` | no | Cancella il messaggio (sì o no) |  |
| `warn` | no | Assegna un warn (sì o no) |  |
| `mute` | no | Timeout temporaneo (durata: /admin-automod mute-duration) (sì o no) |  |
| `ban` | no | Banna l'utente (sì o no) |  |
| `kick` | no | Espelle l'utente (sì o no) |  |

### /admin-automod-filtri anti-attachment

Configura l'anti-attachment-spam (troppi allegati in poco tempo).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod-filtri anti-attachment enabled:True`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | Attiva/disattiva (sì o no) |  |
| `max_attachments` | no | Numero massimo consentito (numero intero) |  |
| `seconds` | no | Finestra in secondi (da 1 a 300) (numero intero) | da 1 a 300 |

### /admin-automod-filtri anti-caps

Configura l'anti-caps (troppo maiuscolo).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod-filtri anti-caps enabled:True`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | Attiva/disattiva (sì o no) |  |
| `percent` | no | Percentuale di lettere maiuscole per far scattare il filtro (numero intero) |  |
| `min_length` | no | Lunghezza minima del messaggio (in lettere) da valutare (numero intero) |  |

### /admin-automod-filtri anti-link-domain

Aggiunge o rimuove un dominio dalla whitelist/blacklist link.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod-filtri anti-link-domain action:Aggiungi lista:Whitelist domain:testo`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `action` | sì | add o remove (testo) | scegli tra: Aggiungi, Rimuovi |
| `lista` | sì | whitelist o blacklist (testo) | scegli tra: Whitelist, Blacklist |
| `domain` | sì | Il dominio, es. esempio.com (testo) | da 1 a 253 caratteri |

**Quando dice di no, o avvisa:**

- Non riconosco un dominio in quello che hai scritto. Esempio: `esempio.com`.
- La … ha già … domini, il massimo. Rimuovi un dominio con `/admin-automod-filtri anti-link-domain` prima di aggiungerne altri.

### /admin-automod-filtri anti-link-mode

Imposta la modalità del filtro link.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod-filtri anti-link-mode mode:Disattivato`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `mode` | sì | off = spento, whitelist = solo i domini elencati, blacklist = blocca i domini elencati (testo) | scegli tra: Disattivato, Whitelist, Blacklist |

### /admin-automod-filtri anti-mention

Configura l'anti-mass-mention (troppi utenti taggati in un messaggio).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod-filtri anti-mention enabled:True`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | Attiva/disattiva (sì o no) |  |
| `max_mentions` | no | Numero massimo di menzioni per messaggio (numero intero) |  |

### /admin-automod-filtri anti-spam-emoji

Configura l'anti-spam emoji (troppe emoji in un messaggio).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod-filtri anti-spam-emoji enabled:True`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | Attiva/disattiva (sì o no) |  |
| `max_emoji` | no | Numero massimo di emoji per messaggio (numero intero) |  |

### /admin-automod-filtri anti-spam-messages

Configura l'anti-spam messaggi (troppi messaggi in poco tempo).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod-filtri anti-spam-messages enabled:True`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | Attiva/disattiva (sì o no) |  |
| `max_messages` | no | Numero massimo consentito (numero intero) |  |
| `seconds` | no | Finestra in secondi (da 1 a 300) (numero intero) | da 1 a 300 |

### /admin-automod-filtri anti-spam-sticker

Configura l'anti-spam sticker (troppi sticker in poco tempo).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod-filtri anti-spam-sticker enabled:True`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | Attiva/disattiva (sì o no) |  |
| `max_sticker` | no | Numero massimo consentito (numero intero) |  |
| `seconds` | no | Finestra in secondi (da 1 a 300) (numero intero) | da 1 a 300 |

### /admin-automod-filtri anti-zalgo

Attiva o disattiva l'anti-zalgo (testo con segni diacritici anomali).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod-filtri anti-zalgo enabled:True`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | Attiva/disattiva (sì o no) |  |

### /admin-automod-filtri canale-media

Canale solo media, senza allegati o normale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod-filtri canale-media canale:#canale modo:Solo media: senza immagine, file o link si cancella`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Il canale (canale) | tipo: testo, annunci |
| `modo` | sì | Cosa vale nel canale (testo) | scegli tra: Solo media: senza immagine, file o link si cancella, Senza allegati: solo testo, Normale |

**Quando dice di no, o avvisa:**

- Al massimo … canali per tipo.

### /admin-automod-filtri contenuto

Embed e inoltri controllati dai filtri; tipi di file vietati.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod-filtri contenuto`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `embed` | no | I filtri dei link leggono anche gli embed del messaggio (sì o no) |  |
| `inoltrati` | no | I filtri di testo leggono anche i messaggi inoltrati (sì o no) |  |
| `estensioni_vietate` | no | Estensioni separate da spazi (es. exe bat scr); «-» svuota la lista (testo) | da 1 a 400 caratteri |
| `file_pericolosi` | no | Togliere programmi, script, pagine attive e file travestiti (acceso di base) (sì o no) |  |

### /admin-automod-filtri emergenza

Blocco dei canali per troppe menzioni e modalità panico dell'AutoMod.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod-filtri emergenza`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `menzioni_soglia` | no | Blocca i canali se il server riceve più di N menzioni nella finestra (0 = spento, da 5 a 500) (numero intero) | da 0 a 500 |
| `menzioni_secondi` | no | Finestra delle menzioni, in secondi (da 5 a 300) (numero intero) | da 5 a 300 |
| `menzioni_minuti` | no | Dopo quanti minuti il blocco si toglie da solo (da 1 a 1440) (numero intero) | da 1 a 1440 |
| `panico` | no | Panico: dopo un'ondata di violazioni, gli account sospetti che violano vanno in timeout (sì o no) |  |
| `panico_utenti` | no | Persone diverse che violano una regola in un minuto per accendere il panico (da 3 a 50) (numero intero) | da 3 a 50 |

### /admin-automod-filtri forma-testo

Limiti sulla forma del messaggio: a-capo, lunghezza, spoiler (0 = spento).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod-filtri forma-testo`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `max_a_capo` | no | Massimo di righe a capo (muri di testo); 0 = spento (numero intero) | da 0 a 200 |
| `max_lunghezza` | no | Massimo di caratteri per messaggio; 0 = spento (numero intero) | da 0 a 4000 |
| `max_spoiler` | no | Massimo di pezzi \|\|nascosti\|\|; 0 = spento (numero intero) | da 0 a 100 |

### /admin-automod-filtri invites

Attiva o disattiva il blocco automatico degli inviti Discord.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod-filtri invites`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | no | True per bloccare gli inviti, False per consentirli (sì o no) |  |
| `permetti` | no | Un invito da lasciar passare (link o codice) (testo) | da 2 a 100 caratteri |
| `togli` | no | Un invito da non lasciar più passare (link o codice) (testo) | da 2 a 100 caratteri |
| `propri` | no | True per lasciar passare gli inviti di questo server (sì o no) |  |

**Quando dice di no, o avvisa:**

- Scegli almeno un'opzione: enabled, permetti, togli o propri.
- Non ho i permessi per leggere/gestire le regole AutoMod di questo server (serve Manage Server).
- Discord non mi ha fatto leggere le regole AutoMod: …
- Non riesco a leggere gli inviti del server (serve Gestire server): restano le eccezioni dell'ultimo aggiornamento riuscito.
- Discord ha rifiutato la regola «…»: …

### /admin-automod-filtri messaggi

Ripetuti, troppo corti, link e menzioni contati nel tempo (0 = spento).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod-filtri messaggi`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `max_ripetuti` | no | Stesso testo mandato più di N volte di fila (numero intero) | da 0 a 20 |
| `min_caratteri` | no | Messaggi di testo più corti di N caratteri (numero intero) | da 0 a 2000 |
| `max_link` | no | Più di N link nella finestra (numero intero) | da 0 a 50 |
| `finestra_link` | no | Finestra dei link, in secondi (numero intero) | da 1 a 300 |
| `max_menzioni` | no | Più di N menzioni nella finestra, su più messaggi (numero intero) | da 0 a 100 |
| `finestra_menzioni` | no | Finestra delle menzioni, in secondi (numero intero) | da 1 a 300 |

### /admin-automod-filtri phishing

Attiva o disattiva il blocco dei link di phishing (finti regali, finti login).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automod-filtri phishing enabled:True`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | Attiva/disattiva (sì o no) |  |
| `canale_log` | no | Canale o forum dove scrivere ogni link bloccato (vuoto: il log dell'AutoMod) (canale) | tipo: testo, annunci, forum, thread |
| `accorciatori` | no | Blocca anche gli accorciatori di link (bit.ly, tinyurl...); vuoto: non cambia (sì o no) |  |
| `inviti_adulti` | no | Blocca anche gli inviti a server per adulti; vuoto: non cambia (sì o no) |  |
| `azione_extra` | no | Sanzione in più oltre alla cancellazione (mai sullo staff); vuoto: non cambia (testo) | scegli tra: nessuna, timeout, kick, ban |
| `siti` | no | Blocca siti che catturano l'IP, per adulti o malware; «nessuno» li spegne (testo) | scegli tra: Nessuno, Cattura dell'IP, Per adulti, Malware, Tutti |
| `link_pericolosi` | no | Controlla ogni link con liste e servizi di sicurezza; vuoto: non cambia (testo) | scegli tra: Spento, Solo i pericolosi, Anche i sospetti |

<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

# Comandi: Canali vocali temporanei

21 comandi. Come si configura e si usa: [Canali vocali temporanei](Vocali-temporanei.md). Come leggere le schede: [Come si leggono i comandi](Come-si-leggono-i-comandi.md).

| Comando | Cosa fa |
|---|---|
| [`/vocali bitrate`](#vocali-bitrate) | Imposta la qualità audio del canale (kbps). |
| [`/vocali claim`](#vocali-claim) | Prendi il canale se il proprietario non c'è più. |
| [`/vocali deny`](#vocali-deny) | Vieta a un utente o a un ruolo di entrare nel canale. |
| [`/vocali invita`](#vocali-invita) | Manda a un utente un invito al tuo canale. |
| [`/vocali kick`](#vocali-kick) | Espelli un utente dal tuo canale. |
| [`/vocali limit`](#vocali-limit) | Imposta il limite di utenti del canale. |
| [`/vocali lock`](#vocali-lock) | Blocca il canale (nessun nuovo ingresso). |
| [`/vocali nascondi`](#vocali-nascondi) | Nascondi o mostra il canale a chi non è dentro. |
| [`/vocali permit`](#vocali-permit) | Permetti a un utente o a un ruolo di entrare anche se il canale è bloccato. |
| [`/vocali rename`](#vocali-rename) | Rinomina il tuo canale vocale. |
| [`/vocali stato`](#vocali-stato) | Scrivi cosa state facendo nel canale (vuoto: toglie). |
| [`/vocali transfer`](#vocali-transfer) | Trasferisci la proprietà del canale. |
| [`/vocali unlock`](#vocali-unlock) | Sblocca il canale. |
| [`/vocali vai`](#vocali-vai) | Spostati in un vocale dove puoi entrare. |
| [`/admin-vocali cap`](#admin-vocali-cap) | Imposta il numero massimo di vocali temporanei per categoria. |
| [`/admin-vocali crea`](#admin-vocali-crea) | Crea la categoria e il canale generatore e configura tutto in un colpo. |
| [`/admin-vocali generatore`](#admin-vocali-generatore) | Altri canali generatori con regole proprie. |
| [`/admin-vocali opzioni`](#admin-vocali-opzioni) | Nome dei nuovi canali, blocco, registro, copia, pannello. |
| [`/admin-vocali panel`](#admin-vocali-panel) | Pubblica il pannello per la creazione manuale di un vocale. |
| [`/admin-vocali piattaforme`](#admin-vocali-piattaforme) | Configura i ruoli informativi PC/Console/Mobile per i vocali temporanei. |
| [`/admin-vocali setup`](#admin-vocali-setup) | Configura il canale generatore e la categoria dei vocali temporanei. |

## vocali

### /vocali bitrate

Imposta la qualità audio del canale (kbps).

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/vocali bitrate kbps:10`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `kbps` | sì | Qualità in kbps (8-384, dipende dal livello del server) (numero intero) | da 8 a 384 |

**Quando dice di no, o avvisa:**

- Questo server arriva al massimo a … kbps.
- Non sono riuscito a farlo: controlla i miei permessi sul canale e riprova.
- Devi essere connesso al tuo canale vocale temporaneo per usare questo comando.
- Questo non è un canale vocale temporaneo gestito da iYokai.
- Solo il proprietario del canale (o lo staff) può gestirlo.
- Il server ha tolto questa azione al tuo ruolo.

### /vocali claim

Prendi il canale se il proprietario non c'è più.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/vocali claim`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Devi essere connesso a un canale vocale temporaneo per usare questo comando.
- Questo non è un canale vocale temporaneo gestito da iYokai.
- Sei già il proprietario del canale.
- Il proprietario è ancora nel canale: chiedi a lui di usare `/vocali transfer`.
- Il canale ha già cambiato proprietario: riprova.
- Non sono riuscito a farlo: controlla i miei permessi sul canale e riprova.

### /vocali deny

Vieta a un utente o a un ruolo di entrare nel canale.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/vocali deny member:@utente`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | L'utente o il ruolo da escludere (membro o ruolo) |  |

**Quando dice di no, o avvisa:**

- Questo ruolo non si può escludere: è del team, oppure è più alto del tuo.
- Non puoi vietare l'accesso al proprietario del canale.
- Non sono riuscito a farlo: controlla i miei permessi sul canale e riprova.
- Devi essere connesso al tuo canale vocale temporaneo per usare questo comando.
- Questo non è un canale vocale temporaneo gestito da iYokai.
- Solo il proprietario del canale (o lo staff) può gestirlo.
- Il server ha tolto questa azione al tuo ruolo.
- Non puoi espellere un amministratore o un moderatore dal tuo canale.

### /vocali invita

Manda a un utente un invito al tuo canale.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/vocali invita member:@utente`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | L'utente da invitare (può entrare anche se il canale è bloccato) (membro) |  |

**Quando dice di no, o avvisa:**

- Non puoi invitare un bot.
- Non hai il permesso di creare inviti su questo canale: usa `/vocali permit`.
- Non sono riuscito a farlo: controlla i miei permessi sul canale e riprova.
- … non riceve DM: mandagli tu questo invito (vale un giorno, un solo uso): …
- Devi essere connesso al tuo canale vocale temporaneo per usare questo comando.
- Questo non è un canale vocale temporaneo gestito da iYokai.
- Solo il proprietario del canale (o lo staff) può gestirlo.
- Il server ha tolto questa azione al tuo ruolo.

### /vocali kick

Espelli un utente dal tuo canale.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/vocali kick member:@utente`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | L'utente da espellere dal canale (membro) |  |

**Quando dice di no, o avvisa:**

- … non è nel canale: non c'è nessuno da espellere.
- Non sono riuscito a farlo: controlla i miei permessi sul canale e riprova.
- Non puoi espellere un amministratore o un moderatore dal tuo canale.
- Devi essere connesso al tuo canale vocale temporaneo per usare questo comando.
- Questo non è un canale vocale temporaneo gestito da iYokai.
- Solo il proprietario del canale (o lo staff) può gestirlo.
- Il server ha tolto questa azione al tuo ruolo.

### /vocali limit

Imposta il limite di utenti del canale.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/vocali limit limit:10`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `limit` | sì | Numero massimo di utenti (0 per nessun limite) (numero intero) | da 0 a 99 |

**Quando dice di no, o avvisa:**

- Non sono riuscito a farlo: controlla i miei permessi sul canale e riprova.
- Devi essere connesso al tuo canale vocale temporaneo per usare questo comando.
- Questo non è un canale vocale temporaneo gestito da iYokai.
- Solo il proprietario del canale (o lo staff) può gestirlo.
- Il server ha tolto questa azione al tuo ruolo.

### /vocali lock

Blocca il canale (nessun nuovo ingresso).

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/vocali lock`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non sono riuscito a farlo: controlla i miei permessi sul canale e riprova.
- Devi essere connesso al tuo canale vocale temporaneo per usare questo comando.
- Questo non è un canale vocale temporaneo gestito da iYokai.
- Solo il proprietario del canale (o lo staff) può gestirlo.
- Il server ha tolto questa azione al tuo ruolo.

### /vocali nascondi

Nascondi o mostra il canale a chi non è dentro.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/vocali nascondi nascosto:True`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nascosto` | sì | Sì per nasconderlo, no per mostrarlo di nuovo (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non sono riuscito a farlo: controlla i miei permessi sul canale e riprova.
- Devi essere connesso al tuo canale vocale temporaneo per usare questo comando.
- Questo non è un canale vocale temporaneo gestito da iYokai.
- Solo il proprietario del canale (o lo staff) può gestirlo.
- Il server ha tolto questa azione al tuo ruolo.

### /vocali permit

Permetti a un utente o a un ruolo di entrare anche se il canale è bloccato.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/vocali permit member:@utente`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | L'utente o il ruolo da ammettere (membro o ruolo) |  |

**Quando dice di no, o avvisa:**

- everyone non si usa qui: per aprire il canale a tutti c'è `/vocali unlock`.
- Non sono riuscito a farlo: controlla i miei permessi sul canale e riprova.
- Devi essere connesso al tuo canale vocale temporaneo per usare questo comando.
- Questo non è un canale vocale temporaneo gestito da iYokai.
- Solo il proprietario del canale (o lo staff) può gestirlo.
- Il server ha tolto questa azione al tuo ruolo.

### /vocali rename

Rinomina il tuo canale vocale.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/vocali rename name:testo`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `name` | sì | Il nuovo nome del canale (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Questo nome non è ammesso: contiene un invito, parole vietate dal server o solo caratteri invisibili. Scegline un altro.
- Non sono riuscito a rinominare il canale: controlla i miei permessi e che il nome sia ammesso da Discord.
- Devi essere connesso al tuo canale vocale temporaneo per usare questo comando.
- Questo non è un canale vocale temporaneo gestito da iYokai.
- Solo il proprietario del canale (o lo staff) può gestirlo.
- Il server ha tolto questa azione al tuo ruolo.

### /vocali stato

Scrivi cosa state facendo nel canale (vuoto: toglie).

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/vocali stato`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | no | Lo stato del canale, fino a 500 caratteri (testo) | da 1 a 500 caratteri |

**Quando dice di no, o avvisa:**

- Non sono riuscito a cambiare lo stato: mi serve il permesso «Impostare lo stato del canale vocale».
- Devi essere connesso al tuo canale vocale temporaneo per usare questo comando.
- Questo non è un canale vocale temporaneo gestito da iYokai.
- Solo il proprietario del canale (o lo staff) può gestirlo.
- Il server ha tolto questa azione al tuo ruolo.

### /vocali transfer

Trasferisci la proprietà del canale.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/vocali transfer member:@utente`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il nuovo proprietario del canale (membro) |  |

**Quando dice di no, o avvisa:**

- Non puoi trasferire il canale a un bot.
- … non è nel canale: puoi trasferirlo solo a chi è connesso qui.
- … è già il proprietario del canale.
- Devi essere connesso al tuo canale vocale temporaneo per usare questo comando.
- Questo non è un canale vocale temporaneo gestito da iYokai.
- Solo il proprietario del canale (o lo staff) può gestirlo.
- Il server ha tolto questa azione al tuo ruolo.
- Il canale ha già cambiato proprietario: riprova.
- Non sono riuscito a farlo: controlla i miei permessi sul canale e riprova.

### /vocali unlock

Sblocca il canale.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/vocali unlock`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non sono riuscito a farlo: controlla i miei permessi sul canale e riprova.
- Devi essere connesso al tuo canale vocale temporaneo per usare questo comando.
- Questo non è un canale vocale temporaneo gestito da iYokai.
- Solo il proprietario del canale (o lo staff) può gestirlo.
- Il server ha tolto questa azione al tuo ruolo.

### /vocali vai

Spostati in un vocale dove puoi entrare.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/vocali vai canale:#canale`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Il vocale dove andare (canale) | tipo: vocale, palco |

## admin-vocali

### /admin-vocali cap

Imposta il numero massimo di vocali temporanei per categoria.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-vocali cap`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `cap` | no | Canali massimi nella categoria (max 50, limite di Discord). Vuoto: nessun limite. (numero intero) | da 1 a 50 |

**Quando dice di no, o avvisa:**

- Configura prima generatore e categoria con `/admin-vocali setup`.

### /admin-vocali crea

Crea la categoria e il canale generatore e configura tutto in un colpo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-vocali crea`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome_categoria` | no | Nome della categoria nuova (testo) | da 1 a 100 caratteri |
| `nome_generatore` | no | Nome del canale generatore nuovo (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Al bot serve il permesso «Gestisci canali» per creare la categoria e il canale.
- Non sono riuscito a farlo: controlla i miei permessi sul canale e riprova.

### /admin-vocali generatore

Altri canali generatori con regole proprie.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-vocali generatore azione:Aggiungi`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: Aggiungi, Togli, Elenco |
| `canale` | no | Il generatore (canale) | tipo: vocale |
| `categoria` | no | Dove nascono i canali (canale) | tipo: categoria |
| `nome` | no | Modello del nome ({utente}, {numero}) (testo) | da 1 a 90 caratteri |
| `limite` | no | Limite di utenti (0 = nessuno) (numero intero) | da 0 a 99 |

**Quando dice di no, o avvisa:**

- Nessun generatore in più: c'è solo quello di `/admin-vocali setup`.
- Scegli il canale generatore.
- Generatore tolto.
- Quel canale non era un generatore in più.
- Configura prima generatore e categoria con `/admin-vocali setup`.
- Scegli la categoria dei nuovi canali.
- Quello è già il generatore principale: cambialo con `/admin-vocali setup`.
- Hai già … generatori in più: toglierne uno prima.

### /admin-vocali opzioni

Nome dei nuovi canali, blocco, registro, copia, pannello.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-vocali opzioni`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | no | Modello del nome: {utente} e {numero} (es. Stanza {numero}). Vuoto: com'è ora (testo) | da 1 a 90 caratteri |
| `chiusi` | no | I nuovi canali nascono bloccati: li apre il proprietario con /vocali unlock (sì o no) |  |
| `registro` | no | Canale dove scrivere le azioni sui vocali (creazione, blocco, espulsioni…) (canale) | tipo: testo, annunci |
| `predefiniti` | no | Torna ai valori di partenza (sì o no) |  |
| `copia_generatore` | no | Copia permessi, limite e qualità del generatore (sì o no) |  |
| `pannello_titolo` | no | Titolo del pannello (testo) | da 1 a 256 caratteri |
| `pannello_testo` | no | Testo del pannello (testo) | da 1 a 1000 caratteri |
| `pannello_colore` | no | Colore esadecimale (5865F2) (testo) | da 3 a 7 caratteri |
| `azione` | no | Un'azione del proprietario da togliere o rendere a un ruolo (con «ruolo») (testo) | da 1 a 20 caratteri |
| `ruolo` | no | Il ruolo a cui togliere o rendere l'azione (ruolo) |  |
| `consenti` | no | Sì = il ruolo può di nuovo fare l'azione; No = non può (di base) (sì o no) |  |
| `scorta` | no | Sì = tiene sempre una stanza vuota pronta nella categoria (entro il tetto) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Configura prima generatore e categoria con `/admin-vocali setup`.
- Il ruolo … … l'azione «…» sul proprio canale vocale.
- Per cambiare un'azione scegli sia l'azione sia il ruolo.
- Il colore va scritto in esadecimale, per esempio 5865F2.

### /admin-vocali panel

Pubblica il pannello per la creazione manuale di un vocale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-vocali panel`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

### /admin-vocali piattaforme

Configura i ruoli informativi PC/Console/Mobile per i vocali temporanei.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-vocali piattaforme`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pc` | no | Ruolo per chi gioca da PC (facoltativo) (ruolo) |  |
| `console` | no | Ruolo per chi gioca da Console (facoltativo) (ruolo) |  |
| `mobile` | no | Ruolo per chi gioca da Mobile (facoltativo) (ruolo) |  |

**Quando dice di no, o avvisa:**

- Configura prima generatore e categoria con `/admin-vocali setup`.

### /admin-vocali setup

Configura il canale generatore e la categoria dei vocali temporanei.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-vocali setup generator:#canale category:#canale`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `generator` | sì | Il canale vocale che, se raggiunto, crea un vocale temporaneo (canale) | tipo: vocale |
| `category` | sì | La categoria dove verranno creati i vocali temporanei (canale) | tipo: categoria |

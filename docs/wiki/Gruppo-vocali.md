<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-voice.md)

# /vocali

Il telecomando del **tuo** canale vocale temporaneo. Entri nel canale generatore, il bot te ne crea uno e ne diventi proprietario; quando resta vuoto sparisce. Quasi tutto si fa anche con i bottoni del pannello.

14 comandi · Categoria: [Canali vocali temporanei](Comandi-Vocali.md) · Guida: [Vocali temporanei](Vocali-temporanei.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Aspetto del canale](#aspetto-del-canale)**

- [`/vocali rename`](#vocali-rename): Rinomina il tuo canale vocale.
- [`/vocali stato`](#vocali-stato): Scrivi cosa state facendo nel canale (vuoto: toglie).
- [`/vocali limit`](#vocali-limit): Imposta il limite di utenti del canale.
- [`/vocali bitrate`](#vocali-bitrate): Imposta la qualità audio del canale (kbps).

**[Chi può entrare](#chi-può-entrare)**

- [`/vocali lock`](#vocali-lock): Blocca il canale (nessun nuovo ingresso).
- [`/vocali unlock`](#vocali-unlock): Sblocca il canale.
- [`/vocali nascondi`](#vocali-nascondi): Nascondi o mostra il canale a chi non è dentro.
- [`/vocali permit`](#vocali-permit): Permetti a un utente o a un ruolo di entrare anche se il canale è bloccato.
- [`/vocali deny`](#vocali-deny): Vieta a un utente o a un ruolo di entrare nel canale.
- [`/vocali invita`](#vocali-invita): Manda a un utente un invito al tuo canale.
- [`/vocali kick`](#vocali-kick): Espelli un utente dal tuo canale.

**[Di chi è il canale](#di-chi-è-il-canale)**

- [`/vocali transfer`](#vocali-transfer): Trasferisci la proprietà del canale.
- [`/vocali claim`](#vocali-claim): Prendi il canale se il proprietario non c'è più.

**[Spostarsi](#spostarsi)**

- [`/vocali vai`](#vocali-vai): Spostati in un vocale dove puoi entrare.

## Aspetto del canale

### /vocali rename

**Rinomina il tuo canale vocale.**

Cambia il nome. Discord permette solo due cambi ogni 10 minuti.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/vocali rename name:Serata film`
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

**Scrivi cosa state facendo nel canale (vuoto: toglie).**

La scritta sotto il nome: a cosa state giocando, cosa guardate. Vuota la toglie.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/vocali stato testo:Si guarda un film, silenzio!`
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

### /vocali limit

**Imposta il limite di utenti del canale.**

Quante persone possono entrare; `0` nessun limite.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/vocali limit limit:5`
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

### /vocali bitrate

**Imposta la qualità audio del canale (kbps).**

La qualità dell'audio. Il massimo dipende dal livello di boost del server.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/vocali bitrate kbps:96`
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

## Chi può entrare

### /vocali lock

**Blocca il canale (nessun nuovo ingresso).**

Chiude a chi non è già dentro.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Si scrive:** `/vocali lock`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non sono riuscito a farlo: controlla i miei permessi sul canale e riprova.
- Devi essere connesso al tuo canale vocale temporaneo per usare questo comando.
- Questo non è un canale vocale temporaneo gestito da iYokai.
- Solo il proprietario del canale (o lo staff) può gestirlo.
- Il server ha tolto questa azione al tuo ruolo.

### /vocali unlock

**Sblocca il canale.**

Riapre a tutti.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Si scrive:** `/vocali unlock`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non sono riuscito a farlo: controlla i miei permessi sul canale e riprova.
- Devi essere connesso al tuo canale vocale temporaneo per usare questo comando.
- Questo non è un canale vocale temporaneo gestito da iYokai.
- Solo il proprietario del canale (o lo staff) può gestirlo.
- Il server ha tolto questa azione al tuo ruolo.

### /vocali nascondi

**Nascondi o mostra il canale a chi non è dentro.**

Il canale non si vede più da fuori.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/vocali nascondi nascosto:True`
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

**Permetti a un utente o a un ruolo di entrare anche se il canale è bloccato.**

Fa entrare una persona o un ruolo anche se è chiuso.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/vocali permit member:@Luca`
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

### /vocali deny

**Vieta a un utente o a un ruolo di entrare nel canale.**

Le vieta di entrare.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/vocali deny member:@Luca`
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

**Manda a un utente un invito al tuo canale.**

Le manda in privato un invito che vale una volta e un giorno, e la ammette.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/vocali invita member:@Luca`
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

**Espelli un utente dal tuo canale.**

La fa uscire adesso. Se non vuoi che rientri, usa anche `deny`.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/vocali kick member:@Luca`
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

## Di chi è il canale

### /vocali transfer

**Trasferisci la proprietà del canale.**

Lo regali a un altro.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/vocali transfer member:@Sara`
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

### /vocali claim

**Prendi il canale se il proprietario non c'è più.**

Se il proprietario è uscito e tu sei ancora dentro, diventa tuo.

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

## Spostarsi

### /vocali vai

**Spostati in un vocale dove puoi entrare.**

Ti porta in un altro vocale in cui puoi entrare, senza cercarlo nell'elenco.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/vocali vai canale:#Sala 2`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Il vocale dove andare (canale) | tipo: vocale, palco |

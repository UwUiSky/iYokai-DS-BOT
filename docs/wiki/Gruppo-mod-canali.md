<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-mod-channels.md)

# /mod-canali

Lavorare sui canali invece che sulle persone: pulire, chiudere, rallentare, gestire i vocali. In emergenza chiude tutto il server con un comando.

18 comandi · Categoria: [Moderazione](Comandi-Moderazione.md) · Guida: [Moderazione](Moderazione.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Pulire](#pulire)**

- [`/mod-canali clear`](#mod-canali-clear): Cancella un numero di messaggi, con filtri opzionali.
- [`/mod-canali reazioni`](#mod-canali-reazioni): Toglie le reazioni dagli ultimi messaggi di un canale, senza cancellarli.
- [`/mod-canali esporta-chat`](#mod-canali-esporta-chat): Manda in un file di testo gli ultimi messaggi di un canale (solo a te).

**[Chiudere e rallentare un canale](#chiudere-e-rallentare-un-canale)**

- [`/mod-canali lock`](#mod-canali-lock): Blocca la possibilità di scrivere in un canale.
- [`/mod-canali unlock`](#mod-canali-unlock): Sblocca la possibilità di scrivere in un canale.
- [`/mod-canali slowmode`](#mod-canali-slowmode): Slowmode di un canale o di una categoria. Senza valori: mostra i canali con slowmode.
- [`/mod-canali thread`](#mod-canali-thread): Crea, archivia o elimina un thread.

**[Chiudere tutto il server](#chiudere-tutto-il-server)**

- [`/mod-canali blocco attiva`](#mod-canali-blocco-attiva): Blocca tutti i canali, gli inviti e gli ingressi del server.
- [`/mod-canali blocco canali`](#mod-canali-blocco-canali): Blocca solo alcuni canali (scelti da un menu) o il gruppo salvato.
- [`/mod-canali blocco stato`](#mod-canali-blocco-stato): Mostra se c'e' un blocco attivo, da quando e quando finisce.
- [`/mod-canali blocco togli`](#mod-canali-blocco-togli): Riapre il server com'era prima del blocco.

**[Canali vocali](#canali-vocali)**

- [`/mod-canali vocale dove`](#mod-canali-vocale-dove): Mostra in quale vocale è un membro, e chiedi un avviso quando entra.
- [`/mod-canali vocale sposta`](#mod-canali-vocale-sposta): Sposta un membro in un altro vocale.
- [`/mod-canali vocale sposta-tutti`](#mod-canali-vocale-sposta-tutti): Sposta tutti i membri di un vocale in un altro.
- [`/mod-canali vocale muta`](#mod-canali-vocale-muta): Silenzia o riattiva il microfono di un membro in vocale.
- [`/mod-canali vocale sordina`](#mod-canali-vocale-sordina): Sordina o riattiva l'audio di un membro in vocale.
- [`/mod-canali vocale scollega`](#mod-canali-vocale-scollega): Scollega un membro dal vocale.

**[Emoji e sticker](#emoji-e-sticker)**

- [`/mod-canali espressione`](#mod-canali-espressione): Aggiungi un'emoji o uno sticker al server da un file o da un'emoji.

## Pulire

### /mod-canali clear

**Cancella un numero di messaggi, con filtri opzionali.**

Guarda gli ultimi messaggi (fino a 1000) e cancella quelli che passano **tutti** i filtri scelti: di una persona, di un ruolo, con link, con inviti, con una parola, tra due messaggi, più vecchi o più nuovi di una durata. Senza filtri cancella tutto. Quelli oltre i 14 giorni Discord li fa togliere solo uno alla volta: il bot ne fa una parte e ti dice di ripetere.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-canali clear amount:100`
- **Esempio:** `/mod-canali clear amount:500 member:@Luca links_only:True`
- **Esempio:** `/mod-canali clear amount:200 contains:gratis skip_pinned:True`
- **Modulo da accendere:** Moderazione — Clear avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `amount` | sì | Quanti messaggi controllare (max 1000) (numero intero) | da 1 a 1000 |
| `member` | no | Cancella solo i messaggi di questo utente (membro) |  |
| `bots_only` | no | Cancella solo i messaggi inviati da bot o webhook (sì o no) |  |
| `attachments_only` | no | Cancella solo i messaggi con allegati (sì o no) |  |
| `channel` | no | Il canale da pulire (default: quello attuale) (canale) | tipo: testo, annunci |
| `humans_only` | no | Cancella solo i messaggi di persone (non bot) (sì o no) |  |
| `contains` | no | Cancella solo i messaggi che contengono questo testo (testo) | da 1 a 100 caratteri |
| `not_contains` | no | Cancella solo i messaggi che NON contengono questo testo (testo) | da 1 a 100 caratteri |
| `links_only` | no | Cancella solo i messaggi con link (sì o no) |  |
| `invites_only` | no | Cancella solo i messaggi con inviti Discord (sì o no) |  |
| `embeds_only` | no | Cancella solo i messaggi con embed (sì o no) |  |
| `mentions_only` | no | Cancella solo i messaggi con menzioni (sì o no) |  |
| `role` | no | Cancella solo i messaggi di chi ha questo ruolo (ruolo) |  |
| `skip_pinned` | no | Salta i messaggi fissati (sì o no) |  |
| `tipo` | no | Cancella solo un tipo di messaggi (webhook, iYokai, solo emoji, solo testo, sospetti) (testo) | scegli tra: webhook, iyokai, emoji, solo-testo, sospetti |
| `modo` | no | Come cercare il testo di «contains» (default: contiene) (testo) | scegli tra: contiene, inizia, finisce, uguale, regex |
| `dopo` | no | Solo i messaggi dopo questo (ID o link, dello stesso canale) (testo) | da 1 a 100 caratteri |
| `prima` | no | Solo i messaggi prima di questo (ID o link, dello stesso canale) (testo) | da 1 a 100 caratteri |
| `piu_vecchi_di` | no | Solo i messaggi più vecchi di questa durata (es. 2h, 3d) (testo) | da 1 a 20 caratteri |
| `piu_nuovi_di` | no | Solo i messaggi più nuovi di questa durata (es. 30m) (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Questo comando funziona solo su canali testuali.
- Non hai il permesso «Gestire i messaggi» in ….
- «Solo bot» e «solo persone» insieme non cancellano niente.
- Non sono riuscito a cancellare i messaggi: controlla i miei permessi in questo canale.

### /mod-canali reazioni

**Toglie le reazioni dagli ultimi messaggi di un canale, senza cancellarli.**

Toglie le reazioni dagli ultimi messaggi, lasciando i messaggi. Con `emoji` toglie solo quella.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-canali reazioni quanti:50 emoji:😂`
- **Modulo da accendere:** Moderazione — Clear avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `quanti` | sì | Quanti messaggi controllare (da 1 a 100) (numero intero) | da 1 a 100 |
| `canale` | no | Il canale da pulire (default: quello attuale) (canale) | tipo: testo, annunci |
| `emoji` | no | Toglie solo questa emoji (default: tutte) (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Questo comando funziona solo su canali testuali.
- Non hai il permesso «Gestire i messaggi» in ….
- Mi servono «Gestire i messaggi» e «Leggere la cronologia» in ….

### /mod-canali esporta-chat

**Manda in un file di testo gli ultimi messaggi di un canale (solo a te).**

Salva gli ultimi messaggi in un file di testo che ricevi solo tu. Degli allegati restano nome, tipo e peso. Il bot ricontrolla che tu possa vedere e gestire quel canale.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-canali esporta-chat quanti:200 canale:#generale`
- **Modulo da accendere:** Moderazione — Clear avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `quanti` | sì | Quanti messaggi salvare (da 1 a 1000) (numero intero) | da 1 a 1000 |
| `canale` | no | Il canale da salvare (default: quello attuale) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Questo comando funziona solo su canali testuali.
- Non hai il permesso «Gestire i messaggi» in ….
- Mi manca il permesso di leggere i messaggi di ….

## Chiudere e rallentare un canale

### /mod-canali lock

**Blocca la possibilità di scrivere in un canale.**

I membri non possono più scrivere, ma continuano a leggere. Con `durata` si riapre da solo (fino a 30 giorni).

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-canali lock channel:#generale durata:30m reason:calma`
- **Modulo da accendere:** Moderazione — Controllo canale (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | no | Il canale da bloccare (default: quello attuale) (canale) | tipo: testo, annunci |
| `reason` | no | Motivo del blocco (testo) | da 3 a 512 caratteri |
| `durata` | no | Si sblocca da solo dopo, es. 30m, 2h, 1d (max 30 giorni). Vuoto: finché non lo sblocchi (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Questo comando funziona solo su canali testuali.
- Un lock a tempo dura al massimo 30 giorni.
- Non ho i permessi per modificare questo canale.
- Non hai il permesso «Gestire i canali» in ….

### /mod-canali unlock

**Sblocca la possibilità di scrivere in un canale.**

Riapre il canale con i permessi che aveva prima.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali unlock`
- **Modulo da accendere:** Moderazione — Controllo canale (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | no | Il canale da sbloccare (default: quello attuale) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Questo comando funziona solo su canali testuali.
- Non ho i permessi per modificare questo canale.
- Non hai il permesso «Gestire i canali» in ….

### /mod-canali slowmode

**Slowmode di un canale o di una categoria. Senza valori: mostra i canali con slowmode.**

Tempo minimo tra due messaggi della stessa persona, in un canale o in tutti quelli di una categoria (fino a 50). Discord arriva a 6 ore; con `lunga` il bot gestisce attese da 7 ore a 7 giorni, senza toccare lo staff. `seconds:0` la toglie; senza niente mostra dove è attiva.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-canali slowmode seconds:10 channel:#generale`
- **Esempio:** `/mod-canali slowmode channel:#annunci-scambi lunga:1d`
- **Modulo da accendere:** Moderazione — Controllo canale (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `seconds` | no | Secondi di attesa tra un messaggio e l'altro (0 per disattivare, max 21600) (numero intero) | da 0 a 21600 |
| `channel` | no | Il canale su cui applicare lo slowmode (default: quello attuale) (canale) | tipo: testo, annunci |
| `categoria` | no | Applica lo slowmode a tutti i canali di testo di questa categoria (al massimo 50) (canale) | tipo: categoria |
| `lunga` | no | Slowmode oltre le 6 ore, gestito dal bot (da 7h a 7d, es. 2d) (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Scegli «seconds» oppure «lunga», non tutti e due.
- Scegli un canale oppure una categoria, non tutti e due.
- Questa categoria non ha canali di testo.
- Non ho i permessi per modificare questo canale.
- Questo comando funziona solo su canali testuali.
- Un server può avere al massimo … canali con slowmode lungo.
- Lo slowmode lungo va da oltre 6 ore a 7 giorni (es. 2d). Fino a 6 ore usa «seconds».
- Non hai il permesso «Gestire i canali» in ….
- Nessun canale ha lo slowmode.

### /mod-canali thread

**Crea, archivia o elimina un thread.**

Crea, archivia o elimina un thread. Eliminarlo cancella tutti i suoi messaggi, quindi chiede conferma.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-canali thread azione:crea nome:Discussione canale:#generale`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: crea, archivia, elimina |
| `nome` | no | Il nome del nuovo thread (solo «crea») (testo) | da 1 a 100 caratteri |
| `canale` | no | Il canale dove crearlo (di base quello attuale) (canale) | tipo: testo, annunci |
| `thread` | no | Il thread da archiviare o eliminare (di base quello attuale) (canale) | tipo: thread |

## Chiudere tutto il server

Per un'emergenza: raid, account dello staff rubato. Il bot salva i permessi com'erano e poi li rimette identici, anche se nel frattempo si riavvia.

### /mod-canali blocco attiva

**Blocca tutti i canali, gli inviti e gli ingressi del server.**

Chiude tutti i canali e ferma gli inviti. In più, se vuoi: nasconde i canali e crea `#server-bloccato` con l'avviso, espelle o banna chi entra, toglie i permessi pericolosi ai ruoli sotto il bot. Con `minuti` si riapre da solo (al massimo un giorno).

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-canali blocco attiva motivo:raid in corso minuti:60 ingressi:Espelli`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `motivo` | no | Perche' si blocca il server (testo) | da 3 a 512 caratteri |
| `minuti` | no | Il server si riapre da solo dopo questi minuti (al massimo 1440, un giorno) (numero intero) | da 1 a 1440 |
| `nascondi` | no | Nasconde i canali ai membri e crea #server-bloccato con l'avviso (si toglie con lo sblocco) (sì o no) |  |
| `ingressi` | no | Durante il blocco, chi entra viene espulso o bannato (testo) | scegli tra: Espelli, Banna |
| `ruoli` | no | Toglie i permessi pericolosi ai ruoli sotto il bot (si rimettono con lo sblocco) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Per questa scelta serve il permesso «…» a te e a me.
- Errore imprevisto: il blocco potrebbe essere rimasto a meta'. Usa `/mod-canali blocco togli` per riaprire tutto com'era.

### /mod-canali blocco canali

**Blocca solo alcuni canali (scelti da un menu) o il gruppo salvato.**

Chiude solo i canali che scegli da un menu, fino a 25. Puoi salvarli come gruppo e la volta dopo usare `gruppo:True`.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-canali blocco canali gruppo:True minuti:30`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `gruppo` | no | Sì: blocca il gruppo di canali salvato (senza menu) (sì o no) |  |
| `motivo` | no | Perche' si bloccano (testo) | da 3 a 512 caratteri |
| `minuti` | no | Si riaprono da soli dopo questi minuti (al massimo 1440) (numero intero) | da 1 a 1440 |
| `nascondi` | no | Nasconde i canali invece di chiuderli (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non c'è un gruppo salvato (o i suoi canali non esistono più): scegli i canali dal menu e premi «Salva come gruppo».
- Errore imprevisto: il blocco potrebbe essere rimasto a meta'. Usa `/mod-canali blocco togli` per riaprire tutto com'era.

### /mod-canali blocco stato

**Mostra se c'e' un blocco attivo, da quando e quando finisce.**

Dice se c'è un blocco, chi l'ha acceso, da quando e quando finisce.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali blocco stato`

### /mod-canali blocco togli

**Riapre il server com'era prima del blocco.**

Riapre com'era prima. Se è stato acceso il **panico** con i comandi riservati, può toglierlo solo il proprietario o una persona fidata dell'anti-nuke.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali blocco togli`

**Quando dice di no, o avvisa:**

- Errore imprevisto durante la riapertura. Rilancia `/mod-canali blocco togli`: riprende da dove si e' fermato.

## Canali vocali

### /mod-canali vocale dove

**Mostra in quale vocale è un membro, e chiedi un avviso quando entra.**

In quale vocale è una persona. Con `avvisa:True`, se non è in vocale, ti scrive quando entra.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali vocale dove membro:@utente`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | membro (membro) |  |
| `avvisa` | no | sì o no (sì o no) |  |

### /mod-canali vocale sposta

**Sposta un membro in un altro vocale.**

Porta un membro in un altro vocale.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-canali vocale sposta membro:@Luca canale:#Sala 2`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | membro (membro) |  |
| `canale` | sì | canale (canale) | tipo: vocale, palco |

**Quando dice di no, o avvisa:**

- Discord non ha accettato la modifica.

### /mod-canali vocale sposta-tutti

**Sposta tutti i membri di un vocale in un altro.**

Sposta tutti quelli di un vocale in un altro. Se sono tanti si fa a blocchi: il bot dice quanti restano.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-canali vocale sposta-tutti da:#Sala 1 a:#Evento`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `da` | sì | canale (canale) | tipo: vocale, palco |
| `a` | sì | canale (canale) | tipo: vocale, palco |

### /mod-canali vocale muta

**Silenzia o riattiva il microfono di un membro in vocale.**

Chiude il microfono di una persona per tutti. Con `attivo:False` lo riapre.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali vocale muta membro:@utente`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | membro (membro) |  |
| `attivo` | no | sì o no (sì o no) |  |

**Quando dice di no, o avvisa:**

- Discord non ha accettato la modifica.

### /mod-canali vocale sordina

**Sordina o riattiva l'audio di un membro in vocale.**

Le toglie anche l'audio: non sente e non parla. Con `attivo:False` torna tutto.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali vocale sordina membro:@utente`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | membro (membro) |  |
| `attivo` | no | sì o no (sì o no) |  |

**Quando dice di no, o avvisa:**

- Discord non ha accettato la modifica.

### /mod-canali vocale scollega

**Scollega un membro dal vocale.**

La fa uscire dal vocale. Può rientrare subito.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-canali vocale scollega membro:@utente`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | membro (membro) |  |

**Quando dice di no, o avvisa:**

- Discord non ha accettato la modifica.

## Emoji e sticker

### /mod-canali espressione

**Aggiungi un'emoji o uno sticker al server da un file o da un'emoji.**

Aggiunge un'emoji o uno sticker da un'immagine, oppure copiando un'emoji di un altro server scritta nel comando. Serve un posto libero tra quelli che il server ha.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-canali espressione tipo:emoji nome:volpe file:(file)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tipo` | sì | Emoji o sticker (testo) | scegli tra: emoji, sticker |
| `nome` | sì | Il nome (emoji: lettere, numeri e _, da 2 a 32; sticker: da 2 a 30 caratteri) (testo) | da 2 a 32 caratteri |
| `file` | no | L'immagine (PNG, JPG o GIF) (file) |  |
| `emoji` | no | Oppure un'emoji di un altro server, scritta qui (testo) | da 1 a 100 caratteri |
| `emoji_associata` | no | Solo sticker: l'emoji che lo richiama (di base 🙂) (testo) | da 1 a 8 caratteri |

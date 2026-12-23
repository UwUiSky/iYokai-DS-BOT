Lavorare sui canali invece che sulle persone: pulire, chiudere, rallentare, gestire i vocali. In emergenza chiude tutto il server con un comando.

## Pulire

### clear
Guarda gli ultimi messaggi (fino a 1000) e cancella quelli che passano **tutti** i filtri scelti: di una persona, di un ruolo, con link, con inviti, con una parola, tra due messaggi, più vecchi o più nuovi di una durata. Senza filtri cancella tutto. Quelli oltre i 14 giorni Discord li fa togliere solo uno alla volta: il bot ne fa una parte e ti dice di ripetere.
> /mod-canali clear amount:100
> /mod-canali clear amount:500 member:@Luca links_only:True
> /mod-canali clear amount:200 contains:gratis skip_pinned:True

### reazioni
Toglie le reazioni dagli ultimi messaggi, lasciando i messaggi. Con `emoji` toglie solo quella.
> /mod-canali reazioni quanti:50 emoji:😂

### esporta-chat
Salva gli ultimi messaggi in un file di testo che ricevi solo tu. Degli allegati restano nome, tipo e peso. Il bot ricontrolla che tu possa vedere e gestire quel canale.
> /mod-canali esporta-chat quanti:200 canale:#generale

## Chiudere e rallentare un canale

### lock
I membri non possono più scrivere, ma continuano a leggere. Con `durata` si riapre da solo (fino a 30 giorni).
> /mod-canali lock channel:#generale durata:30m reason:calma

### unlock
Riapre il canale con i permessi che aveva prima.

### slowmode
Tempo minimo tra due messaggi della stessa persona, in un canale o in tutti quelli di una categoria (fino a 50). Discord arriva a 6 ore; con `lunga` il bot gestisce attese da 7 ore a 7 giorni, senza toccare lo staff. `seconds:0` la toglie; senza niente mostra dove è attiva.
> /mod-canali slowmode seconds:10 channel:#generale
> /mod-canali slowmode channel:#annunci-scambi lunga:1d

### thread
Crea, archivia o elimina un thread. Eliminarlo cancella tutti i suoi messaggi, quindi chiede conferma.
> /mod-canali thread azione:crea nome:Discussione canale:#generale

## Chiudere tutto il server

Per un'emergenza: raid, account dello staff rubato. Il bot salva i permessi com'erano e poi li rimette identici, anche se nel frattempo si riavvia.

### blocco attiva
Chiude tutti i canali e ferma gli inviti. In più, se vuoi: nasconde i canali e crea `#server-bloccato` con l'avviso, espelle o banna chi entra, toglie i permessi pericolosi ai ruoli sotto il bot. Con `minuti` si riapre da solo (al massimo un giorno).
> /mod-canali blocco attiva motivo:raid in corso minuti:60 ingressi:Espelli

### blocco canali
Chiude solo i canali che scegli da un menu, fino a 25. Puoi salvarli come gruppo e la volta dopo usare `gruppo:True`.
> /mod-canali blocco canali gruppo:True minuti:30

### blocco stato
Dice se c'è un blocco, chi l'ha acceso, da quando e quando finisce.

### blocco togli
Riapre com'era prima. Se è stato acceso il **panico** con i comandi riservati, può toglierlo solo il proprietario o una persona fidata dell'anti-nuke.

## Canali vocali

### vocale dove
In quale vocale è una persona. Con `avvisa:True`, se non è in vocale, ti scrive quando entra.

### vocale sposta
Porta un membro in un altro vocale.
> /mod-canali vocale sposta membro:@Luca canale:#Sala 2

### vocale sposta-tutti
Sposta tutti quelli di un vocale in un altro. Se sono tanti si fa a blocchi: il bot dice quanti restano.
> /mod-canali vocale sposta-tutti da:#Sala 1 a:#Evento

### vocale muta
Chiude il microfono di una persona per tutti. Con `attivo:False` lo riapre.

### vocale sordina
Le toglie anche l'audio: non sente e non parla. Con `attivo:False` torna tutto.

### vocale scollega
La fa uscire dal vocale. Può rientrare subito.

## Emoji e sticker

### espressione
Aggiunge un'emoji o uno sticker da un'immagine, oppure copiando un'emoji di un altro server scritta nel comando. Serve un posto libero tra quelli che il server ha.
> /mod-canali espressione tipo:emoji nome:volpe file:(file)

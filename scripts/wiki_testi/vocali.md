Il telecomando del **tuo** canale vocale temporaneo. Entri nel canale generatore, il bot te ne crea uno e ne diventi proprietario; quando resta vuoto sparisce. Quasi tutto si fa anche con i bottoni del pannello.

## Aspetto del canale

### rename
Cambia il nome. Discord permette solo due cambi ogni 10 minuti.
> /vocali rename name:Serata film

### stato
La scritta sotto il nome: a cosa state giocando, cosa guardate. Vuota la toglie.
> /vocali stato testo:Si guarda un film, silenzio!

### limit
Quante persone possono entrare; `0` nessun limite.
> /vocali limit limit:5

### bitrate
La qualità dell'audio. Il massimo dipende dal livello di boost del server.
> /vocali bitrate kbps:96

## Chi può entrare

### lock
Chiude a chi non è già dentro.

### unlock
Riapre a tutti.

### nascondi
Il canale non si vede più da fuori.
> /vocali nascondi nascosto:True

### permit
Fa entrare una persona o un ruolo anche se è chiuso.
> /vocali permit member:@Luca

### deny
Le vieta di entrare.
> /vocali deny member:@Luca

### invita
Le manda in privato un invito che vale una volta e un giorno, e la ammette.
> /vocali invita member:@Luca

### kick
La fa uscire adesso. Se non vuoi che rientri, usa anche `deny`.
> /vocali kick member:@Luca

## Di chi è il canale

### transfer
Lo regali a un altro.
> /vocali transfer member:@Sara

### claim
Se il proprietario è uscito e tu sei ancora dentro, diventa tuo.

## Spostarsi

### vai
Ti porta in un altro vocale in cui puoi entrare, senza cercarlo nell'elenco.
> /vocali vai canale:#Sala 2

Le scelte che restano **solo al proprietario del server**: nemmeno chi ha «Amministratore» può usarle. Così un account dello staff rubato non può toccarle.

## Protezione

### moderazione immuni
I ruoli scelti non possono essere puniti a mano da nessuno, tranne che da te. Per lo staff di fiducia.
> /founder moderazione immuni azione:Aggiungi ruolo:@Fondatori

## Backup

### backup permessi
Decide chi può creare e chi può **caricare** un backup. Caricarne uno riscrive il server: la scelta più prudente è lasciarlo solo a te.
> /founder backup permessi livello:Gli admin creano, solo l'owner carica

### backup automatico
Una copia della struttura ogni tot ore. Tiene le ultime `copie` e sovrascrive la più vecchia.
> /founder backup automatico ore:24 copie:5

### backup sincronia
Tiene uguali ban e ruoli tra due server **tuoi**. Vale nei due sensi e da adesso in poi; i ruoli si abbinano per nome.
> /founder backup sincronia azione:Attiva o aggiorna server:123456789012345678

### backup sincronia-canali
Copia i messaggi tra due canali tuoi, anche di server diversi, con nome e avatar di chi ha scritto. I messaggi dei bot non si copiano, per evitare giri senza fine.
> /founder backup sincronia-canali azione:Attiva canale:#annunci altro_canale:123456789012345678 direzione:Da questo canale all'altro

Chi comanda, dove arrivano segnalazioni e suggerimenti, come si presenta il bot, e lo **storico** di ogni modifica: quasi tutto si può annullare.

## Staff e permessi

### staff
Sceglie i ruoli **admin**, **mod** e **ban** del bot, così lo staff può usare i comandi anche senza i permessi di Discord. Senza opzioni mostra quelli attuali. Per scegliere il ruolo admin serve «Amministratore».
> /admin-bot-config staff mod:@Moderatore ban:@Moderatore anziano

### permessi
Dice che livello ha un membro e **perché**: da quale ruolo o permesso gli arriva.
> /admin-bot-config permessi membro:@Luca

### sincronizza
Riscrive in Discord chi può vedere i comandi. Da usare se un comando non compare a chi dovrebbe.

## Canali di servizio

### canale-report
Dove arrivano le segnalazioni di `/utility report` e del menu «Segnala messaggio». Scegli un canale solo dello staff.
> /admin-bot-config canale-report channel:#segnalazioni

### canale-suggerimenti
Dove si pubblicano i suggerimenti, con i voti. Puoi copiarne le decisioni in un altro canale, nasconderne l'autore, far cambiare colore a chi raggiunge abbastanza voti e accettarli solo da un canale.
> /admin-bot-config canale-suggerimenti channel:#idee decisi:#idee-decise soglia:10

## Come si presenta il bot

### nickname-bot
Il nome del bot in questo server. Vuoto: torna quello normale.
> /admin-bot-config nickname-bot nome:Volpe

### risposte
Per tenere puliti i canali: risposte tutte private, cancellate dopo qualche secondo, o private solo fuori dal canale dei bot. I colori dei messaggi sono premium.
> /admin-bot-config risposte canale_bot:#comandi-bot
> /admin-bot-config risposte cancella_dopo:30

## Storico e ritorno indietro

### history
Le ultime modifiche: chi, quando, cosa. Si filtra per persona, tipo e date; con `voce` si vede il valore prima e dopo; con `come_csv:True` si scarica.
> /admin-bot-config history chi:@Luca limit:25

### rollback
Annulla una modifica, con il numero preso dallo storico. Anche il ritorno indietro finisce nello storico, quindi si può annullare a sua volta.
> /admin-bot-config rollback entry_id:128

### export
Un file con tutta la configurazione: moduli, impostazioni, lingua. Buona abitudine prima di grandi cambiamenti.

### import
Applica un file esportato, anche da un altro server. **Sostituisce tutto** quello che c'è. Canali e ruoli si ritrovano per nome; quelli che qui non esistono si saltano e il bot li elenca. Si annulla con `rollback`.
> /admin-bot-config import file:(file)

## Pulire e azzerare

### pulisci
Mostra canali e ruoli cancellati che la configurazione cita ancora, e quando verranno tolti: il bot aspetta 7 giorni, così un ripristino li ritrova. Con `subito:True` il proprietario può farlo adesso.

### reset
Spegne tutti i moduli e azzera le impostazioni, dopo una conferma: si può annullare con `rollback`. Con `anche_i_dati:True` il proprietario chiede di cancellare **tutti i dati** del server dopo 30 giorni; fino ad allora si ferma con `annulla_dati:True`.

Quello che vedi e fai **tu**: la tua scheda, la classifica, il profilo, gli amici. Livelli e monete valgono dentro un server. Le regole le decide lo staff con [`/admin-livelli`](Gruppo-admin-livelli.md).

## Livello e classifica

### rank
La tua scheda come immagine: livello, XP, posizione, monete. Puoi cambiarne colore, tema e sfondo, e la scelta resta salvata. Puoi guardare quella di un altro, ma non modificarla.
> /level rank
> /level rank colore:#C24A3A tema:Notte

### leaderboard
La classifica: per XP, monete, minuti in vocale o reazioni; di questa settimana, del mese o di sempre. Fino a 100 posizioni.
> /level leaderboard metric:XP period:Questo mese posizioni:20

### calcola
Quanti messaggi o minuti in vocale mancano per un livello. Il conto non considera i moltiplicatori.
> /level calcola livello:20

### premi
I ruoli che si vincono a ogni livello e dove, in questo momento, si guadagna di più.

### livelli-recenti
Gli ultimi 25 passaggi di livello del server.

### progressi
Missioni, giorni di fila, traguardi e pass di 90 giorni in un menu. Con `carta:True` il tuo profilo di tutti i server insieme, come immagine.

## Profilo

### profilo
La scheda pubblica di una persona. Con `presentazione` scrivi la tua, fino a 140 caratteri.
> /level profilo presentazione:Volpe notturna, amo i giochi da tavolo

### righe
Quali righe mostrare nel tuo riepilogo e in che ordine.
> /level righe scelta:monete,banca,partner

### collezione negozio
Badge e sfondi in vendita, e quelli che hai già. Si pagano in monete del gioco, mai con soldi veri.

### collezione compra
Compra un badge o uno sfondo.
> /level collezione compra oggetto_scelto:🌙 Luna (300 coin)

### collezione equipaggia
Lo mette sul profilo. Senza oggetto lo toglie.
> /level collezione equipaggia tipo:Badge oggetto_scelto:🌙 Luna (300 coin)

### movimenti
Le tue entrate e uscite degli ultimi 30 giorni: utile se le monete non tornano.

## Reputazione

Punti di stima tra membri. Funziona solo se il server l'ha accesa.

### rep dai
Dà punti a qualcuno, con un motivo se vuoi. Il server decide quanti e ogni quanto.
> /level rep dai membro:@Luca motivo:mi ha aiutato col bot

### rep togli
Toglie punti. Solo chi ha il ruolo scelto dal server.
> /level rep togli membro:@Luca motivo:scherzo pesante

### rep mostra
I punti e la posizione di una persona, o i tuoi.

### rep classifica
Chi ha più reputazione.

### rep registro
Chi ti ha dato o tolto punti. Lo staff può vedere anche quello degli altri.

## Amici e matrimonio

### sociale amico
Chiede l'amicizia; l'altro deve accettare. Tra amici i pagamenti non hanno tassa.
> /level sociale amico membro:@Sara

### sociale amici
L'elenco, e il modo per toglierne uno.

### sociale sposa
Una proposta: se l'altro accetta, 200 monete a testa vanno alla cassa del server. Va tenuto vivo.
> /level sociale sposa membro:@Sara

### sociale mantieni
Rinnova il matrimonio per altri 14 giorni.

### sociale divorzia
Lo chiude.

## Tranquillità e dati

### sociale blocca
Una persona non può più mandarti richieste, regali, pagamenti o sfide.
> /level sociale blocca membro:@Luca

### sociale sblocca
La toglie dai bloccati. Senza nome mostra l'elenco.

### sociale azzera-dati
Cancella **i tuoi** dati di gioco di questo server: monete, animali, pesci. Non si torna indietro.
> /level sociale azzera-dati conferma:AZZERA

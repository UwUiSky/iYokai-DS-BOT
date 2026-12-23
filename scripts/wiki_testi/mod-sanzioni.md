Tutto ciò che si dà a una persona che **resta nel server**: avvisi, timeout, mute, quarantena, shadowban. Per farla uscire c'è [`/mod-ban`](Gruppo-mod-ban.md). Ogni sanzione crea un caso numerato, che poi si legge e si corregge con [`/mod-casi`](Gruppo-mod-casi.md).

## Avvisi

Il primo passo: un richiamo scritto che resta contato. Se hai impostato la scala delle punizioni, arrivare a un certo numero di avvisi fa partire da sola la sanzione successiva.

### warn
Registra l'avviso, prova a mandarlo in privato alla persona e dice quanti ne ha adesso. Con la scala accesa, la risposta dice anche quale punizione è scattata e perché, oppure perché non è potuta partire.
> /mod-sanzioni warn member:@Luca reason:insulti in chat generale

### massa warn
Lo stesso avviso a più persone in un colpo solo. Scrivi menzioni o ID separati da spazi; se l'elenco è troppo lungo agisce sui primi e te lo dice. Ognuno ha il suo caso e la sua scala.
> /mod-sanzioni massa warn utenti:@Luca @Sara reason:spam di link

### applica
Scegli uno dei motivi pronti del server e il bot propone la sanzione collegata. Prima di confermare puoi cambiarla. Serve a punire tutti allo stesso modo per la stessa cosa. I motivi si preparano con `/mod-casi motivi aggiungi`.
> /mod-sanzioni applica membro:@Luca motivo:spam

## Togliere la parola

Il **timeout** è quello di Discord: semplice, ma al massimo 28 giorni. Il **mute** usa un ruolo: può durare fino a un anno o senza fine, e può anche togliere gli altri ruoli.

### timeout
La persona non scrive, non reagisce e non parla fino alla scadenza. Se non scrivi la durata vale quella di `/mod-sanzioni opzioni imposta`; se non c'è nemmeno quella, il comando te la chiede. Con `appello:False` il messaggio privato non ha il bottone per fare ricorso.
> /mod-sanzioni timeout member:@Luca duration:2h reason:litigio in vocale

### untimeout
Toglie subito il timeout, senza aspettare la scadenza. Il caso resta nello storico.

### massa timeout
Timeout uguale per più persone, utile durante una lite o uno spam di gruppo. Vale il limite di 28 giorni.
> /mod-sanzioni massa timeout utenti:@Luca @Sara duration:30m reason:rissa in chat

### mute
Dà il ruolo del mute. Senza durata resta finché non lo togli. Con `hardmute:True` toglie anche tutti gli altri ruoli e li ridà alla fine. Se la persona è in vocale puoi scollegarla o spostarla in un canale scelto da te.
> /mod-sanzioni mute member:@Luca durata:3d reason:spam ripetuto
> /mod-sanzioni mute member:@Luca hardmute:True vocale:scollega

### unmute
Toglie il ruolo del mute; se era un hardmute, ridà i ruoli tolti.

## Isolare una persona

Servono quando vuoi fermare qualcuno **prima** di decidere, senza farlo uscire.

### quarantena
Mette da parte i ruoli della persona e le dà solo quello di quarantena: resta nel server ma non può fare niente. A tempo o senza fine. Se qualche ruolo è più in alto di quello del bot, non può toglierlo e lo scrive nella risposta. Il ruolo di quarantena lo crea il bot da solo la prima volta.
> /mod-sanzioni quarantena member:@Luca durata:1d reason:account forse rubato

### libera
Fine della quarantena: toglie il ruolo e rimette quelli di prima.

### shadowban dai
La persona non vede più nessun canale tranne due dedicati, uno di testo e uno vocale: crede di essere nel server, ma parla con nessuno. A tempo o senza fine. Prima vanno scelti i due canali.
> /mod-sanzioni shadowban dai member:@Luca durata:7d reason:troll

### shadowban togli
Le ridà i ruoli e i canali di prima.

### shadowban canali
Sceglie i due canali dedicati, o li crea se non indichi niente. Se il canale scelto oggi è visibile a tutti, il bot avvisa e chiede conferma: da quel momento `@everyone` non lo vedrà più.
> /mod-sanzioni shadowban canali testo:#sala-vuota

## Soprannomi

### nick
Cambia il soprannome di un membro; senza `nuovo` lo riporta al nome vero. Utile per nomi offensivi o illeggibili. Non funziona su chi ha un ruolo più alto del bot, né sul proprietario del server.
> /mod-sanzioni nick membro:@Luca nuovo:Luca

## Opzioni delle sanzioni

Le impostazioni valgono per tutto il server. Si guardano una volta, all'inizio.

### opzioni imposta
Il pannello generale. Senza opzioni mostra come è impostato adesso. Qui decidi quanti giorni di messaggi cancella un ban, la durata del timeout quando non la scrivi, se il motivo è obbligatorio, se nel messaggio privato compare «Staff» al posto del tuo nome, se chiedere conferma prima di punire, se creare un caso anche per ban e timeout fatti dal menu di Discord, e quando avvisare lo staff.
> /mod-sanzioni opzioni imposta motivo_obbligatorio:True conferma:True
> /mod-sanzioni opzioni imposta durata_timeout:1h avviso_warn:3

### opzioni dm
Per ogni tipo di sanzione decide se la persona riceve il messaggio privato. Con `testo:True` si apre una finestra per scrivere il testo; lasciarla vuota rimette quello di base.
> /mod-sanzioni opzioni dm azione:Ban attivo:True testo:True

### opzioni avvisi
Manda gli avvisi in un canale invece che in privato: comodo se tanti hanno i messaggi privati chiusi. Senza canale si torna al privato. Il bot deve poter scrivere e mettere embed lì.
> /mod-sanzioni opzioni avvisi canale:#avvisi-sanzioni

### opzioni azioni
Dà a un ruolo **una sola** azione, per esempio solo il timeout ai moderatori in prova. Senza opzioni mostra chi ha già cosa. Restano sempre i controlli di gerarchia. Con `togli:True` e senza azione gliele toglie tutte.
> /mod-sanzioni opzioni azioni ruolo:@Mod in prova azione:timeout

### opzioni muto
Sceglie il ruolo del mute o ne crea uno. Con `aggiorna:True` rimette il blocco su tutti i canali: da fare quando ne hai creati di nuovi. Alla fine dice quanti canali ha sistemato e quanti no.
> /mod-sanzioni opzioni muto aggiorna:True

### opzioni memoria
Tre registri, **spenti di base** perché sono dati personali: i nomi usati negli ultimi 90 giorni; soprannome e mute vocale ridati a chi esce e rientra entro 30 giorni; gli ultimi 100 messaggi del canale salvati insieme a una sanzione (30 giorni).
> /mod-sanzioni opzioni memoria nomi:True persistenza:True

### opzioni aspetto
Cambia colore e icona con cui un tipo di caso appare nel log. È solo estetica.
> /mod-sanzioni opzioni aspetto tipo:ban colore:#C24A3A

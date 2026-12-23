Il controllo automatico dei messaggi: parole vietate, insulti, immagini sospette, punteggi e registro di ciò che è successo. I filtri uno per uno (spam, maiuscole, link…) sono in [`/admin-automod-filtri`](Gruppo-admin-automod-filtri.md).

## Situazione

### status
Tutti i filtri con lo stato e le soglie. Il primo da aprire quando qualcosa non torna.

### log-channel
Il canale dove il bot scrive ogni intervento. **Consigliato**: è lì che ti accorgi se un filtro esagera.
> /admin-automod log-channel channel:#log-automod

### avviso
Se la persona riceve un messaggio privato quando il suo viene cancellato, e con quale testo. `-` rimette quello di base.
> /admin-automod avviso attivo:True testo:Ciao {utente}, in {canale} hai infranto: {regole}

### mute-duration
Quanto dura il timeout quando un filtro ha «mute» tra le azioni.
> /admin-automod mute-duration seconds:600

### sync
Riallinea le regole con l'AutoMod di Discord. Serve se qualcuno le ha toccate a mano dalle impostazioni del server.

## Parole vietate

Le blocca Discord **prima** che il messaggio compaia. Discord permette al massimo 1000 parole per regola: se si supera, il bot avvisa.

### parole add
Aggiunge una parola. `modo` decide se vale da sola o anche dentro altre parole: attenzione, «dentro» prende anche parole innocue.
> /admin-automod parole add word:truffa modo:parola intera

### parole remove
La toglie.
> /admin-automod parole remove word:truffa

### parole list
Tutte le parole vietate; se sono tante arriva un file.

## Insulti d'odio

Una lista di base in italiano e inglese, che riconosce anche i trucchi (cifre al posto delle lettere, spazi, accenti).

### odio stato
Cosa è acceso e con quali soglie.

### odio base
Accende o spegne la lista di base. Per spegnerla bisogna confermare.
> /admin-automod odio base attiva:True

### odio parola
Aggiunge una parola tua, o segna come **lecita** una che viene bloccata per sbaglio.
> /admin-automod odio parola lista:parole lecite azione:aggiungi testo:scunthorpe

### odio prova
Scrivi una frase e vedi se scatterebbe, e per quale parola. Non punisce nessuno.
> /admin-automod odio prova testo:questa è una prova

### odio blocco
Ferma la frase prima della pubblicazione, tramite l'AutoMod di Discord, con un tuo messaggio per chi la scrive.
> /admin-automod odio blocco attivo:True messaggio:Qui non si scrivono insulti.

### odio richiami
Quanti richiami, in quanti minuti, prima del timeout, e quanto dura.
> /admin-automod odio richiami richiami:3 minuti:60 timeout:60

### odio nomi
Controlla anche i nomi di chi entra o li cambia. In più può togliere i simboli messi per stare in cima all'elenco e le lettere decorative. Con `applica_ora:True` pulisce chi è già dentro, fino a 1000 per volta.
> /admin-automod odio nomi attiva:True dehoist:True

## Regole su misura

### regole
Apre il pannello per scrivere regole tue: **se** succede questo (parola, link, ruolo, età dell'account, orario…) **allora** fai quello. Per i casi che i filtri pronti non coprono.

### liste
Liste di parole o domini con un nome, da riusare in più regole.

### gruppo
Accende o spegne in un colpo tutte le regole di un gruppo, per esempio solo durante un evento.
> /admin-automod gruppo nome:evento attivo:True

### calore
Ogni infrazione dà punti che calano col tempo; alla soglia scatta il timeout. Punisce chi insiste, non chi sbaglia una volta. In un canale fermo da un po' i punti possono pesare di più.
> /admin-automod calore attivo:True soglia:100 calo:10 timeout_minuti:30

## Immagini e account rubati

### immagini
Riconosce le immagini delle truffe più diffuse e decide se cancellare, avvisare o mettere in timeout. `account_rubato` ferma chi manda all'improvviso lo stesso messaggio in tanti canali: di solito è un account preso da un ladro.
> /admin-automod immagini filtro:True azione:cancella canale_log:#log-automod

## Chi è escluso

Valgono per i filtri avanzati. Lo staff conviene sempre escluderlo.

### esenzioni role-add
Chi ha questo ruolo non viene controllato.
> /admin-automod esenzioni role-add role:@Staff

### esenzioni role-remove
Il ruolo torna sotto controllo.

### esenzioni channel-add
In questo canale i filtri non agiscono, per esempio nel canale dello staff.
> /admin-automod esenzioni channel-add channel:#staff

### esenzioni channel-remove
Il canale torna sotto controllo.

## Pulizia programmata

### pulizia
Svuota un canale ogni tot tempo: tutto, o solo bot, link, inviti o allegati. I messaggi fissati restano, se non dici il contrario. Il primo giro parte dopo un intero intervallo, non subito.
> /admin-automod pulizia canale:#comandi-bot ogni:6h tipo:bot

## Registro

### violazioni
Tutte le infrazioni di una persona, con il numero di ognuna.
> /admin-automod violazioni utente:@Luca

### riepilogo
La situazione del server: quante violazioni per tipo, o le più recenti.
> /admin-automod riepilogo vista:violazioni giorni:7

### violazione-togli
Toglie una voce sbagliata dal registro. Non cambia la scala delle punizioni: quella si azzera con `/admin-sicurezza escalation reset`.
> /admin-automod violazione-togli numero:57

### azzera
Fa ripartire da zero un contatore delle regole, per tutti o per una persona. Il registro resta.
> /admin-automod azzera contatore:spam utente:@Luca

La memoria dello staff: ogni sanzione ha un numero, un motivo e un autore. Da qui si legge lo storico, si corregge un errore, si aggiungono prove e note. Le note non le vede mai la persona interessata.

## Conoscere una persona

### scheda
Tutto in una schermata: quando è nata l'iscrizione, quando è entrata, casi, note e rischio. Funziona anche con l'ID di chi non è più nel server. È la stessa del menu col tasto destro «Scheda moderazione».
> /mod-casi scheda utente:@Luca

### rischio
Un punteggio con i motivi scritti accanto (account nuovo, avvisi recenti…). **Aiuta a decidere e basta**: il bot non punisce nessuno per il punteggio.

### nomi
I nomi e i soprannomi usati negli ultimi 90 giorni. Bisogna averlo acceso prima con `/mod-sanzioni opzioni memoria nomi:True`.

### membri
Cerca tra i membri con più filtri insieme: nome, ruolo, in vocale o no, bot, data d'ingresso, età dell'account. Con `esporta:True` ti dà anche un file CSV.
> /mod-casi membri account_piu_giovane_di:7d
> /mod-casi membri ruolo:@Membro in_vocale:True

### invito
Prima di cliccare un link d'invito sospetto, guarda qui: dice a quale server porta, in che canale e chi l'ha creato.
> /mod-casi invito codice:discord.gg/abc123

## I casi

### caso vedi
Tutto su un caso: chi, a chi, quando, perché, quanto dura, prove.
> /mod-casi caso vedi case_number:42

### caso storico
Tutti i casi di una persona dal più recente, anche di un tipo solo.
> /mod-casi caso storico member:@Luca

### caso attive
Le sanzioni che stanno ancora correndo, con l'ora di fine: tempban, timeout, mute e canali bloccati a tempo.

### caso motivo
Corregge il motivo. Utile quando hai punito in fretta e vuoi scriverlo bene dopo.
> /mod-casi caso motivo case_number:42 reason:spam di link a un altro server

### caso durata
Allunga o accorcia un tempban, un timeout o un mute **ancora in corso**. La nuova durata parte da adesso.
> /mod-casi caso durata case_number:42 durata:2d

### caso prova
Allega un'immagine, un PDF o un TXT (fino a 10 MB, al massimo 5 per caso). Senza file mostra le prove che ci sono; PDF e TXT si scaricano solo dal pannello web.
> /mod-casi caso prova numero:42 file:(file)

### caso chat
Gli ultimi messaggi del canale nel momento della sanzione, come file visibile solo a te. Vale se il registro della chat era acceso (`/mod-sanzioni opzioni memoria`).

### caso registra
Scrive un caso **senza fare niente** alla persona: per sanzioni date a voce, con un altro bot o prima di avere iYokai. Con `a_nome_di` lo attribuisci al moderatore che l'ha decisa.
> /mod-casi caso registra utente:@Luca tipo:Warn reason:richiamo fatto a voce

### caso nascondi
Il caso resta, ma non conta più in avvisi e classifiche. Con `nascosto:False` torna a contare. È la scelta giusta per un errore, meglio di eliminarlo.

### caso elimina
Cancella il caso per sempre.

### caso esporta
Un file di testo con casi e note di una persona, per esempio per discuterne tra staff.

### caso classifica-staff
Quante azioni ha fatto ogni moderatore, a 7, 30 e 90 giorni. Con `moderatore` si vede il dettaglio di uno solo.

### carico
Come è distribuito il lavoro tra lo staff e quali turni converrebbero, guardando gli ultimi giorni. Lo vedono solo gli amministratori e non è una classifica.
> /mod-casi carico giorni:30

## Avvisi accumulati

### avvisi elenco
Tutti gli avvisi che contano ancora, di tutto il server, a pagine.

### avvisi classifica
Chi ne ha di più. Utile per capire dove intervenire.

### avvisi togli
Ne toglie uno solo, con il numero del caso.
> /mod-casi avvisi togli case_number:42

### avvisi azzera
Toglie tutti quelli di una persona: per ripartire da zero dopo un periodo buono.

### avvisi azzera-tutti
Toglie quelli di **tutto il server**. Per sicurezza devi scrivere quanti sono adesso: il numero è in `/mod-casi avvisi elenco`.
> /mod-casi avvisi azzera-tutti conferma:37

## Note dello staff

Appunti privati: «ne abbiamo parlato, è tranquillo», «attenzione, account doppio di…».

### nota aggiungi
Scrive una nota, anche con un file.
> /mod-casi nota aggiungi member:@Luca note:ha chiarito in vocale, tutto ok

### nota elenca
Le note di una persona, con il numero di ognuna.

### nota modifica
Cambia il testo di una nota, con il numero preso dall'elenco.

### nota rimuovi
Toglie una nota sola.

### nota svuota
Le toglie tutte a quella persona.

## Motivi pronti

Si scrivono una volta e compaiono come suggerimento nel campo «motivo» di ogni comando. Ogni motivo può proporre la sua sanzione, da dare con `/mod-sanzioni applica`.

### motivi aggiungi
Nome breve, testo completo, quanto è grave e, se vuoi, la sanzione consigliata.
> /mod-casi motivi aggiungi nome:spam testo:Spam o pubblicità non richiesta severita:Media azione:Timeout durata:1h

### motivi modifica
Cambia solo le parti che scrivi; il resto rimane.

### motivi elenco
Tutti i motivi pronti del server, con la sanzione che propongono.

### motivi togli
Lo toglie dai suggerimenti. I casi già scritti con quel motivo non cambiano.

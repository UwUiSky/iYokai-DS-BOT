Messaggi con cui i membri scelgono i propri ruoli: reazioni, bottoni o tendina. Ogni menu ha un numero (ID), che si vede con `elenco` e serve agli altri comandi.

## Creare un menu

### guidata
Il modo più facile: il bot chiede tipo, testo, canale, ruoli ed emoji un passo alla volta.

### modello
Un menu pronto: verifica, notifiche, colori o interessi. Tu scegli solo i ruoli.
> /admin-ruoli-menu modello modello:notifiche ruoli:🔔 @Annunci; 🎮 @Eventi

### crea
Tutto a mano, in un comando. I **comportamenti**: `normal` libero; `unique` uno solo per volta; `verify` si prende e non si toglie; `drop` toglie soltanto; `reversed` al contrario (premere toglie, togliere dà); `binding` il primo scelto resta per sempre; `temp` scade dopo i minuti scelti; `lock` il menu è fermo.
> /admin-ruoli-menu crea title:Scegli i tuoi giochi mode:Button channel:#ruoli

### canale
Crea un canale fatto apposta: tutti leggono, scrive solo il bot.
> /admin-ruoli-menu canale nome:ruoli

## Le opzioni del menu

### aggiungi
Una voce in più, con emoji, scritta e, se vuoi, posti limitati. Il messaggio si aggiorna da solo.
> /admin-ruoli-menu aggiungi menu_id:3 role:@Gamer emoji:🎮 label:Gamer

### aggiungi-molti
Tante voci insieme, separate da punto e virgola.
> /admin-ruoli-menu aggiungi-molti menu_id:3 coppie:🎮 @Gamer; 🎨 @Artista

### opzione
Cambia emoji, scritta, colore o posto di una voce.
> /admin-ruoli-menu opzione menu_id:3 ruolo:@Gamer posto:1

### ruoli-extra
Una voce che dà più ruoli insieme, fino a 5.
> /admin-ruoli-menu ruoli-extra menu_id:3 ruolo:@Gamer extra:@Notifiche giochi

### togli
Toglie una voce. Chi ha già il ruolo lo tiene.
> /admin-ruoli-menu togli menu_id:3 role:@Gamer

## Regole e aspetto

### modifica
Titolo, testo, comportamento, minimo e massimo di ruoli, risposta a chi sceglie, scadenza, contatori. Cambiare **tipo** ripubblica il messaggio.
> /admin-ruoli-menu modifica menu_id:3 titolo:I tuoi giochi massimo:3

### immagine
Un'immagine nel messaggio, da file o da indirizzo.
> /admin-ruoli-menu immagine menu_id:3 allegato:(file)

### accesso
Chi può usare il menu e chi no.
> /admin-ruoli-menu accesso menu_id:3 elenco:ammesso ruolo:@Livello 10

### gruppo
Più menu legati: tra tutti si tiene **un solo** ruolo. Utile quando i colori sono più di 25.
> /admin-ruoli-menu gruppo menu_id:3 nome:colori

### colori
Usa un menu `unique` come tavolozza per il colore del nome.
> /admin-ruoli-menu colori menu_id:3

### personale
Permette a un membro di avere un ruolo tutto suo, con nome e colore scelti da lui. Un bel premio per i boost.
> /admin-ruoli-menu personale membro:@Luca

## Sistemare e togliere

### elenco
Tutti i menu con il loro ID.

### sposta
Attacca un menu a reazioni a un messaggio già scritto, anche tuo.
> /admin-ruoli-menu sposta menu_id:3 messaggio_id:123456789012345678

### ripara
Rimette le reazioni del bot se qualcuno le ha tolte.
> /admin-ruoli-menu ripara menu_id:3

### elimina
Elimina il menu. Con `tieni_messaggio:True` il messaggio resta ma non dà più ruoli.
> /admin-ruoli-menu elimina menu_id:3

### svuota
Elimina tutti i menu, del server o di un canale. Senza conferma dice solo quanti sono.
> /admin-ruoli-menu svuota canale:#ruoli conferma:True

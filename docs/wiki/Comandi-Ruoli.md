<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

# Comandi: Ruoli

36 comandi. Come si configura e si usa: [Ruoli](Ruoli.md). Come leggere le schede: [Come si leggono i comandi](Come-si-leggono-i-comandi.md).

| Comando | Cosa fa |
|---|---|
| [`/admin-ruoli auto aggiungi`](#admin-ruoli-auto-aggiungi) | Aggiungi un ruolo dato in automatico a chi entra. |
| [`/admin-ruoli auto elenco`](#admin-ruoli-auto-elenco) | Mostra i ruoli automatici del server. |
| [`/admin-ruoli auto ricorda`](#admin-ruoli-auto-ricorda) | Ridai i ruoli a chi esce e rientra entro un certo tempo. |
| [`/admin-ruoli auto ricorda-ruoli`](#admin-ruoli-auto-ricorda-ruoli) | Scegli quali ruoli si ridanno a chi rientra e quali mai. |
| [`/admin-ruoli auto sincronizza`](#admin-ruoli-auto-sincronizza) | Dai i ruoli automatici anche ai membri già nel server. |
| [`/admin-ruoli auto togli`](#admin-ruoli-auto-togli) | Togli un ruolo dato in automatico a chi entra. |
| [`/admin-ruoli azzera`](#admin-ruoli-azzera) | Togli tutti i ruoli a un membro, con conferma. |
| [`/admin-ruoli crea`](#admin-ruoli-crea) | Crea un ruolo nuovo. |
| [`/admin-ruoli dai`](#admin-ruoli-dai) | Dai uno o più ruoli a un membro, anche per un tempo. |
| [`/admin-ruoli diagnosi`](#admin-ruoli-diagnosi) | Scopri perché il bot non riesce a dare un ruolo. |
| [`/admin-ruoli massa`](#admin-ruoli-massa) | Dai o togli un ruolo a molti membri insieme, con filtri. |
| [`/admin-ruoli massa-ferma`](#admin-ruoli-massa-ferma) | Ferma l'operazione di massa in corso. |
| [`/admin-ruoli modifica`](#admin-ruoli-modifica) | Cambia nome, colore e opzioni di un ruolo. |
| [`/admin-ruoli scelta`](#admin-ruoli-scelta) | Ruoli che i membri si prendono da soli con /utility ruolo. |
| [`/admin-ruoli togli`](#admin-ruoli-togli) | Togli uno o più ruoli a un membro, anche per un tempo. |
| [`/admin-ruoli vocale`](#admin-ruoli-vocale) | Un ruolo per chi è in un canale vocale. |
| [`/admin-ruoli-menu accesso`](#admin-ruoli-menu-accesso) | Limita un menu a certi ruoli o escludine altri. |
| [`/admin-ruoli-menu aggiungi`](#admin-ruoli-menu-aggiungi) | Aggiungi un'opzione a un role menu. |
| [`/admin-ruoli-menu aggiungi-molti`](#admin-ruoli-menu-aggiungi-molti) | Aggiungi a un menu più coppie emoji-ruolo in un colpo solo. |
| [`/admin-ruoli-menu canale`](#admin-ruoli-menu-canale) | Crea un canale per i menu dei ruoli: tutti leggono, scrive solo il bot. |
| [`/admin-ruoli-menu colori`](#admin-ruoli-menu-colori) | Usa i ruoli di un menu «unique» come tavolozza dei colori del nome. |
| [`/admin-ruoli-menu crea`](#admin-ruoli-menu-crea) | Crea un nuovo role menu. |
| [`/admin-ruoli-menu elenco`](#admin-ruoli-menu-elenco) | Mostra i menu di ruoli del server, con gli ID. |
| [`/admin-ruoli-menu elimina`](#admin-ruoli-menu-elimina) | Elimina un role menu. |
| [`/admin-ruoli-menu gruppo`](#admin-ruoli-menu-gruppo) | Collega più menu: tra tutti si tiene un solo ruolo. Nome vuoto: scollega. |
| [`/admin-ruoli-menu guidata`](#admin-ruoli-menu-guidata) | Crea un menu dei ruoli a passi: tipo, testo, canale, ruoli ed emoji. |
| [`/admin-ruoli-menu immagine`](#admin-ruoli-menu-immagine) | Metti un'immagine dentro il messaggio del menu (allegato o indirizzo). |
| [`/admin-ruoli-menu modello`](#admin-ruoli-menu-modello) | Crea un menu da un modello pronto: verifica, notifiche, colori, interessi. |
| [`/admin-ruoli-menu modifica`](#admin-ruoli-menu-modifica) | Cambia titolo, descrizione o comportamento di un menu già pubblicato. |
| [`/admin-ruoli-menu opzione`](#admin-ruoli-menu-opzione) | Cambia emoji, etichetta, descrizione, colore o posto di un'opzione di un menu. |
| [`/admin-ruoli-menu personale`](#admin-ruoli-menu-personale) | Concedi o togli a un membro il ruolo personale (nome e colore scelti da lui). |
| [`/admin-ruoli-menu ripara`](#admin-ruoli-menu-ripara) | Rimetti le reazioni del bot su un menu a reazioni se qualcuno le ha tolte. |
| [`/admin-ruoli-menu ruoli-extra`](#admin-ruoli-menu-ruoli-extra) | Una opzione di un menu dà anche altri ruoli (al massimo 5 in tutto). |
| [`/admin-ruoli-menu sposta`](#admin-ruoli-menu-sposta) | Aggancia o sposta un menu a reazioni su un messaggio già scritto. |
| [`/admin-ruoli-menu svuota`](#admin-ruoli-menu-svuota) | Elimina tutti i menu di ruoli del server, o di un canale. |
| [`/admin-ruoli-menu togli`](#admin-ruoli-menu-togli) | Rimuovi un'opzione da un role menu. |

## admin-ruoli

### /admin-ruoli auto aggiungi

Aggiungi un ruolo dato in automatico a chi entra.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli auto aggiungi ruolo:@ruolo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | sì | Il ruolo da dare a chi entra (ruolo) |  |
| `ritardo_minuti` | no | Attesa prima di darlo (0 = subito, al massimo 7 giorni) (numero intero) | da 0 a 10080 |
| `solo_con` | no | Dallo solo a chi ha già questo ruolo (ruolo) |  |
| `non_con` | no | Non darlo a chi ha questo ruolo (ruolo) |  |
| `ridai_se_tolto` | no | Se qualcuno lo toglie, il bot lo ridà (sì o no) |  |

**Quando dice di no, o avvisa:**

- Questo server ha già … ruoli automatici: togline uno prima.

### /admin-ruoli auto elenco

Mostra i ruoli automatici del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli auto elenco`

### /admin-ruoli auto ricorda

Ridai i ruoli a chi esce e rientra entro un certo tempo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli auto ricorda attivo:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | sì | Ricordare i ruoli di chi esce? (sì o no) |  |
| `giorni` | no | Entro quanti giorni dal rientro (al massimo 30) (numero intero) | da 1 a 30 |

### /admin-ruoli auto ricorda-ruoli

Scegli quali ruoli si ridanno a chi rientra e quali mai.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli auto ricorda-ruoli elenco:ammessi azione:aggiungi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `elenco` | sì | Ammessi: si ricordano solo questi. Esclusi: questi non si ridanno mai (testo) | scegli tra: ammessi, esclusi |
| `azione` | sì | Aggiungere, togliere o svuotare l'elenco (testo) | scegli tra: aggiungi, togli, svuota |
| `ruolo` | no | Il ruolo (non serve per svuotare) (ruolo) |  |

**Quando dice di no, o avvisa:**

- Scegli un ruolo.
- Questo ruolo non si può ricordare.
- Il ruolo di mute si ridà sempre: non si può escludere.
- L'elenco ha già … ruoli: togline uno.

### /admin-ruoli auto sincronizza

Dai i ruoli automatici anche ai membri già nel server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli auto sincronizza`

**Quando dice di no, o avvisa:**

- Una sincronizzazione è già in corso.
- Non ci sono ruoli automatici da dare.

### /admin-ruoli auto togli

Togli un ruolo dato in automatico a chi entra.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli auto togli ruolo:@ruolo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | sì | Il ruolo da non dare più (ruolo) |  |

### /admin-ruoli azzera

Togli tutti i ruoli a un membro, con conferma.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli azzera membro:@utente`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | A chi togliere tutti i ruoli (membro) |  |
| `motivo` | no | Il motivo, finisce nel registro di Discord (testo) | da 1 a 400 caratteri |

**Quando dice di no, o avvisa:**

- Questo membro è pari o sopra di te: non puoi togliergli i ruoli.
- Non c'è nessun ruolo che il bot possa togliere a questo membro.

### /admin-ruoli crea

Crea un ruolo nuovo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli crea nome:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il nome del ruolo (testo) | da 1 a 100 caratteri |
| `colore` | no | Colore, es. #FF8800 (testo) | da 4 a 7 caratteri |
| `menzionabile` | no | Tutti possono menzionarlo? (sì o no) |  |
| `separato` | no | Mostrato a parte nella lista dei membri? (sì o no) |  |

**Quando dice di no, o avvisa:**

- Il server ha già … ruoli, il massimo di Discord.
- Discord ha rifiutato: …

### /admin-ruoli dai

Dai uno o più ruoli a un membro, anche per un tempo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli dai membro:@utente ruolo:@ruolo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | A chi dare i ruoli (membro) |  |
| `ruolo` | sì | Il ruolo da dare (ruolo) |  |
| `ruolo2` | no | Un secondo ruolo (ruolo) |  |
| `ruolo3` | no | Un terzo ruolo (ruolo) |  |
| `durata` | no | Per quanto tempo, es. 2h o 7d (vuoto = per sempre, al massimo 30d) (testo) | da 2 a 10 caratteri |
| `motivo` | no | Il motivo, finisce nel registro di Discord (testo) | da 1 a 400 caratteri |

**Quando dice di no, o avvisa:**

- Non c'è niente da cambiare: il membro è già così.
- Discord ha rifiutato: …

### /admin-ruoli diagnosi

Scopri perché il bot non riesce a dare un ruolo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli diagnosi ruolo:@ruolo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | sì | Il ruolo da controllare (ruolo) |  |

### /admin-ruoli massa

Dai o togli un ruolo a molti membri insieme, con filtri.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli massa azione:dai ruolo:@ruolo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Dare o togliere (testo) | scegli tra: dai, togli, esporta l'elenco |
| `ruolo` | sì | Il ruolo (con «esporta l'elenco»: solo chi lo ha) (ruolo) |  |
| `chi` | no | Tutti, solo gli umani o solo i bot (testo) | scegli tra: tutti, umani, bot |
| `con_ruolo` | no | Solo chi ha questo ruolo (ruolo) |  |
| `senza_ruolo` | no | Solo chi non ha questo ruolo (ruolo) |  |
| `entrati_dopo` | no | Solo chi è entrato da questa data (AAAA-MM-GG) (testo) | da 10 a 10 caratteri |
| `entrati_prima` | no | Solo chi è entrato prima di questa data (AAAA-MM-GG) (testo) | da 10 a 10 caratteri |
| `canale_avviso` | no | Dove scrivere a fine lavoro (vuoto = qui) (canale) | tipo: testo, annunci |
| `formato` | no | Solo per «esporta l'elenco»: csv, txt o json (di base csv) (testo) | scegli tra: csv, txt, json |

**Quando dice di no, o avvisa:**

- C'è già un'operazione di massa in corso: aspetta o fermala con `/admin-ruoli massa-ferma`.
- Nessun membro da cambiare con questi filtri.
- Sono … membri: il massimo per un'operazione è …. Usa i filtri per dividerla.
- In questo server sono già partite … operazioni di massa nell'ultima ora: riprova più tardi.
- errore inatteso
- troppi errori di fila (ultimo: …)
- Nessun membro corrisponde ai filtri.

### /admin-ruoli massa-ferma

Ferma l'operazione di massa in corso.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli massa-ferma`

**Quando dice di no, o avvisa:**

- Non c'è nessuna operazione di massa in corso.

### /admin-ruoli modifica

Cambia nome, colore e opzioni di un ruolo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli modifica ruolo:@ruolo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | sì | Il ruolo da cambiare (ruolo) |  |
| `nome` | no | Il nome nuovo (testo) | da 1 a 100 caratteri |
| `colore` | no | Colore nuovo, es. #FF8800 (testo) | da 4 a 7 caratteri |
| `menzionabile` | no | Tutti possono menzionarlo? (sì o no) |  |
| `separato` | no | Mostrato a parte nella lista dei membri? (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non posso cambiarlo: …
- Scegli almeno una cosa da cambiare.
- Discord ha rifiutato: …

### /admin-ruoli scelta

Ruoli che i membri si prendono da soli con /utility ruolo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli scelta azione:aggiungi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: aggiungi, rimuovi, svuota, elenco |
| `ruolo` | no | Il ruolo (per aggiungi e rimuovi) (ruolo) |  |

**Quando dice di no, o avvisa:**

- Indica il ruolo.
- Ci sono già … ruoli a scelta: togline uno prima.

### /admin-ruoli togli

Togli uno o più ruoli a un membro, anche per un tempo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli togli membro:@utente ruolo:@ruolo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | A chi togliere i ruoli (membro) |  |
| `ruolo` | sì | Il ruolo da togliere (ruolo) |  |
| `ruolo2` | no | Un secondo ruolo (ruolo) |  |
| `ruolo3` | no | Un terzo ruolo (ruolo) |  |
| `durata` | no | Per quanto tempo, es. 2h o 7d (vuoto = per sempre, al massimo 30d) (testo) | da 2 a 10 caratteri |
| `motivo` | no | Il motivo, finisce nel registro di Discord (testo) | da 1 a 400 caratteri |

**Quando dice di no, o avvisa:**

- Non c'è niente da cambiare: il membro è già così.
- Discord ha rifiutato: …

### /admin-ruoli vocale

Un ruolo per chi è in un canale vocale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli vocale azione:aggiungi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Aggiungere, togliere o vedere i ruoli vocali (testo) | scegli tra: aggiungi, togli, elenco |
| `canale` | no | Il canale vocale (canale) | tipo: vocale, palco |
| `ruolo` | no | Il ruolo da dare a chi è nel canale (serve per aggiungere) (ruolo) |  |

**Quando dice di no, o avvisa:**

- Scegli il canale vocale.
- Canale scollegato.
- Quel canale non aveva un ruolo.
- Scegli il ruolo da dare.
- Questo server ha già … ruoli vocali: toglierne uno.

## admin-ruoli-menu

### /admin-ruoli-menu accesso

Limita un menu a certi ruoli o escludine altri.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli-menu accesso menu_id:10 elenco:ammesso`
- **Modulo da accendere:** Role Menus (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `menu_id` | sì | ID del menu (numero intero) |  |
| `elenco` | sì | Ammessi: solo chi ha uno di questi ruoli. Esclusi: chi ne ha uno non può usare il menu (testo) | scegli tra: ammesso, escluso |
| `ruolo` | no | Il ruolo da aggiungere o togliere (non serve per svuotare) (ruolo) |  |
| `azione` | no | Aggiungere o togliere il ruolo dall'elenco (testo) | scegli tra: aggiungi, togli, svuota |

**Quando dice di no, o avvisa:**

- Nessun role menu trovato con questo ID in questo server.
- Scegli un ruolo.
- L'elenco ha già … ruoli: togline uno.

### /admin-ruoli-menu aggiungi

Aggiungi un'opzione a un role menu.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli-menu aggiungi menu_id:10 role:@ruolo`
- **Modulo da accendere:** Role Menus (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `menu_id` | sì | ID del menu (mostrato da /admin-ruoli-menu crea) (numero intero) |  |
| `role` | sì | Il ruolo da assegnare (ruolo) |  |
| `emoji` | no | Emoji (obbligatoria per reaction/button) (testo) | da 1 a 60 caratteri |
| `label` | no | Etichetta del bottone/opzione (obbligatoria per button/select) (testo) | da 1 a 80 caratteri |
| `max_membri` | no | Posti limitati: quanti membri al massimo possono avere il ruolo da questo menu (numero intero) | da 1 a 1000000 |
| `colore` | no | Colore del bottone (testo) | scegli tra: blu, grigio, verde, rosso |
| `descrizione` | no | Riga sotto l'opzione nella tendina (massimo 100 caratteri) (testo) | da 0 a 100 caratteri |
| `emoji_esterna` | no | Emoji di un server dove il bot non c'è (menu a reazioni): la reazione la metti tu (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nessun role menu trovato con questo ID in questo server.
- La modalità **…** richiede un'emoji.
- La modalità **…** richiede un'etichetta.
- Limite di opzioni raggiunto per la modalità **…**.
- Quella non è un'emoji valida: scrivi un'emoji (🎮) oppure una personalizzata nel formato <:nome:id>.
- Non vedo quell'emoji personalizzata: il bot deve essere nel server a cui appartiene.
- Questo menu non esiste più.
- L'opzione … non è stata aggiunta. …

### /admin-ruoli-menu aggiungi-molti

Aggiungi a un menu più coppie emoji-ruolo in un colpo solo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli-menu aggiungi-molti menu_id:10 coppie:testo`
- **Modulo da accendere:** Role Menus (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `menu_id` | sì | ID del menu (numero intero) |  |
| `coppie` | sì | Coppie «emoji ruolo» separate da punto e virgola, per esempio: 🎮 @Gamer; 🎨 @Artista (testo) | da 1 a 1500 caratteri |

**Quando dice di no, o avvisa:**

- Nessun menu con quell'ID.
- Il menu non ha posto per … opzioni in più.
- Uno dei ruoli non esiste più.
- Per «…» serve un'emoji.
- Nessuna opzione aggiunta. …
- Non vedo l'emoji personalizzata di «…»: il bot deve essere nel suo server.

### /admin-ruoli-menu canale

Crea un canale per i menu dei ruoli: tutti leggono, scrive solo il bot.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli-menu canale`
- **Modulo da accendere:** Role Menus (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | no | Il nome del canale (massimo 100 caratteri) (testo) | da 1 a 100 caratteri |
| `categoria` | no | La categoria in cui metterlo (facoltativa) (canale) | tipo: categoria |

**Quando dice di no, o avvisa:**

- Per creare un canale servono i permessi «Gestire i canali», a te e al bot.
- Non c'è più posto: un server ha al massimo 500 canali, una categoria 50.
- Discord non ha creato il canale: riprova.

### /admin-ruoli-menu colori

Usa i ruoli di un menu «unique» come tavolozza dei colori del nome.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli-menu colori menu_id:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `menu_id` | sì | ID del menu (comportamento unique) (numero intero) |  |
| `attivo` | no | Sì: è la tavolozza; no: non lo è più (sì o no) |  |

### /admin-ruoli-menu crea

Crea un nuovo role menu.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli-menu crea title:testo mode:Reaction`
- **Modulo da accendere:** Role Menus (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `title` | sì | Titolo del menu (testo) | da 1 a 256 caratteri |
| `mode` | sì | Modalità di interazione (testo) | scegli tra: Reaction, Button, Select menu |
| `description` | no | Descrizione facoltativa (testo) | da 0 a 2000 caratteri |
| `channel` | no | Canale dove pubblicare il menu (default: questo canale) (canale) | tipo: testo, annunci |
| `toggle` | no | Ri-cliccare/reagire toglie il ruolo? (solo bottone/reazione) (sì o no) |  |
| `max_selectable` | no | Quanti ruoli del menu si possono avere insieme (numero intero) | da 1 a 25 |
| `comportamento` | no | Come si comporta il menu (unique, verify, drop, reversed, binding, temp, lock) (testo) | scegli tra: normal, unique, verify, drop, reversed, binding, temp, lock |
| `durata_minuti` | no | Quanto dura il ruolo (solo comportamento temp) (numero intero) | da 1 a 43200 |
| `min_ruoli` | no | Quanti ruoli del menu restano sempre (almeno questi) (numero intero) | da 1 a 25 |
| `coppie` | no | testo (testo) | da 1 a 1500 caratteri |

**Quando dice di no, o avvisa:**

- Il minimo non può superare il massimo.
- Scegli un canale di testo valido.
- Menu creato (ID …). …
- Il comportamento «…» non funziona con questa modalità: vale solo per le ….
- Per il comportamento temp indica la durata del ruolo in minuti.
- Nessun menu con quell'ID.
- Il menu non ha posto per … opzioni in più.
- Uno dei ruoli non esiste più.
- Per «…» serve un'emoji.
- Nessuna opzione aggiunta. …
- Non vedo l'emoji personalizzata di «…»: il bot deve essere nel suo server.

### /admin-ruoli-menu elenco

Mostra i menu di ruoli del server, con gli ID.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli-menu elenco`
- **Modulo da accendere:** Role Menus (`/admin-bot setup attiva`)

### /admin-ruoli-menu elimina

Elimina un role menu.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli-menu elimina menu_id:10`
- **Modulo da accendere:** Role Menus (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `menu_id` | sì | ID del menu da eliminare (numero intero) |  |
| `tieni_messaggio` | no | Stacca il menu ma lascia il messaggio, senza più bottoni né reazioni che funzionano (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nessun role menu trovato con questo ID in questo server.
- Role menu eliminato dal database, ma non sono riuscito a cancellare il messaggio: cancellalo a mano.

### /admin-ruoli-menu gruppo

Collega più menu: tra tutti si tiene un solo ruolo. Nome vuoto: scollega.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli-menu gruppo menu_id:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `menu_id` | sì | ID del menu (numero intero) |  |
| `nome` | no | Nome del gruppo (vuoto: il menu esce dal gruppo) (testo) | da 0 a 40 caratteri |

### /admin-ruoli-menu guidata

Crea un menu dei ruoli a passi: tipo, testo, canale, ruoli ed emoji.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli-menu guidata`

### /admin-ruoli-menu immagine

Metti un'immagine dentro il messaggio del menu (allegato o indirizzo).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli-menu immagine menu_id:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `menu_id` | sì | ID del menu (numero intero) |  |
| `allegato` | no | L'immagine da mettere (file) |  |
| `indirizzo` | no | Oppure l'indirizzo di un'immagine (testo) | da 0 a 500 caratteri |
| `togli` | no | Togli l'immagine (sì o no) |  |

**Quando dice di no, o avvisa:**

- Questo menu sta su un messaggio di altri: non ci posso mettere un'immagine.
- Scegli una sola fonte: un allegato oppure un indirizzo (oppure «togli»).
- Non riesco a usare quell'immagine: formato non ammesso, troppo grande o indirizzo non raggiungibile.
- Nessun menu con quell'ID in questo server.

### /admin-ruoli-menu modello

Crea un menu da un modello pronto: verifica, notifiche, colori, interessi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli-menu modello modello:verifica ruoli:testo`
- **Modulo da accendere:** Role Menus (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `modello` | sì | Il modello da usare (testo) | scegli tra: verifica, notifiche, colori, interessi |
| `ruoli` | sì | I ruoli, separati da punto e virgola (menzioni o nomi); l'emoji davanti è facoltativa (testo) | da 1 a 1500 caratteri |
| `canale` | no | Dove pubblicarlo (se non lo indichi, questo canale) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Scegli un canale di testo valido.
- Menu non creato. …
- Nessun menu con quell'ID.
- Il menu non ha posto per … opzioni in più.
- Uno dei ruoli non esiste più.
- Per «…» serve un'emoji.
- Nessuna opzione aggiunta. …
- Non vedo l'emoji personalizzata di «…»: il bot deve essere nel suo server.

### /admin-ruoli-menu modifica

Cambia titolo, descrizione o comportamento di un menu già pubblicato.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli-menu modifica menu_id:10`
- **Modulo da accendere:** Role Menus (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `menu_id` | sì | ID del menu (lo mostra /admin-ruoli-menu elenco) (numero intero) |  |
| `titolo` | no | Nuovo titolo (testo) | da 1 a 256 caratteri |
| `descrizione` | no | Nuova descrizione (testo) | da 0 a 2000 caratteri |
| `comportamento` | no | Nuovo comportamento (testo) | scegli tra: normal, unique, verify, drop, reversed, binding, temp, lock |
| `durata_minuti` | no | Durata del ruolo (comportamento temp) (numero intero) | da 1 a 43200 |
| `massimo` | no | Quanti ruoli del menu si possono avere insieme (0 = nessun tetto) (numero intero) | da 0 a 25 |
| `minimo` | no | Quanti ruoli del menu restano sempre (0 = nessun minimo) (numero intero) | da 0 a 25 |
| `colore` | no | Colore del messaggio, per esempio #C24A3A (oppure «predefinito») (testo) | da 4 a 11 caratteri |
| `testo_guida` | no | Testo-guida della tendina (vuoto = quello di base) (testo) | da 0 a 150 caratteri |
| `risposta` | no | Risposta a chi prende un ruolo; {ruolo} diventa il ruolo (vuoto = quella di base) (testo) | da 0 a 200 caratteri |
| `avvisa` | no | Conferma in privato a chi usa il menu (bottoni e tendina) (sì o no) |  |
| `voce_azzera` | no | Tendina: aggiungi in fondo la voce «Togli tutti i ruoli» (sì o no) |  |
| `tipo` | no | Cambia il tipo del menu (da solo, senza altre modifiche): il messaggio si ripubblica (testo) | scegli tra: reazioni, bottoni, tendina |
| `scade_tra_ore` | no | Il menu si cancella da solo dopo questo tempo (0 = mai) (numero intero) | da 0 a 8760 |
| `contatori` | no | Mostra quanti membri ha ogni ruolo (si aggiorna al massimo ogni 5 minuti) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nessun role menu trovato con questo ID in questo server.
- Non hai indicato nulla da cambiare.
- Questo menu non esiste più.
- Il menu non è stato modificato: il messaggio non si aggiorna. …
- Il minimo non può superare il massimo.
- La durata serve solo al comportamento temp: scegli temp oppure togli la durata.
- Un menu agganciato a un messaggio di altri non cambia tipo.
- Il comportamento «…» non esiste nel nuovo tipo: cambialo prima.
- Il tipo non è cambiato. …
- Il colore va scritto come #RRGGBB, oppure «predefinito».
- La voce serve solo alle tendine.
- La tendina ha già 25 opzioni: toglierne una per fare posto.

### /admin-ruoli-menu opzione

Cambia emoji, etichetta, descrizione, colore o posto di un'opzione di un menu.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli-menu opzione menu_id:10 ruolo:@ruolo`
- **Modulo da accendere:** Role Menus (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `menu_id` | sì | ID del menu (numero intero) |  |
| `ruolo` | sì | Il ruolo dell'opzione da cambiare (ruolo) |  |
| `emoji` | no | Nuova emoji (testo) | da 1 a 60 caratteri |
| `etichetta` | no | Nuova etichetta (massimo 80 caratteri) (testo) | da 1 a 80 caratteri |
| `descrizione` | no | Nuova riga sotto l'opzione nella tendina (massimo 100 caratteri) (testo) | da 0 a 100 caratteri |
| `colore` | no | Nuovo colore del bottone (testo) | scegli tra: blu, grigio, verde, rosso |
| `posto` | no | Nuovo posto nel menu (1 = primo) (numero intero) | da 1 a 25 |

**Quando dice di no, o avvisa:**

- Nessun role menu trovato con questo ID in questo server.
- Non hai indicato nulla da cambiare.
- Quella non è un'emoji valida: scrivi un'emoji (🎮) oppure una personalizzata nel formato <:nome:id>.
- Non vedo quell'emoji personalizzata: il bot deve essere nel server a cui appartiene.
- Quel ruolo non è in questo menu.
- Il menu non è stato modificato. …

### /admin-ruoli-menu personale

Concedi o togli a un membro il ruolo personale (nome e colore scelti da lui).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli-menu personale membro:@utente`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Il membro (membro) |  |
| `togli` | no | Togli il permesso e cancella il suo ruolo personale (sì o no) |  |

**Quando dice di no, o avvisa:**

- Scegli un membro del server (non un bot).

### /admin-ruoli-menu ripara

Rimetti le reazioni del bot su un menu a reazioni se qualcuno le ha tolte.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli-menu ripara menu_id:10`
- **Modulo da accendere:** Role Menus (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `menu_id` | sì | ID del menu a reazioni (numero intero) |  |

**Quando dice di no, o avvisa:**

- Nessun role menu trovato con questo ID in questo server.
- Serve solo ai menu a reazioni.
- Non riesco a ripararlo. …

### /admin-ruoli-menu ruoli-extra

Una opzione di un menu dà anche altri ruoli (al massimo 5 in tutto).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli-menu ruoli-extra menu_id:10 ruolo:@ruolo extra:@ruolo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `menu_id` | sì | ID del menu (numero intero) |  |
| `ruolo` | sì | Il ruolo dell'opzione (ruolo) |  |
| `extra` | sì | Il ruolo in più (ruolo) |  |
| `togli` | no | Togli il ruolo in più invece di aggiungerlo (sì o no) |  |

**Quando dice di no, o avvisa:**

- Quel ruolo non è un'opzione del menu.
- Il ruolo in più deve essere diverso dal ruolo dell'opzione.
- Nessun menu con quell'ID in questo server.

### /admin-ruoli-menu sposta

Aggancia o sposta un menu a reazioni su un messaggio già scritto.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli-menu sposta menu_id:10 messaggio_id:testo`
- **Modulo da accendere:** Role Menus (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `menu_id` | sì | ID del menu a reazioni (numero intero) |  |
| `messaggio_id` | sì | ID del messaggio (tasto destro > Copia ID messaggio) (testo) | da 15 a 22 caratteri |
| `canale` | no | Il canale del messaggio (se non lo indichi, quello del menu) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Nessun role menu trovato con questo ID in questo server.
- Bottoni e tendina vivono solo sui messaggi del bot: si agganciano solo i menu a reazioni.
- Scegli un canale di testo valido.
- Questo menu non esiste più.
- Quel messaggio ha già un menu.
- Non trovo quel messaggio in quel canale.
- Il menu non è stato spostato. …

### /admin-ruoli-menu svuota

Elimina tutti i menu di ruoli del server, o di un canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli-menu svuota`
- **Modulo da accendere:** Role Menus (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Solo i menu di questo canale (se vuoto: tutto il server) (canale) | tipo: testo, annunci |
| `conferma` | no | Scrivi sì per eliminare davvero; senza, vedi solo quanti sono (sì o no) |  |

**Quando dice di no, o avvisa:**

- Menu da eliminare: …. Per farlo davvero ripeti il comando con `conferma: sì`.
- Un'eliminazione è già in corso.

### /admin-ruoli-menu togli

Rimuovi un'opzione da un role menu.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli-menu togli menu_id:10 role:@ruolo`
- **Modulo da accendere:** Role Menus (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `menu_id` | sì | ID del menu (numero intero) |  |
| `role` | sì | Il ruolo da rimuovere dal menu (ruolo) |  |

**Quando dice di no, o avvisa:**

- Nessun role menu trovato con questo ID in questo server.
- Questo menu non esiste più.
- Quel ruolo non fa parte di questo menu.
- Opzione rimossa: …. Il menu era rimasto senza opzioni …
- L'opzione … non è stata rimossa: il messaggio del menu non si aggiorna. …

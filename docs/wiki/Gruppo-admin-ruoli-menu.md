<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-role-menus.md)

# /admin-ruoli-menu

Messaggi con cui i membri scelgono i propri ruoli: reazioni, bottoni o tendina. Ogni menu ha un numero (ID), che si vede con `elenco` e serve agli altri comandi.

20 comandi · Categoria: [Ruoli](Comandi-Ruoli.md) · Guida: [Ruoli](Ruoli.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Creare un menu](#creare-un-menu)**

- [`/admin-ruoli-menu guidata`](#admin-ruoli-menu-guidata): Crea un menu dei ruoli a passi: tipo, testo, canale, ruoli ed emoji.
- [`/admin-ruoli-menu modello`](#admin-ruoli-menu-modello): Crea un menu da un modello pronto: verifica, notifiche, colori, interessi.
- [`/admin-ruoli-menu crea`](#admin-ruoli-menu-crea): Crea un nuovo role menu.
- [`/admin-ruoli-menu canale`](#admin-ruoli-menu-canale): Crea un canale per i menu dei ruoli: tutti leggono, scrive solo il bot.

**[Le opzioni del menu](#le-opzioni-del-menu)**

- [`/admin-ruoli-menu aggiungi`](#admin-ruoli-menu-aggiungi): Aggiungi un'opzione a un role menu.
- [`/admin-ruoli-menu aggiungi-molti`](#admin-ruoli-menu-aggiungi-molti): Aggiungi a un menu più coppie emoji-ruolo in un colpo solo.
- [`/admin-ruoli-menu opzione`](#admin-ruoli-menu-opzione): Cambia emoji, etichetta, descrizione, colore o posto di un'opzione di un menu.
- [`/admin-ruoli-menu ruoli-extra`](#admin-ruoli-menu-ruoli-extra): Una opzione di un menu dà anche altri ruoli (al massimo 5 in tutto).
- [`/admin-ruoli-menu togli`](#admin-ruoli-menu-togli): Rimuovi un'opzione da un role menu.

**[Regole e aspetto](#regole-e-aspetto)**

- [`/admin-ruoli-menu modifica`](#admin-ruoli-menu-modifica): Cambia titolo, descrizione o comportamento di un menu già pubblicato.
- [`/admin-ruoli-menu immagine`](#admin-ruoli-menu-immagine): Metti un'immagine dentro il messaggio del menu (allegato o indirizzo).
- [`/admin-ruoli-menu accesso`](#admin-ruoli-menu-accesso): Limita un menu a certi ruoli o escludine altri.
- [`/admin-ruoli-menu gruppo`](#admin-ruoli-menu-gruppo): Collega più menu: tra tutti si tiene un solo ruolo. Nome vuoto: scollega.
- [`/admin-ruoli-menu colori`](#admin-ruoli-menu-colori): Usa i ruoli di un menu «unique» come tavolozza dei colori del nome.
- [`/admin-ruoli-menu personale`](#admin-ruoli-menu-personale): Concedi o togli a un membro il ruolo personale (nome e colore scelti da lui).

**[Sistemare e togliere](#sistemare-e-togliere)**

- [`/admin-ruoli-menu elenco`](#admin-ruoli-menu-elenco): Mostra i menu di ruoli del server, con gli ID.
- [`/admin-ruoli-menu sposta`](#admin-ruoli-menu-sposta): Aggancia o sposta un menu a reazioni su un messaggio già scritto.
- [`/admin-ruoli-menu ripara`](#admin-ruoli-menu-ripara): Rimetti le reazioni del bot su un menu a reazioni se qualcuno le ha tolte.
- [`/admin-ruoli-menu elimina`](#admin-ruoli-menu-elimina): Elimina un role menu.
- [`/admin-ruoli-menu svuota`](#admin-ruoli-menu-svuota): Elimina tutti i menu di ruoli del server, o di un canale.

## Creare un menu

### /admin-ruoli-menu guidata

**Crea un menu dei ruoli a passi: tipo, testo, canale, ruoli ed emoji.**

Il modo più facile: il bot chiede tipo, testo, canale, ruoli ed emoji un passo alla volta.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli-menu guidata`

### /admin-ruoli-menu modello

**Crea un menu da un modello pronto: verifica, notifiche, colori, interessi.**

Un menu pronto: verifica, notifiche, colori o interessi. Tu scegli solo i ruoli.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli-menu modello modello:notifiche ruoli:🔔 @Annunci; 🎮 @Eventi`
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

### /admin-ruoli-menu crea

**Crea un nuovo role menu.**

Tutto a mano, in un comando. I **comportamenti**: `normal` libero; `unique` uno solo per volta; `verify` si prende e non si toglie; `drop` toglie soltanto; `reversed` al contrario (premere toglie, togliere dà); `binding` il primo scelto resta per sempre; `temp` scade dopo i minuti scelti; `lock` il menu è fermo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli-menu crea title:Scegli i tuoi giochi mode:Button channel:#ruoli`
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

### /admin-ruoli-menu canale

**Crea un canale per i menu dei ruoli: tutti leggono, scrive solo il bot.**

Crea un canale fatto apposta: tutti leggono, scrive solo il bot.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli-menu canale nome:ruoli`
- **Modulo da accendere:** Role Menus (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | no | Il nome del canale (massimo 100 caratteri) (testo) | da 1 a 100 caratteri |
| `categoria` | no | La categoria in cui metterlo (facoltativa) (canale) | tipo: categoria |

**Quando dice di no, o avvisa:**

- Per creare un canale servono i permessi «Gestire i canali», a te e al bot.
- Non c'è più posto: un server ha al massimo 500 canali, una categoria 50.
- Discord non ha creato il canale: riprova.

## Le opzioni del menu

### /admin-ruoli-menu aggiungi

**Aggiungi un'opzione a un role menu.**

Una voce in più, con emoji, scritta e, se vuoi, posti limitati. Il messaggio si aggiorna da solo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli-menu aggiungi menu_id:3 role:@Gamer emoji:🎮 label:Gamer`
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

**Aggiungi a un menu più coppie emoji-ruolo in un colpo solo.**

Tante voci insieme, separate da punto e virgola.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli-menu aggiungi-molti menu_id:3 coppie:🎮 @Gamer; 🎨 @Artista`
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

### /admin-ruoli-menu opzione

**Cambia emoji, etichetta, descrizione, colore o posto di un'opzione di un menu.**

Cambia emoji, scritta, colore o posto di una voce.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli-menu opzione menu_id:3 ruolo:@Gamer posto:1`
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

### /admin-ruoli-menu ruoli-extra

**Una opzione di un menu dà anche altri ruoli (al massimo 5 in tutto).**

Una voce che dà più ruoli insieme, fino a 5.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli-menu ruoli-extra menu_id:3 ruolo:@Gamer extra:@Notifiche giochi`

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

### /admin-ruoli-menu togli

**Rimuovi un'opzione da un role menu.**

Toglie una voce. Chi ha già il ruolo lo tiene.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli-menu togli menu_id:3 role:@Gamer`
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

## Regole e aspetto

### /admin-ruoli-menu modifica

**Cambia titolo, descrizione o comportamento di un menu già pubblicato.**

Titolo, testo, comportamento, minimo e massimo di ruoli, risposta a chi sceglie, scadenza, contatori. Cambiare **tipo** ripubblica il messaggio.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli-menu modifica menu_id:3 titolo:I tuoi giochi massimo:3`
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

### /admin-ruoli-menu immagine

**Metti un'immagine dentro il messaggio del menu (allegato o indirizzo).**

Un'immagine nel messaggio, da file o da indirizzo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli-menu immagine menu_id:3 allegato:(file)`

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

### /admin-ruoli-menu accesso

**Limita un menu a certi ruoli o escludine altri.**

Chi può usare il menu e chi no.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli-menu accesso menu_id:3 elenco:ammesso ruolo:@Livello 10`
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

### /admin-ruoli-menu gruppo

**Collega più menu: tra tutti si tiene un solo ruolo. Nome vuoto: scollega.**

Più menu legati: tra tutti si tiene **un solo** ruolo. Utile quando i colori sono più di 25.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli-menu gruppo menu_id:3 nome:colori`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `menu_id` | sì | ID del menu (numero intero) |  |
| `nome` | no | Nome del gruppo (vuoto: il menu esce dal gruppo) (testo) | da 0 a 40 caratteri |

### /admin-ruoli-menu colori

**Usa i ruoli di un menu «unique» come tavolozza dei colori del nome.**

Usa un menu `unique` come tavolozza per il colore del nome.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli-menu colori menu_id:3`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `menu_id` | sì | ID del menu (comportamento unique) (numero intero) |  |
| `attivo` | no | Sì: è la tavolozza; no: non lo è più (sì o no) |  |

### /admin-ruoli-menu personale

**Concedi o togli a un membro il ruolo personale (nome e colore scelti da lui).**

Permette a un membro di avere un ruolo tutto suo, con nome e colore scelti da lui. Un bel premio per i boost.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli-menu personale membro:@Luca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Il membro (membro) |  |
| `togli` | no | Togli il permesso e cancella il suo ruolo personale (sì o no) |  |

**Quando dice di no, o avvisa:**

- Scegli un membro del server (non un bot).

## Sistemare e togliere

### /admin-ruoli-menu elenco

**Mostra i menu di ruoli del server, con gli ID.**

Tutti i menu con il loro ID.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli-menu elenco`
- **Modulo da accendere:** Role Menus (`/admin-bot setup attiva`)

### /admin-ruoli-menu sposta

**Aggancia o sposta un menu a reazioni su un messaggio già scritto.**

Attacca un menu a reazioni a un messaggio già scritto, anche tuo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli-menu sposta menu_id:3 messaggio_id:123456789012345678`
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

### /admin-ruoli-menu ripara

**Rimetti le reazioni del bot su un menu a reazioni se qualcuno le ha tolte.**

Rimette le reazioni del bot se qualcuno le ha tolte.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli-menu ripara menu_id:3`
- **Modulo da accendere:** Role Menus (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `menu_id` | sì | ID del menu a reazioni (numero intero) |  |

**Quando dice di no, o avvisa:**

- Nessun role menu trovato con questo ID in questo server.
- Serve solo ai menu a reazioni.
- Non riesco a ripararlo. …

### /admin-ruoli-menu elimina

**Elimina un role menu.**

Elimina il menu. Con `tieni_messaggio:True` il messaggio resta ma non dà più ruoli.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli-menu elimina menu_id:3`
- **Modulo da accendere:** Role Menus (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `menu_id` | sì | ID del menu da eliminare (numero intero) |  |
| `tieni_messaggio` | no | Stacca il menu ma lascia il messaggio, senza più bottoni né reazioni che funzionano (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nessun role menu trovato con questo ID in questo server.
- Role menu eliminato dal database, ma non sono riuscito a cancellare il messaggio: cancellalo a mano.

### /admin-ruoli-menu svuota

**Elimina tutti i menu di ruoli del server, o di un canale.**

Elimina tutti i menu, del server o di un canale. Senza conferma dice solo quanti sono.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli-menu svuota canale:#ruoli conferma:True`
- **Modulo da accendere:** Role Menus (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Solo i menu di questo canale (se vuoto: tutto il server) (canale) | tipo: testo, annunci |
| `conferma` | no | Scrivi sì per eliminare davvero; senza, vedi solo quanti sono (sì o no) |  |

**Quando dice di no, o avvisa:**

- Menu da eliminare: …. Per farlo davvero ripeti il comando con `conferma: sì`.
- Un'eliminazione è già in corso.

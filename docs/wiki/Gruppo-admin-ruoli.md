<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-roles.md)

# /admin-ruoli

Dare e togliere ruoli: a uno, a tanti, da soli all'ingresso, a tempo. Il ruolo del bot deve stare **sopra** quelli che dà. I menu dove i membri scelgono da soli sono in [`/admin-ruoli-menu`](Gruppo-admin-ruoli-menu.md).

16 comandi · Categoria: [Ruoli](Comandi-Ruoli.md) · Guida: [Ruoli](Ruoli.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[A una persona](#a-una-persona)**

- [`/admin-ruoli dai`](#admin-ruoli-dai): Dai uno o più ruoli a un membro, anche per un tempo.
- [`/admin-ruoli togli`](#admin-ruoli-togli): Togli uno o più ruoli a un membro, anche per un tempo.
- [`/admin-ruoli azzera`](#admin-ruoli-azzera): Togli tutti i ruoli a un membro, con conferma.

**[A tante persone](#a-tante-persone)**

- [`/admin-ruoli massa`](#admin-ruoli-massa): Dai o togli un ruolo a molti membri insieme, con filtri.
- [`/admin-ruoli massa-ferma`](#admin-ruoli-massa-ferma): Ferma l'operazione di massa in corso.

**[All'ingresso](#allingresso)**

- [`/admin-ruoli auto aggiungi`](#admin-ruoli-auto-aggiungi): Aggiungi un ruolo dato in automatico a chi entra.
- [`/admin-ruoli auto togli`](#admin-ruoli-auto-togli): Togli un ruolo dato in automatico a chi entra.
- [`/admin-ruoli auto elenco`](#admin-ruoli-auto-elenco): Mostra i ruoli automatici del server.
- [`/admin-ruoli auto sincronizza`](#admin-ruoli-auto-sincronizza): Dai i ruoli automatici anche ai membri già nel server.
- [`/admin-ruoli auto ricorda`](#admin-ruoli-auto-ricorda): Ridai i ruoli a chi esce e rientra entro un certo tempo.
- [`/admin-ruoli auto ricorda-ruoli`](#admin-ruoli-auto-ricorda-ruoli): Scegli quali ruoli si ridanno a chi rientra e quali mai.

**[Da soli o in vocale](#da-soli-o-in-vocale)**

- [`/admin-ruoli scelta`](#admin-ruoli-scelta): Ruoli che i membri si prendono da soli con /utility ruolo.
- [`/admin-ruoli vocale`](#admin-ruoli-vocale): Un ruolo per chi è in un canale vocale.

**[Il ruolo stesso](#il-ruolo-stesso)**

- [`/admin-ruoli crea`](#admin-ruoli-crea): Crea un ruolo nuovo.
- [`/admin-ruoli modifica`](#admin-ruoli-modifica): Cambia nome, colore e opzioni di un ruolo.
- [`/admin-ruoli diagnosi`](#admin-ruoli-diagnosi): Scopri perché il bot non riesce a dare un ruolo.

## A una persona

### /admin-ruoli dai

**Dai uno o più ruoli a un membro, anche per un tempo.**

Fino a 3 ruoli insieme. Con `durata` tornano via da soli (al massimo 30 giorni).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli dai membro:@Luca ruolo:@Evento durata:7d`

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

### /admin-ruoli togli

**Togli uno o più ruoli a un membro, anche per un tempo.**

Il contrario. Anche qui, con `durata`, poi tornano.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli togli membro:@Luca ruolo:@Evento`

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

### /admin-ruoli azzera

**Togli tutti i ruoli a un membro, con conferma.**

Le toglie **tutti** i ruoli, dopo una conferma.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli azzera membro:@Luca motivo:inattivo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | A chi togliere tutti i ruoli (membro) |  |
| `motivo` | no | Il motivo, finisce nel registro di Discord (testo) | da 1 a 400 caratteri |

**Quando dice di no, o avvisa:**

- Questo membro è pari o sopra di te: non puoi togliergli i ruoli.
- Non c'è nessun ruolo che il bot possa togliere a questo membro.

## A tante persone

### /admin-ruoli massa

**Dai o togli un ruolo a molti membri insieme, con filtri.**

Dà o toglie un ruolo a tutti quelli che passano i filtri: umani o bot, chi ha o non ha un ruolo, chi è entrato in un periodo. Lavora piano per rispettare i limiti di Discord e avvisa alla fine. Può anche solo esportare l'elenco.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli massa azione:dai ruolo:@Veterano entrati_prima:2024-01-01 chi:umani`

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

**Ferma l'operazione di massa in corso.**

Ferma il lavoro in corso. Quello già fatto resta.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli massa-ferma`

**Quando dice di no, o avvisa:**

- Non c'è nessuna operazione di massa in corso.

## All'ingresso

### /admin-ruoli auto aggiungi

**Aggiungi un ruolo dato in automatico a chi entra.**

Un ruolo per chi entra, subito o dopo un po'. Si può dare solo a chi ha (o non ha) un altro ruolo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli auto aggiungi ruolo:@Membro ritardo_minuti:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | sì | Il ruolo da dare a chi entra (ruolo) |  |
| `ritardo_minuti` | no | Attesa prima di darlo (0 = subito, al massimo 7 giorni) (numero intero) | da 0 a 10080 |
| `solo_con` | no | Dallo solo a chi ha già questo ruolo (ruolo) |  |
| `non_con` | no | Non darlo a chi ha questo ruolo (ruolo) |  |
| `ridai_se_tolto` | no | Se qualcuno lo toglie, il bot lo ridà (sì o no) |  |

**Quando dice di no, o avvisa:**

- Questo server ha già … ruoli automatici: togline uno prima.

### /admin-ruoli auto togli

**Togli un ruolo dato in automatico a chi entra.**

Non lo dà più ai nuovi. Chi ce l'ha lo tiene.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli auto togli ruolo:@ruolo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | sì | Il ruolo da non dare più (ruolo) |  |

### /admin-ruoli auto elenco

**Mostra i ruoli automatici del server.**

I ruoli automatici e se la memoria dei ruoli è accesa.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli auto elenco`

### /admin-ruoli auto sincronizza

**Dai i ruoli automatici anche ai membri già nel server.**

Li dà anche a chi è già nel server, una persona al secondo. L'esito arriva nel canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ruoli auto sincronizza`

**Quando dice di no, o avvisa:**

- Una sincronizzazione è già in corso.
- Non ci sono ruoli automatici da dare.

### /admin-ruoli auto ricorda

**Ridai i ruoli a chi esce e rientra entro un certo tempo.**

Chi esce e rientra entro i giorni scelti ritrova i suoi ruoli.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli auto ricorda attivo:True giorni:30`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | sì | Ricordare i ruoli di chi esce? (sì o no) |  |
| `giorni` | no | Entro quanti giorni dal rientro (al massimo 30) (numero intero) | da 1 a 30 |

### /admin-ruoli auto ricorda-ruoli

**Scegli quali ruoli si ridanno a chi rientra e quali mai.**

Quali ruoli si ridanno e quali mai. Metti tra gli esclusi quelli dello staff.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli auto ricorda-ruoli elenco:esclusi azione:aggiungi ruolo:@Moderatore`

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

## Da soli o in vocale

### /admin-ruoli scelta

**Ruoli che i membri si prendono da soli con /utility ruolo.**

I ruoli che i membri possono prendersi con `/utility ruolo`.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli scelta azione:aggiungi ruolo:@Notifiche`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: aggiungi, rimuovi, svuota, elenco |
| `ruolo` | no | Il ruolo (per aggiungi e rimuovi) (ruolo) |  |

**Quando dice di no, o avvisa:**

- Indica il ruolo.
- Ci sono già … ruoli a scelta: togline uno prima.

### /admin-ruoli vocale

**Un ruolo per chi è in un canale vocale.**

Un ruolo a chi è in un canale vocale, tolto quando esce: per mostrargli una chat dedicata.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli vocale azione:aggiungi canale:#Sala 1 ruolo:@In vocale`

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

## Il ruolo stesso

### /admin-ruoli crea

**Crea un ruolo nuovo.**

Un ruolo nuovo, senza permessi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli crea nome:Artista colore:#9B4D7A separato:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il nome del ruolo (testo) | da 1 a 100 caratteri |
| `colore` | no | Colore, es. #FF8800 (testo) | da 4 a 7 caratteri |
| `menzionabile` | no | Tutti possono menzionarlo? (sì o no) |  |
| `separato` | no | Mostrato a parte nella lista dei membri? (sì o no) |  |

**Quando dice di no, o avvisa:**

- Il server ha già … ruoli, il massimo di Discord.
- Discord ha rifiutato: …

### /admin-ruoli modifica

**Cambia nome, colore e opzioni di un ruolo.**

Nome, colore, se si può menzionare, se appare separato. Non tocca i ruoli pari o sopra il tuo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli modifica ruolo:@Artista colore:#C24A3A`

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

### /admin-ruoli diagnosi

**Scopri perché il bot non riesce a dare un ruolo.**

«Perché il bot non dà questo ruolo?» Controlla posizione, permessi e ruoli speciali, e dice come rimediare.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ruoli diagnosi ruolo:@Artista`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | sì | Il ruolo da controllare (ruolo) |  |

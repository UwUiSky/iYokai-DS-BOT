<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-tournament.md)

# /admin-torneo

Organizzare un torneo dall'inizio alla fine. L'ordine normale è: `crea` → `apri` → `match genera` → `match inizia` → `match fine` → `chiudi`.

26 comandi · Categoria: [Tornei](Comandi-Tornei.md) · Guida: [Tornei e anticheat](Tornei-e-anticheat.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Creare il torneo](#creare-il-torneo)**

- [`/admin-torneo crea`](#admin-torneo-crea): Crea un torneo (resta in bozza finché non lo apri).
- [`/admin-torneo impostazioni`](#admin-torneo-impostazioni): Regola del microfono e giorni di revisione delle registrazioni.
- [`/admin-torneo piattaforme`](#admin-torneo-piattaforme): Sceglie da quali piattaforme si può giocare il torneo.
- [`/admin-torneo documento`](#admin-torneo-documento): Imposta EULA, contratti, privacy o regolamento di questo torneo.
- [`/admin-torneo staff`](#admin-torneo-staff): Imposta il canale dello staff del torneo per gli avvisi anti-cheat.
- [`/admin-torneo regola`](#admin-torneo-regola): Scrive la regola dei controlli dello staff per chi gioca senza anticheat.
- [`/admin-torneo apri`](#admin-torneo-apri): Apre il torneo: i giocatori possono iscriversi.
- [`/admin-torneo elenco`](#admin-torneo-elenco): Tutti i tornei del server.

**[Iscritti](#iscritti)**

- [`/admin-torneo iscritti`](#admin-torneo-iscritti): Chi è iscritto al torneo e se l'anticheat è pronto.
- [`/admin-torneo ammetti`](#admin-torneo-ammetti): Iscrive a mano un ritardatario dopo la chiusura delle iscrizioni.
- [`/admin-torneo piattaforma`](#admin-torneo-piattaforma): Corregge la piattaforma di una persona iscritta al torneo.
- [`/admin-torneo codice`](#admin-torneo-codice): Genera il codice del torneo da dare ai giocatori al briefing.

**[Partite](#partite)**

- [`/admin-torneo match genera`](#admin-torneo-match-genera): Crea i match dagli iscritti: girone o eliminazione.
- [`/admin-torneo match crea`](#admin-torneo-match-crea): Crea un match con i giocatori attesi.
- [`/admin-torneo match inizia`](#admin-torneo-match-inizia): Inizia il match: parte solo se tutti hanno dato il consenso.
- [`/admin-torneo match fine`](#admin-torneo-match-fine): Chiude il match: iYokai AC si ferma.
- [`/admin-torneo match decidi`](#admin-torneo-match-decidi): Decidi un risultato (con il motivo scritto).
- [`/admin-torneo classifica`](#admin-torneo-classifica): Pubblica la classifica dal vivo in questo canale.
- [`/admin-torneo chiudi`](#admin-torneo-chiudi): Chiude il torneo.

**[Controllo delle partite](#controllo-delle-partite)**

- [`/admin-torneo match verdetti`](#admin-torneo-match-verdetti): I verdetti di un match (prima i sospetti).
- [`/admin-torneo match visione`](#admin-torneo-match-visione): Link a tempo (15 minuti) ai pezzi caricati da un giocatore.
- [`/admin-torneo whitelist-ac`](#admin-torneo-whitelist-ac): Chi può giocare qui anche se il suo hardware è bannato.
- [`/admin-torneo spazio`](#admin-torneo-spazio): Lo spazio S3 del server per le registrazioni: imposta, stato o togli.
- [`/admin-torneo variante aggiungi`](#admin-torneo-variante-aggiungi): Aggiunge una variante del programma valida per il torneo.
- [`/admin-torneo variante elenco`](#admin-torneo-variante-elenco): Le varianti del programma valide per il torneo.
- [`/admin-torneo variante togli`](#admin-torneo-variante-togli): Toglie una variante del programma dal torneo.

## Creare il torneo

### /admin-torneo crea

**Crea un torneo (resta in bozza finché non lo apri).**

Lo prepara in **bozza**: ancora nessuno lo vede. Gli orari sono in UTC.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo crea nome:Coppa d'inverno gioco:Rocket League inizio:2026-12-28 18:30 anticheat:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il nome del torneo (testo) | da 1 a 80 caratteri |
| `gioco` | sì | Il gioco (testo) | da 1 a 60 caratteri |
| `regole` | no | Le regole in breve (testo) | da 0 a 1000 caratteri |
| `partner` | no | Le chiavi dei partner scelti fra quelli dell'owner (facoltative) (testo) | da 0 a 100 caratteri |
| `privato` | no | Sì = torneo privato (può non avere partner) (sì o no) |  |
| `inizio` | no | Inizio previsto in UTC, per esempio 2026-12-07 18:30 (facoltativo) (testo) | da 0 a 40 caratteri |
| `fine` | no | Fine prevista in UTC (facoltativa) (testo) | da 0 a 40 caratteri |
| `anticheat` | no | Sì = il torneo richiede iYokai AC (serve l'inizio) (sì o no) |  |

### /admin-torneo impostazioni

**Regola del microfono e giorni di revisione delle registrazioni.**

Regola del microfono, orari, per quanti giorni tenere le registrazioni.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo impostazioni torneo:3 microfono:facoltativo revisione_giorni:30`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |
| `microfono` | no | Il microfono dei giocatori (vuoto = invariato) (testo) | scegli tra: richiesto, vietato, facoltativo |
| `revisione_giorni` | no | Giorni in cui si tengono le registrazioni dopo la chiusura (1-365, di base 30) (numero intero) | da 1 a 365 |
| `inizio` | no | Inizio previsto in UTC, per esempio 2026-12-07 18:30 (- = toglie, vuoto = invariato) (testo) | da 0 a 40 caratteri |
| `fine` | no | Fine prevista in UTC (- = toglie, vuoto = invariata) (testo) | da 0 a 40 caratteri |
| `anticheat` | no | Sì o no: il torneo richiede iYokai AC (vuoto = invariato) (sì o no) |  |

### /admin-torneo piattaforme

**Sceglie da quali piattaforme si può giocare il torneo.**

Da dove si può giocare. L'anticheat esiste solo per PC.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo piattaforme torneo:3 pc:True playstation:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |
| `pc` | no | Ammetti chi gioca da PC (con l'anticheat) (sì o no) |  |
| `playstation` | no | Ammetti chi gioca da PlayStation (sì o no) |  |
| `xbox` | no | Ammetti chi gioca da Xbox (sì o no) |  |
| `switch` | no | Ammetti chi gioca da Switch (sì o no) |  |
| `mobile` | no | Ammetti chi gioca da telefono o tablet (sì o no) |  |

### /admin-torneo documento

**Imposta EULA, contratti, privacy o regolamento di questo torneo.**

Regolamento, privacy, contratti. Se lo cambi, chi aveva accettato deve accettare di nuovo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo documento torneo:3 tipo:regolamento testo:Si gioca al meglio di tre partite.`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |
| `tipo` | sì | Quale documento (testo) | scegli tra: eula, contratti, privacy, regolamento |
| `testo` | sì | Il testo del documento (massimo 1000 caratteri qui) (testo) | da 1 a 1000 caratteri |

### /admin-torneo staff

**Imposta il canale dello staff del torneo per gli avvisi anti-cheat.**

Il canale per gli avvisi dell'anticheat: tienilo **privato**.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo staff torneo:3 canale:#staff-torneo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |
| `canale` | no | Il canale (vuoto = toglie) (canale) | tipo: testo, annunci |

### /admin-torneo regola

**Scrive la regola dei controlli dello staff per chi gioca senza anticheat.**

La regola per chi gioca senza anticheat, come le console. Si vede all'iscrizione.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo regola torneo:3 testo:Foto della schermata a fine partita`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |
| `testo` | no | Per esempio: screen a fine partita (vuoto = toglie la regola) (testo) | da 1 a 500 caratteri |

### /admin-torneo apri

**Apre il torneo: i giocatori possono iscriversi.**

Apre le iscrizioni.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo apri torneo:3`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |

### /admin-torneo elenco

**Tutti i tornei del server.**

Tutti i tornei del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo elenco`

## Iscritti

### /admin-torneo iscritti

**Chi è iscritto al torneo e se l'anticheat è pronto.**

Chi c'è, e se l'anticheat è pronto.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo iscritti torneo:3`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |

### /admin-torneo ammetti

**Iscrive a mano un ritardatario dopo la chiusura delle iscrizioni.**

Aggiunge a mano chi è arrivato tardi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo ammetti torneo:3 utente:@Luca piattaforma:pc`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |
| `utente` | sì | La persona da ammettere (membro) |  |
| `piattaforma` | no | La sua piattaforma (se il torneo ne ammette più di una) (testo) | scegli tra: pc, playstation, xbox, switch, mobile |

### /admin-torneo piattaforma

**Corregge la piattaforma di una persona iscritta al torneo.**

Corregge la piattaforma di un iscritto.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo piattaforma torneo:3 utente:@Luca piattaforma:xbox`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |
| `utente` | sì | La persona iscritta (membro) |  |
| `piattaforma` | sì | La piattaforma giusta (testo) | scegli tra: pc, playstation, xbox, switch, mobile |

### /admin-torneo codice

**Genera il codice del torneo da dare ai giocatori al briefing.**

Un codice da dire ai giocatori prima di iniziare. Si vede una volta sola.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo codice torneo:3 ore:24`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |
| `ore` | no | Per quante ore vale il codice (1-336, di base 24) (numero intero) | da 1 a 336 |

## Partite

### /admin-torneo match genera

**Crea i match dagli iscritti: girone o eliminazione.**

Crea tutte le partite dagli iscritti: tutti contro tutti, o a eliminazione.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo match genera torneo:3 formato:girone`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |
| `formato` | sì | Come si affrontano i giocatori (testo) | scegli tra: girone, eliminazione |

### /admin-torneo match crea

**Crea un match con i giocatori attesi.**

Una partita a mano. Le squadre si separano con `|`.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo match crea torneo:3 nome:Finale giocatori:@Luca | @Sara`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |
| `nome` | sì | Il nome del match (testo) | da 1 a 80 caratteri |
| `giocatori` | sì | Menzioni o ID dei giocatori (2-32); le squadre si separano con \| (testo) | da 1 a 1000 caratteri |
| `orario` | no | Orario previsto in UTC, es. 2026-12-07 18:30 (facoltativo) (testo) | da 0 a 40 caratteri |

### /admin-torneo match inizia

**Inizia il match: parte solo se tutti hanno dato il consenso.**

Parte **solo se** tutti hanno dato il consenso. Da qui l'anticheat controlla.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo match inizia match:12`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `match` | sì | Il numero del match (numero intero) | da 1 a 1000000000 |

### /admin-torneo match fine

**Chiude il match: iYokai AC si ferma.**

La chiude, e l'anticheat si ferma.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo match fine match:12`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `match` | sì | Il numero del match (numero intero) | da 1 a 1000000000 |

### /admin-torneo match decidi

**Decidi un risultato (con il motivo scritto).**

Scrivi tu il risultato, con il motivo: per le contestazioni.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo match decidi match:12 giocatore:@Luca punti_giocatore:3 punti_avversario:1 motivo:visto dalla registrazione`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `match` | sì | Il numero del match (numero intero) | da 1 a 1000000000 |
| `giocatore` | sì | Uno dei due giocatori (membro) |  |
| `punti_giocatore` | sì | I suoi punti (numero intero) | da 0 a 10000 |
| `punti_avversario` | sì | I punti dell'altro giocatore (numero intero) | da 0 a 10000 |
| `motivo` | sì | Il motivo della decisione (resta nel registro) (testo) | da 1 a 500 caratteri |

### /admin-torneo classifica

**Pubblica la classifica dal vivo in questo canale.**

Pubblica una classifica che si aggiorna da sola.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo classifica torneo:3`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |

### /admin-torneo chiudi

**Chiude il torneo.**

Finisce il torneo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo chiudi torneo:3`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |

## Controllo delle partite

I verdetti sono **indizi**, non condanne: guarda sempre la partita prima di decidere.

### /admin-torneo match verdetti

**I verdetti di un match (prima i sospetti).**

I verdetti di una partita, prima i più sospetti.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo match verdetti match:12`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `match` | sì | Il numero del match (numero intero) | da 1 a 1000000000 |

### /admin-torneo match visione

**Link a tempo (15 minuti) ai pezzi caricati da un giocatore.**

Un collegamento, valido 15 minuti, alla registrazione di un giocatore.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo match visione match:12 giocatore:@Luca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `match` | sì | Il numero del match (numero intero) | da 1 a 1000000000 |
| `giocatore` | sì | Il giocatore (membro) |  |
| `da` | no | Dal pezzo numero (di base 0; ne escono 4 per volta) (numero intero) | da 0 a 5000 |

### /admin-torneo whitelist-ac

**Chi può giocare qui anche se il suo hardware è bannato.**

Fa giocare **nel tuo server** una persona bannata dai tornei. Il proprietario del bot viene avvisato, e negli altri server il ban resta.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo whitelist-ac azione:aggiungi utente:@Luca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: elenco, aggiungi, togli |
| `utente` | no | La persona (per aggiungere o togliere) (membro) |  |
| `ovunque` | no | In tutti i server: solo per le persone di fiducia di iYokai (sì o no) |  |

**Quando dice di no, o avvisa:**

- In tutti i server possono farlo solo il proprietario di iYokai e le persone scelte da lui. Senza «ovunque» vale per questo server.
- Scegli una persona da aggiungere o togliere.
- Non puoi aggiungere te stesso: chiedi a un altro admin.

### /admin-torneo spazio

**Lo spazio S3 del server per le registrazioni: imposta, stato o togli.**

Lo spazio (S3) dove salvare le registrazioni. Le chiavi si scrivono in una finestra, sono cifrate e non si possono più rileggere.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo spazio azione:stato`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | no | Cosa fare (di base si apre il modulo) (testo) | scegli tra: imposta, stato, togli |

**Quando dice di no, o avvisa:**

- Nessuno spazio impostato per questo server.

### /admin-torneo variante aggiungi

**Aggiunge una variante del programma valida per il torneo.**

Per esperti: accetta anche un'altra versione del programma, riconosciuta dalla sua impronta.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo variante aggiungi torneo:3 impronta:(64 cifre) ore:168`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |
| `impronta` | sì | L'impronta SHA-256 dei file del programma (64 cifre esadecimali) (testo) | da 1 a 80 caratteri |
| `ore` | no | Per quante ore vale (di base 168, massimo 720) (numero intero) | da 1 a 720 |

### /admin-torneo variante elenco

**Le varianti del programma valide per il torneo.**

Le versioni accettate.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo variante elenco torneo:3`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |

### /admin-torneo variante togli

**Toglie una variante del programma dal torneo.**

Ne toglie una.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-torneo variante togli torneo:3 impronta:(64 cifre)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |
| `impronta` | sì | L'impronta SHA-256 della variante (dall'elenco) (testo) | da 1 a 80 caratteri |

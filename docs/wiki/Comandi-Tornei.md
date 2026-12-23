<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

# Comandi: Tornei

37 comandi. Come si configura e si usa: [Tornei](Tornei-e-anticheat.md). Come leggere le schede: [Come si leggono i comandi](Come-si-leggono-i-comandi.md).

| Comando | Cosa fa |
|---|---|
| [`/torneo cancella`](#torneo-cancella) | Cancelli i tuoi verdetti e segnalazioni di iYokai AC. |
| [`/torneo classifica`](#torneo-classifica) | La classifica di un torneo. |
| [`/torneo conferma`](#torneo-conferma) | Confermi il risultato dichiarato dal tuo avversario. |
| [`/torneo consenso`](#torneo-consenso) | Leggi cosa raccoglie iYokai AC e decidi se accettare. |
| [`/torneo contesta`](#torneo-contesta) | Contesti un risultato: decidono i moderatori. |
| [`/torneo dati`](#torneo-dati) | Vedi cosa iYokai AC ha di te: consensi, verdetti e segnalazioni. |
| [`/torneo elenco`](#torneo-elenco) | I tornei aperti di questo server. |
| [`/torneo iscriviti`](#torneo-iscriviti) | Ti iscrivi a un torneo aperto. |
| [`/torneo revoca`](#torneo-revoca) | Revochi il consenso a iYokai AC per un torneo. |
| [`/torneo risultato`](#torneo-risultato) | Dichiari il risultato del tuo match con uno screenshot. |
| [`/torneo ritirati`](#torneo-ritirati) | Ti ritiri da un torneo. |
| [`/admin-torneo ammetti`](#admin-torneo-ammetti) | Iscrive a mano un ritardatario dopo la chiusura delle iscrizioni. |
| [`/admin-torneo apri`](#admin-torneo-apri) | Apre il torneo: i giocatori possono iscriversi. |
| [`/admin-torneo chiudi`](#admin-torneo-chiudi) | Chiude il torneo. |
| [`/admin-torneo classifica`](#admin-torneo-classifica) | Pubblica la classifica dal vivo in questo canale. |
| [`/admin-torneo codice`](#admin-torneo-codice) | Genera il codice del torneo da dare ai giocatori al briefing. |
| [`/admin-torneo crea`](#admin-torneo-crea) | Crea un torneo (resta in bozza finché non lo apri). |
| [`/admin-torneo documento`](#admin-torneo-documento) | Imposta EULA, contratti, privacy o regolamento di questo torneo. |
| [`/admin-torneo elenco`](#admin-torneo-elenco) | Tutti i tornei del server. |
| [`/admin-torneo impostazioni`](#admin-torneo-impostazioni) | Regola del microfono e giorni di revisione delle registrazioni. |
| [`/admin-torneo iscritti`](#admin-torneo-iscritti) | Chi è iscritto al torneo e se l'anticheat è pronto. |
| [`/admin-torneo match crea`](#admin-torneo-match-crea) | Crea un match con i giocatori attesi. |
| [`/admin-torneo match decidi`](#admin-torneo-match-decidi) | Decidi un risultato (con il motivo scritto). |
| [`/admin-torneo match fine`](#admin-torneo-match-fine) | Chiude il match: iYokai AC si ferma. |
| [`/admin-torneo match genera`](#admin-torneo-match-genera) | Crea i match dagli iscritti: girone o eliminazione. |
| [`/admin-torneo match inizia`](#admin-torneo-match-inizia) | Inizia il match: parte solo se tutti hanno dato il consenso. |
| [`/admin-torneo match verdetti`](#admin-torneo-match-verdetti) | I verdetti di un match (prima i sospetti). |
| [`/admin-torneo match visione`](#admin-torneo-match-visione) | Link a tempo (15 minuti) ai pezzi caricati da un giocatore. |
| [`/admin-torneo piattaforma`](#admin-torneo-piattaforma) | Corregge la piattaforma di una persona iscritta al torneo. |
| [`/admin-torneo piattaforme`](#admin-torneo-piattaforme) | Sceglie da quali piattaforme si può giocare il torneo. |
| [`/admin-torneo regola`](#admin-torneo-regola) | Scrive la regola dei controlli dello staff per chi gioca senza anticheat. |
| [`/admin-torneo spazio`](#admin-torneo-spazio) | Lo spazio S3 del server per le registrazioni: imposta, stato o togli. |
| [`/admin-torneo staff`](#admin-torneo-staff) | Imposta il canale dello staff del torneo per gli avvisi anti-cheat. |
| [`/admin-torneo variante aggiungi`](#admin-torneo-variante-aggiungi) | Aggiunge una variante del programma valida per il torneo. |
| [`/admin-torneo variante elenco`](#admin-torneo-variante-elenco) | Le varianti del programma valide per il torneo. |
| [`/admin-torneo variante togli`](#admin-torneo-variante-togli) | Toglie una variante del programma dal torneo. |
| [`/admin-torneo whitelist-ac`](#admin-torneo-whitelist-ac) | Chi può giocare qui anche se il suo hardware è bannato. |

## torneo

### /torneo cancella

Cancelli i tuoi verdetti e segnalazioni di iYokai AC.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/torneo cancella`

### /torneo classifica

La classifica di un torneo.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/torneo classifica torneo:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (lo vedi nell'elenco) (numero intero) | da 1 a 1000000000 |

### /torneo conferma

Confermi il risultato dichiarato dal tuo avversario.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/torneo conferma match:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `match` | sì | Il numero del match (numero intero) | da 1 a 1000000000 |

### /torneo consenso

Leggi cosa raccoglie iYokai AC e decidi se accettare.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/torneo consenso torneo:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (lo vedi nell'elenco) (numero intero) | da 1 a 1000000000 |

### /torneo contesta

Contesti un risultato: decidono i moderatori.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/torneo contesta match:10 motivo:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `match` | sì | Il numero del match (numero intero) | da 1 a 1000000000 |
| `motivo` | sì | Perché lo contesti (testo) | da 1 a 500 caratteri |

### /torneo dati

Vedi cosa iYokai AC ha di te: consensi, verdetti e segnalazioni.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/torneo dati`

### /torneo elenco

I tornei aperti di questo server.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/torneo elenco`

### /torneo iscriviti

Ti iscrivi a un torneo aperto.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/torneo iscriviti torneo:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (lo vedi nell'elenco) (numero intero) | da 1 a 1000000000 |
| `piattaforma` | no | Da dove giochi (se il torneo ne ammette più di una) (testo) | scegli tra: pc, playstation, xbox, switch, mobile |

**Quando dice di no, o avvisa:**

- Iscritto da …. Da questa piattaforma non serve l'anticheat: non devi dare nessun consenso.

### /torneo revoca

Revochi il consenso a iYokai AC per un torneo.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/torneo revoca torneo:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (lo vedi nell'elenco) (numero intero) | da 1 a 1000000000 |

### /torneo risultato

Dichiari il risultato del tuo match con uno screenshot.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/torneo risultato match:10 punti_tuoi:10 punti_avversario:10 screenshot:(file)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `match` | sì | Il numero del match (numero intero) | da 1 a 1000000000 |
| `punti_tuoi` | sì | I tuoi punti (numero intero) | da 0 a 10000 |
| `punti_avversario` | sì | I punti del tuo avversario (numero intero) | da 0 a 10000 |
| `screenshot` | sì | Lo screenshot del punteggio finale (file) |  |

### /torneo ritirati

Ti ritiri da un torneo.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/torneo ritirati torneo:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (lo vedi nell'elenco) (numero intero) | da 1 a 1000000000 |

## admin-torneo

### /admin-torneo ammetti

Iscrive a mano un ritardatario dopo la chiusura delle iscrizioni.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo ammetti torneo:10 utente:@utente`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |
| `utente` | sì | La persona da ammettere (membro) |  |
| `piattaforma` | no | La sua piattaforma (se il torneo ne ammette più di una) (testo) | scegli tra: pc, playstation, xbox, switch, mobile |

### /admin-torneo apri

Apre il torneo: i giocatori possono iscriversi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo apri torneo:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |

### /admin-torneo chiudi

Chiude il torneo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo chiudi torneo:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |

### /admin-torneo classifica

Pubblica la classifica dal vivo in questo canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo classifica torneo:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |

### /admin-torneo codice

Genera il codice del torneo da dare ai giocatori al briefing.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo codice torneo:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |
| `ore` | no | Per quante ore vale il codice (1-336, di base 24) (numero intero) | da 1 a 336 |

### /admin-torneo crea

Crea un torneo (resta in bozza finché non lo apri).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo crea nome:testo gioco:testo`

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

### /admin-torneo documento

Imposta EULA, contratti, privacy o regolamento di questo torneo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo documento torneo:10 tipo:testo testo:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |
| `tipo` | sì | eula, contratti, privacy o regolamento (testo) | da 1 a 20 caratteri |
| `testo` | sì | Il testo del documento (massimo 1000 caratteri qui) (testo) | da 1 a 1000 caratteri |

### /admin-torneo elenco

Tutti i tornei del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo elenco`

### /admin-torneo impostazioni

Regola del microfono e giorni di revisione delle registrazioni.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo impostazioni torneo:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |
| `microfono` | no | richiesto, vietato o facoltativo (vuoto = invariato) (testo) | da 0 a 12 caratteri |
| `revisione_giorni` | no | Giorni in cui si tengono le registrazioni dopo la chiusura (1-365, di base 30) (numero intero) | da 1 a 365 |
| `inizio` | no | Inizio previsto in UTC, per esempio 2026-12-07 18:30 (- = toglie, vuoto = invariato) (testo) | da 0 a 40 caratteri |
| `fine` | no | Fine prevista in UTC (- = toglie, vuoto = invariata) (testo) | da 0 a 40 caratteri |
| `anticheat` | no | Sì o no: il torneo richiede iYokai AC (vuoto = invariato) (sì o no) |  |

### /admin-torneo iscritti

Chi è iscritto al torneo e se l'anticheat è pronto.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo iscritti torneo:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |

### /admin-torneo match crea

Crea un match con i giocatori attesi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo match crea torneo:10 nome:testo giocatori:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |
| `nome` | sì | Il nome del match (testo) | da 1 a 80 caratteri |
| `giocatori` | sì | Menzioni o ID dei giocatori (2-32); le squadre si separano con \| (testo) | da 1 a 1000 caratteri |
| `orario` | no | Orario previsto in UTC, es. 2026-12-07 18:30 (facoltativo) (testo) | da 0 a 40 caratteri |

### /admin-torneo match decidi

Decidi un risultato (con il motivo scritto).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo match decidi match:10 giocatore:@utente punti_giocatore:10 punti_avversario:10 motivo:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `match` | sì | Il numero del match (numero intero) | da 1 a 1000000000 |
| `giocatore` | sì | Uno dei due giocatori (membro) |  |
| `punti_giocatore` | sì | I suoi punti (numero intero) | da 0 a 10000 |
| `punti_avversario` | sì | I punti dell'altro giocatore (numero intero) | da 0 a 10000 |
| `motivo` | sì | Il motivo della decisione (resta nel registro) (testo) | da 1 a 500 caratteri |

### /admin-torneo match fine

Chiude il match: iYokai AC si ferma.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo match fine match:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `match` | sì | Il numero del match (numero intero) | da 1 a 1000000000 |

### /admin-torneo match genera

Crea i match dagli iscritti: girone o eliminazione.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo match genera torneo:10 formato:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |
| `formato` | sì | girone o eliminazione (testo) | da 1 a 20 caratteri |

### /admin-torneo match inizia

Inizia il match: parte solo se tutti hanno dato il consenso.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo match inizia match:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `match` | sì | Il numero del match (numero intero) | da 1 a 1000000000 |

### /admin-torneo match verdetti

I verdetti di un match (prima i sospetti).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo match verdetti match:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `match` | sì | Il numero del match (numero intero) | da 1 a 1000000000 |

### /admin-torneo match visione

Link a tempo (15 minuti) ai pezzi caricati da un giocatore.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo match visione match:10 giocatore:@utente`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `match` | sì | Il numero del match (numero intero) | da 1 a 1000000000 |
| `giocatore` | sì | Il giocatore (membro) |  |
| `da` | no | Dal pezzo numero (di base 0; ne escono 4 per volta) (numero intero) | da 0 a 5000 |

### /admin-torneo piattaforma

Corregge la piattaforma di una persona iscritta al torneo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo piattaforma torneo:10 utente:@utente piattaforma:pc`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |
| `utente` | sì | La persona iscritta (membro) |  |
| `piattaforma` | sì | La piattaforma giusta (testo) | scegli tra: pc, playstation, xbox, switch, mobile |

### /admin-torneo piattaforme

Sceglie da quali piattaforme si può giocare il torneo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo piattaforme torneo:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |
| `pc` | no | Ammetti chi gioca da PC (con l'anticheat) (sì o no) |  |
| `playstation` | no | Ammetti chi gioca da PlayStation (sì o no) |  |
| `xbox` | no | Ammetti chi gioca da Xbox (sì o no) |  |
| `switch` | no | Ammetti chi gioca da Switch (sì o no) |  |
| `mobile` | no | Ammetti chi gioca da telefono o tablet (sì o no) |  |

### /admin-torneo regola

Scrive la regola dei controlli dello staff per chi gioca senza anticheat.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo regola torneo:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |
| `testo` | no | Per esempio: screen a fine partita (vuoto = toglie la regola) (testo) | da 1 a 500 caratteri |

### /admin-torneo spazio

Lo spazio S3 del server per le registrazioni: imposta, stato o togli.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo spazio`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | no | imposta (di base: si apre il modulo), stato o togli (testo) | da 0 a 10 caratteri |

**Quando dice di no, o avvisa:**

- Nessuno spazio impostato per questo server.

### /admin-torneo staff

Imposta il canale dello staff del torneo per gli avvisi anti-cheat.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo staff torneo:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |
| `canale` | no | Il canale (vuoto = toglie) (canale) | tipo: testo, annunci |

### /admin-torneo variante aggiungi

Aggiunge una variante del programma valida per il torneo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo variante aggiungi torneo:10 impronta:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |
| `impronta` | sì | L'impronta SHA-256 dei file del programma (64 cifre esadecimali) (testo) | da 1 a 80 caratteri |
| `ore` | no | Per quante ore vale (di base 168, massimo 720) (numero intero) | da 1 a 720 |

### /admin-torneo variante elenco

Le varianti del programma valide per il torneo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo variante elenco torneo:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |

### /admin-torneo variante togli

Toglie una variante del programma dal torneo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo variante togli torneo:10 impronta:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (numero intero) | da 1 a 1000000000 |
| `impronta` | sì | L'impronta SHA-256 della variante (dall'elenco) (testo) | da 1 a 80 caratteri |

### /admin-torneo whitelist-ac

Chi può giocare qui anche se il suo hardware è bannato.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-torneo whitelist-ac azione:elenco`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: elenco, aggiungi, togli |
| `utente` | no | La persona (per aggiungere o togliere) (membro) |  |
| `ovunque` | no | In tutti i server: solo per le persone di fiducia di iYokai (sì o no) |  |

**Quando dice di no, o avvisa:**

- In tutti i server possono farlo solo il proprietario di iYokai e le persone scelte da lui. Senza «ovunque» vale per questo server.
- Scegli una persona da aggiungere o togliere.
- Non puoi aggiungere te stesso: chiedi a un altro admin.

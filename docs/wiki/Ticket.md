🇬🇧 [Read this page in English](Tickets.md)

# Ticket

Un canale privato tra una persona e lo staff, aperto con un bottone.

Comandi: [Comandi dei ticket](Comandi-Ticket.md).

## Come si configura

### La strada corta

1. Accendi il modulo **Ticket System** con `/admin-bot setup attiva`.
2. Crea su Discord una categoria `Ticket`, invisibile a `@everyone`.
3. `/admin-ticket setup`: scegli la categoria e il ruolo dello staff.
4. Vai nel canale dove le persone chiedono aiuto e scrivi `/admin-ticket panel`.

### Con più argomenti

Un **pannello** è un bottone con le sue regole. Un server ne ha fino a 25.

1. `/admin-ticket-pannelli crea`: nome, categoria, scritta del bottone, messaggio di benvenuto. Oppure `/admin-ticket-pannelli modello` per partire da uno pronto.
2. `/admin-ticket-pannelli modulo-aggiungi`: fino a 5 domande da compilare prima di aprire.
3. `/admin-ticket-pannelli motivo-aggiungi`: motivi pronti da scegliere in un menu.
4. `/admin-ticket-pannelli pubblica` nel canale scelto: mette lì i bottoni di uno o più pannelli.
5. `/admin-ticket-opzioni mostra`: riepilogo di tutto.

**Il bot deve poter:** gestire i canali e i ruoli nella categoria, vedere, scrivere, allegare file.

## Lo staff

- `/admin-ticket ruolo aggiungi` aggiunge un ruolo di supporto. Con il livello «addetto» vede e risponde; con «admin» chiude, forza la chiusura e vede i ticket riservati agli admin.
- `/admin-ticket-opzioni permessi` dà a un pannello una squadra sua, osservatori, e toglie singoli permessi all'utente.
- `/ticket reperibile`: ogni membro dello staff decide se essere avvisato a ogni nuovo ticket.

## Lavorare un ticket

| Vuoi | Comando |
|---|---|
| prenderlo in carico | `/ticket claim` |
| lasciarlo o passarlo | `/ticket rilascia`, `/ticket passa` |
| aggiungere o togliere qualcuno | `/ticket add`, `/ticket remove` |
| parlarne tra staff | `/ticket note` (thread privato) |
| rispondere con un testo pronto | `/ticket pronta` |
| segnare la priorità | `/ticket priority` |
| chiedere se si può chiudere | `/ticket chiedi-chiusura` |
| chiudere | `/ticket close` |
| riaprire | `/ticket riapri`, se il pannello tiene il canale |

Le stesse cose sono nei bottoni dentro il ticket.

## Regole per pannello

| Vuoi | Comando |
|---|---|
| quanti ticket aperti, pausa tra uno e l'altro | `/admin-ticket-opzioni limiti` |
| orari di apertura | `/admin-ticket-opzioni orari` |
| chi può aprire, per ruolo | `/admin-ticket-opzioni accesso` |
| nome del canale, categorie di riserva, ticket come thread | `/admin-ticket-opzioni canale` |
| chi avvisare all'apertura | `/admin-ticket-opzioni avvisi` |
| presa in carico esclusiva o automatica | `/admin-ticket-opzioni presa` |
| conferma, due passi, eliminazione dopo ore | `/admin-ticket-opzioni chiusura` |
| se nessuno scrive da N minuti: chiudi, elimina o scrivi | `/admin-ticket-opzioni regole` |
| voto a stelle alla fine | `/admin-ticket voto` |

Di base ogni persona ha un ticket aperto alla volta (`/admin-ticket limite`).

## La copia del ticket

Alla chiusura il bot prepara la **trascrizione** (testo, pagina web o entrambi).

- `/admin-ticket archivio`: la mette in un canale tuo. Dal pannello si collega anche Google Drive.
- Una copia cifrata resta sul pannello per 90 giorni, solo per lo staff.
- La persona la riceve in privato, se il pannello lo prevede.

## Rispondere da soli alle domande solite

- `/admin-ticket risposte standard`: il bot propone di salvare le risposte buone dello staff. Le usa solo dopo l'approvazione.
- `/admin-ticket risposte articolo`: scrivi tu un articolo.
- `/admin-ticket sollecito`: se lo staff non risponde entro N minuti, il bot chiede cosa serve e chiama il ruolo giusto.
- Con l'[AI](Intelligenza-artificiale.md) accesa, `/ticket assistente` prepara una bozza per lo staff. Non risponde mai al posto suo con testo inventato.

## ModMail: ticket in privato

La persona scrive in privato al bot e lo staff risponde da un canale.

1. `/admin-ticket modmail attiva` con una categoria.
2. Lo staff risponde con `/ticket rispondi`, anche in forma anonima, e chiude con `/ticket dm-chiudi`.

Quello che lo staff scrive **senza** `/ticket rispondi` resta interno. Con l'opzione `inoltra_tutto` è il contrario: tutto parte, tranne le righe che iniziano con `//`.

Ogni persona ha una sola conversazione aperta alla volta, in tutti i server.

## Fermare gli abusi

`/admin-ticket lista-nera` (persone e ruoli), `/admin-ticket modmail blocca`, `/admin-ticket sospendi` (nessuno può aprire, con un motivo), `/admin-ticket chiudi-tutti`.

## Cosa non fa

- Non crea la categoria al posto tuo con `/admin-ticket setup`, e non ne cambia i permessi: li decidi tu su Discord.
- Discord permette 50 canali per categoria: oltre servono categorie di riserva o i thread.
- La trascrizione non contiene gli allegati originali: solo immagini controllate.
- Un canale cancellato a mano su Discord chiude il ticket, ma la trascrizione può mancare.

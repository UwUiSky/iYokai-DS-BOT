<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Right-click-menus.md)

# Menu del tasto destro e comandi brevi

Un menu si apre con il tasto destro (o tenendo premuto dal telefono) su un utente o su un messaggio, alla voce **App**.

## Nel server (bot principale)

| Menu | Su cosa | Cosa fa | Chi |
|---|---|---|---|
| **Apri ticket** | un messaggio | Apre un ticket partendo dal messaggio. Lo staff può aggiungere anche l'autore del messaggio. | tutti |
| **Orari nel mio fuso** | un messaggio | Riscrive gli orari del messaggio in modo che ognuno li veda nel proprio fuso. | tutti |
| **Richiedi copia sicura** | un messaggio | Mostra solo a te una copia ripulita degli allegati (al massimo 5), senza aprire l'originale. | chi ha il permesso «Gestire i messaggi» |
| **Riestrai giveaway** | un messaggio | Sull'annuncio di un giveaway finito: estrae altri vincitori tra chi ha partecipato. | chi ha il permesso «Gestire il server» o il ruolo admin del bot |
| **Salva citazione** | un messaggio | Salva il messaggio tra le citazioni del server. | tutti |
| **Scheda moderazione** | un utente | Apre la scheda dell'utente (date, casi, note, rischio) con cinque tasti rapidi per le sanzioni. | chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot |
| **Segnala messaggio** | un messaggio | Manda il messaggio allo staff, come `/utility report`. | tutti |
| **Statistiche del canale** | un messaggio | Le statistiche del canale dove sta il messaggio, negli ultimi 30 giorni. | tutti, oppure solo i ruoli scelti con `/admin-moduli statistiche impostazioni` |
| **Statistiche del membro** | un utente | Le statistiche del membro negli ultimi 30 giorni. | tutti, oppure solo i ruoli scelti con `/admin-moduli statistiche impostazioni` |

## Ovunque, con iYokai App sul tuo account

| Menu | Su cosa | Cosa fa | Chi |
|---|---|---|---|
| **Citazione come immagine** | un messaggio | Fa un'immagine con il testo e l'autore del messaggio. | tutti |
| **Controlla i link** | un messaggio | Dice se i link del messaggio sembrano pericolosi. | tutti |
| **Leggi ad alta voce** | un messaggio | Ti manda in privato il messaggio letto a voce. | tutti |
| **Meme da questa immagine** | un messaggio | Fa un meme con l'immagine del messaggio. | tutti |
| **Profilo** | un utente | La scheda pubblica dell'utente. | tutti |
| **Ricordamelo** | un messaggio | Ti ricorda il messaggio in privato, tra il tempo che scegli. | tutti |
| **Salva come risposta pronta** | un messaggio | Salva il testo tra le tue risposte pronte. | tutti |
| **Salva nei segnalibri** | un messaggio | Mette il messaggio nei tuoi segnalibri (`/segnalibri elenco`). | tutti |
| **Segnala alla rete iYokai** | un messaggio | Segnala il messaggio a chi gestisce iYokai. | tutti |
| **Spiega o riassumi** | un messaggio | Spiega o riassume il messaggio con l'AI. | tutti |
| **Stato rete iYokai** | un utente | Solo su te stesso: dice in quanti server della rete dei ban compare il tuo account. | tutti |
| **Testo pulito** | un messaggio | Il testo del messaggio senza formattazione, pronto da copiare. | tutti |
| **Traduci** | un messaggio | Traduce il messaggio nella tua lingua. | tutti |
| **Trascrivi vocale** | un messaggio | Scrive il testo di un messaggio vocale. | tutti |

## Comandi brevi

Fanno la stessa cosa del comando lungo, con gli stessi permessi.

| Breve | Comando vero |
|---|---|
| `/ban` | `/mod-ban ban` |
| `/kick` | `/mod-ban kick` |
| `/mute` | `/mod-sanzioni mute` |
| `/pause` | `/music pause` |
| `/play` | `/music play` |
| `/queue` | `/music coda mostra` |
| `/resume` | `/music resume` |
| `/shadowban` | `/mod-sanzioni shadowban dai` |
| `/skip` | `/music skip` |
| `/stop` | `/music stop` |

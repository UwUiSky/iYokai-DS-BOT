<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Commands-Tickets.md)

# Comandi: Ticket

76 comandi. Come si configura, passo per passo: [Ticket](Ticket.md).

## [/ticket](Gruppo-ticket.md)

I comandi che si usano **dentro** un ticket: chi ha chiesto aiuto e lo staff. Come si prepara il sistema è in [`/admin-ticket`](Gruppo-admin-ticket.md) e [`/admin-ticket-pannelli`](Gruppo-admin-ticket-pannelli.md).

| Sottocategoria | Comandi |
|---|---|
| [Aprire e chiudere](Gruppo-ticket.md#aprire-e-chiudere) | [apri](Gruppo-ticket.md#ticket-apri), [close](Gruppo-ticket.md#ticket-close), [chiedi-chiusura](Gruppo-ticket.md#ticket-chiedi-chiusura), [forceclose](Gruppo-ticket.md#ticket-forceclose), [riapri](Gruppo-ticket.md#ticket-riapri), [tieni-aperto](Gruppo-ticket.md#ticket-tieni-aperto), [transcript](Gruppo-ticket.md#ticket-transcript) |
| [Chi se ne occupa](Gruppo-ticket.md#chi-se-ne-occupa) | [claim](Gruppo-ticket.md#ticket-claim), [rilascia](Gruppo-ticket.md#ticket-rilascia), [passa](Gruppo-ticket.md#ticket-passa), [reperibile](Gruppo-ticket.md#ticket-reperibile), [priority](Gruppo-ticket.md#ticket-priority), [note](Gruppo-ticket.md#ticket-note) |
| [Persone e nome](Gruppo-ticket.md#persone-e-nome) | [add](Gruppo-ticket.md#ticket-add), [remove](Gruppo-ticket.md#ticket-remove), [rename](Gruppo-ticket.md#ticket-rename), [azzera-pausa](Gruppo-ticket.md#ticket-azzera-pausa) |
| [Risposte veloci](Gruppo-ticket.md#risposte-veloci) | [pronta](Gruppo-ticket.md#ticket-pronta), [assistente](Gruppo-ticket.md#ticket-assistente) |
| [ModMail (ticket in privato)](Gruppo-ticket.md#modmail-ticket-in-privato) | [rispondi](Gruppo-ticket.md#ticket-rispondi), [dm-chiudi](Gruppo-ticket.md#ticket-dm-chiudi) |

## [/admin-ticket](Gruppo-admin-ticket.md)

Le impostazioni generali dei ticket: dove nascono, chi risponde, archivio, risposte pronte, ModMail. Per creare i bottoni: [`/admin-ticket-pannelli`](Gruppo-admin-ticket-pannelli.md). Passo per passo: [Ticket](Ticket.md).

| Sottocategoria | Comandi |
|---|---|
| [Partire](Gruppo-admin-ticket.md#partire) | [setup](Gruppo-admin-ticket.md#admin-ticket-setup), [panel](Gruppo-admin-ticket.md#admin-ticket-panel), [limite](Gruppo-admin-ticket.md#admin-ticket-limite), [categoria aggiungi](Gruppo-admin-ticket.md#admin-ticket-categoria-aggiungi), [categoria togli](Gruppo-admin-ticket.md#admin-ticket-categoria-togli), [categoria elenco](Gruppo-admin-ticket.md#admin-ticket-categoria-elenco) |
| [Chi risponde](Gruppo-admin-ticket.md#chi-risponde) | [ruolo aggiungi](Gruppo-admin-ticket.md#admin-ticket-ruolo-aggiungi), [ruolo togli](Gruppo-admin-ticket.md#admin-ticket-ruolo-togli), [ruolo elenco](Gruppo-admin-ticket.md#admin-ticket-ruolo-elenco) |
| [Tenere in ordine](Gruppo-admin-ticket.md#tenere-in-ordine) | [etichette aggiungi](Gruppo-admin-ticket.md#admin-ticket-etichette-aggiungi), [etichette togli](Gruppo-admin-ticket.md#admin-ticket-etichette-togli), [etichette elenco](Gruppo-admin-ticket.md#admin-ticket-etichette-elenco), [chiusura-auto](Gruppo-admin-ticket.md#admin-ticket-chiusura-auto), [sollecito](Gruppo-admin-ticket.md#admin-ticket-sollecito), [chiudi-tutti](Gruppo-admin-ticket.md#admin-ticket-chiudi-tutti) |
| [Fermare gli abusi](Gruppo-admin-ticket.md#fermare-gli-abusi) | [lista-nera](Gruppo-admin-ticket.md#admin-ticket-lista-nera), [sospendi](Gruppo-admin-ticket.md#admin-ticket-sospendi) |
| [Archivio, voti e numeri](Gruppo-admin-ticket.md#archivio-voti-e-numeri) | [archivio](Gruppo-admin-ticket.md#admin-ticket-archivio), [log](Gruppo-admin-ticket.md#admin-ticket-log), [voto](Gruppo-admin-ticket.md#admin-ticket-voto), [stats](Gruppo-admin-ticket.md#admin-ticket-stats) |
| [Risposte pronte](Gruppo-admin-ticket.md#risposte-pronte) | [risposte articolo](Gruppo-admin-ticket.md#admin-ticket-risposte-articolo), [risposte standard](Gruppo-admin-ticket.md#admin-ticket-risposte-standard), [risposte elenco](Gruppo-admin-ticket.md#admin-ticket-risposte-elenco), [risposte modifica](Gruppo-admin-ticket.md#admin-ticket-risposte-modifica), [risposte elimina](Gruppo-admin-ticket.md#admin-ticket-risposte-elimina) |
| [ModMail](Gruppo-admin-ticket.md#modmail) | [modmail attiva](Gruppo-admin-ticket.md#admin-ticket-modmail-attiva), [modmail opzioni](Gruppo-admin-ticket.md#admin-ticket-modmail-opzioni), [modmail blocca](Gruppo-admin-ticket.md#admin-ticket-modmail-blocca) |
| [Roblox](Gruppo-admin-ticket.md#roblox) | [bloxlink](Gruppo-admin-ticket.md#admin-ticket-bloxlink) |

## [/admin-ticket-pannelli](Gruppo-admin-ticket-pannelli.md)

Un **pannello** è un tipo di ticket con il suo bottone, le sue domande e la sua categoria: «Aiuto», «Candidature», «Segnalazioni». Si crea, si riempie e si pubblica.

| Sottocategoria | Comandi |
|---|---|
| [Creare un pannello](Gruppo-admin-ticket-pannelli.md#creare-un-pannello) | [modello](Gruppo-admin-ticket-pannelli.md#admin-ticket-pannelli-modello), [crea](Gruppo-admin-ticket-pannelli.md#admin-ticket-pannelli-crea), [duplica](Gruppo-admin-ticket-pannelli.md#admin-ticket-pannelli-duplica), [elenco](Gruppo-admin-ticket-pannelli.md#admin-ticket-pannelli-elenco), [rimuovi](Gruppo-admin-ticket-pannelli.md#admin-ticket-pannelli-rimuovi) |
| [Le domande all'apertura](Gruppo-admin-ticket-pannelli.md#le-domande-allapertura) | [modulo-aggiungi](Gruppo-admin-ticket-pannelli.md#admin-ticket-pannelli-modulo-aggiungi), [modulo-mostra](Gruppo-admin-ticket-pannelli.md#admin-ticket-pannelli-modulo-mostra), [modulo-togli](Gruppo-admin-ticket-pannelli.md#admin-ticket-pannelli-modulo-togli), [modulo-copia](Gruppo-admin-ticket-pannelli.md#admin-ticket-pannelli-modulo-copia) |
| [I motivi](Gruppo-admin-ticket-pannelli.md#i-motivi) | [motivo-aggiungi](Gruppo-admin-ticket-pannelli.md#admin-ticket-pannelli-motivo-aggiungi), [motivo-togli](Gruppo-admin-ticket-pannelli.md#admin-ticket-pannelli-motivo-togli) |
| [Aspetto e pubblicazione](Gruppo-admin-ticket-pannelli.md#aspetto-e-pubblicazione) | [aspetto](Gruppo-admin-ticket-pannelli.md#admin-ticket-pannelli-aspetto), [pubblica](Gruppo-admin-ticket-pannelli.md#admin-ticket-pannelli-pubblica) |

## [/admin-ticket-opzioni](Gruppo-admin-ticket-opzioni.md)

Le regolazioni fini di **ogni pannello**. Nessuna è obbligatoria: si cambiano quando serve. Dove si può scrivere «nessuno», quella parola toglie la scelta.

| Sottocategoria | Comandi |
|---|---|
| [Vedere tutto](Gruppo-admin-ticket-opzioni.md#vedere-tutto) | [mostra](Gruppo-admin-ticket-opzioni.md#admin-ticket-opzioni-mostra) |
| [Chi può aprire e quando](Gruppo-admin-ticket-opzioni.md#chi-può-aprire-e-quando) | [accesso](Gruppo-admin-ticket-opzioni.md#admin-ticket-opzioni-accesso), [orari](Gruppo-admin-ticket-opzioni.md#admin-ticket-opzioni-orari), [limiti](Gruppo-admin-ticket-opzioni.md#admin-ticket-opzioni-limiti) |
| [Il canale del ticket](Gruppo-admin-ticket-opzioni.md#il-canale-del-ticket) | [canale](Gruppo-admin-ticket-opzioni.md#admin-ticket-opzioni-canale), [permessi](Gruppo-admin-ticket-opzioni.md#admin-ticket-opzioni-permessi) |
| [Avvisi e messaggi](Gruppo-admin-ticket-opzioni.md#avvisi-e-messaggi) | [avvisi](Gruppo-admin-ticket-opzioni.md#admin-ticket-opzioni-avvisi), [messaggi](Gruppo-admin-ticket-opzioni.md#admin-ticket-opzioni-messaggi) |
| [Presa in carico](Gruppo-admin-ticket-opzioni.md#presa-in-carico) | [presa](Gruppo-admin-ticket-opzioni.md#admin-ticket-opzioni-presa), [attesa](Gruppo-admin-ticket-opzioni.md#admin-ticket-opzioni-attesa) |
| [Chiusura e automatismi](Gruppo-admin-ticket-opzioni.md#chiusura-e-automatismi) | [chiusura](Gruppo-admin-ticket-opzioni.md#admin-ticket-opzioni-chiusura), [regole](Gruppo-admin-ticket-opzioni.md#admin-ticket-opzioni-regole) |

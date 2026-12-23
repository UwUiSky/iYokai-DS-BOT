The general ticket settings: where they are created, who answers, archive, ready answers, ModMail. To create the buttons: [`/admin-ticket-pannelli`](Gruppo-admin-ticket-pannelli.md). Step by step: [Tickets](Ticket.md).

## Getting started

### setup
The minimum to begin: the category where the channels are created and the role that answers.

### panel
Posts the **simple** panel, with a single button, in the channel you are in. To have more than one, with your own questions and texts, use the panels.

### limite
How many tickets one person can have open at once, from 1 to 5.

### categoria aggiungi
Adds a choice to the simple panel ("Technical support", "Reports"), each in its own Discord category.

### categoria togli
Removes a choice, written with its exact name.

### categoria elenco
The current choices and where they lead.

## Who answers

### ruolo aggiungi
A staff role. An **agent** sees and answers; an **admin** can also force the closure and see reserved tickets.

### ruolo togli
It won't see new tickets. The ones already open stay visible until they close.

### ruolo elenco
The ticket staff roles, with their level.

## Keeping things tidy

### etichette aggiungi
A colored label to put on tickets: "waiting", "bug", "payments". 25 at most.

### etichette togli
Removes it, also from the tickets that have it.

### etichette elenco
All the labels.

### chiusura-auto
Closes by itself the tickets where nobody has written for a while. `0` turns it off. It applies to tickets opened from now on.

### sollecito
If the staff doesn't answer within the minutes you choose, the bot asks the person what they need, tries a ready answer and, if that isn't enough, calls the role.

### chiudi-tutti
Closes the open tickets, 25 at a time; if some are left, repeat.

## Stopping abuse

### lista-nera
Who can't open tickets, a person or a role. The staff is never blocked.

### sospendi
Closes ticket opening for everyone, with a reason, for example at night or during a problem. Used **without a reason** it reopens.

## Archive, ratings and numbers

### archivio
Where the conversation of every closed ticket ends up: a channel and, if you connect it from the web panel, Google Drive too.

### log
Which ticket actions to write in the log. They are **all off** until you turn them on.

### voto
When the ticket closes, asks privately for a rating from 1 to 5 stars, plus a question of yours if you want.

### stats
Tickets opened and closed, first response time, ratings; also for a single agent. With `dettagli:True` peak hours, backlog and reasons.

## Ready answers
A small knowledge base: the questions that always come up, with the answer written once.

### risposte articolo
Writes an article in a window, corrects one or deletes it.

### risposte standard
For one panel, the bot learns the answers the staff keeps repeating and suggests them: they only count after a person approves them.

### risposte elenco
The approved ones, or those waiting.

### risposte modifica
Corrects the text.

### risposte elimina
Deletes it.

## ModMail
Tickets by private message: handy for people who don't want to open a channel. It makes sense in a server where the staff prefers to write everything from one place.

### modmail attiva
Turns it on and chooses the category for the staff channels. Turning it off doesn't close the ongoing conversations.

### modmail opzioni
Anonymous or signed answers; every staff message forwarded by itself (those starting with `//` stay internal); confirmation before sending.

### modmail blocca
A person can no longer use ModMail. Their open conversation closes. `bloccato:False` lets them back in.

## Roblox

### bloxlink
Saves the server's Bloxlink key, needed to show the Roblox profile of the person in the ticket. You paste it in a private window; empty removes it. Then turn it on with `roblox` in `/admin-ticket setup`.

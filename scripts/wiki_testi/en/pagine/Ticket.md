# Tickets

A private channel between a person and the staff, opened with a button.

Commands: [Ticket commands](Comandi-Ticket.md).

## How to set it up

### The short way

1. Turn on the **{m:tickets}** module with `/admin-bot setup attiva`.
2. On Discord, create a `Tickets` category, hidden from `@everyone`.
3. `/admin-ticket setup`: choose the category and the staff role.
4. Go to the channel where people ask for help and write `/admin-ticket panel`.

### With several topics

A **panel** is a button with its own rules. A server has up to 25.

1. `/admin-ticket-pannelli crea`: name, category, button label, welcome message. Or `/admin-ticket-pannelli modello` to start from a ready-made one.
2. `/admin-ticket-pannelli modulo-aggiungi`: up to 5 questions to fill in before opening.
3. `/admin-ticket-pannelli motivo-aggiungi`: ready-made reasons to pick from a menu.
4. `/admin-ticket-pannelli pubblica` in the chosen channel: puts the buttons of one or more panels there.
5. `/admin-ticket-opzioni mostra`: a summary of everything.

**The bot must be able to:** manage channels and roles in the category, view, write, attach files.

## The staff

- `/admin-ticket ruolo aggiungi` adds a support role. With the "agent" level it sees and answers; with "admin" it closes, forces the closure and sees the tickets reserved to admins.
- `/admin-ticket-opzioni permessi` gives a panel its own team and observers, and takes single permissions away from the user.
- `/ticket reperibile`: each staff member decides whether to be notified about every new ticket.

## Working on a ticket

| You want to | Command |
|---|---|
| take it | `/ticket claim` |
| leave it or hand it over | `/ticket rilascia`, `/ticket passa` |
| add or remove someone | `/ticket add`, `/ticket remove` |
| talk about it among staff | `/ticket note` (private thread) |
| answer with a ready text | `/ticket pronta` |
| mark the priority | `/ticket priority` |
| ask whether it can be closed | `/ticket chiedi-chiusura` |
| close it | `/ticket close` |
| reopen it | `/ticket riapri`, if the panel keeps the channel |

The same things are in the buttons inside the ticket.

## Rules for each panel

| You want | Command |
|---|---|
| how many open tickets, wait between one and the next | `/admin-ticket-opzioni limiti` |
| opening hours | `/admin-ticket-opzioni orari` |
| who can open, by role | `/admin-ticket-opzioni accesso` |
| channel name, spare categories, tickets as threads | `/admin-ticket-opzioni canale` |
| who to notify on opening | `/admin-ticket-opzioni avvisi` |
| exclusive or automatic taking | `/admin-ticket-opzioni presa` |
| confirmation, two steps, deletion after hours | `/admin-ticket-opzioni chiusura` |
| if nobody writes for N minutes: close, delete or write | `/admin-ticket-opzioni regole` |
| a star rating at the end | `/admin-ticket voto` |

By default each person has one open ticket at a time (`/admin-ticket limite`).

## The copy of the ticket

On closing, the bot prepares the **transcript** (text, web page or both).

- `/admin-ticket archivio`: puts it in a channel of yours. From the panel you can also connect Google Drive.
- An encrypted copy stays on the panel for 90 days, only for the staff.
- The person receives it privately, if the panel is set that way.

## Answering the usual questions automatically

- `/admin-ticket risposte standard`: the bot suggests saving the staff's good answers. It only uses them after approval.
- `/admin-ticket risposte articolo`: you write an article.
- `/admin-ticket sollecito`: if the staff doesn't answer within N minutes, the bot asks what is needed and calls the right role.
- With the [AI](Intelligenza-artificiale.md) on, `/ticket assistente` prepares a draft for the staff. It never answers in their place with made-up text.

## ModMail: tickets by private message

The person writes privately to the bot and the staff answers from a channel.

1. `/admin-ticket modmail attiva` with a category.
2. The staff answers with `/ticket rispondi`, anonymously too, and closes with `/ticket dm-chiudi`.

What the staff writes **without** `/ticket rispondi` stays internal. With the `{o:admin-ticket modmail opzioni:inoltra_tutto}` option it is the opposite: everything is sent, except lines starting with `//`.

Each person has a single open conversation at a time, across all servers.

## Stopping abuse

`/admin-ticket lista-nera` (people and roles), `/admin-ticket modmail blocca`, `/admin-ticket sospendi` (nobody can open, with a reason), `/admin-ticket chiudi-tutti`.

## What it doesn't do

- It doesn't create the category for you with `/admin-ticket setup`, and doesn't change its permissions: you decide them on Discord.
- Discord allows 50 channels per category: beyond that you need spare categories or threads.
- The transcript doesn't contain the original attachments: only checked images.
- A channel deleted by hand on Discord closes the ticket, but the transcript may be missing.

The commands used **inside** a ticket, by the person asking for help and by the staff. How to set the system up is in [`/admin-ticket`](Gruppo-admin-ticket.md) and [`/admin-ticket-pannelli`](Gruppo-admin-ticket-pannelli.md).

## Opening and closing

### apri
Opens a ticket without looking for the panel. The staff can open one **for** someone else, or starting from a message to quote, adding its author too.

### close
Closes the ticket and, if that is on, saves the conversation. The reason stays with the ticket. In some panels the person who opened it can close it too.

### chiedi-chiusura
Asks the person "is it solved?" with two buttons: **Accept** closes, **Reject** keeps it open. Without an answer the ticket closes after the hours you set.

### forceclose
Staff only: closes and **deletes the channel right away**, with no waiting and no confirmation. For spam tickets.

### riapri
Reopens a closed ticket, if the panel keeps closed channels.

### tieni-aperto
This ticket no longer closes by itself, even if nobody writes. With `attivo:False` it goes back to normal.

### transcript
Get the conversation in a file right away, without closing.

## Who takes care of it

### claim
Take the ticket: the rest of the staff see that you are on it.

### rilascia
Leaves it free for someone else.

### passa
Hands it to a specific colleague.

### reperibile
You join or leave the list of people notified about every new ticket. Use it at the start and end of a shift.

### priority
Marks how urgent it is: normal, high, urgent.

### note
Opens a private staff thread attached to the ticket: the person doesn't see it.

## People and name

### add
Lets another person or a whole role into the ticket.

### remove
Takes them out.

### rename
Changes the channel name, to recognize it at a glance.

### azzera-pausa
If the panel makes people wait between one ticket and the next, removes the wait for this person.

## Quick answers

### pronta
Writes an answer prepared earlier, with the name and ticket number filled in.

### assistente
The AI prepares an answer. It shows it to the staff as a **draft to check**, with an idea of who should handle it.

## ModMail (tickets by private message)
The person writes to the bot privately and the staff answers from a channel. These only work inside a ModMail channel.

### rispondi
Sends the answer to the person, signed or anonymous, with a file if you like.

### dm-chiudi
Closes the conversation. The person reads the reason too.

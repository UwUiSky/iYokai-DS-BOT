The fine settings of **each panel**. None is required: change them when you need to. Where you can write "nessuno" (none), that word removes the choice.

## Seeing everything

### mostra
All the options of a panel on one screen.

## Who can open and when

### accesso
Rules by role, read from the top: the first one that matches a role of the person wins. Without rules everyone can open. `solo_admin` creates tickets only the ticket admins can see.

### orari
When it is open, in which time zone, and what people read outside those hours. You can also let them open anyway, with a notice.

### limiti
How many open tickets in the whole panel, how long to wait between two, who skips the rules. `riserva` keeps some empty channels ready, so the ticket opens instantly.

## The ticket channel

### canale
The channel names (`{numero}`, `{utente}`), the spare categories when the first one is full (Discord holds 50 per category), or tickets as private threads.

### permessi
What the person **can't** do in the ticket, who can only watch, which role they have while it is open, and which team answers instead of the general support.

## Notices and messages

### avvisi
Who to mention when it opens, whether to delete the ping right away and whether to pin the first message.

### messaggi
The private texts on opening and closing, and those for when the staff takes or leaves the ticket.

## Taking a ticket

### presa
What happens when a staff member takes it: move the channel, leave the others read-only, or assign it automatically to whoever answers first.

### attesa
After the staff answers, if the person goes quiet, the ticket moves to the "waiting" category: you see at once what is left to do.

## Closing and automations

### chiusura
Confirmation, who can close, the format of the saved conversation. With `due_passi` the closed channel does **not** disappear: the Reopen, Delete and Transcript buttons stay, and it can delete itself after some hours.

### regole
"If the user doesn't write for a day, send a message; after three, close." You can add more than one.

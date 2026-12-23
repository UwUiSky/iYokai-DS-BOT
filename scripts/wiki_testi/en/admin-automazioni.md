Making things happen by themselves: answering a word, starting a tag at a set time, creating the server's own commands.

## Automatic replies
The bot reads a word and answers.

### risposte crea
One word, one reply. You can limit it to a channel or a role.

### risposte elenco
All of them, with their numbers.

### risposte mostra
A single one in detail, with who is excluded.

### risposte modifica
Changes it. `ovunque:True` removes the channel and role limits.

### risposte escludi
People, channels or roles that don't trigger it.

### risposte elimina
Deletes one.

### risposte svuota
Deletes them all, after you confirm. There is no going back.

### risposte globali
Whether to also use the replies shared by all servers, written by the bot owner.

## Triggers
They start a tag without anyone calling it.

### inneschi aggiungi
When: someone adds a reaction, every so often, at a set time, on a button, when a role is given or removed, or on every message in a channel.

### inneschi elenco
The active ones.

### inneschi avvia-ora
Starts it right away, to try it.

### inneschi togli
Removes it.

### programma
An action in a while: give or remove a role, a message, reopen a channel. 5 waiting at most. When it starts, the bot checks again that you still have permission.

## Your own commands and menus

### slash pubblica
Creates a real `/` command of the server, which answers with a tag.

### slash menu
Adds an entry to the menu that opens with a **right click** (or a long press) on a person or a message.

### slash elenco
Commands and entries created.

### slash togli
Removes a command.

## When something is wrong

### script errori
The last 10 errors of a tag's script: they tell you where to fix it.

Saving the server and putting it back together. A copy contains roles, channels and permissions; if you want, also bans, nicknames and the latest messages. Loading a copy **adds** what is missing: whatever is already there, with the same name, is reused.

## Saving and loading

### salva
Makes a copy now. An idea: do it before every big change.

### lista
The copies you have; with a number, what one contains.

### carica
Loads a copy, choosing the parts. After an attack use `ultima_automatica:True` (owner only).

### stato
How far the loading has got.

### annulla
Stops it. What is already done stays.

### elimina
Deletes a copy. For 7 days you can still get it back, with `recupera:True`.

### registro
Who has used the copies.

## A channel, a role, a chat

### copia canale
The duplicate of a channel with its permissions, or of a whole category.

### copia ruolo
The duplicate of a role.

### chat salva
The latest messages of a channel, up to 1000.

### chat carica
Writes them again, even in another channel. Attached files are good for about a day; after that only the link remains.

## Files and templates

### esporta
A file with the structure, the channels, the roles, the bans or the reactions to a message.

### importa
Reads that file and lets you choose what to apply.

### modello
A template is a copy **without** people, bans and messages, to reuse or share. Some are ready-made.

### raccolta
The public collection: search, vote, use, submit your own. Submissions are checked first.

## A second, spare server
If the server gets destroyed or closed, you already have one ready. It updates by itself every 6 hours.

### main
Step 1, in the main server: tells the bot "this is the original".

### crea
Step 2, still in the main one: gives you a code and the links to prepare the new server. A bot can't create it alone: you do it.

### collega
Step 3, in the **new** server: write the code.

### ripristino modo
How to bring people back: with a permission given earlier (they come back by themselves), or with a simple invite.

### ripristino utenti
Brings people into the new server. People who had left on their own aren't disturbed.

### promuovi
The main one is lost: the spare one takes its place.

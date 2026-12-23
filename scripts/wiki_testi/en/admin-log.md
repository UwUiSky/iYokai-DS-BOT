The record of what happens: deleted messages, changed roles, joins, sanctions. It is there to understand **who did what**. Only the staff should see the channel.

## Where the logs go

### crea-canali
The quickest way: creates a private category with one channel per type.

### crea-forum
The same, but in a single forum with one post per type: tidier if you have few free channels.

### canale
Chooses by hand a channel or a forum for one type of log.

### rotta
Moves **a single event** to a channel of its own, leaving the others where they are.

### vista-forum
On top of the normal logs, a forum with one post per channel or per moderation case: the whole story of one thing in a single place.

### stato
Where each type of log goes and whether the bot can write there.

## What to record

### eventi
Opens a panel to turn each single event on or off.

### ignora
Channels, people or roles that should not be recorded, or messages that start a certain way (for example another bot's commands).

### formato
Rewrites the text of an event with placeholders such as `{utente}`, `{canale}`, `{data}`. Without text it goes back to the default.

### webhook
Logs come out grouped, faster and with fewer messages. Useful in very active servers. Turning it off deletes the webhooks it created.

## Searching the past

### cerca utente
What happened to a person, or because of them.

### cerca canale
The history of a channel.

### cerca ruolo
Who gave it, removed it or changed it.

### esporta
The whole history in a JSON file. If it is huge it stops and tells you from which point it is missing.

## Saving a conversation

### archivio-canale
A file with the latest messages of a channel, **including those just deleted** that the bot still remembers.

### istantanea
Puts a channel's messages on a private web page that expires by itself, after 7 days at most. You choose who can open it. It needs the web panel.

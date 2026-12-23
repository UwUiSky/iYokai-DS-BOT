These commands are **only for the bot owner** and are only visible in their server. The sensitive ones also ask for a 6-digit code from the authenticator app (`{o:owner system eval:codice}`).

## How the bot is doing

### system stats
How many servers, people, commands.

### system memory-status
How much memory it uses.

### system announce
An announcement in **all** servers.

### system leave-guild
The bot leaves a server.

### system richieste-canale
Where proposals for new commands arrive.

### system risposte-globali
Up to 20 automatic replies, the same everywhere. Each server can turn them off.

## Parts of the program

### cog reload
Reloads a part without restarting; it can take it from GitHub.

### cog load
Turns a part on.

### cog unload
Turns a part off.

### system eval
Runs Python code inside the bot. **Dangerous**: never paste code written by others.

### system shell
Runs a command on the computer where the bot runs. **Dangerous** in the same way.

### system chiave-soccorso
A key to keep in a safe place, to get back in if you lose access. It is shown only once.

## Premium

### premium panel
The panel with all the modules and prices.

### premium piano
Limits, prices and discounts of the plans.

### premium toggle
A module becomes paid, or goes back to free.

### premium list
Which modules are paid.

### premium grant
Gives premium to a server, gives seats to a person, or creates a gift code.

### premium revoke
Takes it away.

### premium subscriptions
A server's subscriptions.

### premium status-all
Everyone's.

### premium whitelist-add
A server with everything free.

### premium whitelist-list
Which ones they are.

### premium whitelist-remove
Removes one.

### desktop licenza
A person's iYokai Desktop license: status, revocation, how many devices.

## Blocking people and servers

### blacklist utente-add
That person can no longer use the bot, anywhere.

### blacklist utente-list
Who is blocked.

### blacklist utente-remove
Unblocks them.

### blacklist server-add
The bot leaves the server and doesn't go back.

### blacklist server-list
The blocked servers.

### blacklist server-remove
Unblocks one.

### system ban-rete
Marks a person for life in the iYokai network, and informs the servers that want to know. It asks you to confirm.

### rete
Blocks a **server** that sends false reports.

### system ban-ac
Out of all tournaments with the anticheat, both person and PC. With `togli` it lets them back in, with `fiducia` it allows someone to lift these bans, with nothing it shows the history.

## Security

### system segnali-account
An account's signals, including the IP address. **Only the bot owner** sees it, in private: never the server admins.

### system storico-vpn
In which servers a person was seen with a VPN.

### system codice-caso
Who a case code belongs to: needed for requests from the authorities.

### immagini-trappola
The images used for scams, which servers can have recognized: approve, reject, add.

### parole-odio
The variants of hate words the filters recognize.

## Personal data

### privacy richieste
Who has asked for their data to be deleted.

### privacy approva
Deletes it and informs the person.

### privacy rifiuta
Refuses, explaining why.

### nsfw
Corrects a person's age in the adult bot, or unblocks them.

## Artificial intelligence

### ai modello
Which service the bot uses and how much it can write.

### ai manutenzione
Stops the AI everywhere, with a message.

### ai boss-rete
A boss that appears in all the servers taking part. Without a name it closes it.

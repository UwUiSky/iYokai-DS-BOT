Everything that **makes a person leave** the server, temporary bans and appeals. Before each sanction the bot tries to tell the person privately; if their messages are closed, the sanction goes ahead anyway and the reply says so.

## Kicking and banning
From lightest to heaviest: a kick lets people come straight back, a softban does too but cleans up their messages, a tempban ends by itself, a ban doesn't.

### kick
Makes the person leave; they can come back with an invite. If you want, it also deletes their recent messages.

### softban
Bans and unbans right away: it deletes the recent messages in one go (the last day by default) without keeping the person out. If the automatic unban fails the bot tells you, and you can do it by hand with `/mod-ban unban`.

### tempban
A ban that ends by itself, even if the bot restarts in the meantime. Three modes: **out of the server**; **out, with an invite and roles on return**; **isolation**, meaning they stay but see only one channel. To make it longer or shorter: `/mod-casi caso durata`.

### ban
A ban with no end. You can choose how many days of messages to delete (0-7) and whether to allow an appeal.

### unban
Removes the ban, including temporary bans and isolation. It needs the ID, because the person is not in the server: find it with `/mod-ban cerca`. If the ban had reached other servers in the network, it is removed there too.

### cerca
Searches the bans by part of the name, ID or a word in the reason. It uses the list read in the last 5 minutes; with `aggiorna:True` it reads it again from Discord. In servers with very many bans the search may be incomplete, and the bot says so.

## Many people at once
For a wave of fake accounts. Every command has a cap and always skips the staff and anyone above the bot.

### massa ban
Up to 50 people at a time, by mention or ID: it also works on people who are not (or no longer) in the server.

### massa kick
The same, but it only makes them leave.

### massa unban
Removes the ban from several IDs. People in isolation must be released one by one with `/mod-ban unban`.

### massa entrati
The fastest one after a raid: it takes everyone who joined in the last minutes, says how many they are and asks you to confirm. 200 at a time at most; if some are left, repeat.

### massa invito
Like `massa entrati`, but it picks the people who came with a certain invite. As you type, the field suggests the invites the bot has seen being used, with how many people joined. 200 at a time at most.

## Appeals
A banned person finds the **Appeal** button in the private message. Their text arrives in the channel you choose, with **Accept** and **Reject**.

### appelli canale
Chooses the staff channel and turns appeals on; without a channel it turns them off. The button only appears on bans given **from now on**.

### appelli timeout
Allows appeals against timeouts too. You need the channel first.

### appelli elenco
The latest appeals with their status and case number. You can filter them, for example only the open ones.

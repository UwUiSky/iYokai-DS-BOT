Working on channels instead of people: cleaning, locking, slowing down, managing voice. In an emergency it closes the whole server with one command.

## Cleaning

### clear
Looks at the latest messages (up to 1000) and deletes those that pass **all** the filters you chose: from a person, from a role, with links, with invites, with a word, between two messages, older or newer than a duration. Without filters it deletes everything. Discord only lets bots remove messages older than 14 days one at a time: the bot does part of them and tells you to repeat.

### reazioni
Removes the reactions from the latest messages and leaves the messages. With `emoji` it only removes that one.

### esporta-chat
Saves the latest messages to a text file that only you receive. For attachments it keeps name, type and size. The bot checks again that you can see and manage that channel.

## Locking and slowing down a channel

### lock
Members can no longer write, but can still read. With `durata` it reopens by itself (up to 30 days).

### unlock
Reopens the channel with the permissions it had before.

### slowmode
The minimum time between two messages from the same person, in one channel or in all those of a category (up to 50). Discord goes up to 6 hours; with `lunga` the bot handles waits from 7 hours to 7 days, without affecting the staff. `seconds:0` removes it; with nothing written it shows where it is active.

### thread
Creates, archives or deletes a thread. Deleting it removes all its messages, so it asks you to confirm.

## Closing the whole server
For an emergency: a raid, a stolen staff account. The bot saves the permissions as they were and later puts them back exactly the same, even if it restarts in the meantime.

### blocco attiva
Locks every channel and stops invites. If you want, it also hides the channels and creates `#server-bloccato` with the notice, kicks or bans whoever joins, and removes dangerous permissions from the roles below the bot. With `minuti` it reopens by itself (one day at most).

### blocco canali
Locks only the channels you pick from a menu, up to 25. You can save them as a group and use `gruppo:True` the next time.

### blocco stato
Tells you whether there is a lockdown, who started it, since when and until when.

### blocco togli
Reopens everything as it was. If **panic** was turned on with reserved commands, only the owner or a trusted person of the anti-nuke can lift it.

## Voice channels

### vocale dove
Which voice channel a person is in. With `avvisa:True`, if they aren't in one, it writes to you when they join.

### vocale sposta
Moves a member to another voice channel.

### vocale sposta-tutti
Moves everyone from one voice channel to another. If they are many it works in batches: the bot says how many are left.

### vocale muta
Closes a person's microphone for everyone. With `attivo:False` it opens it again.

### vocale sordina
Takes away their audio too: they can't hear or talk. With `attivo:False` everything comes back.

### vocale scollega
Takes them out of the voice channel. They can come back right away.

## Emojis and stickers

### espressione
Adds an emoji or a sticker from an image, or by copying an emoji from another server written in the command. The server needs a free slot for it.

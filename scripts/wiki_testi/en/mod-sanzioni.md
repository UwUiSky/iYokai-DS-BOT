Everything you give to a person who **stays in the server**: warnings, timeouts, mutes, quarantine, shadowban. To make someone leave, use [`/mod-ban`](Gruppo-mod-ban.md). Every sanction creates a numbered case, which you can read and correct with [`/mod-casi`](Gruppo-mod-casi.md).

## Warnings
The first step: a written warning that stays on record. If you have set up the punishment ladder, reaching a certain number of warnings starts the next sanction by itself.

### warn
Records the warning, tries to send it to the person privately and tells you how many they have now. With the ladder on, the reply also says which punishment was triggered and why, or why it could not start.

### massa warn
The same warning to several people at once. Write mentions or IDs separated by spaces; if the list is too long it acts on the first ones and tells you so. Everyone gets their own case and their own ladder.

### applica
Pick one of the server's ready-made reasons and the bot suggests the sanction linked to it. You can change it before confirming. It helps the staff punish everyone the same way for the same thing. Prepare the reasons with `/mod-casi motivi aggiungi`.

## Taking away the right to speak
A **timeout** is Discord's own: simple, but 28 days at most. A **mute** uses a role: it can last up to a year or have no end, and it can also take away the other roles.

### timeout
The person can't write, react or talk until it expires. If you don't write a duration, the one from `/mod-sanzioni opzioni imposta` applies; if there isn't one, the command asks you for it. With `appello:False` the private message has no appeal button.

### untimeout
Removes the timeout right away, without waiting for it to expire. The case stays in the history.

### massa timeout
The same timeout for several people, useful during an argument or group spam. The 28-day limit applies.

### mute
Gives the mute role. Without a duration it stays until you remove it. With `hardmute:True` it also takes away all other roles and gives them back at the end. If the person is in a voice channel you can disconnect them or move them to a channel you choose.

### unmute
Removes the mute role; if it was a hardmute, it gives back the roles that were taken.

## Isolating a person
Use these when you want to stop someone **before** deciding, without making them leave.

### quarantena
Puts the person's roles aside and gives them only the quarantine role: they stay in the server but can't do anything. With or without an end date. If some role is higher than the bot's, the bot can't remove it and says so in the reply. The bot creates the quarantine role by itself the first time.

### libera
Ends the quarantine: removes the role and puts the previous ones back.

### shadowban dai
The person no longer sees any channel except two dedicated ones, one text and one voice: they think they are in the server, but nobody is there to answer. With or without an end date. You must choose the two channels first.

### shadowban togli
Gives back the roles and channels they had before.

### shadowban canali
Chooses the two dedicated channels, or creates them if you don't pick any. If the channel you choose is visible to everyone today, the bot warns you and asks you to confirm: from then on `@everyone` will no longer see it.

## Nicknames

### nick
Changes a member's nickname; without `nuovo` it goes back to their real name. Useful for offensive or unreadable names. It doesn't work on people with a role above the bot's, nor on the server owner.

## Sanction options
These settings apply to the whole server. You look at them once, at the start.

### opzioni imposta
The general panel. Without options it shows the current settings. Here you decide how many days of messages a ban deletes, the timeout length when you don't write one, whether a reason is required, whether the private message says "Staff" instead of your name, whether to ask before punishing, whether to create a case also for bans and timeouts made from Discord's own menu, and when to alert the staff.

### opzioni dm
For each type of sanction, decides whether the person gets the private message. With `testo:True` a window opens to write the text; leaving it empty restores the default one.

### opzioni avvisi
Sends warnings to a channel instead of privately: handy if many people have their private messages closed. Without a channel it goes back to private. The bot must be able to write and use embeds there.

### opzioni azioni
Gives a role **one single** action, for example only timeouts to trial moderators. Without options it shows who already has what. Role hierarchy checks always apply. With `togli:True` and no action it takes them all away.

### opzioni muto
Chooses the mute role or creates one. With `aggiorna:True` it applies the block to all channels again: do this after creating new ones. At the end it says how many channels it fixed and how many it couldn't.

### opzioni memoria
Three records, **off by default** because they are personal data: names used in the last 90 days; nickname and voice mute given back to people who leave and return within 30 days; the last 100 messages of the channel saved together with a sanction (30 days).

### opzioni aspetto
Changes the color and icon a case type has in the log. It is only cosmetic.

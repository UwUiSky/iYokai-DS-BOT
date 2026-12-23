Who is in charge, where reports and suggestions go, how the bot presents itself, and the **history** of every change: almost everything can be undone.

## Staff and permissions

### staff
Chooses the bot's **admin**, **mod** and **ban** roles, so the staff can use the commands even without Discord's permissions. Without options it shows the current ones. Choosing the admin role requires "Administrator".

### permessi
Tells you a member's level and **why**: which role or permission gives it to them.

### sincronizza
Rewrites in Discord who can see the commands. Use it if a command doesn't show up for someone who should have it.

## Service channels

### canale-report
Where reports from `/utility report` and the "Report message" menu arrive. Choose a staff-only channel.

### canale-suggerimenti
Where suggestions are published, with votes. You can copy the decisions to another channel, hide the author, change the color of those that get enough votes, and accept them only from one channel.

## How the bot presents itself

### nickname-bot
The bot's name in this server. Empty: it goes back to normal.

### risposte
To keep channels tidy: all replies private, deleted after a few seconds, or private only outside the bot channel. Message colors are premium.

## History and going back

### history
The latest changes: who, when, what. You can filter by person, type and dates; with `voce` you see the value before and after; with `come_csv:True` you download it.

### rollback
Undoes a change, using the number from the history. Going back is recorded in the history too, so it can be undone in turn.

### export
A file with the whole configuration: modules, settings, language. A good habit before big changes.

### import
Applies an exported file, even from another server. **It replaces everything** that is there. Channels and roles are matched by name; those that don't exist here are skipped and the bot lists them. You can undo it with `rollback`.

## Cleaning and resetting

### pulisci
Shows deleted channels and roles that the configuration still mentions, and when they will be removed: the bot waits 7 days, so a restore can find them. With `subito:True` the owner can do it now.

### reset
Turns off all modules and resets the settings, after you confirm: it can be undone with `rollback`. With `anche_i_dati:True` the owner asks to delete **all the server's data** after 30 days; until then it can be stopped with `annulla_dati:True`.

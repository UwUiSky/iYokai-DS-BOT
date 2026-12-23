Messages members use to choose their own roles: reactions, buttons or a drop-down. Every menu has a number (ID), shown by `elenco` and used by the other commands.

## Creating a menu

### guidata
The easiest way: the bot asks for type, text, channel, roles and emojis one step at a time.

### modello
A ready-made menu: verification, notifications, colors or interests. You only choose the roles.

### crea
Everything by hand, in one command. The **behaviors**: `normal` free; `unique` only one at a time; `verify` you take it and can't leave it; `drop` only removes; `reversed` the opposite (pressing removes, unpressing gives); `binding` the first choice stays forever; `temp` expires after the chosen minutes; `lock` the menu is frozen.

### canale
Creates a purpose-made channel: everyone reads, only the bot writes.

## The menu options

### aggiungi
One more entry, with an emoji, a label and, if you want, limited places. The message updates by itself.

### aggiungi-molti
Many entries together, separated by semicolons.

### opzione
Changes the emoji, label, color or position of an entry.

### ruoli-extra
An entry that gives several roles together, up to 5.

### togli
Removes an entry. Those who already have the role keep it.

## Rules and look

### modifica
Title, text, behavior, minimum and maximum roles, reply to whoever chooses, expiry, counters. Changing the **type** posts the message again.

### immagine
An image in the message, from a file or an address.

### accesso
Who can use the menu and who can't.

### gruppo
Several linked menus: among them all you keep **only one** role. Useful when there are more than 25 colors.

### colori
Uses a `unique` menu as a palette for the name color.

### personale
Lets a member have a role all their own, with a name and color they choose. A nice reward for boosts.

## Fixing and removing

### elenco
All the menus with their ID.

### sposta
Attaches a reaction menu to a message already written, even one of yours.

### ripara
Puts the bot's reactions back if someone removed them.

### elimina
Deletes the menu. With `tieni_messaggio:True` the message stays but no longer gives roles.

### svuota
Deletes all the menus, of the server or of a channel. Without confirmation it only tells you how many there are.

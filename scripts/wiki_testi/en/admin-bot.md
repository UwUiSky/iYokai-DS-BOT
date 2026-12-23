The general settings: which modules are on, what language the bot speaks, where it answers, short command names, premium. It is the first group to open after inviting the bot.

## First start and modules
A **module** is one feature of the bot (music, tickets, levels…). The ones that are off do nothing.

### setup guidato
The recommended way to begin. One step at a time you choose language, staff roles and modules; at the end you see the summary and **only then** is it saved. You can do it again whenever you like: it starts from your previous choices.

### setup wizard
Like the guided one, but it goes through **all** the module categories one by one. Longer and more complete.

### setup attiva
Turns the modules of a category on or off from a menu. The ones already on are preselected: untick them to turn them off and press **Save settings**. Without a category it only shows the list.

### setup identita-bot
Gives iYokai's other bots (Mod, Creator, NSFW, App) a name and a logo, only in this server. The music bots stay "iYokai Music". With `originale:True` everything goes back to normal.

## Language

### lingua set
The language of the bot's public messages in this server. Private replies follow the Discord language of whoever uses the command.

### lingua show
Tells you which language is set now.

## Short names (aliases)
An alias starts a command by writing in the channel: `!p title` instead of `/music play`.

### alias aggiungi
Creates the shortcut, or changes the existing one.

### alias togli
Removes one of your shortcuts. A built-in one can't be deleted: it is only turned off in this server, and repeating the command turns it back on.

### alias elenco
All the server's shortcuts, the built-in ones and yours.

### alias prefisso
Adds a second symbol besides `!`, which always works. Without options it tells you which ones are active.

## Where and to whom it answers (policy)
These rules don't apply to the owner or to people with "Manage Server", so you can't lock yourself out.

### politica comando
Turns off **a single** command and leaves the rest of the module on. With `acceso:True` it turns it back on.

### politica canali
Two possible rules: commands work **only** in that channel, or **never** there. It also works for a whole category.

### politica ruolo-richiesto
To use a command, or a whole group, people need a role. If you add more than one, any of them is enough.

### politica ignora
The bot stops answering commands from a person or from anyone with a role.

### politica elenco
All the active rules. With `azzera` you clear one type in one go.

### politica diagnosi
"Why doesn't this command work?" It checks module, level, premium and rules, and tells you the cause with the command to fix it. Use it before asking for help.

## Premium
How it works in general: [Premium](Premium.md).

### premium stato
Tells you whether the server is premium, for what reason and until when.

### premium assegna
Puts one of your subscription's premium seats on this server.

### premium togli-posto
Frees the seat, so you can move it to another server.

### premium riscatta
Uses a code you received.

### premium sblocca
Buys **a single** premium module for 30 days with the coins in the server treasury. It shows the price and asks you to confirm.

### premium aspetto
Changes the bot's avatar, banner and description only in this server.

### premium marchio
Lets a bot **of yours**, with your name and your avatar, answer instead of iYokai. You connect it with your bot's token, written in a private window. From here you also see its status and latest errors, and turn it on or off.

### premium chiave
Uses your own AI service key, for the server or only for you: it gives the AI's VIP level. The key is stored encrypted and is never shown again.

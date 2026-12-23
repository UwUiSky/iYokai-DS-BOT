Giving and removing roles: to one, to many, automatically on joining, for a while. The bot's role must be **above** the ones it gives. The menus where members choose for themselves are in [`/admin-ruoli-menu`](Gruppo-admin-ruoli-menu.md).

## To one person

### dai
Up to 3 roles together. With `durata` they go away by themselves (30 days at most).

### togli
The opposite. Here too, with `durata`, they come back later.

### azzera
Takes **all** their roles away, after you confirm.

## To many people

### massa
Gives or removes a role for everyone who passes the filters: humans or bots, people with or without a role, people who joined in a period. It works slowly to respect Discord's limits and lets you know at the end. It can also just export the list.

### massa-ferma
Stops the job in progress. What is already done stays.

## On joining

### auto aggiungi
A role for people who join, right away or after a while. It can be given only to those who have (or don't have) another role.

### auto togli
New people no longer get it. Those who have it keep it.

### auto elenco
The automatic roles and whether role memory is on.

### auto sincronizza
Also gives them to people already in the server, one person per second. The result arrives in the channel.

### auto ricorda
People who leave and come back within the chosen days find their roles again.

### auto ricorda-ruoli
Which roles are given back and which never are. Put the staff ones among the excluded.

## By themselves or in voice

### scelta
The roles members can take with `/utility ruolo`.

### vocale
A role for whoever is in a voice channel, removed when they leave: to show them a dedicated chat.

## The role itself

### crea
A new role, without permissions.

### modifica
Name, color, whether it can be mentioned, whether it is shown separately. It doesn't touch roles equal to or above yours.

### diagnosi
"Why doesn't the bot give this role?" It checks position, permissions and special roles, and tells you how to fix it.

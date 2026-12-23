# Roles

All the commands: [Role commands](Comandi-Ruoli.md). Which roles the bot agrees to give: [Roles and permissions](Ruoli-e-permessi.md).

**First of all:** the bot's role must be **above** the ones it has to give. If something is wrong, `/admin-ruoli diagnosi`.

## Role menus

A message where people take roles by themselves.

The easy way: `/admin-ruoli-menu guidata`. It asks for type, text, channel, roles and emojis.

By hand:

1. `/admin-ruoli-menu canale`: creates a read-only channel (optional).
2. `/admin-ruoli-menu crea`: title and type, that is reactions, buttons or a drop-down menu.
3. `/admin-ruoli-menu aggiungi`: once per role. With `/admin-ruoli-menu aggiungi-molti` several roles together.
4. `/admin-ruoli-menu elenco`: the menus with their numbers.

| Behavior | What it does |
|---|---|
| normal | you take it and leave it |
| unique | only one at a time |
| verify | you take it and can't leave it |
| drop | you can only remove it |
| reversed | clicking removes, unclicking gives |
| binding | the first choice stays forever |
| temp | the role lasts for a chosen time |
| lock | the menu is frozen |

More: `/admin-ruoli-menu modello` (verification, notifications, colors and interests ready-made), `/admin-ruoli-menu gruppo` (a single role among several menus), `/admin-ruoli-menu accesso` (who can use it), `/admin-ruoli-menu ripara` (puts back removed reactions).

## Automatic roles

- `/admin-ruoli auto aggiungi`: for people who join, right away or after a while.
- `/admin-ruoli auto ricorda`: gives the roles back to people who leave and return within 30 days.
- `/admin-ruoli auto sincronizza`: also gives them to people already here.

With [verification](Sicurezza.md) on, give the roles there and not on joining.

## Other ways to give roles

| Way | Where |
|---|---|
| When someone reaches a level | `/admin-livelli premi aggiungi` |
| By buying it | `/admin-economia shop-add` |
| To whoever is in a voice channel | `/admin-ruoli vocale` |
| To active people | `/admin-moduli statistiche ruolo-aggiungi` |
| To whoever is live | `/admin-alert ruolo-live aggiungi` |
| On their birthday | `/admin-moduli compleanni ruolo` |
| Chosen with a command | `/admin-ruoli scelta`, then `/utility ruolo` |
| A personal role with a name and color | `/admin-ruoli-menu personale`, then `/utility identita ruolo-mio` |

## By hand

- `/admin-ruoli dai`, `/admin-ruoli togli`: up to three roles, temporary too.
- `/admin-ruoli massa`: to many members with filters. It first shows how many they are and asks you to confirm; `/admin-ruoli massa-ferma` stops it.
- `/admin-ruoli crea`, `/admin-ruoli modifica`.

## What it doesn't do

- It doesn't give roles above its own, nor those of integrations (for example the boosters' role).
- It doesn't give roles with powerful permissions by itself.
- In a large server a mass operation takes time: Discord limits the speed.

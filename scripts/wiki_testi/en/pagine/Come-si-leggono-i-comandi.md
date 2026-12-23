# How to read the commands

## How to use a command

Write `/` in the channel and pick the command from the list, or write the whole name. Discord shows the options: the required ones open by themselves, the others are added by clicking "+".

The commands are divided into families:

| Family | For whom |
|---|---|
| `/utility`, `/level`, `/monete`, `/giochi`, `/music`, `/vocali`, `/ai`… | everyone |
| `/ticket` | people with a ticket and the ticket staff |
| `/mod-…` | moderators |
| `/admin-…` | people who manage the server |
| `/founder` | only the server owner |
| `/owner`, `/owner-radio` | only the bot owner, in their server |

The most used commands also have a short name, for example `/play` and `/ban`: see [Right-click menus and short commands](Menu-tasto-destro.md).

## Names in your language

Discord shows the commands in the language of **your app**. In this half of the wiki they are written in **English**; if your Discord is in Italian, use the [Italian pages](it:Home.md). The names in every language are in [docs/comandi](../comandi).

## Writing in the channel works too

Many commands also work with an exclamation mark and a shortcut: `!p title` is `/music play`, `!b` is `/mod-ban ban`. The list is in `/admin-bot alias elenco`; the admin can add shortcuts with `/admin-bot alias aggiungi` and a second symbol instead of `!` with `/admin-bot alias prefisso`.

## How to find it in this wiki

**Category** (for example [Music](Comandi-Musica.md)) → **group** ([`/music`](Gruppo-music.md)) → **subcategory** ([The queue](Gruppo-music.md#the-queue)). At the top of each group's page there is the list of its commands. Everything is listed in the [Index](Indice.md).

## A command's card

Under the name there is a line in bold, the same one you see on Discord, then the explanation: what happens, when you need it, what to watch out for. Then come:

| Entry | Meaning |
|---|---|
| **Who** | the level you need. The levels are in [Roles and permissions](Ruoli-e-permessi.md). "It depends" means it changes with your role or with what you ask: "When it says no" explains it |
| **Where** | only in the server, in private messages too, or everywhere |
| **Example** | a real use, ready to go. Replace `@Luca`, `#general` and the numbers with yours |
| **How to write it** | for simple commands: how it is written with only the required options |
| **Shortcut** | the short command that does the same thing |
| **Module to turn on** | without that module the command replies that it is off |
| **Options** | what to write, whether it is required, the limits |
| **When it says no** | the possible replies when the command doesn't start, or when it warns you about something |

`…` in the replies is a piece the bot fills in at the time, for example a name or a number.

## How to write the values

- **Durations**: a number and a letter, for example `30m`, `2h`, `7d`. Options that ask for minutes, hours or days only want the number.
- **Yes or no**: Discord shows `True` (yes) and `False` (no).
- **IDs**: turn on Developer Mode on Discord (User settings → Advanced), then right click → "Copy ID".
- **Colors**: a hex code, for example `#C24A3A`.
- **Fixed words**: a few options want a fixed word, for example `lun-ven` (Monday to Friday) for the ticket hours or `cuori` (hearts) in the card game. For now the bot only understands these words in Italian, even where Discord shows them in English: copy them from the examples in this wiki.

## Replies common to all commands

| Reply | What it means | What to do |
|---|---|---|
| The module is not active | the admin hasn't turned that feature on | `/admin-bot setup attiva` |
| You need a permission or a bot role | your level isn't high enough | [Roles and permissions](Ruoli-e-permessi.md) |
| The command is off in this server or in this channel | the admin decided so | `/admin-bot politica elenco` |
| The server is in panic | the emergency lockdown is on: moderation is reserved to the owner and trusted people | `/admin-sicurezza panico stato` |
| It only works in a server | you used it in private messages | use it in the server |
| Wait a few seconds | you used the command too many times in a row | try again |
| Something went wrong | a bot error | try again; if it goes on, see [Troubleshooting](Problemi.md) |

To find out why a command doesn't answer you in particular, an admin can use `/admin-bot politica diagnosi`.

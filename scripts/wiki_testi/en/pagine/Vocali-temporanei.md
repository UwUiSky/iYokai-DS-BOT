# Temporary voice channels

Personal voice rooms that appear when they are needed and disappear when they are empty.

All the commands: [Voice commands](Comandi-Vocali.md).

## How to set it up

1. Turn on **{m:voice_temp}** with `/admin-bot setup attiva`.
2. `/admin-vocali crea`: creates the category and the **generator** channel. If you already have them, use `/admin-vocali setup`.
3. Try it: enter the generator. A room of yours is created and you are moved there.

Optional:

- `/admin-vocali panel`: a button that creates the room without moving anyone. Useful for PlayStation and phones, where being moved sometimes disconnects you.
- `/admin-vocali generatore`: more generators, each with its own category, name and limit.
- `/admin-vocali opzioni`: name template (`{utente}`, `{numero}`), rooms that start locked, a record of the actions, an empty room always ready.
- `/admin-vocali piattaforme`: PC, Console and Mobile roles to show the others.
- `/admin-vocali cap`: how many rooms at most.

**The bot must be able to:** manage channels, move members and manage roles in the category.

## For whoever has the room

From the commands or from the buttons in the room's chat:

| You want to | Command |
|---|---|
| change the name or the number of places | `/vocali rename`, `/vocali limit` |
| lock it and reopen it | `/vocali lock`, `/vocali unlock` |
| hide it | `/vocali nascondi` |
| let someone in or keep them out | `/vocali permit`, `/vocali deny` |
| send someone out | `/vocali kick` |
| invite | `/vocali invita` |
| write what you are doing | `/vocali stato` |
| hand it over | `/vocali transfer` |
| take it if the owner has left | `/vocali claim` |

## What it doesn't do

- Discord only lets you change a channel's name 2 times every 10 minutes: the third one waits.
- 50 channels per category is Discord's maximum: for more you need other generators with other categories.
- The room's owner can't lock the server staff out.

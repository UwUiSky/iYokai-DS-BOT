# Messages and automations

Welcome, embeds, scheduled messages, commands you invent and automatic replies.

All the commands: [Message commands](Comandi-Messaggi.md).

**The bot must be able to:** write, embed links and attach files in the chosen channels; manage webhooks for some features; manage roles if a message gives one.

## Welcome and goodbye

1. `/admin-benvenuto messaggio`: turn it on, choose the channel and write the text. You can use placeholders, for example `{user}`, `{server}`, `{membercount}`.
2. `/admin-benvenuto immagine`: add a card with avatar and name.
3. `/admin-benvenuto anteprima`: look at the result without waiting for someone.
4. Optional: `/admin-benvenuto addio`, `/admin-benvenuto boost`, `/admin-benvenuto extra` (private message, random texts, reactions, ban notice).

If you use verification, put the welcome in a channel new people can **see**.

## Embeds

An embed is a colored box with a title, text and images.

1. `/admin-messaggi embed crea` with a name: you see the preview right away.
2. `/admin-messaggi embed bottoni`: add links or buttons.
3. `/admin-messaggi embed pubblica`: send it to a channel.
4. `/admin-messaggi embed modifica`: it changes the message already published too.

The [web panel](Pannello-web.md) has the editor with a live preview.

## Scheduled and sticky messages

| You want | Command |
|---|---|
| a message in two hours, or every day at 9 | `/admin-messaggi programmati crea` |
| to skip only the next time | `/admin-messaggi programmati salta` |
| a message that always stays at the bottom of the channel | `/admin-messaggi fissi imposta` |
| the bot to write a text now | `/admin-messaggi scrivi` |

## Custom commands (tags)

A **tag** is a name with a reply. Use it by writing `!name` or with `/utility-server tag usa`.

1. `/admin-messaggi-tag crea`: name and text; if you want, a role to give or remove.
2. `/admin-messaggi-tag prefisso`: add another symbol besides `!`.
3. `/admin-messaggi-tag opzioni`: who can use it, where it answers, whether it deletes itself.
4. `/admin-messaggi-tag azioni`: up to 3 safe actions (role, reaction, message).

A tag can start by itself with `/admin-automazioni inneschi aggiungi` (a reaction, a time, a role given) and can become a real slash command with `/admin-automazioni slash pubblica`.

`/admin-messaggi-tag creatori` lets a role create its own tags.

## Automatic replies

`/admin-automazioni risposte crea`: when someone writes a certain word, the bot answers. You can limit it to a channel or a role, and `/admin-automazioni risposte escludi` leaves out whoever you want.

## Other helpers

- `/admin-messaggi auto`: shows the content when someone pastes a message link, fixes social links that don't show, publishes announcement channels by itself.
- `/admin-automazioni programma`: an action in a few hours (give a role, unlock a channel).

## What it doesn't do

- A tag can't ban, kick or give roles with powerful permissions.
- The bot doesn't write in a member's name: you can always see it is the bot.
- Mentions of everyone inside a tag notify nobody.

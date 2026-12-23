# Adult content

It is a **separate** bot. These commands don't exist in the main bot. If the bot owner hasn't turned it on, it isn't there.

All the commands: [NSFW commands](Comandi-NSFW.md).

## How to set it up

1. Invite the NSFW bot to the server.
2. Create a channel and turn on **Age-Restricted Channel** in its Discord settings.
3. `/nsfw-admin attiva`: it needs an administrator and a confirmation.
4. `/nsfw-admin tag-aggiungi`: add the allowed tags. With no tags in the list nothing can be searched.
5. Optional: `/nsfw-admin autopost`.

## The rules

- It works **only** in age-restricted channels.
- Everyone must declare they are of legal age. The bot owner can also ask for a check with an external service.
- A list of banned topics can't be removed: minors, real violence, real people without consent.
- Every piece of content has the **Report** button.
- `/nsfw-admin segnala-minorenne` immediately blocks the account in the whole NSFW bot, waiting for a check.

## What it doesn't do

- It sends nothing in private messages.
- It doesn't work in a normal channel, not even for the server owner.

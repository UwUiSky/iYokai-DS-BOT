# For the bot owner

The commands for whoever **runs** iYokai. They are only visible in their server and only answer them.

All the commands: [Owner commands](Comandi-Owner.md). The guides to install it and keep it up to date are in [docs/guide](../guide/LEGGIMI.md) (in Italian).

## Security

- They only answer the account written in `OWNER_ID`.
- The sensitive commands also ask for the 6-digit code from the authenticator app, in the `{o:owner system eval:codice}` field: so a stolen Discord account isn't enough. It needs `OWNER_TOTP_SECRET` in the `.env` file; while it is empty those commands **refuse to run**.
- Every use stays in the log.

## Every day

| You want to | Command |
|---|---|
| know how the bot is doing | `/owner system stats`, `/owner system memory-status` |
| answer data deletion requests | `/owner privacy richieste` |
| read the command proposals | the channel chosen with `/owner system richieste-canale` |
| give Premium to a server | `/owner premium grant` |
| decide which modules are premium | `/owner premium panel` |
| set prices and limits | `/owner premium piano` |
| block a person or a server | `/owner blacklist utente-add`, `/owner blacklist server-add` |
| announce something to everyone | `/owner system announce` |

## The copies

Every night at 00:00 UTC the bot:

1. saves the whole database, encrypted, on the server where it runs, and deletes copies older than 30 days;
2. uploads to a **forum in your server** one post per server, with its data and structure, encrypted.

The bot creates the forum by itself in the `MAIN_GUILD_ID` server. That server needs **Community** turned on, and the bot needs "Manage Channels". To restore a server press the button under its copy: it only works for you.

**Keep safe, outside the server:** the `.env` file and the key of the copies. Without the key the copies can't be opened, and nobody can recover it.

## Updating

`/owner cog reload` reloads a part without restarting. For a real update follow the [guide](../guide/LEGGIMI.md).

## Emergencies

| It happens | What to do |
|---|---|
| a feature causes problems | `/owner cog unload` |
| the AI answers badly everywhere | `/owner ai manutenzione` |
| a person is dangerous for everyone | `/owner system ban-rete` |
| a server abuses reports | `/owner rete` |
| you have lost your Discord account | the key from `/owner system chiave-soccorso`, created **beforehand** and written on paper |

## Music

`/owner-radio cartella` reads your track folder again. The music bots are configured in the `.env` file.

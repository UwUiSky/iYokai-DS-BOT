# Something is wrong

First of all: `/admin-bot politica diagnosi` with the name of the command. It tells you the exact reason why it doesn't work, here and now.

## The commands don't show up

1. Restart Discord (`Ctrl+R` on a PC).
2. Check that you have the right level: `/admin-bot-config permessi`.
3. **Server settings → Integrations → iYokai**: someone may have turned the commands off for your role.
4. An admin can use `/admin-bot-config sincronizza`.
5. In the channel you need the **Use Application Commands** permission.

## "The application did not respond"

The bot is off or restarting. Try again in a minute with `/utility ping`.

## The bot answers but doesn't do what it should

| Symptom | Most common cause |
|---|---|
| it doesn't give a role | its role is lower: `/admin-ruoli diagnosi` |
| it doesn't punish a person | they have a role equal to or above yours, or above the bot's |
| it doesn't write in a channel | it lacks "Send Messages" or "Embed Links": `/utility scheda permessi` |
| it gives no XP | `/admin-livelli diagnosi` |
| it doesn't count statistics | `/admin-moduli statistiche diagnosi` |
| AutoMod doesn't trigger | module off, exempt channel, or you are staff: `/admin-automod status` |
| the private message doesn't arrive | the person has closed their private messages |
| the logs are empty | `/admin-log stato` |

## The music doesn't start

- No free music bot: invite another one, or wait.
- The music bot doesn't have "Connect" and "Speak" in that channel.
- The track is blocked: try another link.
- It doesn't play in any server: the music engine is off. Only the bot owner can turn it back on.

## I got a setting wrong

`/admin-bot-config history` shows the latest changes with a number. `/admin-bot-config rollback` with that number goes back.

## I locked everyone out

- After a lockdown: `/mod-canali blocco togli`.
- After panic: `/admin-sicurezza panico togli`.
- After verification: give the role by hand with `/admin-sicurezza-verifica manuale`.

The server owner always sees all the channels.

## Still nothing?

- `/supporto apri`, if you have iYokai App.
- The support server: the link is in `/utility info`.
- An [issue on GitHub](https://github.com/UwUiSky/iYokai-DS-BOT/issues), with the command you used and what it answered. **Never** passwords, tokens or other people's data.

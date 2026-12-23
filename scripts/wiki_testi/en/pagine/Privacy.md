# Privacy

In simple words. The full text is on the site's `/privacy` page.

## Your rights, in three commands

| You want | Command |
|---|---|
| a copy of everything the bot knows about you | `/utility privacy esporta` |
| to delete your data | `/utility privacy cancella` |
| not to appear with your name in the statistics | `/utility privacy statistiche` |

The deletion is reviewed by the bot owner and you get the answer. Only the security data needed to protect others stays, such as an active ban.

## How long data is kept

| What | How long |
|---|---|
| Message text, only if advanced logs are on | 7 days, encrypted |
| Event history | 30 days (180 with Premium) |
| Ticket transcripts | 90 days, encrypted |
| Evidence attached to cases | 180 days |
| IP address from the web page verification | 30 days after leaving, 180 after a kick, 365 after a ban |
| Comparison between alt accounts | 90 days |
| Anticheat data | 90 days; that of a ban for as long as it lasts |
| Data of a server that removes the bot | 90 days |
| Nightly copy of the whole database | 30 days |

The bot owner also keeps an encrypted copy of every server, which stays until they delete it.

## The IP address

It is collected **only** if the server uses the web page verification, or in tournaments with the anticheat. It is encrypted. Your server's admins **never see it**: they only see "possible alt account" or "VPN". Only the bot owner can read it, for security, and every reading is recorded.

## Who it is shared with

- With nobody, for advertising or sale. Ever.
- If the server turns the AI on, the text you ask it to work on goes to the service that answers. See [Artificial intelligence](Intelligenza-artificiale.md).
- If the server joins the [protection network](Sicurezza.md), other servers know that a person was sanctioned, not what they wrote.

## For admins

`/admin-bot-config reset` with `{o:admin-bot-config reset:anche_i_dati}` deletes everything about your server, after 30 days in which you can change your mind.

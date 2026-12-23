# Moderation

Warnings, timeouts, bans, case history, notes, channel lockdown and appeals.

All the commands: [Moderation commands](Comandi-Moderazione.md).

## How to set it up

1. Turn on the "Moderation" modules with `/admin-bot setup attiva`.
2. Choose the mod and ban roles with `/admin-bot-config staff`. People who already have Discord's permissions don't need them: see [Roles and permissions](Ruoli-e-permessi.md).
3. Choose where to write the sanctions: `/admin-log canale`, type "{s:Sanzioni di moderazione}".
4. Open `/mod-sanzioni opzioni imposta` and look at the choices: how many days of messages a ban deletes, the timeout length when you don't write one, required reason, anonymous moderator, confirmation before punishing.
5. If you want to give people a second chance, choose the appeals channel with `/mod-ban appelli canale`.

**The bot must be able to:** kick, ban, time out, manage roles, messages, channels and nicknames, with its role above the members'.

## The sanctions, from the lightest

| Sanction | What happens | How long | How to remove it |
|---|---|---|---|
| `/mod-sanzioni warn` | a written warning, counted | until you remove it | `/mod-casi avvisi togli` |
| `/mod-sanzioni timeout` | can't write or talk (a Discord feature) | 28 days at most | `/mod-sanzioni untimeout` |
| `/mod-sanzioni mute` | like the timeout, but with a role | as long as you want, up to a year or with no end | `/mod-sanzioni unmute` |
| `/mod-sanzioni quarantena` | loses the roles and stays put | with or without an end | `/mod-sanzioni libera` |
| `/mod-sanzioni shadowban dai` | only sees two dedicated channels | with or without an end | `/mod-sanzioni shadowban togli` |
| `/mod-ban kick` | leaves the server, can come back | — | — |
| `/mod-ban softban` | leaves and the recent messages disappear, can come back | — | — |
| `/mod-ban tempban` | banned for a while | what you write | by itself, or `/mod-ban unban` |
| `/mod-ban ban` | banned | forever | `/mod-ban unban` |

Before the sanction the bot tries to tell the person privately. If their private messages are closed, the sanction goes ahead anyway. With `/mod-sanzioni opzioni avvisi` the warning can go to a channel; with `/mod-sanzioni opzioni dm` you choose for each type whether to send it.

**Tempban with isolation:** the person stays in the server but sees only one channel. Use it when you want to talk to them before deciding.

**Several people together:** `/mod-sanzioni massa warn`, `/mod-sanzioni massa timeout`, `/mod-ban massa ban`, `/mod-ban massa kick`. After a wave of fake accounts: `/mod-ban massa entrati` (people who joined in the last minutes) and `/mod-ban massa invito` (people who joined with a certain invite).

## Cases

Every sanction becomes a numbered **case**. From the number you can see everything and correct it:

- `/mod-casi caso vedi`, `/mod-casi caso storico`: read;
- `/mod-casi caso motivo`, `/mod-casi caso durata`: correct;
- `/mod-casi caso prova`: attach an image, a PDF or a text;
- `/mod-casi caso nascondi`: it no longer counts, but stays;
- `/mod-casi caso elimina`: delete (needs the admin level).

`/mod-casi scheda` brings together a person's dates, cases, notes and risk, even if they are outside the server. It is the same as the "{menu:Scheda moderazione}" right-click menu.

**Cases made outside the bot.** If a moderator bans from Discord's menu, the bot can create the case by itself: option `{o:mod-sanzioni opzioni imposta:casi_esterni}` of `/mod-sanzioni opzioni imposta`.

**The risk** (`/mod-casi rischio`) is a score with the reasons written next to it. It helps you decide; it doesn't decide and doesn't punish.

## Ready-made reasons

With `/mod-casi motivi aggiungi` you write a reason once ("spam", "insults") with the recommended sanction. Then:

- it appears as a suggestion in the "reason" field of every command;
- `/mod-sanzioni applica` gives its sanction directly, after you confirm.

## Appeals

Once the channel is chosen, the private message about the ban has the **Appeal** button. The person writes the text (one appeal every 24 hours), and the staff finds it in the channel with **Accept** and **Reject**. Accepting removes the ban and tells the person.

- Only people who can ban decide.
- `/mod-ban appelli timeout` turns them on for timeouts too.
- With `{o:mod-ban ban:appello}: False` in `/mod-ban ban` that ban can't be appealed.
- People who lost the message can write to the bot privately.

## Channels

| You want to | Command |
|---|---|
| delete messages with filters | `/mod-canali clear` (checks up to 1000 messages) |
| lock and reopen a channel | `/mod-canali lock`, `/mod-canali unlock` |
| slow down a channel or a category | `/mod-canali slowmode` |
| close **the whole server** | `/mod-canali blocco attiva`, then `/mod-canali blocco togli` |
| close only some channels | `/mod-canali blocco canali` |

The server lockdown saves the previous permissions and puts them back exactly the same at the end, even if the bot restarts halfway.

## Reports from members

`/utility report` and the "{menu:Segnala messaggio}" menu send the report to the channel chosen with `/admin-bot-config canale-report`. 5 reports every 10 minutes per person at most.

A member sees their own sanctions with `/utility mie-sanzioni`, if the admin allows it (`{o:mod-sanzioni opzioni imposta:utente_vede_casi}`). They never see the staff notes.

## What it doesn't do

- It doesn't punish people with a role equal to or above yours or the bot's, nor the owner.
- It doesn't delete messages older than 14 days all at once: Discord makes bots remove them one at a time, so it is slow.
- It doesn't read private messages between people.
- A timeout can't go over 28 days (Discord's limit): for longer, use the mute.

# Logs

It writes in a channel what happens in the server, and keeps it so you can search it later.

All the commands: [Log commands](Comandi-Log.md).

## How to set it up

The shortest way:

1. Turn on **{m:logging_basic}** (free) and, if available, **{m:logging_advanced}** with `/admin-bot setup attiva`.
2. `/admin-log crea-canali`: creates a private category with one channel per type. Or `/admin-log crea-forum`: a single forum, with one post per type.
3. `/admin-log stato`: check where everything goes.
4. `/admin-log eventi`: turn off what doesn't interest you.

If you already have your own channels use `/admin-log canale` once per type.

**The bot must be able to:** view the channel, write, embed links, attach files; view the audit log to say **who** did something; manage webhooks if you use them.

## The types

| Type | What it contains | Module |
|---|---|---|
| Server events | joins, leaves, bans, roles and nicknames | basic |
| Deleted and edited messages | in bulk too, with cleaned attachments | advanced |
| Joining and leaving voice | also who disconnects or moves someone | advanced |
| Channels, invites and settings | channels, roles, webhooks, emojis, threads, server | advanced |
| Moderation sanctions | every case | moderation |

All events are on, except "microphone and audio turned off by yourself", which would be too noisy.

## Made to measure

| You want | Command |
|---|---|
| a single event in a channel of its own | `/admin-log rotta` |
| to write an event's text yourself | `/admin-log formato` |
| not to record a channel, a person, a role or a text | `/admin-log ignora` |
| fewer messages, grouped | `/admin-log webhook` |
| a forum with one post per channel or per case | `/admin-log vista-forum` |

## Searching later

- `/admin-log cerca utente`, `/admin-log cerca canale`, `/admin-log cerca ruolo`: the history.
- `/admin-log esporta`: everything in a file.
- `/admin-log archivio-canale`: a channel's latest messages in a file, including those just deleted.
- `/admin-log istantanea`: a private web page with a channel's latest messages (up to 200). It expires by itself after 3 days, 7 at most.

## How long it lasts

| What | How long it stays |
|---|---|
| Event history | 30 days; 180 with Premium |
| Message text of recorded channels | 7 days, encrypted |
| Images of deleted messages | 30 days |
| The messages in the log channel | until you delete them |

## What it doesn't do

- It doesn't record messages written **before** it was turned on, nor those of channels it can't see.
- A very old message deleted today may appear without its text: the bot no longer had it in memory.
- It doesn't post the original attachments: only cleaned copies, or a card with name and size. A dangerous file stays out.
- It doesn't listen to voice conversations.

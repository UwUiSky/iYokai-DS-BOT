# Alerts

The bot writes in a channel when someone goes live or publishes something.

All the commands: [Alert commands](Comandi-Avvisi.md).

## How to set it up

1. Turn on the **{m:feed_alerts}** module with `/admin-bot setup attiva`.
2. Add what you want to follow (table).
3. `/admin-alert piattaforme opzioni`: role to notify, "Watch" button, message at the end of the stream, filters by word or game.
4. `/admin-alert messaggio`: write the text the way you want.
5. `/admin-alert diretta`: try a channel right away.

| What | Command |
|---|---|
| Twitch streams | `/admin-alert piattaforme twitch` |
| YouTube streams | `/admin-alert piattaforme youtube-live` |
| Kick streams | `/admin-alert piattaforme kick` |
| Picarto streams | `/admin-alert picarto` |
| YouTube videos | `/admin-alert youtube`, with any link of the channel |
| Bluesky | `/admin-alert bluesky` |
| Reddit | `/admin-alert subreddit` |
| Podcasts | `/admin-alert podcast` |
| Anime and manga news, free games | `/admin-alert feed-noto` |
| Any site with an RSS or Atom feed | `/admin-alert piattaforme feed` |
| A service of yours | `/admin-alert piattaforme webhook` |

The check runs every 1-5 minutes, depending on the platform. A server has up to 25 alerts per type and 50 in all; four times as many with [Premium](Premium.md).

`/admin-alert piattaforme elenco` shows all the alerts with their code (for example `TW-2`): you need it for the other commands.

## "Live" role

`/admin-alert ruolo-live aggiungi` gives a role to people in the server who are streaming, and removes it at the end. It relies on the status Discord shows: the person must have linked Twitch or YouTube to their profile, and the bot owner must have turned on the presence intent.

## What it doesn't do

- TikTok, Instagram and X give no free access to their content. The bot doesn't get around the blocks: `/admin-alert piattaforme guida-social` explains how to use an external service with a webhook.
- Twitch, Kick and YouTube work if the bot owner has added their keys.
- It doesn't alert you about what came out **before** the alert was added.

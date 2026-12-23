The bot tells you when a streamer goes live, or a video, a post or an episode comes out. Every alert has a code (`TW-2`, `RSS-1`): you need it to change or remove it.

## Live streams

### piattaforme twitch
When a streamer goes live on Twitch. Write the username, not the address.

### piattaforme kick
The same for Kick.

### piattaforme youtube-live
YouTube **live streams**. It needs the channel ID (`UC…`).

### picarto
Drawing streams on Picarto.

### diretta
Checks **now** whether someone is live, without creating an alert.

### eventi-twitch
Creates server events from the schedule of a Twitch channel you already follow.

## Videos, posts, podcasts and news
They are checked every 5 minutes. The first time, the bot notes what is already there without posting it.

### youtube
New **videos**. Any link works: the channel's, a video's, a Short's.

### bluesky
A profile's posts.

### subreddit
New posts in a subreddit.

### podcast
You search by name, pick from the results, and it tells you about every episode.

### feed-noto
Ready-made sources: anime and manga news, free games.

### piattaforme feed
Any site that has an RSS feed.

### piattaforme webhook
A secret address to give another service, so that it can write in the channel. Don't show it to anyone.

### piattaforme guida-social
TikTok, Instagram and X don't allow direct alerts: here you find how to get there anyway.

## Changing an alert

### piattaforme elenco
All the alerts, with their code.

### messaggio
The text, including the one for the end of the stream.

### formato
Plain text or embed, and for YouTube whether to include Shorts.

### piattaforme opzioni
Role to notify, end message, "Watch" button, only certain words or a game, pause.

### sposta
To another channel.

### piattaforme rimuovi
Removes it.

### ferma-tutti
Deletes them all, or only those of one channel. It asks you to confirm.

## "Live" role for members
Whoever is streaming gets a role, which goes away at the end.

### piattaforme ruolo-live
The role for people **linked to an alert** (the `{o:admin-alert piattaforme opzioni:membro}` field in the options).

### ruolo-live aggiungi
Works for **anyone** in the server who is streaming. It works if the bot owner has turned on presence reading.

### ruolo-live elenco
The rules, with their numbers.

### ruolo-live filtri
Only with certain words in the title or certain games.

### ruolo-live annuncio
Also announces it in a channel. Without a channel it turns off.

### ruolo-live esclusi
Who never gets it.

### ruolo-live eccezioni
Who **always** gets it, even without the right words or game.

### ruolo-live rimuovi
Removes a rule.

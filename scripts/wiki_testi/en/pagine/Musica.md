# Music and radio

All the commands: [Music commands](Comandi-Musica.md).

## How it works

iYokai doesn't join voice itself: it commands **five music bots** (iYokai Music 1-5). So in the same server music can play in five different voice channels at the same time.

## How to set it up

1. Invite at least **one** music bot to the server. Each invited bot is one more channel that can play. The links are in the summary of `/admin-bot setup guidato`.
2. Turn on the **{m:music}** module with `/admin-bot setup attiva`.
3. Give the music bots **Connect** and **Speak** in the voice channels.
4. `/admin-musica impostazioni`: maximum volume, maximum length, required voice channel, automatic exit…
5. `/admin-musica riepilogo` to see everything.

## Using it

Join a voice channel, then:

| You want | Command |
|---|---|
| to play a track, a link or a playlist | `/play` (or `/music play`) |
| to choose among 10 results | `/music brano cerca` |
| to see, move, remove from the queue | `/music coda mostra`, `/music coda sposta`, `/music coda togli` |
| pause, skip, stop | `/pause`, `/skip`, `/stop` |
| to repeat | `/music loop track`, `/music loop queue` |
| the lyrics | `/music brano testo`, `/music brano karaoke` |
| a radio from around the world | `/music radio` |
| your playlists | `/music-playlist salva`, `/music-playlist carica` |
| a sound effect | `/music suono` |

Sources: YouTube, SoundCloud, Spotify, Apple Music, Deezer, Tidal, Bandcamp, Vimeo, Twitch and attached files. The bot owner decides which ones are on. For Spotify, Apple Music, Deezer and Tidal the bot reads the **title** and looks for the same track where it can be played.

## The request channel

`/admin-musica canale-richieste`: in that channel you just write a title. A message that is always up to date acts as the player, with the pause, skip, stop, shuffle and repeat buttons.

## Who is in control

- By default anyone in the channel. To skip someone else's track you need the vote of half the listeners (`{o:admin-musica impostazioni:voto_salto}`).
- **DJ mode** (`{o:admin-musica impostazioni:modalita_dj}`): only people with the DJ role, the staff, or someone alone in the channel control the queue and the player.
- **Fair queue** (`{o:admin-musica impostazioni:coda}`): tracks alternate between people, so nobody fills it alone.
- **Jukebox** (`{o:admin-musica impostazioni:prezzo_jukebox}`): each track costs coins, which go to the server treasury.

## What it doesn't do

- It doesn't download or give away tracks: it only plays them.
- It doesn't play with nobody in the channel: it pauses when it empties and resumes when people come back.
- With five channels already busy, the sixth has to wait.
- A track blocked in the server's country may not start: another version is tried, but there isn't always one.

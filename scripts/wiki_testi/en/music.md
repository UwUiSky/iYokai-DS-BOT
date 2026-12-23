Music in voice channels, from YouTube, Spotify, SoundCloud and others. Join a voice channel and write `/music play`. Several music bots can play in different channels at the same time.

## Listening

### play
A title, a link or an audio file. A whole playlist too. `in_cima:True` puts it right after the current track; `fonte` chooses where to search.

### brano cerca
Shows 10 results and you choose: for when `play` picks the wrong version.

### genere
Choose a genre from the menu and a ready-made playlist starts.

### radio
A station from anywhere in the world.

### join
Brings the bot in without playing.

### nowplaying
What is playing, how far along, and who added it.

### history
The latest tracks played, to find one again.

### disconnect
Makes the bot leave the channel.

## Player controls
The same buttons are under the message of the current track.

### pause
Pauses.

### resume
Resumes.

### skip
Goes to the next one.

### previous
Goes back to the track before.

### stop
Stops everything **and empties the queue**.

### volume set
The volume, from 0 to 200. The server can set a maximum.

### volume up
Raises it, by 10 if you don't say how much.

### volume down
Lowers it, by 10 if you don't say how much.

## Inside the track

### brano testo
The song's lyrics.

### brano karaoke
The lines light up in time with the music. Not every song has it.

### brano vai-a
Jumps to an exact point, or back and forth.

### brano ricomincia
From the beginning.

## The queue

### coda mostra
The tracks waiting. With `file:True` a file with titles and links.

### coda cerca
Finds a track in the queue and its position.

### coda sposta
Changes a track's place.

### coda cima
Puts it first.

### coda subito
Starts it **now**, skipping the current one.

### coda salta-a
Goes to track number N; the ones before are skipped.

### coda togli
Removes a track.

### coda ultimo
Removes the last one you added: "I picked the wrong song".

### coda miei
Removes all of yours.

### coda salta
Removes a stretch of the queue, or all of one person's tracks.

### coda pulisci
Removes the tracks of people who have left the voice channel.

### coda svuota
Empties everything; the current track goes on.

### coda ripristina
After a bot restart, puts back the tracks that were there.

### coda anteprime
The preview tracks chosen by the bot owner.

## Repeating and shuffling

### shuffle
Shuffles the queue, or only your tracks. `resta:True` keeps it shuffled for new ones too.

### loop track
Repeats the current song. Do it again to turn it off.

### loop queue
Repeats the whole queue.

### nonstop on
The queue goes on forever: for a channel with music around the clock.

### nonstop off
Turns it off.

## Sound effects

### suono
A soundboard sound, in your voice channel.

### suono-altri
A sound from other servers, if they share it and yours allows it.

### suono-ferma
Stops it.

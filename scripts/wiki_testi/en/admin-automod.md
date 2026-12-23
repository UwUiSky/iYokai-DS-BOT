Automatic message control: banned words, insults, suspicious images, scores and a record of what happened. The single filters (spam, caps, links…) are in [`/admin-automod-filtri`](Gruppo-admin-automod-filtri.md).

## Overview

### status
All the filters with their state and thresholds. The first one to open when something looks wrong.

### log-channel
The channel where the bot writes every action it takes. **Recommended**: that is where you notice if a filter overdoes it.

### avviso
Whether the person gets a private message when theirs is deleted, and with what text. `-` restores the default one.

### mute-duration
How long the timeout lasts when a filter has "mute" among its actions.

### sync
Realigns the rules with Discord's AutoMod. You need it if someone changed them by hand in the server settings.

## Banned words
Discord blocks them **before** the message appears. Discord allows 1000 words per rule at most: if you go over, the bot warns you.

### parole add
Adds a word. `modo` decides whether it counts alone or also inside other words: be careful, "inside" also catches harmless words.

### parole remove
Removes it.

### parole list
All the banned words; if there are many you get a file.

## Hate speech
A built-in list in Italian and English that also recognizes the tricks (digits instead of letters, spaces, accents).

### odio stato
What is on and with which thresholds.

### odio base
Turns the built-in list on or off. Turning it off needs confirmation.

### odio parola
Adds a word of yours, or marks as **allowed** one that gets blocked by mistake.

### odio prova
Write a sentence and see whether it would be caught, and because of which word. Nobody is punished.

### odio blocco
Stops the sentence before it is published, through Discord's AutoMod, with your own message for the person who writes it.

### odio richiami
How many strikes, in how many minutes, before the timeout, and how long it lasts.

### odio nomi
Also checks the names of people who join or change them. It can also remove symbols used to get to the top of the list, and decorative letters. With `applica_ora:True` it cleans up the people already here, up to 1000 at a time.

## Custom rules

### regole
Opens the panel to write your own rules: **if** this happens (word, link, role, account age, time of day…) **then** do that. For the cases the ready-made filters don't cover.

### liste
Named lists of words or domains, to reuse in several rules.

### gruppo
Turns all the rules of a group on or off at once, for example only during an event.

### calore
Every violation gives points that fade over time; at the threshold a timeout starts. It punishes people who keep going, not a single mistake. In a channel that has been quiet for a while the points can weigh more.

## Images and stolen accounts

### immagini
Recognizes the images used in the most common scams and decides whether to delete, warn or time out. `account_rubato` stops anyone who suddenly sends the same message in many channels: usually it is an account taken by a thief.

## Who is exempt
These apply to the advanced filters. It is always a good idea to exempt the staff.

### esenzioni role-add
People with this role are not checked.

### esenzioni role-remove
The role is checked again.

### esenzioni channel-add
The filters don't act in this channel, for example the staff one.

### esenzioni channel-remove
The channel is checked again.

## Scheduled cleaning

### pulizia
Empties a channel every so often: everything, or only bots, links, invites or attachments. Pinned messages stay, unless you say otherwise. The first round starts after a full interval, not right away.

## Record

### violazioni
All of a person's violations, each with its number.

### riepilogo
How the server is doing: how many violations per type, or the most recent ones.

### violazione-togli
Removes a wrong entry from the record. It doesn't change the punishment ladder: reset that with `/admin-sicurezza escalation reset`.

### azzera
Restarts a rule counter from zero, for everyone or for one person. The record stays.

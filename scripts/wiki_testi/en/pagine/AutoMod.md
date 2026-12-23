# AutoMod

It checks messages by itself and acts. There are three layers, which can be used together.

All the commands: [AutoMod commands](Comandi-AutoMod.md).

| Layer | Who does the work | When it acts |
|---|---|---|
| **Discord's filters** | the native AutoMod, guided by the bot | before the message is seen |
| **Advanced filters** | the bot | right after, on spam, links, caps, files… |
| **Rules** | the bot, with conditions and actions you choose | whenever you want |

## How to set it up

1. Turn on the **{m:automod}** module with `/admin-bot setup attiva`. The dangerous files filter is on from the start; everything else is off.
2. Choose the channel where you see what is done: `/admin-automod log-channel`.
3. Add the banned words with `/admin-automod parole add` and block invites with `/admin-automod-filtri invites`. These two become Discord rules.
4. Turn on the filters you need (table below).
5. For each filter choose what happens with `/admin-automod-filtri actions-set`: delete, warn, timeout, kick, ban. By default the message is only deleted; for fake gifts there is a timeout too.
6. Exempt the staff channels and roles with `/admin-automod esenzioni channel-add` and `/admin-automod esenzioni role-add`.
7. Check the result with `/admin-automod status`.

**The bot must be able to:** manage the server (for Discord's rules), manage messages, time out. In the Discord portal it must have the "Message Content" intent.

## The advanced filters

| Filter | Command | Starting values |
|---|---|---|
| Too many messages | `/admin-automod-filtri anti-spam-messages` | 5 in 10 seconds |
| Too many emojis | `/admin-automod-filtri anti-spam-emoji` | 5 in a message |
| Too many stickers | `/admin-automod-filtri anti-spam-sticker` | 5 in 10 seconds |
| Too many attachments | `/admin-automod-filtri anti-attachment` | 5 in 10 seconds |
| Too many mentions | `/admin-automod-filtri anti-mention` | 5 in a message |
| Too many capitals | `/admin-automod-filtri anti-caps` | 70%, from 10 characters |
| Distorted text | `/admin-automod-filtri anti-zalgo` | |
| Links | `/admin-automod-filtri anti-link-mode` | only the listed sites, or all except the listed ones |
| Fake gifts and fake logins | `/admin-automod-filtri phishing` | dangerous sites and shorteners too |
| Lines, length, spoilers | `/admin-automod-filtri forma-testo` | 0 = off |
| Repeated, short, links and mentions over time | `/admin-automod-filtri messaggi` | 0 = off |
| File types, embeds, forwards | `/admin-automod-filtri contenuto` | |
| Only images in a channel | `/admin-automod-filtri canale-media` | |

## Hate speech

`/admin-automod odio base` turns on the ready-made list of insults. `/admin-automod odio parola` adds your words or saves allowed ones; `/admin-automod odio prova` tells you whether a text would be stopped, without acting.

Strikes: by default, at the third strike in 60 minutes a 60-minute timeout starts (`/admin-automod odio richiami`). `/admin-automod odio nomi` checks nicknames too.

## Suspicious images and stolen accounts

`/admin-automod immagini` turns on two defenses:

- **image filter:** recognizes the images used for scams and those hiding something else. It applies to everyone, staff included, because a stolen account often belongs to a staff member;
- **stolen account:** when someone sends the same message in many channels within a few seconds, the bot limits them and alerts the staff.

## The rules

`/admin-automod regole` opens a panel where you build a rule with:

- **conditions:** channels, roles, account age, time in the server, level, hours, threads;
- **when:** new or edited message, name change, join, leave, role given, moderation case;
- **actions** (up to 8): delete, warn, timeout, role, slowmode, thread, message…

There are ready-made templates: YouTube only, swear words, invite showcase sites, no links for new accounts. A server has up to 50 rules of its own, 100 with Premium. The lists of words and domains used by the rules are managed with `/admin-automod liste`.

## Sanctions that grow

- **Ladder** (`/admin-sicurezza escalation enable`): a warning the first time, then a 10-minute timeout, then an hour. Change the steps with `/admin-sicurezza escalation set-step`; the count resets after 30 clean days.
- **Heat** (`/admin-automod calore`): each violation gives points that fade over time. The sanction starts at the threshold. By default 100 points, 5 fewer per minute, a 10-minute timeout.

## Emergency

`/admin-automod-filtri emergenza` locks the channels if the server gets a wave of mentions, and times out suspicious accounts when many people break the rules in the same minute.

## Fixing a mistake

- `/admin-automod violazioni` shows a person's violations, `/admin-automod violazione-togli` removes one.
- `/admin-automod azzera` resets a counter.
- `/admin-automod sync` rewrites the native rules, if someone changed them by hand.

## What it doesn't do

- It doesn't delete the server owner's messages with the native rules: Discord excludes them, like anyone who can manage the server.
- It doesn't always understand irony: try a text with `/admin-automod odio prova` before turning a list on.
- It doesn't open the files downloaded on people's computers: it only checks those sent on Discord.

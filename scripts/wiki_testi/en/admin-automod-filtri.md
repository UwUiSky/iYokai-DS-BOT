The ready-made filters, one by one. Turn them on with the default threshold and then adjust them by watching the log. Tip: turn on two or three at a time, with only the "delete" action, and add punishments after a few days.

## What happens when a filter triggers

### actions-set
For each filter, decides the actions: delete, warn, timeout, kick, ban. You can add up more than one. The command **rewrites** the whole choice for that filter.

## Spam

### anti-spam-messages
Too many messages in a few seconds from the same person.

### anti-spam-emoji
Too many emojis in the same message.

### anti-spam-sticker
Too many stickers in a row.

### anti-attachment
Too many attachments in a short time.

### anti-mention
Too many people mentioned in a single message.

### messaggi
The thresholds that look at **several messages together**: the same text repeated, messages that are too short, links and mentions counted over time. `0` turns off that single threshold.

## Shape of the text

### anti-caps
People who WRITE ALL IN CAPITALS. It only counts messages that are long enough, so "OK" doesn't trigger it.

### anti-zalgo
"Broken" text full of marks above and below the lines.

### forma-testo
Walls of text, very long messages, too many spoilers. `0` turns it off.

## Links and invites

### invites
Blocks invites to other servers. You can let through your own server's and a list of friendly invites.

### phishing
Blocks fake gifts, fake login pages and dangerous sites. It can check every link against safety lists, stop link shorteners and add a punishment (never to the staff). **Always worth turning on.**

### anti-link-mode
How to treat links: **Allowlist** only lets the listed sites through; **Blacklist** only blocks the listed ones.

### anti-link-domain
Adds or removes a site from one of the two lists.

## Files and special channels

### contenuto
Removes programs, scripts and disguised files (already on by default), bans other extensions, and lets the filters also read embeds and forwarded messages.

### canale-media
A channel for images, files and links only, where plain text is deleted; or the opposite: text only, no attachments.

## Emergency

### emergenza
Two automatic brakes. Too many mentions in a few seconds: the bot locks the channels for a few minutes. Too many different people breaking the rules together: **panic** starts, and suspicious accounts that break a rule get a timeout.

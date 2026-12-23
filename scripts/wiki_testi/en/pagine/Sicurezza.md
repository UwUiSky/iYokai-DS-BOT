# Security and verification

It defends the server from waves of fake accounts, from anyone trying to destroy it and from people pretending to be someone else.

All the commands: [Security commands](Comandi-Sicurezza.md). They need the **Security** level: see [Roles and permissions](Ruoli-e-permessi.md).

**The bot must be able to:** manage roles and channels, ban, kick, view the audit log, with its role **at the top** of the list. An attacker with a role above the bot's can't be stopped.

`/admin-sicurezza score` gives a score from 0 to 100 and says what is missing. Start there.

## Verifying new members

Whoever joins sees a single channel and must prove they are a person.

1. Create a `#verify` channel visible to everyone, and a `Verified` role.
2. Hide the other channels from `@everyone` and show them to `Verified`.
3. `/admin-sicurezza-verifica setup`: choose the method and the role.
4. `/admin-sicurezza-verifica panel` **inside** `#verify`: it posts the message with the button.
5. Try it with a second account.

| Method | How it works | Notes |
|---|---|---|
| Button | one click, plus a captcha if you turn it on | the simplest |
| Reaction | you add an emoji | without a captcha: Discord doesn't allow it |
| Web page | a page opens | recognizes alt accounts and VPNs; needs the [web panel](Pannello-web.md) |

The captcha is a sum or an image with crooked letters. People have 3 minutes and 3 attempts.

Other choices:

- `/admin-sicurezza-verifica opzioni`: an "unverified" role given on joining, up to 3 extra roles, the look of the captcha;
- `/admin-sicurezza-verifica tempi`: reminders, time limit, what to do with people who don't make it, verification only for suspicious accounts (less than 7 days old or with no avatar);
- `/admin-sicurezza-verifica manuale`: verifies a person by hand;
- `/admin-sicurezza-verifica tentativi`, `/admin-sicurezza-verifica statistiche`: check;
- `/admin-sicurezza-verifica whitelist-add` and `/admin-sicurezza-verifica blacklist-add`: who always passes and who never does.

**VPNs and proxies.** With the web page, anyone coming from a VPN or a proxy is stopped. The staff gets a notice with the **Let through** button. No method is perfect: some company networks can look like a VPN. The rule can be turned off from the panel.

**Alt accounts.** `/admin-sicurezza alt elenco` shows the suspected ones. The bot never bans for this: the staff decides.

## Anti-raid

It stops many joins in a short time.

1. `/admin-sicurezza-antiraid enable`.
2. `/admin-sicurezza-antiraid alert-channel`: where the alerts arrive.
3. `/admin-sicurezza-antiraid lockdown-action`: what to do with the raid accounts (quarantine, higher verification level, kick, ban).
4. `/admin-sicurezza-antiraid status` to check.

Starting values: a raid is 10 joins in 60 seconds; an account is suspicious if it is less than a day old, has a bot-like name or no avatar; response: quarantine. Change the threshold with `/admin-sicurezza-antiraid join-rate`.

**Filters that are always on**, even without a raid: `/admin-sicurezza-antiraid filtro-ingresso` (young account, unverified bot, invite in the name, banned name).

**Alert levels** (`/admin-sicurezza-antiraid livello`): normal, alert, high, lockdown. The higher it is, the lower the threshold and the older an account must be (3, 7 or 14 days).

**Freeing someone:** `/admin-sicurezza-antiraid rilascia` removes the quarantine the right way and gives the roles back.

## Anti-nuke

It stops anyone destroying the server from the inside: deleted channels and roles, mass bans, webhooks, changed permissions.

1. `/admin-sicurezza-antinuke enable`.
2. `/admin-sicurezza-antinuke trusted-add`: add the bots and people you trust, only for the actions they really do.
3. `/admin-sicurezza-antinuke punish-action`: quarantine (default), removing the roles, or a ban.
4. `/admin-sicurezza-antinuke status`.

| Action | By default it triggers past | Slow attack, in an hour |
|---|---|---|
| Channels | 3 in 60 seconds | 10 |
| Roles | 3 in 60 seconds | 10 |
| Webhooks | 3 in 60 seconds | 10 |
| Emojis and stickers | 5 in 60 seconds | 20 |
| Bans and kicks | 3 in 60 seconds | 10 |
| Channel permissions | 5 in 60 seconds | 20 |

Change the thresholds with `/admin-sicurezza-antinuke limits`. Channels and roles deleted during the attack are recreated. `/admin-sicurezza-antinuke casi` is the record of attacks.

**Guards** (`/admin-sicurezza-antinuke guardie`), off by default: they undo a single dangerous move, such as giving the administrator permission to `@everyone` or adding a bot without being trusted.

The messages of a recreated channel don't come back. For the rest there are the copies: see [Backups](Backup.md).

## Panic

`/admin-sicurezza panico attiva` closes everything at once: channels, invites, verification level. During panic only the owner moderates, with trusted people. `/admin-sicurezza panico togli` reopens the server as it was.

Prepare it beforehand with `/admin-sicurezza panico configura`: roles to alert, categories to leave alone, automatic release, automatic start after an attack (off by default).

## Spam trap

A channel where nobody should write. Spam programs write everywhere and fall for it.

1. `/admin-sicurezza spamtrap`: creates or chooses the channel and its log.
2. Write in the channel, clearly visible: "Don't write here, you will be banned".

By default whoever writes is banned, their recent messages are deleted and the staff gets a copy. You can choose a kick, a timeout, deletion only, or a staff decision. People who manage messages and exempt roles are not touched. Whoever was banned can appeal.

## Networks between servers

Two separate things, both optional:

| Network | What it does | Command |
|---|---|---|
| **Global ban** | shares the trap's bans among the servers that joined | `/admin-sicurezza globalban enable` |
| **Protection network** | alerts you if a member was sanctioned elsewhere; times out stolen accounts; bans by proposal or automatically | `/admin-sicurezza rete impostazioni`, `/admin-sicurezza rete ban` |

The alerts never include the content of messages. Your server's name is only shown if you allow it. A ban from the network can always be undone.

## Checking permissions

`/admin-sicurezza heatmap` shows which roles have dangerous permissions and who has them. When a member gets one, the server owner is told privately.

## What it doesn't do

- It doesn't stop the server owner, nor people with a role above the bot's.
- It doesn't recover the messages of a deleted channel, if there was no copy.
- It doesn't show anyone's IP address to the admins: see [Privacy](Privacy.md).
- It isn't a certainty: a small, patient group can look like normal people. That is why doubtful signals go to the staff and don't become bans.

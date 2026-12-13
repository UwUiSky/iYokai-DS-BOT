# Command list (English) — iYokai

Generated automatically by `scripts/generate_command_list.py` on 2026-12-13 06:00 UTC from the REAL command tree. English names and descriptions are the ones Discord shows to users with the client in English (`locales/en-US/comandi.json`); the base names in the code are Italian. Regenerate after every commit that adds, removes or renames a command.

**Total: 1240 commands in 62 categories.**

## Admin: AI

- **`/admin-ai banned-words`** — Words or topics the AI must refuse.
- **`/admin-ai boss set`** — Channel, days, time and rewards of the World Boss.
- **`/admin-ai boss start`** — Summons the World Boss right now.
- **`/admin-ai build`** — The AI suggests roles and channels from a description; you confirm.
- **`/admin-ai channel`** — Turns the AI off or back on in a channel.
- **`/admin-ai character`** — Installs, removes or deletes a server AI character.
- **`/admin-ai dungeon start`** — Starts a group dungeon in a channel.
- **`/admin-ai dungeon stories`** — How many dungeon stories are ready for the server theme.
- **`/admin-ai enable`** — Turns the AI on or off in the server (consent required).
- **`/admin-ai features`** — Turns on automatic features: reply to mentions, flags.
- **`/admin-ai knowledge add`** — Adds an entry to the knowledge base.
- **`/admin-ai knowledge list`** — The knowledge base entries.
- **`/admin-ai knowledge remove`** — Removes an entry from the knowledge base.
- **`/admin-ai limits`** — Spending cap and quotas: per user, per feature, images.
- **`/admin-ai lore`** — Server tone and setting used in every AI text.
- **`/admin-ai moderation`** — The AI flags suspicious messages of a channel to the staff.
- **`/admin-ai mystery create`** — Hides a mystery with a code and a prize for the server.
- **`/admin-ai mystery list`** — The server mysteries (the code stays secret).
- **`/admin-ai mystery remove`** — Removes a mystery.
- **`/admin-ai privacy`** — User messages sent to the AI, memory and answer length.
- **`/admin-ai staff first-answer`** — Turns the AI first automatic answer on or off in a ticket panel.
- **`/admin-ai staff incident`** — Summarises the latest security events of the server.
- **`/admin-ai staff rule`** — Tell AutoMod what you want: it proposes the rule, you turn it on.
- **`/admin-ai staff search-log`** — Search the logs with a question (who, what, when).
- **`/admin-ai staff ticket-summary`** — Turns the AI summary in the log on or off when a ticket closes.
- **`/admin-ai status`** — AI status in the server: providers, settings and monthly usage.
- **`/admin-ai summary preview`** — Shows you the digest as of now, without publishing it.
- **`/admin-ai summary set`** — Server digest: channel, hour, frequency and channels to read.
- **`/admin-ai switch`** — Turns one AI feature off or on, one by one.
- **`/admin-ai translation`** — Automatically translates every message of a channel.
- **`/admin-ai voice set`** — Voice: on or off, tone and greeting channels.
- **`/admin-ai voice speak`** — Yokai says an announcement out loud in a channel.

## Admin: social alerts

- **`/admin-alerts bluesky`** — Alert for new posts of a Bluesky profile.
- **`/admin-alerts format`** — Text or embed, a saved embed as template, YouTube Shorts.
- **`/admin-alerts known-feed`** — News about anime and manga or free games, from ready-made feeds.
- **`/admin-alerts live`** — Check right now whether a Twitch, Kick or YouTube channel is live.
- **`/admin-alerts live-role add`** — New rule: gives a role to whoever goes live.
- **`/admin-alerts live-role announcement`** — Announce in a channel who goes live.
- **`/admin-alerts live-role exceptions`** — Members who get the role even without the words or the game.
- **`/admin-alerts live-role excluded`** — Members or roles that never get the role of a rule.
- **`/admin-alerts live-role filters`** — Title words, games and required role of a rule.
- **`/admin-alerts live-role list`** — The live role rules of the server.
- **`/admin-alerts live-role remove`** — Removes a live role rule.
- **`/admin-alerts message`** — Change the text of an alert, also for Twitch, YouTube and Kick.
- **`/admin-alerts move`** — Move an alert to another channel.
- **`/admin-alerts picarto`** — Alert when a Picarto channel goes live.
- **`/admin-alerts platforms feed`** — Follows an RSS/Atom feed (YouTube, Reddit, or any other).
- **`/admin-alerts platforms kick`** — Notify when a Kick channel goes live.
- **`/admin-alerts platforms list`** — Shows the feeds followed by this server.
- **`/admin-alerts platforms live-role`** — Role given to members who are live.
- **`/admin-alerts platforms options`** — Alert options: role, end of stream, button.
- **`/admin-alerts platforms remove`** — Removes a feed or Twitch subscription, or a webhook.
- **`/admin-alerts platforms social-guide`** — Alerts for TikTok, Instagram and X.
- **`/admin-alerts platforms twitch`** — Notifies when a Twitch streamer goes live/offline.
- **`/admin-alerts platforms webhook`** — Creates a custom webhook: third-party services can post in a channel.
- **`/admin-alerts platforms youtube-live`** — Notifies when a YouTube channel goes live (needs YOUTUBE_API_KEY on the bot).
- **`/admin-alerts podcast`** — Search a podcast by name and get alerts for new episodes.
- **`/admin-alerts stop-all`** — Delete all alerts of the server or of a channel (with confirmation).
- **`/admin-alerts subreddit`** — Alert for new posts of a subreddit, as text or embed.
- **`/admin-alerts twitch-events`** — Create Discord events from a Twitch channel's schedule.
- **`/admin-alerts youtube`** — Add a YouTube channel from any link: video, Short, @name, playlist.

## Admin: automations

- **`/admin-automations replies clear`** — Delete all the automatic replies of the server.
- **`/admin-automations replies create`** — Creates an automatic reply.
- **`/admin-automations replies delete`** — Deletes an automatic reply.
- **`/admin-automations replies edit`** — Change the reply, mode or limits of an automatic reply.
- **`/admin-automations replies exclude`** — Users, channels and roles that do not trigger a reply (10 per list).
- **`/admin-automations replies global`** — Turn the owner's shared automatic replies on or off in this server.
- **`/admin-automations replies list`** — Shows the server's automatic replies.
- **`/admin-automations replies show`** — Detail of an automatic reply, with the raw text.
- **`/admin-automations schedule`** — Schedule a safe action for later (role, message, channel unlock): up to 5.
- **`/admin-automations script errors`** — The latest 10 errors of a tag's script.
- **`/admin-automations slash list`** — The server's commands and menu entries.
- **`/admin-automations slash menu`** — Right-click menu entries (on a user or a message) that answer with a tag.
- **`/admin-automations slash publish`** — Create a server command that answers with a tag.
- **`/admin-automations slash remove`** — Remove a server command.
- **`/admin-automations triggers add`** — Make a tag run by itself: reaction, interval, schedule, button, role.
- **`/admin-automations triggers list`** — The triggers of the server.
- **`/admin-automations triggers remove`** — Remove a trigger.
- **`/admin-automations triggers start-now`** — Run a trigger right now, to test it.

## Admin: AutoMod

- **`/admin-automod alert`** — Tells people when AutoMod deletes their message.
- **`/admin-automod cleanup`** — Cleans a channel now and then, by message type.
- **`/admin-automod exemptions channel-add`** — Exempts a channel from all advanced AutoMod filters.
- **`/admin-automod exemptions channel-remove`** — Removes a channel's exemption.
- **`/admin-automod exemptions role-add`** — Exempts a role from all advanced AutoMod filters.
- **`/admin-automod exemptions role-remove`** — Removes a role's exemption.
- **`/admin-automod group`** — Turns all rules of a group on or off.
- **`/admin-automod hate basic`** — Turns the base list of hate slurs on or off.
- **`/admin-automod hate lockdown`** — Preventive block of hateful phrases.
- **`/admin-automod hate names`** — Checks nicknames and display names on join and on change.
- **`/admin-automod hate proof`** — Tests a text against the banned words without acting.
- **`/admin-automod hate status`** — Shows how the banned words are set up.
- **`/admin-automod hate warnings`** — How many warnings for hate words lead to a timeout.
- **`/admin-automod hate word`** — Adds or removes a custom word or an allowed word.
- **`/admin-automod heat`** — Heat: rules add points that fade over time; a penalty fires at the threshold.
- **`/admin-automod images`** — Settings for the suspicious image filter.
- **`/admin-automod lists`** — Opens the AutoMod named lists panel: words and domains.
- **`/admin-automod log-channel`** — Sets the channel for the advanced AutoMod action log.
- **`/admin-automod mute-duration`** — Sets the timeout length used by the AutoMod 'mute' action.
- **`/admin-automod reset`** — Resets an AutoMod rule counter.
- **`/admin-automod rules`** — Opens the AutoMod rules panel: conditions and actions.
- **`/admin-automod status`** — Shows the current advanced AutoMod filter setup.
- **`/admin-automod summary`** — AutoMod violations summary for the server, in pages.
- **`/admin-automod sync`** — Forces a manual sync of the AutoMod rules.
- **`/admin-automod violation-remove`** — Removes one violation from the AutoMod log.
- **`/admin-automod violations`** — Shows a user's AutoMod violations, in pages.
- **`/admin-automod words add`** — Adds a banned word.
- **`/admin-automod words list`** — Shows the configured banned words.
- **`/admin-automod words remove`** — Removes a banned word.

## Admin: filters

- **`/admin-automod-filters actions-set`** — Sets which actions run when an advanced filter triggers.
- **`/admin-automod-filters anti-attachment`** — Configures anti attachment-spam (too many attachments in a short time).
- **`/admin-automod-filters anti-caps`** — Configures anti-caps (too many capital letters).
- **`/admin-automod-filters anti-link-domain`** — Adds or removes a domain from the link whitelist/blacklist.
- **`/admin-automod-filters anti-link-mode`** — Sets the link filter mode.
- **`/admin-automod-filters anti-mention`** — Configures anti mass-mention (too many users tagged in one message).
- **`/admin-automod-filters anti-spam-emoji`** — Configures emoji anti-spam (too many emoji in one message).
- **`/admin-automod-filters anti-spam-messages`** — Configures message anti-spam (too many messages in a short time).
- **`/admin-automod-filters anti-spam-sticker`** — Configures sticker anti-spam (too many stickers in a short time).
- **`/admin-automod-filters anti-zalgo`** — Turns anti-zalgo on or off (text with abnormal diacritics).
- **`/admin-automod-filters content`** — Embeds and forwards checked by filters; banned file types.
- **`/admin-automod-filters emergency`** — Lockdown for too many mentions and the AutoMod panic mode.
- **`/admin-automod-filters invites`** — Turns the automatic Discord invite block on or off.
- **`/admin-automod-filters media-channel`** — Media-only channel, no attachments or normal.
- **`/admin-automod-filters messages`** — Repeated, too short, links and mentions counted over time (0 = off).
- **`/admin-automod-filters phishing`** — Turn the phishing link block on or off (fake gifts, fake logins).
- **`/admin-automod-filters text-shape`** — Limits on message shape: line breaks, length, spoilers (0 = off).

## Admin: backup

- **`/admin-backup cancel`** — Stops the running load (what is done stays).
- **`/admin-backup chat load`** — Loads a saved chat into a channel, even a different one.
- **`/admin-backup chat save`** — Saves the latest messages of a channel (up to 1000) to load them later.
- **`/admin-backup collection`** — Public template collection: list, vote, use and propose.
- **`/admin-backup connect`** — Links THIS server as backup, with the code received from the main server.
- **`/admin-backup copy channel`** — Copies a channel with its permissions; a category with its channels.
- **`/admin-backup copy role`** — Copies a role with its permissions and, optionally, its channel permissions.
- **`/admin-backup create`** — Prepares the backup: link code and link for the new server.
- **`/admin-backup delete`** — Deletes a saved copy, or all of them (with confirmation).
- **`/admin-backup export`** — Exports structure, channels, roles, bans or reactions to a file.
- **`/admin-backup import`** — Imports the structure from a JSON file, picking what to apply.
- **`/admin-backup list`** — The saved copies, with their date; with a number, what a copy contains.
- **`/admin-backup load`** — Loads a saved copy into this server, picking the parts.
- **`/admin-backup log`** — Who used backups, templates and syncs (last 20, 365 days).
- **`/admin-backup main`** — Registers this server as 'main' for the Backup System.
- **`/admin-backup promote`** — Promotes THIS server (so far a backup) to new main, if the original main is lost.
- **`/admin-backup restore mode`** — Picks how this server handles user restore via OAuth2.
- **`/admin-backup restore users`** — Restores into THIS server the users of another server's latest snapshot.
- **`/admin-backup save`** — Saves a dated copy of this server structure.
- **`/admin-backup status`** — Progress of the latest load in this server.
- **`/admin-backup template`** — Templates: ready-made, yours or Discord ones. List, card, use and share.

## Admin: welcome

- **`/admin-welcome boost`** — Sets up the boost message.
- **`/admin-welcome embed`** — Use a saved embed for the welcome, the DM or the goodbye message.
- **`/admin-welcome extra`** — Welcome: DM text, variants, reactions; ban and goodbye messages.
- **`/admin-welcome goodbye`** — Sets up the goodbye message.
- **`/admin-welcome image`** — Adds to the welcome an image with the member's avatar, name and number.
- **`/admin-welcome images`** — Own welcome images (10 at most): one is picked at random on every join.
- **`/admin-welcome message`** — Sets up the welcome message.
- **`/admin-welcome preview`** — Shows a preview of how a message would look.
- **`/admin-welcome topic-notice`** — Announce in a channel when a channel's topic changes.

## Admin: bot setup

- **`/admin-bot alias add`** — Creates or changes an alias: a short name for a command.
- **`/admin-bot alias list`** — Shows the server's aliases.
- **`/admin-bot alias prefix`** — Shows or adds a prefix next to «!» for aliases and custom commands.
- **`/admin-bot alias remove`** — Removes an alias (a built-in one is only turned off here).
- **`/admin-bot language set`** — Sets this server's language.
- **`/admin-bot language show`** — Shows the language set for this server.
- **`/admin-bot policy channels`** — Where the bot answers commands.
- **`/admin-bot policy command`** — Turns a single command off or on again.
- **`/admin-bot policy diagnosis`** — Finds out why a command does not work here.
- **`/admin-bot policy ignore`** — The bot ignores a role or a user.
- **`/admin-bot policy list`** — Shows the command policy and, if you want, clears a list.
- **`/admin-bot policy required-role`** — Whoever uses a command must have a certain role.
- **`/admin-bot premium appearance`** — The bot's avatar, banner and description in this server (premium).
- **`/admin-bot premium assign`** — Puts one of your premium seats on this server.
- **`/admin-bot premium branding`** — Use a bot with your own name and avatar (premium).
- **`/admin-bot premium key`** — Use your own AI API key: it gives the VIP level.
- **`/admin-bot premium redeem`** — Redeems a premium code for this server.
- **`/admin-bot premium remove-seat`** — Removes your premium seat from this server.
- **`/admin-bot premium status`** — Shows how premium is unlocked in this server.
- **`/admin-bot premium unblock`** — Unlocks a premium module for 30 days with coins from the server treasury.
- **`/admin-bot setup bot-identity`** — Name and logo of the other iYokai bots in this server.
- **`/admin-bot setup enable`** — Turns the bot's modules on or off, by category.
- **`/admin-bot setup guided`** — First setup or setup edit, step by step with a summary.
- **`/admin-bot setup wizard`** — Step-by-step setup of the bot's roles and modules, one category at a time.

## Admin: configuration

- **`/admin-bot-config bot-nickname`** — Changes the bot's name in this server.
- **`/admin-bot-config clean-up`** — Deleted channels and roles: what will be cleaned from the settings and when (after 7 days).
- **`/admin-bot-config export`** — Exports this server's configuration to a file.
- **`/admin-bot-config history`** — Shows the latest configuration changes.
- **`/admin-bot-config import`** — Imports a configuration from a file exported with /admin-bot-config export.
- **`/admin-bot-config permissions`** — Shows a member's permission level and why.
- **`/admin-bot-config replies`** — Bot replies: private, deleted after a while, colours.
- **`/admin-bot-config report-channel`** — Sets the reports channel.
- **`/admin-bot-config reset`** — Resets this server's configuration (and, on request, all data after 30 days).
- **`/admin-bot-config rollback`** — Restores the previous value of a change.
- **`/admin-bot-config staff`** — Bot admin, mod and ban roles: list and choice.
- **`/admin-bot-config suggestions-channel`** — Sets the suggestions channel.
- **`/admin-bot-config sync`** — Rewrites this server's command permissions.

## Admin: economy

- **`/admin-economy announcements clan-off`** — Turns off the automatic top 3 guilds announcement.
- **`/admin-economy announcements clan-set`** — Sets the channel for the monthly top 3 guilds announcement.
- **`/admin-economy announcements winners-off`** — Turns off the monthly winners announcement.
- **`/admin-economy announcements winners-set`** — Sets the channel for the monthly winners announcement.
- **`/admin-economy award-lobby`** — Participation prize: gives coins to those in voice NOW, from the server treasury.
- **`/admin-economy award-winner`** — Winner prize: gives coins to a member, from the server treasury.
- **`/admin-economy chest`** — Make coin chests appear in a channel.
- **`/admin-economy coins`** — Edits a member's balance.
- **`/admin-economy drop`** — Random drops: chance, amounts, pause and channel.
- **`/admin-economy giftable`** — Decide whether a shop item can be gifted.
- **`/admin-economy limits`** — Starting balance, balance cap, game bets and balance of who leaves.
- **`/admin-economy premium-cashbox`** — Unlocks one month of premium bot by spending from the treasury.
- **`/admin-economy reset`** — Reset every balance on the server (type the server name).
- **`/admin-economy reset-inventories`** — Clear every inventory on the server (type the server name).
- **`/admin-economy rewards`** — Daily, streak, weekly, monthly rewards and work.
- **`/admin-economy role`** — Add or remove coins for every member of a role.
- **`/admin-economy shop-add`** — Adds an item to the shop.
- **`/admin-economy shop-edit`** — Edits a shop item (price, stock, required role...).
- **`/admin-economy shop-remove`** — Removes an item from the shop.
- **`/admin-economy statistics`** — Coins in circulation and how they are spread.
- **`/admin-economy status`** — All economy rules at a glance.

## Admin: advanced shop

- **`/admin-economy-shop deal close`** — Close the flash deal of an item right now.
- **`/admin-economy-shop deal flash`** — Start a timed flash deal with a buy button.
- **`/admin-economy-shop event bonus`** — Leave a timed bonus in chat: the first to take it earns more for a while.
- **`/admin-economy-shop event close`** — Close the running coin event.
- **`/admin-economy-shop event code`** — Launch a code in chat: who writes it first wins the coins.
- **`/admin-economy-shop event raffle`** — A raffle paid by the server chest: whoever clicks can win the prize.
- **`/admin-economy-shop event random`** — Turn the server's random events on or off in a channel.
- **`/admin-economy-shop event server`** — A timed bonus for the whole server, right now (work and rewards).
- **`/admin-economy-shop event start`** — Start the event: whoever writes in the channel gets coins.
- **`/admin-economy-shop fund give`** — Give a member an item donated to the prize fund.
- **`/admin-economy-shop gain create`** — Create an earning command: whoever uses it receives coins, with a cooldown.
- **`/admin-economy-shop gain delete`** — Delete a server earning command.
- **`/admin-economy-shop item-action`** — What a shop item does when used: coins, a role or a creature.
- **`/admin-economy-shop recipe create`** — Create a recipe: some items become another item.
- **`/admin-economy-shop recipe delete`** — Delete a recipe.
- **`/admin-economy-shop rotation how-many`** — How many rotating items are in the window each day (0 = off).
- **`/admin-economy-shop rotation item`** — Put an item among the rotating ones (or take it out).
- **`/admin-economy-shop salaries auto`** — Pay salaries automatically at an hour (UTC) and choose coins per message.
- **`/admin-economy-shop salaries list`** — Salaries and taxes per role, and the message rules.
- **`/admin-economy-shop salaries lottery`** — Lottery ticket price and refunded share of losses.
- **`/admin-economy-shop salaries remove`** — Remove the salary or tax of a role.
- **`/admin-economy-shop salaries set`** — Salary (positive) or tax (negative) for a role.
- **`/admin-economy-shop vote`** — The reward this server gives to who votes for the bot (no values: the status).

## Admin: games

- **`/admin-games auto remove-photo`** — Remove the photo of a member's car (one or all).
- **`/admin-games canvas block`** — Block a person from the pixel canvas.
- **`/admin-games canvas remove-user`** — Remove from the canvas all pixels placed by a person.
- **`/admin-games canvas reset`** — Empty the whole server pixel canvas.
- **`/admin-games canvas settings`** — Wait, cost to skip it and public page of the canvas.
- **`/admin-games canvas unblock`** — Unblock a person from the pixel canvas.
- **`/admin-games cards packs`** — Which card packs are turned on in the server.
- **`/admin-games counting channel`** — Pick the channels where people count (up to 10) and how.
- **`/admin-games counting import`** — Bring scores from a CSV or JSON file into a channel.
- **`/admin-games counting milestone`** — Role or message when the count hits a number.
- **`/admin-games counting rules`** — Punishment after a mistake and role of the last counter.
- **`/admin-games phone block`** — Block or unblock a person or another server from the phone.
- **`/admin-games phone channel`** — The server's phone channel.
- **`/admin-games phone consent`** — Turn the phone on or off: off by default.
- **`/admin-games phone log`** — The server's latest calls: only servers, time and length.
- **`/admin-games quiz list`** — The quiz questions uploaded by the server.
- **`/admin-games quiz load`** — Upload quiz questions from a CSV or JSON file.
- **`/admin-games quiz remove`** — Remove a question uploaded by the server.
- **`/admin-games quiz rules`** — Quiz rules: points, time, answer shown, bot plays.
- **`/admin-games scores reset`** — Reset the scores of a game (with confirmation).
- **`/admin-games services`** — Turn the external services on or off: Lemmy images and GIF search.
- **`/admin-games suspension`** — Suspend a person from the games, restore them or rule on their appeal.
- **`/admin-games typing add`** — Add a typing text (window).
- **`/admin-games typing list`** — The server's typing texts.
- **`/admin-games typing remove`** — Remove a typing text.

## Admin: giveaways

- **`/admin-giveaway cancel`** — Cancels a running giveaway, with no winners.
- **`/admin-giveaway close`** — Closes a giveaway early and draws the winners.
- **`/admin-giveaway edit`** — Change duration, winners, prize or image of a giveaway.
- **`/admin-giveaway guided`** — Creates a giveaway step by step: prize, duration, channel and requirements.
- **`/admin-giveaway list`** — The giveaways running in the server.
- **`/admin-giveaway options`** — Look, messages, log and excluded roles of giveaways.
- **`/admin-giveaway participants`** — Who takes part in a giveaway, 20 per page.
- **`/admin-giveaway scheduled`** — Scheduled giveaways: list (including failed ones) or cancel.
- **`/admin-giveaway start`** — Starts a giveaway.
- **`/admin-giveaway template`** — Giveaway templates: save, list, delete, start.

## Admin: invites

- **`/admin-invites bonus`** — Add or remove invites for a member (staff points).
- **`/admin-invites codes`** — Invite codes created by a member, 10 per page.
- **`/admin-invites create`** — Create a never-expiring invite with a name and a role.
- **`/admin-invites delete`** — Delete invites: one, the rarely used or a channel's.
- **`/admin-invites exclude`** — Hide members or roles from the invite leaderboard.
- **`/admin-invites export`** — Export joins, leaderboard or codes to a file.
- **`/admin-invites label`** — Name an invite code, with a role for who joins.
- **`/admin-invites reset`** — Delete the invite history and the server's bonuses.
- **`/admin-invites resync`** — Reread invites from Discord and compare them with saved joins.
- **`/admin-invites settings`** — Invite log, personal link and entries that do not count.
- **`/admin-invites statistics`** — How many invited members stay and are active.

## Admin: levels and XP

- **`/admin-levels announcement`** — Where and when to announce level-ups.
- **`/admin-levels card`** — Shows or hides image backgrounds of cards and profiles in this server.
- **`/admin-levels diagnosis`** — Explains why a member gets no XP in a channel.
- **`/admin-levels exclude`** — A channel, category or role gives no XP (repeat to undo).
- **`/admin-levels member`** — Edits a member's XP and level.
- **`/admin-levels multiplier`** — XP multiplied in a channel or for a role (factor 1 = removes the rule).
- **`/admin-levels progress`** — Turns missions, streaks, achievements and pass on or off; sets the server goal.
- **`/admin-levels ranking-roles`** — A role for the XP leaderboard's first place, top 3 or top 10 (updated hourly).
- **`/admin-levels reset auto`** — Resets whoever leaves or is banned; locks XP and resets to the owner.
- **`/admin-levels reset import`** — Load XP from a JSON or CSV file exported from another bot.
- **`/admin-levels reset restore`** — Puts back the XP of a backup (valid 30 days).
- **`/admin-levels reset server`** — Resets the XP of the whole server (makes a backup first).
- **`/admin-levels rewards add`** — Gives a role to whoever reaches a level.
- **`/admin-levels rewards list`** — Shows the reward roles configured on this server.
- **`/admin-levels rewards mode`** — Reward roles: keep them all or only the highest.
- **`/admin-levels rewards remove`** — Removes a configured reward role.
- **`/admin-levels shop`** — Asks for confirmation before each shop purchase (can be turned off).
- **`/admin-levels show`** — Shows this server's level settings.
- **`/admin-levels xp`** — How much XP and coins are earned, and how multipliers add up.

## Admin: XP gain

- **`/admin-levels-earnings channels`** — XP everywhere except excluded channels, or only in the channels of the list.
- **`/admin-levels-earnings commands`** — Turns XP for using slash commands on or off (off by default).
- **`/admin-levels-earnings contexts`** — Whether threads, forum posts and voice channel chat give XP.
- **`/admin-levels-earnings formula`** — Picks the level curve and recalculates everyone's levels.
- **`/admin-levels-earnings messages`** — XP per message: fixed or per word, plus a bonus for long messages or images.
- **`/admin-levels-earnings prefixes`** — Other bots' prefixes: messages starting with them give no XP.
- **`/admin-levels-earnings reactions`** — XP for reactions added and received (off by default).
- **`/admin-levels-earnings voice`** — Voice XP: minimum people in the channel and anti-farm check.

## Admin: reputation

- **`/admin-levels-rep delete`** — Reset the reputation of a member to zero.
- **`/admin-levels-rep reset`** — Reset the reputation of the whole server (needs the confirmation word).
- **`/admin-levels-rep reward`** — Roles given at a reputation threshold (no threshold: the list).
- **`/admin-levels-rep set`** — Set the reputation points of a member.
- **`/admin-levels-rep settings`** — Turn reputation on and choose name, pause, limits, roles and "thanks".

## Admin: log

- **`/admin-log channel`** — Sets the server log channel (or forum).
- **`/admin-log channel-archive`** — Download the latest messages of a channel in a file, including just-deleted ones.
- **`/admin-log create-channels`** — Creates a private category with one channel for each log type.
- **`/admin-log create-forum`** — Creates a private forum for logs: one post for each type.
- **`/admin-log events`** — Turn each single log event on or off.
- **`/admin-log export`** — Exports the full server event history as a JSON file.
- **`/admin-log format`** — Write the text of a log event yourself, with placeholders. Without text, it goes back to normal.
- **`/admin-log forum-view`** — A forum with one post for each channel or case. Without a forum, the view turns off.
- **`/admin-log ignore`** — What the logs do not record (channels, users, roles; texts only for messages).
- **`/admin-log route`** — Sends one kind of event to a channel of its own. Without a channel, it goes back to its group.
- **`/admin-log search channel`** — Shows a channel's event history.
- **`/admin-log search role`** — Shows a role's event history.
- **`/admin-log search user`** — Shows a user's event history.
- **`/admin-log snapshot`** — A channel in a private web page that expires. Create, list or remove.
- **`/admin-log status`** — Shows where the server logs go.
- **`/admin-log webhook`** — Sends logs through a channel webhook, grouped, with its own rate limits.

## Admin: messages

- **`/admin-messages auto`** — Automations: quotes, link fixing, announcement publishing, shortener.
- **`/admin-messages embed buttons`** — Add or remove an embed's buttons (link or show tag).
- **`/admin-messages embed color`** — The default color of your embeds (empty to remove it).
- **`/admin-messages embed create`** — Creates an embed and shows the preview.
- **`/admin-messages embed delete`** — Deletes a saved embed (the published message stays).
- **`/admin-messages embed edit`** — Edits a saved embed (and the already published message).
- **`/admin-messages embed json`** — Import an embed from JSON or export it to a file.
- **`/admin-messages embed list`** — Shows the saved embeds.
- **`/admin-messages embed publish`** — Sends a saved embed to a channel.
- **`/admin-messages pinned list`** — List the server's pinned messages.
- **`/admin-messages pinned remove`** — Removes a channel's sticky message.
- **`/admin-messages pinned set`** — Sets a channel's sticky message.
- **`/admin-messages reminders`** — For staff: the reminders set in this server.
- **`/admin-messages scheduled cancel`** — Cancels a scheduled message.
- **`/admin-messages scheduled create`** — Schedules a message.
- **`/admin-messages scheduled list`** — Shows this server's scheduled messages.
- **`/admin-messages scheduled skip`** — Skip the next round of a repeating message.
- **`/admin-messages write`** — Make the bot write a message in a channel.

## Admin: tags

- **`/admin-messages-tag actions`** — Safe actions of a tag: role, message, reaction (up to 3).
- **`/admin-messages-tag alias`** — Alternative names of a tag (up to 3).
- **`/admin-messages-tag blocks`** — Block a tag for a role, a channel or a user (up to 10 per list).
- **`/admin-messages-tag create`** — Creates a custom command.
- **`/admin-messages-tag creators`** — Pick the role of who can create their own tags with /utility-server tag create.
- **`/admin-messages-tag delete`** — Deletes a custom command.
- **`/admin-messages-tag edit`** — Edits a custom command.
- **`/admin-messages-tag export`** — Export the server's tags to a code or a file.
- **`/admin-messages-tag groups`** — Rules per tag group: one channel and/or a required role.
- **`/admin-messages-tag import`** — Import tags from a code or a JSON file.
- **`/admin-messages-tag info`** — Card of a tag: author, uses, alternative names and raw text.
- **`/admin-messages-tag list`** — Shows the server's custom commands.
- **`/admin-messages-tag options`** — How a tag behaves: permission, target, where it replies.
- **`/admin-messages-tag prefix`** — Adds a prefix next to «!» to use commands by typing in the channel.
- **`/admin-messages-tag replace`** — Change a text in all tags, after a preview.
- **`/admin-messages-tag replies`** — Give a tag up to 5 replies, each with its weight.

## Admin: modules

- **`/admin-modules applications create`** — Creates a form or application.
- **`/admin-modules applications delete`** — Deletes a form and its answers.
- **`/admin-modules applications list`** — This server's forms.
- **`/admin-modules birthdays channel`** — Picks the wishes channel (empty to turn them off).
- **`/admin-modules birthdays member`** — Register a member's birthday (day and month only).
- **`/admin-modules birthdays role`** — A role for 24 hours for whoever has a birthday (empty to remove it).
- **`/admin-modules birthdays status`** — How the birthday wishes are set up.
- **`/admin-modules counters category`** — Creates a category with the most used counters.
- **`/admin-modules counters create`** — Creates a channel that shows a number.
- **`/admin-modules counters delete`** — Stops updating a counter (the channel stays).
- **`/admin-modules counters edit`** — Changes a counter's label or goal.
- **`/admin-modules counters list`** — Shows the server's counters.
- **`/admin-modules counters reset`** — Stops updating all counters (the channels stay).
- **`/admin-modules polls weights`** — Give a weight to the vote of a role in polls (max 25 roles).
- **`/admin-modules quotes action`** — Export, import or delete the quotes (JSON).
- **`/admin-modules starboard disable`** — Turns the board off.
- **`/admin-modules starboard excluded`** — Channels that never reach the board (up to 25).
- **`/admin-modules starboard set`** — Picks the board channel and the star threshold.
- **`/admin-modules starboard status`** — How the board is set up.
- **`/admin-modules starboard threshold`** — Changes how many stars are needed to reach the board.
- **`/admin-modules statistics diagnosis`** — Why are the statistics not counting?
- **`/admin-modules statistics export`** — Exports statistics, counters and rules to a ZIP file.
- **`/admin-modules statistics list`** — Show the statistics rules and exclusions.
- **`/admin-modules statistics role-assign`** — Give a role to active members and remove it when they stop.
- **`/admin-modules statistics role-delete`** — Delete an activity role rule.
- **`/admin-modules statistics settings`** — Statistics filters: channels, members, roles, who can view them.

## Admin: music

- **`/admin-music request-channel`** — Channel where typing a title queues it, with the player.
- **`/admin-music settings`** — Changes the server's music settings.
- **`/admin-music share-sound`** — Choose whether this server's sounds can be used elsewhere and vice versa.
- **`/admin-music sound-roles`** — Who can use a sound: allowed or banned roles.
- **`/admin-music summary`** — Shows all the server's music settings.

## Admin: roles

- **`/admin-roles auto add`** — Adds a role given automatically to new members.
- **`/admin-roles auto list`** — Shows the server's automatic roles.
- **`/admin-roles auto remember-roles`** — Choose which roles are given back to returning members and which never are.
- **`/admin-roles auto remind`** — Gives roles back to people who leave and rejoin within a set time.
- **`/admin-roles auto remove`** — Removes a role given automatically to new members.
- **`/admin-roles auto sync`** — Give the automatic roles to members already in the server too.
- **`/admin-roles bulk`** — Give or remove a role to many members at once, with filters.
- **`/admin-roles bulk-stop`** — Stop the bulk operation in progress.
- **`/admin-roles create`** — Create a new role.
- **`/admin-roles diagnosis`** — Find out why the bot cannot give a role.
- **`/admin-roles edit`** — Change name, color and options of a role.
- **`/admin-roles give`** — Give one or more roles to a member, also for a time.
- **`/admin-roles remove`** — Remove one or more roles from a member, also for a time.
- **`/admin-roles reset`** — Remove all roles from a member, with confirmation.
- **`/admin-roles self-roles`** — Roles members take by themselves with /utility role.
- **`/admin-roles voice`** — Give a role to people in a voice channel and take it away when they leave.

## Admin: role menus

- **`/admin-role-menus access`** — Limits a menu to certain roles or excludes others.
- **`/admin-role-menus add`** — Adds an option to a role menu.
- **`/admin-role-menus add-many`** — Add several emoji-role pairs to a menu in one go.
- **`/admin-role-menus channel`** — Create a channel for role menus: everyone reads, only the bot writes.
- **`/admin-role-menus clear`** — Delete all role menus in the server or in one channel.
- **`/admin-role-menus colors`** — Use the roles of a unique menu as the name colour palette.
- **`/admin-role-menus create`** — Creates a new role menu.
- **`/admin-role-menus delete`** — Deletes a role menu.
- **`/admin-role-menus edit`** — Changes title, description or behavior of an already published menu.
- **`/admin-role-menus extra-roles`** — An option of a menu also gives other roles (5 at most in total).
- **`/admin-role-menus group`** — Link menus: only one role is kept across all of them. Empty name: unlink.
- **`/admin-role-menus guided`** — Create a role menu step by step: type, text, channel, roles and emoji.
- **`/admin-role-menus image`** — Put an image inside the menu message (attachment or link).
- **`/admin-role-menus list`** — Shows the server's role menus, with IDs.
- **`/admin-role-menus move`** — Attach or move a reaction menu to an existing message.
- **`/admin-role-menus option`** — Change an option's emoji, label, description, colour or position in a menu.
- **`/admin-role-menus personal`** — Grant or remove a member's personal role (name and colour chosen by them).
- **`/admin-role-menus remove`** — Removes an option from a role menu.
- **`/admin-role-menus repair`** — Put the bot's reactions back on a reaction menu if someone removed them.
- **`/admin-role-menus template`** — Create a menu from a ready-made template: verify, notifications, colours, interests.

## Admin: security

- **`/admin-security alt list`** — Duplicate accounts found by web verification.
- **`/admin-security escalation disable`** — Turns the escalation ladder off.
- **`/admin-security escalation enable`** — Turns the escalation ladder on.
- **`/admin-security escalation remove-step`** — Removes a step from the custom ladder.
- **`/admin-security escalation reset`** — Resets a member's infraction count.
- **`/admin-security escalation set-reset-days`** — Days of good behaviour needed to reset the count.
- **`/admin-security escalation set-step`** — Sets the action for a step of the ladder.
- **`/admin-security escalation status`** — Shows the configured escalation ladder.
- **`/admin-security globalban check`** — How many servers in the network banned this user via Spam Trap.
- **`/admin-security globalban disable`** — Leaves the global ban network.
- **`/admin-security globalban enable`** — Joins the global ban network (send and receive).
- **`/admin-security globalban status`** — Shows the global ban status and recent history.
- **`/admin-security heatmap`** — Shows which roles have critical permissions and who holds them.
- **`/admin-security net ban`** — Optional ban network: join, choose proposal or automatic, undo.
- **`/admin-security net settings`** — Protection network: alerts from other servers and safety timeout.
- **`/admin-security net timeout-remove`** — Removes the timeout the network put on a compromised account.
- **`/admin-security panic configure`** — Panic settings: notified roles, excluded categories, unlock, rules.
- **`/admin-security panic enable`** — Turn panic on: full lockdown with the emergency rules.
- **`/admin-security panic remove`** — Turn panic off and reopen the server as it was.
- **`/admin-security panic status`** — Show whether the server is locked and the panic settings.
- **`/admin-security score`** — Computes the server security score with advice.
- **`/admin-security spamtrap`** — Sets up the Spam Trap trap and log channels.

## Admin: anti-nuke

- **`/admin-security-antinuke alarm-channel`** — Choose where Anti-Nuke alarms are sent (channel or forum).
- **`/admin-security-antinuke cases`** — Log of stopped attacks: list or detail of a case.
- **`/admin-security-antinuke enable`** — Turns Anti-Nuke on or off.
- **`/admin-security-antinuke guards`** — Guards on single actions: role permissions, roles to members, links, bots.
- **`/admin-security-antinuke limits`** — Sets the detection threshold for a category.
- **`/admin-security-antinuke punish-action`** — What to do to the author of a mass destructive action.
- **`/admin-security-antinuke recovery`** — Turns automatic re-creation of channels/roles deleted during an attack on or off.
- **`/admin-security-antinuke release`** — Lifts the quarantine of a case's author and gives their roles back.
- **`/admin-security-antinuke status`** — Shows the current Anti-Nuke setup.
- **`/admin-security-antinuke trusted-add`** — Exempts a user, bot or webhook from Anti-Nuke checks.
- **`/admin-security-antinuke trusted-list`** — Lists who is exempt from Anti-Nuke checks and with which limits.
- **`/admin-security-antinuke trusted-remove`** — Removes a user, bot or webhook from the Anti-Nuke trusted list.

## Admin: anti-raid

- **`/admin-security-antiraid account-age`** — Minimum account age to not be considered suspicious.
- **`/admin-security-antiraid alert-channel`** — Channel for security alerts (Anti-Raid + Anti-Nuke).
- **`/admin-security-antiraid avatar-check`** — Turns missing-avatar detection on or off.
- **`/admin-security-antiraid banned-names`** — Words or patterns (with *) banned in the names of new members.
- **`/admin-security-antiraid enable`** — Turns Anti-Raid on or off.
- **`/admin-security-antiraid join-filter`** — Action for a join filter (works outside a raid too).
- **`/admin-security-antiraid join-rate`** — Sets the join limit in a time window.
- **`/admin-security-antiraid level`** — Alert levels: normal, alert, high, lockdown.
- **`/admin-security-antiraid list`** — File with every raid account from the last hours.
- **`/admin-security-antiraid lockdown-action`** — What to do when a raid is detected.
- **`/admin-security-antiraid ping-roles`** — Staff roles pinged on the first raid alert (empty: none).
- **`/admin-security-antiraid quarantine-hold`** — Stops untrusted people from lifting quarantine by hand.
- **`/admin-security-antiraid release`** — Lifts a member's quarantine (the right way, with the lock on).
- **`/admin-security-antiraid report`** — Report an undetected raid to the bot team.
- **`/admin-security-antiraid signals`** — Raid signals on the latest joins and action on earlier joiners.
- **`/admin-security-antiraid status`** — Shows the current Anti-Raid setup.
- **`/admin-security-antiraid username-check`** — Turns suspicious username pattern detection on or off.

## Admin: verification

- **`/admin-security-verification attempts`** — A user's verification attempts.
- **`/admin-security-verification blacklist-add`** — Adds a user to the blacklist.
- **`/admin-security-verification blacklist-remove`** — Removes a user from the blacklist.
- **`/admin-security-verification manual`** — Verifies a member by hand, with no checks.
- **`/admin-security-verification options`** — "Unverified" role and extra roles.
- **`/admin-security-verification panel`** — Publishes the verification panel.
- **`/admin-security-verification send`** — Sends a member the message to verify again.
- **`/admin-security-verification setup`** — Sets up Verify.
- **`/admin-security-verification statistics`** — Joins, leaves, captchas and verifications.
- **`/admin-security-verification timing`** — Reminder, time limit, action on failures, verification only for suspicious accounts.
- **`/admin-security-verification whitelist-add`** — Adds a user to the whitelist.
- **`/admin-security-verification whitelist-remove`** — Removes a user from the whitelist.

## Admin: tickets

- **`/admin-tickets archive`** — Channel where the bot archives the transcript of every closed ticket.
- **`/admin-tickets auto-close`** — Closes tickets idle for N minutes (0 = off).
- **`/admin-tickets blacklist`** — Users and roles that cannot open tickets.
- **`/admin-tickets bloxlink`** — Set or remove the server's Bloxlink key (for the Roblox profile in tickets).
- **`/admin-tickets category add`** — Adds (or updates) a ticket category.
- **`/admin-tickets category list`** — Lists the configured ticket categories.
- **`/admin-tickets category remove`** — Removes a ticket category.
- **`/admin-tickets close-all`** — Closes the open tickets (up to 25 at a time).
- **`/admin-tickets labels add`** — Creates a colored label for tickets (max 25).
- **`/admin-tickets labels list`** — Lists the ticket labels.
- **`/admin-tickets labels remove`** — Removes a label (it disappears from tickets that have it).
- **`/admin-tickets limit`** — How many open tickets each user can have at once (default 1).
- **`/admin-tickets log`** — Which ticket actions go to the log, and in which channel.
- **`/admin-tickets modmail block`** — Blocks or unblocks a user from ModMail.
- **`/admin-tickets modmail enable`** — Turns ModMail (tickets in DM) on or off.
- **`/admin-tickets modmail options`** — ModMail options: anonymous replies, forwarding, confirmation.
- **`/admin-tickets panel`** — Publishes the ticket opening panel in this channel.
- **`/admin-tickets reminder`** — Reminder after N minutes without staff (0 = off).
- **`/admin-tickets replies article`** — Knowledge base: new article, edit or delete one.
- **`/admin-tickets replies delete`** — Deletes a standard reply.
- **`/admin-tickets replies edit`** — Corrects a standard reply.
- **`/admin-tickets replies list`** — Lists the server's standard replies.
- **`/admin-tickets replies standard`** — Standard replies learned by the staff.
- **`/admin-tickets role add`** — Adds a support role.
- **`/admin-tickets role list`** — Lists the configured support roles.
- **`/admin-tickets role remove`** — Removes a support role.
- **`/admin-tickets setup`** — Sets the category (and optionally the support role) for tickets.
- **`/admin-tickets stats`** — Ticket system statistics.
- **`/admin-tickets suspend`** — Suspend ticket opening (no reason: resume).
- **`/admin-tickets vote`** — Star rating in DM at closing.

## Admin: ticket options

- **`/admin-ticket-options access`** — Who can open: per-role rules, read from the top.
- **`/admin-ticket-options alerts`** — Who to ping on opening and pinned first message.
- **`/admin-ticket-options channel`** — Channel name, fallback categories and tickets as private threads.
- **`/admin-ticket-options claiming`** — Claiming: category, exclusivity, auto-assignment.
- **`/admin-ticket-options closing`** — Confirmation before closing and who can close.
- **`/admin-ticket-options hours`** — Opening hours and what happens outside them.
- **`/admin-ticket-options limits`** — Open-ticket cap, cooldown and exempt roles.
- **`/admin-ticket-options messages`** — DMs to the user and claim/release texts.
- **`/admin-ticket-options permissions`** — User permissions, observers, roles while open, staff team.
- **`/admin-ticket-options rules`** — Rules: if nobody writes for N minutes, close, delete or send a message.
- **`/admin-ticket-options show`** — All the options of a panel.
- **`/admin-ticket-options waiting`** — Moves tickets waiting for the user to a category.

## Admin: ticket panels

- **`/admin-ticket-panels appearance`** — Button colour, menu text and opening message of a panel.
- **`/admin-ticket-panels create`** — Creates a ticket panel.
- **`/admin-ticket-panels duplicate`** — Duplicate a configured panel, or copy a canned reply to another panel.
- **`/admin-ticket-panels form-add`** — Adds a question to the form (max 5).
- **`/admin-ticket-panels form-copy`** — Copies a panel's form to another (replaces its questions).
- **`/admin-ticket-panels form-remove`** — Removes a question from the form.
- **`/admin-ticket-panels form-show`** — Shows the questions of a panel's form.
- **`/admin-ticket-panels list`** — Lists the server's ticket panels.
- **`/admin-ticket-panels publish`** — Publishes the buttons of one or more panels here.
- **`/admin-ticket-panels reason-add`** — Adds a ready-made reason to the panel (max 24).
- **`/admin-ticket-panels reason-remove`** — Removes a ready-made reason (no number: lists them).
- **`/admin-ticket-panels remove`** — Deletes a panel and its form.
- **`/admin-ticket-panels template`** — Imports a ready-made panel template (form, reasons, answers).

## Admin-torneo

- **`/admin-tournament close`** — Close the tournament.
- **`/admin-tournament code`** — Generate the tournament code to give players at the briefing.
- **`/admin-tournament create`** — Create a tournament (stays a draft until you open it).
- **`/admin-tournament document`** — Set EULA, contracts, privacy or rules of this tournament.
- **`/admin-tournament leaderboard`** — Post the live standings in this channel (updated at every result).
- **`/admin-tournament list`** — All the tournaments of the server.
- **`/admin-tournament match create`** — Create a match with the expected players.
- **`/admin-tournament match decide`** — Decide a result as moderator (with a written reason).
- **`/admin-tournament match end`** — End the match: iYokai AC stops.
- **`/admin-tournament match generate`** — Create the matches from the sign-ups: round robin or knockout.
- **`/admin-tournament match start`** — Start the match: it starts only if everyone gave consent.
- **`/admin-tournament match verdicts`** — The verdicts of a match (suspicious first).
- **`/admin-tournament match watch`** — Time-limited links (15 minutes) to the pieces a player uploaded.
- **`/admin-tournament open`** — Open the tournament: players can sign up.
- **`/admin-tournament settings`** — Microphone rule and review days of the recordings.
- **`/admin-tournament space`** — The server's S3 space for recordings: set, status or remove.
- **`/admin-tournament staff`** — Tournament staff channel for anti-cheat notices
- **`/admin-tournament variant add`** — Add a program variant valid for the tournament.
- **`/admin-tournament variant list`** — The program variants valid for the tournament.
- **`/admin-tournament variant remove`** — Remove a program variant from the tournament.

## Admin: temporary voice

- **`/admin-voice cap`** — Sets the maximum number of temporary voice channels per category.
- **`/admin-voice create`** — Creates the category and the generator channel and sets everything up.
- **`/admin-voice generator`** — Extra generator channels with their own rules.
- **`/admin-voice options`** — Name of new channels, lock, log, copy, panel.
- **`/admin-voice panel`** — Publishes the panel to create a voice channel by hand.
- **`/admin-voice platforms`** — Sets the PC/Console/Mobile info roles for temporary voice channels.
- **`/admin-voice setup`** — Sets the generator channel and category for temporary voice channels.

## AI assistant

- **`/ai alert`** — Follow up to 3 words: I notify you when they are discussed a lot.
- **`/ai character`** — Talk to a server AI character.
- **`/ai create-character`** — Creates an AI character to chat with.
- **`/ai explain`** — Explains a message in simple words (from its link).
- **`/ai fragments`** — The lore fragments you collected.
- **`/ai imagine`** — Generates an image from a description.
- **`/ai lore`** — Lore card about a name, a place or a yokai.
- **`/ai mystery`** — Answer a server mystery with the code.
- **`/ai pack`** — Buy 5 extra AI images with server coins.
- **`/ai preference`** — Your AI choices: replies for you and a style others may imitate.
- **`/ai speak`** — Yokai says a phrase out loud in this channel or privately.
- **`/ai spirit`** — Your Yokai spirit: an affinity that grows with your activity.
- **`/ai style`** — A new message written like you write (or like someone who allows it).
- **`/ai summarize`** — Summary of the latest messages of a channel.
- **`/ai translate`** — Translates a text into the language you choose.
- **`/ai upscale`** — Upscales and cleans up an image you upload.
- **`/ai write`** — Writes a text you ask for: a poem, an explanation, an answer.

## iYokai App (separate app, installed on the user)

- **`/Check links`** — “Apps” menu (right click)
- **`/Clean text`** — “Apps” menu (right click)
- **`/Explain or summarize`** — “Apps” menu (right click)
- **`/Meme from this image`** — “Apps” menu (right click)
- **`/Profile`** — “Apps” menu (right click)
- **`/Quote as image`** — “Apps” menu (right click)
- **`/Remind me`** — “Apps” menu (right click)
- **`/Report to iYokai network`** — “Apps” menu (right click)
- **`/Save as saved reply`** — “Apps” menu (right click)
- **`/Save to bookmarks`** — “Apps” menu (right click)
- **`/Transcribe voice message`** — “Apps” menu (right click)
- **`/Translate`** — “Apps” menu (right click)
- **`/assistant`** — AI features for everyone: summaries, translations, images, characters
- **`/bookmarks list`** — Shows your bookmarks, newest first.
- **`/bookmarks remove`** — Removes a bookmark.
- **`/channel reminders`** — The bot posts a reminder in this channel after the time you choose.
- **`/channel search`** — Searches for text in the latest messages of the channel.
- **`/channel summarize`** — Summarizes the latest messages in the channel.
- **`/channel translate`** — Translates the latest messages in the channel into your language.
- **`/desktop alerts`** — Turns mention and reply alerts on or off.
- **`/desktop connect`** — Connects iYokai Desktop: type the short code the program shows.
- **`/desktop devices`** — The devices connected to iYokai Desktop: view and disconnect them.
- **`/desktop disconnect`** — Revokes the code: the program can no longer sign in.
- **`/desktop staff`** — Gives or removes a device's permission to act on servers where you are staff.
- **`/desktop status`** — How iYokai Desktop is connected and which alerts you have.
- **`/desktop words`** — The keywords that alert you (comma separated; empty removes them).
- **`/find`** — Find an iYokai App feature: commands and message menus.
- **`/fun 8ball`** — Ask the magic 8 ball a question.
- **`/fun animal`** — Show a random animal picture.
- **`/fun choose`** — I pick at random among the options you write.
- **`/fun coin`** — Flip a coin: heads or tails.
- **`/fun dice`** — Roll a die, or a formula like 3d6+2.
- **`/fun effect`** — Avatar effect: rainbow, R.I.P., wanted, triggered.
- **`/fun fact`** — Show a random fun fact.
- **`/fun image`** — Search for a family-friendly image on Pixabay.
- **`/fun joke`** — Tell a random joke.
- **`/fun meme`** — A meme with top and bottom text, on an image or an avatar.
- **`/fun number`** — A random number in a range.
- **`/fun quote`** — Show a random quote.
- **`/fun random`** — Would you rather, topic, advice, magic item.
- **`/fun rate`** — Rate something from 0 to 10.
- **`/fun rps`** — Rock, paper, scissors against the bot.
- **`/fun ship`** — Compute the compatibility between two users.
- **`/fun text`** — Write a text in a special style.
- **`/history list`** — Your latest commands.
- **`/history reset`** — Deletes your command history.
- **`/iYokai network status`** — “Apps” menu (right click)
- **`/notes add`** — Adds a note, or an entry to a list.
- **`/notes list`** — Shows your notes, or a list.
- **`/notes remove`** — Removes a note or a list entry.
- **`/playlist add`** — Adds a track to one of your playlists.
- **`/playlist create`** — Creates an empty playlist.
- **`/playlist delete`** — Deletes one of your playlists.
- **`/playlist list`** — Your playlists.
- **`/playlist remove`** — Removes a track from one of your playlists.
- **`/playlist show`** — Shows the tracks of one of your playlists.
- **`/profile`** — A user's card: name, ID, account age, level, clan, avatar.
- **`/radio now`** — What plays now on the iYokai radio, with a lyrics search link.
- **`/reminders cancel`** — Cancels one of your reminders.
- **`/reminders create`** — I will DM you after the time you choose.
- **`/reminders list`** — Shows your pending reminders.
- **`/saved-reply list`** — Your saved replies.
- **`/saved-reply remove`** — Removes a saved reply.
- **`/saved-reply save`** — Save a reply (text, or embed with title, color and image).
- **`/saved-reply use`** — Posts one of your saved replies as an app reply.
- **`/settings dm`** — Can the app DM you (reminders, remind me)?
- **`/settings history`** — Save your latest commands (turning it off deletes the history).
- **`/settings language`** — Italian or English for the replies only you see.
- **`/settings profile`** — Others see your global profile (level, clans, medals).
- **`/settings replies`** — Command replies are seen only by you, or by everyone.
- **`/settings show`** — Your current settings.
- **`/support list`** — Your latest support requests.
- **`/support open`** — Open a support request with the iYokai staff.
- **`/support reply`** — Write to the staff in your open request.
- **`/tools calculate`** — Calculates an expression, e.g. (2+3)*4 or sqrt(16).
- **`/tools color`** — Shows a colour in HEX, RGB and HSL.
- **`/tools convert`** — Converts lengths, weights, volumes, speeds, data and temperatures.
- **`/tools qr`** — Makes a QR code from a text or link.
- **`/tools timezone`** — What time it is in another time zone.

## iYokai NSFW (separate app, age-restricted channels only)

- **`/nsfw search`** — Posts here a piece of content with a tag allowed by the server.
- **`/nsfw-admin autopost`** — Posts automatically in an age-restricted channel.
- **`/nsfw-admin autopost-stop`** — Stops automatic posting (empty: all of them).
- **`/nsfw-admin enable`** — Turns the NSFW instance on or off in this server.
- **`/nsfw-admin report-minor`** — Reports an account as a minor: it is blocked in the NSFW bot right away.
- **`/nsfw-admin status`** — Shows the NSFW settings of this server.
- **`/nsfw-admin tag-add`** — Adds a tag to the server allowlist.
- **`/nsfw-admin tag-remove`** — Removes a tag from the server allowlist.

## Direct commands (same function as the long command)

- **`/ban`** — Permanently bans a member.
- **`/kick`** — Kicks a member from the server.
- **`/mute`** — Mutes a member with a dedicated role (alternative to timeout).
- **`/pause`** — Pauses playback.
- **`/play`** — Plays a song or playlist.
- **`/queue`** — Shows the playback queue.
- **`/resume`** — Resumes paused playback.
- **`/shadowban`** — Removes every channel from a member except two dedicated ones (can be timed).
- **`/skip`** — Skips the track that is playing.
- **`/stop`** — Stops playback and clears the queue.

## Founder (server owner)

- **`/founder backup automatic`** — Automatic copies of the structure at intervals.
- **`/founder backup channel-sync`** — Copies messages between two channels of yours, one way or both.
- **`/founder backup permissions`** — Who can create and who can load backups (owner only).
- **`/founder backup sync`** — Keeps bans and roles equal with another server of yours.
- **`/founder moderation immune`** — Roles manual moderation can't touch (owner only).

## Fun

- **`/fun 8ball`** — Ask the magic 8-ball a question.
- **`/fun choose`** — I pick at random among the options you write.
- **`/fun coinflip`** — Flips a coin: heads or tails.
- **`/fun dice`** — Rolls a die.
- **`/fun fact`** — Shows a random fun fact.
- **`/fun joke`** — Tells a random joke.
- **`/fun measure`** — Measures from 0 to 100% how much of something you choose.
- **`/fun number`** — A random number in a range.
- **`/fun phone call`** — Call another random server (off by default).
- **`/fun phone reattach`** — End the call in progress.
- **`/fun phone report`** — Report the call, block the other server and hang up.
- **`/fun prank`** — A harmless prank on a user.
- **`/fun quotes add`** — Save a quote of the server.
- **`/fun quotes case`** — Show a random quote: from the server or a famous one.
- **`/fun quotes delete`** — Delete a quote you saved.
- **`/fun quotes search`** — Search a word among the server's quotes.
- **`/fun random`** — Would you rather, topic, advice, magic item.
- **`/fun rate`** — Rates something from 0 to 10.
- **`/fun ship`** — Computes the compatibility between two users.
- **`/fun text`** — Write a text in a special style.

## Games

- **`/games acronyms`** — Invent phrases that follow the given letters and vote for the best.
- **`/games canvas paint`** — Paint a pixel of the canvas (there is a wait between pixels).
- **`/games canvas pixel`** — Who painted a pixel and when.
- **`/games canvas status`** — Your wait, your pixels and what skipping the wait costs.
- **`/games canvas view`** — View the server's pixel canvas, or a zoomed area.
- **`/games card`** — Guess the drawn card: colour, suit or value.
- **`/games cards start`** — Card game: complete the sentence with the funniest card.
- **`/games challenges battle`** — Turn-based battle against a member: attack, defend and skill, with an optional stake.
- **`/games challenges battles`** — A member's battles won and lost, and the server's best.
- **`/games challenges blackjack`** — Blackjack against the dealer: hit, stand, double down, surrender.
- **`/games challenges clash`** — Make your creature fight a member's creature, with a stake.
- **`/games challenges connect4`** — Connect four against a member, with an optional stake.
- **`/games challenges creatures`** — Your fantasy creatures: strength and wins.
- **`/games challenges duel`** — Challenge a member to a duel: the winner takes the stake.
- **`/games challenges duels`** — Duel leaderboard and your latest duels.
- **`/games challenges high-low`** — Higher or lower? The prize grows with every right answer.
- **`/games challenges tictactoe`** — Tic-tac-toe against a member, with an optional stake.
- **`/games challenges tower`** — Climb the tower: each floor pays more, but it can collapse.
- **`/games counting leaderboard`** — Who counted the most correct numbers.
- **`/games counting notifyme`** — Get pinged in the channel when the count reaches a number.
- **`/games daily-dice`** — One roll a day from 1 to 100 and the server board.
- **`/games deck`** — A 52-card deck for the server: draw, shuffle, check.
- **`/games guess-the-song`** — Guess the song from a short excerpt, in voice.
- **`/games ladder`** — Lucky ladder: the higher you climb, the more it pays.
- **`/games minesweeper`** — Minesweeper: open the spoilers and avoid the mines.
- **`/games play`** — Play your coins: coin flip, dice or slots.
- **`/games quiz leaderboard`** — Quiz ranking: this week or all-time.
- **`/games quiz start`** — Start a quiz in the channel.
- **`/games record`** — The 10 biggest wins on the server.
- **`/games roulette`** — Roulette: colour, even/odd, dozen, column or number.
- **`/games rps`** — Rock, paper, scissors against the bot.
- **`/games smash`** — Smash or pass: an adult AniList character (age-restricted channels only).
- **`/games spinner`** — Spin the spinner: the longest spin wins.
- **`/games statistics`** — Your games, wins and losses per game.
- **`/games typing`** — Typing race: copy the text shown in the image.

## Pets and fishing

- **`/games-pets abandon`** — Leave one of your animals in the server's adoption queue.
- **`/games-pets activity`** — An activity with a healthy pet: it brings a few coins (every 2 hours).
- **`/games-pets adopt`** — Adopt an animal from the queue (you need a free slot).
- **`/games-pets adoptions`** — The animals waiting for a family.
- **`/games-pets buy`** — Buy a pet to take care of.
- **`/games-pets care`** — Feed, clean or play with a pet (once an hour per kind).
- **`/games-pets fight`** — Make your animal fight another member's animal (no stake).
- **`/games-pets fishing aquarium`** — Your aquarium: the species you found and how many you have.
- **`/games-pets fishing cast`** — Cast the line in a place (every 15 minutes).
- **`/games-pets fishing guide`** — Your fish storage and the species you have found.
- **`/games-pets fishing history`** — The latest fish caught and sales (30 days).
- **`/games-pets fishing leaderboard`** — Today's best fishers.
- **`/games-pets fishing net`** — Collect the fish your net caught while you were away (one cast per hour).
- **`/games-pets fishing season`** — The monthly pass: a reward every 100 fishing points (free track).
- **`/games-pets fishing sell`** — Sell every fish in the storage.
- **`/games-pets fishing skills`** — Fishing skills: unlocked with challenge points.
- **`/games-pets fishing tackle`** — The tackle shop: paid with pearls you find while fishing.
- **`/games-pets list`** — Your pets: hunger, cleanliness, play and level.
- **`/games-pets meeting`** — Make two animals meet: they play together and a puppy may be born.
- **`/games-pets sitter`** — Pay a pet sitter: the animal's needs stay full for the chosen days.
- **`/games-pets slot`** — Buy one more slot for another pet (max 2 extra).

## Your world

- **`/games-world adventure`** — A choice-based story: the ending gives coins (once every 6 hours).
- **`/games-world auto buy`** — Buy a collectible car for your garage.
- **`/games-world auto catalogue`** — The collectible cars you can buy.
- **`/games-world auto garage`** — The cars in your garage (or another member's).
- **`/games-world auto photo`** — Set your car's photo (only the re-encoded image is kept).
- **`/games-world auto photo-remove`** — Remove the photo of one of your cars.
- **`/games-world auto race`** — Race with one of your cars against the house or a member, with an optional stake.
- **`/games-world auto upgrade`** — Upgrade a part of your car with coins.
- **`/games-world auto view`** — A garage car's sheet, with its photo.
- **`/games-world autosell`** — Sell an item automatically when the day's rate reaches the threshold.
- **`/games-world character`** — Talk to a character: one question a day, a gift if you answer well.
- **`/games-world farm`** — Plant in your garden and harvest when ripe (3 plots).
- **`/games-world house`** — Your house: furnish it with tokens (the coin of all servers).
- **`/games-world live`** — Today's stream: more days in a row, more coins.
- **`/games-world stocks order`** — An automatic order: buy or sell when the price reaches the threshold.
- **`/games-world stocks orders`** — Your automatic orders (with a number you cancel it).
- **`/games-world stocks prices`** — The fake stock market prices and your shares.
- **`/games-world stocks trade`** — Buy or sell fake market shares at the current price.
- **`/games-world vacation`** — Freeze the daily reward streak while you are away.

## Game room

- **`/games-room battle`** — Battle with up to 6 and your own rules: lives, rounds and items.
- **`/games-room bingo`** — Bingo among members: complete a row of your card to win the pot.
- **`/games-room bomb`** — Cut the right wire: who blows up the bomb is out, the last one wins.
- **`/games-room cards`** — Turn-based cards: same colour or same number, who runs out of cards wins.
- **`/games-room drum`** — A drum with a red ball: whoever finds it leaves, the last one takes the pot.
- **`/games-room fight`** — Fight with up to 6 with your pet: the last one standing takes the pot.
- **`/games-room hangman`** — Group hangman: guess the word together and win a prize.
- **`/games-room quiz`** — Timed quiz with a coin prize: five questions, four answers.
- **`/games-room race`** — Animal race: whoever arrives first takes the pot.
- **`/games-room roulette`** — Multiplayer roulette: the same stake for everyone, a single spin.

## Help

- **`/Channel statistics`** — “Apps” menu (right click)
- **`/Member statistics`** — “Apps” menu (right click)
- **`/Moderation card`** — “Apps” menu (right click)
- **`/Open ticket`** — “Apps” menu (right click)
- **`/Redraw giveaway`** — “Apps” menu (right click)
- **`/Report message`** — “Apps” menu (right click)
- **`/Request safe copy`** — “Apps” menu (right click)
- **`/Save quote`** — “Apps” menu (right click)
- **`/Times in my time zone`** — “Apps” menu (right click)
- **`/help`** — Type what you want to do: I will show you the right commands.

## Images

- **`/images animal`** — Shows random animal pictures (up to 5).
- **`/images blur`** — Blurs an image.
- **`/images effect`** — Avatar effect: rainbow, R.I.P., wanted, pinged, sepia, neon...
- **`/images fusion`** — Two Pokémon: the fused name and their official images side by side.
- **`/images gif action`** — An action GIF aimed at a user: hug, kiss, slap...
- **`/images gif preferences`** — Your GIF preferences: character gender, favourite characters, anime or not.
- **`/images gif privacy`** — Choose who can send you GIF actions.
- **`/images gif reaction`** — A reaction GIF: cry, dance, laugh...
- **`/images gif search`** — Search a GIF by words (off by default: needs a key set up by the bot owner).
- **`/images grayscale`** — Turns an image to grayscale.
- **`/images invert`** — Inverts an image's colors.
- **`/images meme`** — Makes a meme with top/bottom text.
- **`/images photo`** — A nice photo to look at: food or good mood.
- **`/images pixelate`** — Pixelates an image.
- **`/images post`** — An image from a Lemmy community (off by default: an admin turns it on).
- **`/images search-image`** — Searches a SFW image on Pixabay.
- **`/images xkcd`** — An xkcd comic: the latest or the number you pick.

## Levels

- **`/level calculate`** — How many messages or voice minutes are missing to reach a level.
- **`/level collection buy`** — Buys a badge or background with your coins.
- **`/level collection equip`** — Puts a badge or background on your profile (no item removes it).
- **`/level collection shop`** — Shows badges and backgrounds on sale and the ones you own.
- **`/level leaderboard`** — Shows the server leaderboard.
- **`/level movements`** — The latest movements of your coins (kept for 30 days).
- **`/level profile`** — Shows a member's profile; with "presentazione" you change yours.
- **`/level progress`** — Missions, streaks, achievements and the 90-day pass, in a menu.
- **`/level rank`** — Shows the rank card: level, XP, position and coins.
- **`/level recent-levels`** — The last 25 level-ups in the server.
- **`/level rep give`** — Give reputation points to a member.
- **`/level rep leaderboard`** — Reputation leaderboard of the server.
- **`/level rep log`** — Who gave or took reputation (yours; staff can see others').
- **`/level rep remove`** — Take reputation points from a member (only who has the role chosen by the server).
- **`/level rep show`** — Reputation and rank of a member (no name: yours).
- **`/level rewards`** — Shows level reward roles and active XP multipliers.
- **`/level rows`** — Choose which rows to show in your summary and in which order.
- **`/level social block`** — Block a user: no requests, gifts, payments or challenges from them.
- **`/level social divorce`** — End your marriage.
- **`/level social friend`** — Ask a member to be your friend (no tax on payments between friends).
- **`/level social friends`** — Your friends, and remove one.
- **`/level social keep`** — Keep your marriage alive (valid 14 days).
- **`/level social marry`** — Propose marriage (200 coins each to the chest); it must be kept alive.
- **`/level social reset-data`** — Delete your game data on this server (coins, pets, fish...).
- **`/level social unblock`** — Unblock a user (no name: list the blocked).

## Mod: bans

- **`/mod-ban appeals channel`** — Picks the staff channel for appeals (empty to turn them off).
- **`/mod-ban appeals list`** — Shows the server's latest appeals.
- **`/mod-ban appeals timeout`** — Turns appeals on or off for timeouts too.
- **`/mod-ban ban`** — Permanently bans a member.
- **`/mod-ban bulk ban`** — Bans several users at once, even outside the server (IDs or mentions).
- **`/mod-ban bulk invite`** — Ban or kick everyone who joined with a certain invite (after a confirmation).
- **`/mod-ban bulk joined`** — Bans or kicks whoever joined in the last minutes (after a confirmation).
- **`/mod-ban bulk kick`** — Kicks several members at once (IDs or mentions).
- **`/mod-ban bulk unban`** — Unbans several users at once (IDs).
- **`/mod-ban kick`** — Kicks a member from the server.
- **`/mod-ban search`** — Searches the server's bans by name, ID or reason.
- **`/mod-ban softban`** — Bans and unbans a member right away, to delete their recent messages.
- **`/mod-ban tempban`** — Bans a member for a set time.
- **`/mod-ban unban`** — Removes a user's ban.

## Mod: channels

- **`/mod-channels clear`** — Deletes a number of messages, with optional filters.
- **`/mod-channels export-chat`** — Sends the last messages of a channel in a text file (only to you).
- **`/mod-channels expression`** — Add an emoji or a sticker to the server from a file or from an emoji.
- **`/mod-channels lock`** — Blocks the ability to write in a channel.
- **`/mod-channels lockdown channels`** — Locks only some channels (picked from a menu) or the saved group.
- **`/mod-channels lockdown enable`** — Lock all channels, invites and joins of the server.
- **`/mod-channels lockdown remove`** — Reopen the server as it was before the lockdown.
- **`/mod-channels lockdown status`** — Shows whether a lockdown is on, since when and when it ends.
- **`/mod-channels reactions`** — Removes reactions from the latest messages of a channel, without deleting them.
- **`/mod-channels slowmode`** — Sets slowmode on a channel or category. With no values: lists channels with slowmode.
- **`/mod-channels thread`** — Create, archive or delete a thread.
- **`/mod-channels unlock`** — Unblocks the ability to write in a channel.
- **`/mod-channels voice deafen`** — Deafens or undeafens a member in voice.
- **`/mod-channels voice disconnect`** — Disconnects a member from voice.
- **`/mod-channels voice move`** — Moves a member to another voice channel.
- **`/mod-channels voice move-all`** — Moves everyone in a voice channel to another one.
- **`/mod-channels voice mute`** — Mutes or unmutes a member's microphone in voice.
- **`/mod-channels voice where`** — Shows which voice channel a member is in, and asks for an alert when they join.

## Mod: cases and notes

- **`/mod-cases alerts leaderboard`** — Members with the most active warnings.
- **`/mod-cases alerts list`** — All active warns in the server, in pages.
- **`/mod-cases alerts remove`** — Removes a single warning (by case number).
- **`/mod-cases alerts reset`** — Removes all of a member's active warnings (needs "Manage Server").
- **`/mod-cases alerts reset-all`** — Removes the active warns of the whole server (needs Manage Server).
- **`/mod-cases case active`** — Sanctions still running: tempbans, timeouts, mutes, timed locks.
- **`/mod-cases case chat`** — Sends the log of the channel's last messages saved with a case.
- **`/mod-cases case delete`** — Deletes a case (needs "Manage Server").
- **`/mod-cases case duration`** — Changes the duration of a tempban, timeout or mute still in progress.
- **`/mod-cases case export`** — Sends a member's cases and notes in a text file.
- **`/mod-cases case hide`** — Hides a case (it stops counting in rankings and alerts) or restores it.
- **`/mod-cases case history`** — Shows a member's case history.
- **`/mod-cases case proof`** — Attaches a proof (image, PDF or TXT) to a case; without a file it shows the ones already attached.
- **`/mod-cases case reason`** — Changes the reason of an already logged case.
- **`/mod-cases case record`** — Logs a case without taking the action (sanction given outside the bot).
- **`/mod-cases case staff-leaderboard`** — Moderator leaderboard by number of actions, or one moderator's cases.
- **`/mod-cases case view`** — Shows the details of a single case.
- **`/mod-cases invite`** — Shows what is behind an invite: server, channel, who created it.
- **`/mod-cases lookup`** — A user's card: dates, cases, notes and risk (even outside the server).
- **`/mod-cases members`** — Searches the server's members with filters (and can export a CSV).
- **`/mod-cases names`** — Shows the names and nicknames a member has had.
- **`/mod-cases note add`** — Adds a note on a user.
- **`/mod-cases note clear`** — Deletes all of a member's notes (needs "Manage Server").
- **`/mod-cases note edit`** — Changes a note's text.
- **`/mod-cases note list`** — Lists the notes on a user.
- **`/mod-cases note remove`** — Removes a note (the number is in the notes list).
- **`/mod-cases reasons add`** — Adds a saved reason, to pick in the "reason" field (needs "Manage Server").
- **`/mod-cases reasons edit`** — Changes text, severity or sanction of a saved reason (needs "Manage Server").
- **`/mod-cases reasons list`** — Shows the server's saved reasons.
- **`/mod-cases reasons remove`** — Removes a saved reason (needs "Manage Server").
- **`/mod-cases risk`** — A member's risk score, with the reasons. Only an aid to decide.
- **`/mod-cases workload`** — Staff workload and proposed shifts. Admins only, never public.

## Mod: sanctions

- **`/mod-sanctions apply`** — Applies the sanction of a saved reason, which you can change before confirming.
- **`/mod-sanctions bulk timeout`** — Times out several members at once (max 28 days).
- **`/mod-sanctions bulk warn`** — Warns several members at once.
- **`/mod-sanctions mute`** — Mutes a member with a dedicated role (alternative to timeout).
- **`/mod-sanctions nick`** — Changes or resets a member's nickname.
- **`/mod-sanctions options actions`** — Gives a role the permission for one moderation action only (or removes it).
- **`/mod-sanctions options alerts`** — Writes the sanction notice in a channel instead of a private message.
- **`/mod-sanctions options appearance`** — Picks the colour and icon of a case type in the moderation log.
- **`/mod-sanctions options dm`** — Choose whether the user gets a DM for a type of action.
- **`/mod-sanctions options memory`** — Turns on the name history and the nickname and voice mute given back to returning members.
- **`/mod-sanctions options mute-role`** — Pick or create the mute role and put the block back on every channel.
- **`/mod-sanctions options set`** — Ban message cleanup, timeout, external cases, alerts. Empty: shows the options.
- **`/mod-sanctions quarantine`** — Removes a member's roles and gives the quarantine role (can be timed).
- **`/mod-sanctions release`** — Ends a member's quarantine and gives their old roles back.
- **`/mod-sanctions shadowban channels`** — Picks or creates the two dedicated shadowban channels.
- **`/mod-sanctions shadowban give`** — Removes every channel from a member except two dedicated ones (can be timed).
- **`/mod-sanctions shadowban remove`** — Ends a shadowban and gives the old roles back.
- **`/mod-sanctions timeout`** — Times out a member (max 28 days).
- **`/mod-sanctions unmute`** — Removes the mute role from a member.
- **`/mod-sanctions untimeout`** — Removes a member's timeout.
- **`/mod-sanctions warn`** — Gives a member a warning.

## Coins

- **`/coins account bank`** — Your bank: view, deposit or withdraw (thefts only hit cash).
- **`/coins account deposit`** — Lock bank coins for 7 days and get 10% more (ECO-005).
- **`/coins account earnings`** — How to earn coins on this server.
- **`/coins account job`** — Your current job and how far the promotion is.
- **`/coins account lottery`** — Buy tickets for today's lottery or see the latest draws.
- **`/coins account prestige`** — Start over for a permanent bonus (+5% to work and reward per level).
- **`/coins account refund`** — Collect part of your game losses, if the server refunds them.
- **`/coins account resign`** — Quit the job and restart as an intern.
- **`/coins account upgrade`** — Upgrade your job or periodic reward: more levels, more coins.
- **`/coins account vote`** — Claim the reward for voting for the bot, or choose automatic claiming.
- **`/coins balance`** — Shows your coins.
- **`/coins cashbox`** — Shows the server treasury balance.
- **`/coins collect`** — Collect the salary of your roles (and pay the taxes).
- **`/coins cooldowns`** — When you can use daily and work again.
- **`/coins daily`** — Claims the daily reward.
- **`/coins gift`** — Gift an item from your inventory to another member.
- **`/coins inventory`** — The items you bought.
- **`/coins item`** — The card of a shop item.
- **`/coins leave`** — Leave coins in this channel: the first to arrive takes them.
- **`/coins market accept`** — Accept a member's offer on your listing (without a member: see the offers).
- **`/coins market buy`** — Buy a listing at the stated price.
- **`/coins market donate`** — Donate coins or an item to the server's prize fund.
- **`/coins market fund`** — The items donated to the server's prize fund.
- **`/coins market list`** — The market listings (also only one member's).
- **`/coins market offer`** — Make a lower offer: the coins are held in custody until the seller answers.
- **`/coins market sell`** — Put one of your items up for sale to other members.
- **`/coins market withdraw`** — Withdraw one of your listings (or offers): item and coins go back.
- **`/coins monthly`** — Claim the monthly reward.
- **`/coins pay`** — Transfers coins to another user.
- **`/coins risk adventure`** — A safer risky outing: pays less, works more often.
- **`/coins risk beg`** — Beg: a small amount, sometimes nothing.
- **`/coins risk chest-box`** — Open a surprise chest for 100 coins.
- **`/coins risk dig`** — Dig for coins (sometimes a treasure).
- **`/coins risk earn`** — Use a server-made earning command (without a name: the list).
- **`/coins risk heist`** — A risky heist: big pay if it works, a fine if it fails.
- **`/coins risk meme`** — Post a meme: the type you pick changes risk and prize.
- **`/coins risk pet`** — Pet the bot: it leaves you a few coins.
- **`/coins risk scratch`** — Scratch card: a 20-coin ticket, pick a square.
- **`/coins risk search`** — Search for coins in a place of your choice.
- **`/coins risk target`** — A target appears in a few seconds: click in time.
- **`/coins risk theft`** — Try to steal cash from a member (only if the server allows it).
- **`/coins sell`** — Resell an item for half its price.
- **`/coins shop buy`** — Buys a shop item.
- **`/coins shop create`** — Craft an item from other items with a recipe.
- **`/coins shop list`** — Shows the items available in the shop.
- **`/coins shop recipes`** — The server's recipes: what you craft with what.
- **`/coins use`** — Use an item from your inventory.
- **`/coins weekly`** — Claim the weekly reward.
- **`/coins work`** — Work to earn some coins.

## Clan

- **`/coins-clan boost guild`** — Buys a x2 boost for 24h for ALL members, from the treasury.
- **`/coins-clan boost individual`** — Buys a personal x2 boost for 24h on your guild voice tick.
- **`/coins-clan buy-channel`** — Unlocks a new extra channel for your guild.
- **`/coins-clan create`** — Creates a new guild/clan.
- **`/coins-clan disband`** — Disbands your guild.
- **`/coins-clan expel`** — Expels a member from your guild.
- **`/coins-clan info`** — Shows a guild's information.
- **`/coins-clan invite`** — Invites a member to your guild.
- **`/coins-clan leaderboard`** — Guild leaderboard by XP (monthly or total).
- **`/coins-clan leave`** — Leaves the guild you belong to.
- **`/coins-clan members`** — Shows a guild's members.
- **`/coins-clan promote`** — Changes the role of a member of your guild.
- **`/coins-clan treasury donate`** — Donates personal coins to your guild's treasury.
- **`/coins-clan treasury transfer`** — Moves coins from the treasury to another guild of YOURS (even on another server).

## Music

- **`/music disconnect`** — Disconnects the music bot from the voice channel.
- **`/music genre`** — Pick a playlist by genre from the menu.
- **`/music history`** — Shows the latest tracks already played.
- **`/music join`** — Makes the music bot join your channel without playing.
- **`/music loop queue`** — Turns repeat of the whole queue on or off.
- **`/music loop track`** — Turns repeat of the current track on or off.
- **`/music nonstop off`** — Turns off the continuous loop.
- **`/music nonstop on`** — Turns on the continuous loop on the current queue.
- **`/music nowplaying`** — Shows the playing track with a progress bar.
- **`/music pause`** — Pauses playback.
- **`/music play`** — Plays a song or playlist.
- **`/music previous`** — Goes back to the previous track.
- **`/music queue clean-up`** — Removes from the queue the tracks of people who left the voice channel.
- **`/music queue clear`** — Clears the queue without touching the track that is playing.
- **`/music queue last`** — Removes the last track you added.
- **`/music queue mine`** — Removes all your tracks from the queue.
- **`/music queue move`** — Moves a queue track to another position.
- **`/music queue now`** — Plays a queue track right now, skipping the current one.
- **`/music queue previews`** — Queues the owner's preview tracks.
- **`/music queue remove`** — Removes a track from the queue.
- **`/music queue restore`** — Puts the saved tracks of your voice channel back in the queue (after a restart).
- **`/music queue search`** — Searches the queue for a track by title.
- **`/music queue show`** — Shows the playback queue.
- **`/music queue skip`** — Removes a range of positions and/or one user's tracks from the queue.
- **`/music queue skip-to`** — Jumps straight to track number N of the queue.
- **`/music queue top`** — Moves a queue track to the top, right after the current one.
- **`/music radio`** — Searches a radio from all over the world and queues it.
- **`/music resume`** — Resumes paused playback.
- **`/music shuffle`** — Shuffles the order of the queued tracks.
- **`/music skip`** — Skips the track that is playing.
- **`/music sound`** — Plays a sound effect in your voice channel.
- **`/music sound-others`** — Pick a sound from other servers' soundboards, preview it and play it in voice.
- **`/music stop`** — Stops playback and clears the queue.
- **`/music stop-sound`** — Stops the sound that just started in your voice channel.
- **`/music track karaoke`** — Shows the lines of the track as it plays, in time.
- **`/music track restart`** — Restarts the current track from the beginning.
- **`/music track search`** — Searches for a track and lets you pick from 10 results.
- **`/music track seek-to`** — Jumps to a point in the track: 1:30, +0:30 forward, -0:15 back.
- **`/music track text`** — Shows the lyrics of the current track.
- **`/music volume down`** — Lowers the volume.
- **`/music volume set`** — Sets the volume to a specific value (0-200).
- **`/music volume up`** — Raises the volume.

## Playlists

- **`/music-playlist add`** — Adds a track (or a link) to one of your playlists.
- **`/music-playlist collaborate`** — Who can edit one of your playlists.
- **`/music-playlist create`** — Creates an empty playlist.
- **`/music-playlist delete`** — Deletes one of your saved playlists.
- **`/music-playlist export`** — Downloads one of your playlists as a file.
- **`/music-playlist import`** — Saves a playlist from an exported file.
- **`/music-playlist list`** — Your saved playlists, or the tracks of one.
- **`/music-playlist load`** — Queues one of your saved playlists.
- **`/music-playlist receive`** — Saves a copy of a playlist shared with a code.
- **`/music-playlist refresh`** — Reloads the link a playlist was saved from.
- **`/music-playlist remove`** — Removes a track from one of your playlists.
- **`/music-playlist rename`** — Renames one of your playlists.
- **`/music-playlist save`** — Saves your channel's queue (or a link) as a playlist.
- **`/music-playlist server-delete`** — Deletes a server playlist.
- **`/music-playlist server-list`** — The server's playlists.
- **`/music-playlist server-load`** — Queues a server playlist.
- **`/music-playlist server-save`** — Saves the queue as a server playlist.
- **`/music-playlist share`** — Creates a code to share one of your playlists.

## Owner

- **`/owner ai maintenance`** — AI in maintenance everywhere.
- **`/owner ai network-boss`** — Publish or close the network boss.
- **`/owner ai template`** — Model, tier, types; cap.
- **`/owner blacklist server-add`** — Blocks a server (bot leaves).
- **`/owner blacklist server-list`** — Blocked servers.
- **`/owner blacklist server-remove`** — Removes a server.
- **`/owner blacklist user-add`** — Blocks a user from the bot.
- **`/owner blacklist user-list`** — Blocked users.
- **`/owner blacklist user-remove`** — Removes a user.
- **`/owner cog load`** — Loads an extension.
- **`/owner cog reload`** — Reloads or updates an extension.
- **`/owner cog unload`** — Unloads an extension.
- **`/owner desktop license`** — A person's Desktop license.
- **`/owner hate-words`** — Library of hate words.
- **`/owner net`** — Blocks bad-reporting servers.
- **`/owner nsfw correct`** — Correct the declared date of birth (proof in the reason, logged).
- **`/owner nsfw status`** — A person's age declaration status.
- **`/owner nsfw unblock`** — Unblock a person in the NSFW bot (reason required, logged).
- **`/owner premium grant`** — Gives premium to a server or makes a code.
- **`/owner premium list`** — Premium status of modules.
- **`/owner premium panel`** — Premium modules panel.
- **`/owner premium plan`** — Limits, prices, discounts, levels.
- **`/owner premium revoke`** — Revokes a module's subscription.
- **`/owner premium status-all`** — Premium of all servers.
- **`/owner premium subscriptions`** — A server's active subscriptions.
- **`/owner premium toggle`** — Makes a module premium, or not.
- **`/owner premium whitelist-add`** — Adds a server to the whitelist.
- **`/owner premium whitelist-list`** — Lists the premium whitelist.
- **`/owner premium whitelist-remove`** — Removes a server from the whitelist.
- **`/owner privacy approve`** — Runs a deletion and notifies.
- **`/owner privacy decline`** — Rejects a request.
- **`/owner privacy requests`** — Pending deletion requests.
- **`/owner system account-signals`** — IP and device fingerprint of a person.
- **`/owner system announce`** — Announcement to all servers.
- **`/owner system case-code`** — Whose case code this is (data deletion).
- **`/owner system eval`** — Runs Python code.
- **`/owner system global-replies`** — Global replies (up to 20).
- **`/owner system leave-guild`** — The bot leaves a server.
- **`/owner system memory-status`** — Process RAM use.
- **`/owner system network-ban`** — Global ban on the iYokai network (with confirmation).
- **`/owner system requests-channel`** — Sets the requests channel.
- **`/owner system rescue-key`** — Owner rescue key.
- **`/owner system shell`** — Runs a shell command.
- **`/owner system stats`** — Global bot statistics.
- **`/owner system vpn-history`** — Server and IP history (VPN).
- **`/owner trap-images`** — Library of trap images.

## Owner: radio

- **`/owner-radio add-local`** — Adds an unreleased file to the radio playlist.
- **`/owner-radio add-track`** — Adds a track to the radio playlist.
- **`/owner-radio ban-word`** — Words banned in track titles across the whole bot.
- **`/owner-radio country`** — Country for music searches (default: none).
- **`/owner-radio folder`** — Owner track folder: list, reread, previews.
- **`/owner-radio genre`** — Genre playlists for the /music genre menu.
- **`/owner-radio list-tracks`** — Shows the radio playlist.
- **`/owner-radio log`** — Local Lavalink log tail (no keys).
- **`/owner-radio nodes`** — Shows each music bot's Lavalink nodes (no passwords).
- **`/owner-radio reconnect`** — Reconnects the downed Lavalink nodes.
- **`/owner-radio remove-track`** — Removes a track from the radio playlist.
- **`/owner-radio source`** — Turns a music source on or off while the bot runs.
- **`/owner-radio sources`** — Shows the state of the music sources (on, keys yes/no, paused).
- **`/owner-radio start`** — Joins the shared radio at the point where it is now.
- **`/owner-radio status`** — How many music players are playing now.
- **`/owner-radio stop`** — Leaves the radio on this server.

## Tickets

- **`/ticket add`** — Adds a user or role to this ticket.
- **`/ticket ask-close`** — Ask the user whether the ticket can be closed.
- **`/ticket assistant`** — AI assistant answer (for staff: draft and triage).
- **`/ticket canned`** — Writes a ready-made answer (approved article) in the ticket.
- **`/ticket claim`** — Takes charge of this ticket.
- **`/ticket close`** — Closes this ticket.
- **`/ticket dm-close`** — Closes this ModMail conversation.
- **`/ticket forceclose`** — Closes this ticket immediately, with no wait.
- **`/ticket keep-open`** — Excludes this ticket from automatic closing (or puts it back).
- **`/ticket notes`** — Private staff thread to discuss the ticket.
- **`/ticket on-call`** — Join or leave the staff notified on every new ticket.
- **`/ticket open`** — Open a ticket (staff also for a user or from a message).
- **`/ticket pass`** — Hands the ticket over to a colleague.
- **`/ticket priority`** — Sets this ticket's priority.
- **`/ticket release`** — Gives up taking charge of this ticket.
- **`/ticket remove`** — Removes a user or role from this ticket.
- **`/ticket rename`** — Renames this ticket.
- **`/ticket reopen`** — Reopens this closed ticket (if the panel keeps the channel).
- **`/ticket reply`** — Replies to the user of this ModMail conversation.
- **`/ticket reset-cooldown`** — Remove a user's cooldown between tickets.
- **`/ticket transcript`** — Get the transcript without closing the ticket.

## Torneo

- **`/tournament confirm`** — Confirm the result your opponent declared.
- **`/tournament consent`** — Read what iYokai AC collects and decide whether to accept.
- **`/tournament data`** — See what iYokai AC holds about you: consents, verdicts, reports.
- **`/tournament delete`** — Delete your iYokai AC verdicts and reports.
- **`/tournament dispute`** — Dispute a result: the moderators decide.
- **`/tournament join`** — Sign up for an open tournament.
- **`/tournament leaderboard`** — The standings of a tournament.
- **`/tournament list`** — The open tournaments of this server.
- **`/tournament result`** — Declare the result of your match with a screenshot.
- **`/tournament revoke`** — Revoke your consent to iYokai AC for a tournament.
- **`/tournament withdraw`** — Withdraw from a tournament.

## Utility

- **`/utility form`** — Fills in a form or application of this server.
- **`/utility identity color`** — Pick the colour of your name from the server palette.
- **`/utility identity my-role`** — Change the name and colour of your personal role (if staff granted it).
- **`/utility info`** — Bot information: version, invite and support.
- **`/utility language`** — Shows or changes your personal language (Italian or English).
- **`/utility lookup channel`** — Channel card.
- **`/utility lookup emoji`** — Emoji card: ID, date, animated, image.
- **`/utility lookup invite`** — Invite card: server, channel, members, expiry.
- **`/utility lookup members`** — Members with a role, or everyone in a file.
- **`/utility lookup permissions`** — Permissions of a member or the bot in a channel.
- **`/utility lookup role`** — Role card: members, color, date, permissions.
- **`/utility lookup roles`** — All roles with ID, members and color.
- **`/utility lookup seniority`** — Oldest or newest accounts, first or last to join.
- **`/utility lookup server`** — Server card: owner, date, numbers, boosts.
- **`/utility lookup user`** — Member card: ID, dates and roles.
- **`/utility my-sanctions`** — The sanctions you received in this server (only you see them).
- **`/utility news`** — The latest news about the bot.
- **`/utility ping`** — Checks whether iYokai Main is online and its latency.
- **`/utility privacy delete`** — Request the deletion of your personal data.
- **`/utility privacy export`** — Get a copy of the data the bot keeps about you.
- **`/utility privacy statistics`** — Show your name in the statistics leaderboards, or stay anonymous.
- **`/utility reminder cancel`** — Cancel a reminder, or all of yours.
- **`/utility reminder list`** — Shows your pending reminders.
- **`/utility reminder set`** — Sets a reminder.
- **`/utility report`** — Reports a user to the server staff.
- **`/utility request-command`** — Suggests a new command for the bot.
- **`/utility role`** — Take or leave the server's self-assignable roles.
- **`/utility serverstats`** — Shows the server statistics, with a growth chart.
- **`/utility snipe edit`** — Shows the last edited message in this channel.
- **`/utility snipe message`** — Shows the last deleted message in this channel.
- **`/utility snipe reaction`** — Shows the last removed reaction in this channel.
- **`/utility suggest`** — Suggest an idea for this server.
- **`/utility tools avatar`** — A member's avatar in large size, of the server or global.
- **`/utility tools characters`** — Unicode name, code and category of the characters in a text.
- **`/utility tools stopwatch`** — A stopwatch with Lap and Stop buttons.
- **`/utility verify`** — Verify yourself in this server (same as the panel button).

## Your server

- **`/utility-server birthday remove`** — Deletes your birthday.
- **`/utility-server birthday set`** — Saves your birthday (day and month only).
- **`/utility-server birthday show`** — Shows the birthday you saved.
- **`/utility-server birthday upcoming`** — The next birthdays in the server.
- **`/utility-server events cancel`** — Cancel an event: sign-ups can no longer change.
- **`/utility-server events create`** — Create an event with sign-ups, seats and a reminder.
- **`/utility-server events edit`** — Change the title, date, seats or description of an event.
- **`/utility-server events list`** — Upcoming events, or the attendees of one event.
- **`/utility-server invites codes`** — Your invite codes, 10 per page.
- **`/utility-server invites history`** — Who invited a member and the last people they brought in.
- **`/utility-server invites leaderboard`** — The 10 members who invited the most people.
- **`/utility-server invites link`** — Your personal invite link, served through the bot's website.
- **`/utility-server invites user`** — How many people a member invited.
- **`/utility-server polls buttons`** — Create a button poll (up to 20 options).
- **`/utility-server polls create`** — Creates a poll (up to 10 options).
- **`/utility-server polls edit`** — Edit the question, options or length of an open button poll.
- **`/utility-server polls manage`** — List, summarize or close button polls.
- **`/utility-server stars case`** — A random message from the board.
- **`/utility-server stars leaderboard`** — Who received the most stars on the board.
- **`/utility-server tag create`** — Create a tag of your own (needs the role the server picked).
- **`/utility-server tag delete`** — Delete a tag you created.
- **`/utility-server tag edit`** — Change the text of a tag you created.
- **`/utility-server tag proof`** — Test a tag script: saves nothing and does not write the real data.
- **`/utility-server tag take`** — Take a tag whose author left the server.
- **`/utility-server tag use`** — Uses a custom command of this server.

## Web search

- **`/utility-web dictionary`** — The meaning of a word, from Wiktionary.
- **`/utility-web emergency`** — Emergency numbers of a country.
- **`/utility-web game`** — A Steam game: price, date and genres.
- **`/utility-web lookup`** — The card of a Pokémon, anime, card or player.
- **`/utility-web movie`** — Information on a movie or a TV series.
- **`/utility-web price`** — The price of a cryptocurrency.
- **`/utility-web rotations`** — Splatoon 3 rotations and the World of Warcraft weekly reset.
- **`/utility-web search`** — Search anything: a quick answer, the web or videos.
- **`/utility-web shorten`** — Shorten a link (if the server turned the command on).
- **`/utility-web weather`** — Weather of a city: now and the next days.
- **`/utility-web wiki`** — The summary of a Wikipedia entry.

## Voice

- **`/voice bitrate`** — Sets the channel's audio quality (kbps).
- **`/voice claim`** — Takes the channel if the owner is gone.
- **`/voice deny`** — Forbids a user from joining the channel.
- **`/voice go`** — Move to a voice channel you can join.
- **`/voice hide`** — Hides or shows the channel to people who are not in it.
- **`/voice invite`** — Sends a user an invite to your channel.
- **`/voice kick`** — Kicks a user from your channel.
- **`/voice limit`** — Sets the channel's user limit.
- **`/voice lock`** — Locks the channel (no new joins).
- **`/voice permit`** — Lets a user join even if the channel is locked.
- **`/voice rename`** — Renames your voice channel.
- **`/voice status`** — Writes what you are doing in the channel (empty: removes it).
- **`/voice transfer`** — Transfers the channel's ownership.
- **`/voice unlock`** — Unlocks the channel.

# Channels

Which channels the bot uses, which command chooses them and what permissions they need. None is required: without a channel, that feature stays still or answers where you called it.

In every chosen channel the bot must be able to **view, write and embed links**. For the staff channels remove "View Channel" from `@everyone`.

## Staff channels (private)

| Channel | Command | What arrives there |
|---|---|---|
| Logs | `/admin-log crea-canali`, `/admin-log crea-forum` or `/admin-log canale` | joins, deleted messages, voice, settings, sanctions |
| A single event apart | `/admin-log rotta` | for example only bans |
| Reports | `/admin-bot-config canale-report` | `/utility report` and the "{menu:Segnala messaggio}" menu |
| Security alerts | `/admin-sicurezza-antiraid alert-channel` | raids and attacks (anti-raid and anti-nuke) |
| Anti-nuke alerts apart | `/admin-sicurezza-antinuke canale-allarmi` | a forum too |
| AutoMod actions | `/admin-automod log-channel` | what was deleted and why |
| Verification attempts | `/admin-sicurezza-verifica setup`, option `{o:admin-sicurezza-verifica setup:log_channel}` | successful and failed |
| Ban appeals | `/mod-ban appelli canale` | with the Accept and Reject buttons |
| Ticket archive | `/admin-ticket archivio` | the copy of every closed ticket |
| Tournament staff | `/admin-torneo staff` | anticheat alerts |

## Channels for everyone

| Channel | Command | Note |
|---|---|---|
| Welcome and goodbye | `/admin-benvenuto messaggio`, `/admin-benvenuto addio` | |
| Verification | `/admin-sicurezza-verifica panel` in the chosen channel | it must be the only one unverified people can see |
| Roles | `/admin-ruoli-menu canale` creates it already read-only | |
| Opening tickets | `/admin-ticket-pannelli pubblica` in the chosen channel | better read-only |
| Suggestions | `/admin-bot-config canale-suggerimenti` | |
| Board | `/admin-moduli starboard imposta` | the messages with enough stars |
| Birthdays | `/admin-moduli compleanni canale` | |
| Level ups | `/admin-livelli annuncio` | |
| Music requests | `/admin-musica canale-richieste` | write the title and it starts |
| Counting | `/admin-giochi conteggio canale` | |
| Live stream alerts | chosen in each alert, see [Alerts](Avvisi.md) | |
| Bot commands | `/admin-bot-config risposte`, option `{o:admin-bot-config risposte:canale_bot}` | |

## Voice channels

| Channel | Command | Note |
|---|---|---|
| Room generator | `/admin-vocali crea` | whoever enters gets a room of their own |
| Counters | `/admin-moduli contatori crea` | locked channels whose name shows a number |
| Music only here | `/admin-musica impostazioni`, option `{o:admin-musica impostazioni:canale_vocale}` | |

## Special channels

| Channel | Command | Careful |
|---|---|---|
| Trap | `/admin-sicurezza spamtrap` | whoever writes there gets banned: write it clearly in the channel |
| Shadowban | `/mod-sanzioni shadowban canali` | the only two channels a shadowbanned person sees |
| Images only | `/admin-automod-filtri canale-media` | |
| Cleaned now and then | `/admin-automod pulizia` | |

## Categories

| Category | Command |
|---|---|
| Tickets | `/admin-ticket setup` or each panel's category |
| ModMail | `/admin-ticket modmail attiva` |
| Temporary rooms | `/admin-vocali setup` |

Discord allows 50 channels per category at most. For tickets you can add spare categories with `/admin-ticket-opzioni canale`.

## If a channel is deleted

The bot notices, tells the server owner once and after 7 days removes the channel from the configuration. `/admin-bot-config pulisci` shows what is about to be removed.

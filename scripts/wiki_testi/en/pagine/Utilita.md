# Utilities

All the commands: [Utility commands](Comandi-Utility.md).

## For everyone

| You want | Command |
|---|---|
| to find a command | `/help`, writing what you want to do |
| a reminder | `/utility reminder set` |
| to suggest an idea to the staff | `/utility suggest` |
| to report someone | `/utility report` |
| the card of a member, a role, the server | `/utility scheda utente`, `/utility scheda ruolo`, `/utility scheda server` |
| to register your birthday | `/utility-server compleanno imposta` |
| who invited you and who you invited | `/utility-server inviti utente` |
| weather, Wikipedia, films, games | `/utility-web meteo`, `/utility-web wiki`, `/utility-web film`, `/utility-web gioco` |
| your language | `/utility lingua` |
| your data | `/utility privacy esporta`: see [Privacy](Privacy.md) |

## For the staff

### Polls

- `/utility-server sondaggi crea`: Discord's poll, up to 10 answers.
- `/utility-server sondaggi bottoni`: up to 20, also anonymous or with required roles.

### Events with sign-ups

`/utility-server eventi crea`: title, date, places, reminders. People who sign up when the places are gone go on the waiting list.

### Suggestions

1. `/admin-bot-config canale-suggerimenti` chooses the channel.
2. Every `/utility suggest` becomes a message with votes, and the staff decides with buttons.

### Giveaways

`/admin-giveaway guidato` asks for everything one step at a time. `/admin-giveaway avvia` does it all in one command: requirements, excluded roles, extra entries, a role for the winner. To draw again use the "{menu:Riestrai giveaway}" right-click menu: see [Right-click menus](Menu-tasto-destro.md).

### Star board

`/admin-moduli starboard imposta`: messages with at least 3 ⭐ are copied to the chosen channel.

### Counters

`/admin-moduli contatori crea`: a voice channel whose name shows a number (members, online, boosts, tickets, YouTube subscribers…). Discord allows 2 name changes every 10 minutes, so the number updates at a calm pace.

### Birthdays

`/admin-moduli compleanni canale` for the wishes, `/admin-moduli compleanni ruolo` for the 24-hour role. Only day and month are saved, never the year.

### Applications

1. `/admin-moduli candidature crea`: title, channel for the answers, questions, role for whoever is accepted.
2. Members fill it in with `/utility modulo`.
3. The staff accepts or rejects with buttons.

### Invites

**{m:invites}** module: `/admin-inviti impostazioni` says who joins and with which link. `/admin-inviti etichetta` gives a role to whoever joins with a certain code.

### Statistics

`/utility serverstats` for the numbers, `/admin-moduli statistiche ruolo-aggiungi` to give a role to active people. Only daily totals are counted, never the texts.

## What it doesn't do

- `/utility snipe messaggio` only shows messages deleted a short while ago, if the module is on.
- A private reminder doesn't reach people with their private messages closed: use `{o:utility reminder set:nel_canale}`.

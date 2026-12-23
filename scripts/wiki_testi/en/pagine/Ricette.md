# Recipes: ready-made servers

Copy the commands in order. First of all do steps 1, 2 and 3 of [Getting started](Primi-passi.md): bot invited, role high up, guided setup. Every recipe can be mixed with the others.

## The minimum for every server

| Step | Command | What it is for |
|---|---|---|
| 1 | `/admin-log crea-canali` | knowing what happens |
| 2 | `/admin-sicurezza-antinuke enable` | stopping anyone destroying the server |
| 3 | `/admin-sicurezza-antiraid enable` | stopping waves of accounts |
| 4 | `/admin-automod-filtri phishing` | deleting scam links |
| 5 | `/founder backup automatico` | a copy every so many hours |
| 6 | `/admin-sicurezza score` | the score, and what is missing |

## A small server of friends

1. Modules: **{m:fun}**, **{m:leveling}**, **{m:music}**, **{m:voice_temp}**.
2. `/admin-vocali crea`: rooms that create themselves.
3. `/admin-moduli compleanni canale`: birthday wishes.
4. `/admin-moduli starboard imposta`: the best messages in one channel.
5. `/admin-giochi conteggio canale`: counting all together.

No verification and few filters: you already know each other.

## A gaming community

1. `/admin-sicurezza-verifica setup`, then `/admin-sicurezza-verifica panel`: whoever joins proves they are a person.
2. `/admin-ruoli-menu guidata`: everyone chooses their games and platform.
3. `/admin-vocali crea` and `/admin-vocali piattaforme`: a room per team, with PC, Console or Mobile on display.
4. `/admin-livelli premi aggiungi`: roles for the most active.
5. `/admin-ticket-pannelli modello`, then `/admin-ticket-pannelli pubblica`: requests for help don't get lost.
6. `/utility-server eventi crea`: game nights, with places and a waiting list.

## A streamer

1. `/admin-alert piattaforme twitch` (or `/admin-alert piattaforme kick`, `/admin-alert piattaforme youtube-live`): the alert when you are live.
2. `/admin-alert piattaforme opzioni`: the role to notify and the "Watch" button.
3. `/admin-ruoli-menu modello`: a menu for people who want notifications. This way you don't bother everybody with `@everyone`.
4. `/admin-alert youtube`: new videos too.
5. `/admin-inviti crea` with a label for each social network: find out where people come from.
6. `/admin-giveaway guidato`: the prizes.

## A server that runs tournaments

1. `/admin-torneo crea`, `/admin-torneo documento` and `/admin-torneo staff`.
2. `/admin-torneo apri`: players use `/torneo iscriviti`.
3. `/admin-torneo match genera`: the matches create themselves.
4. `/admin-torneo classifica`: always up to date.
5. `/admin-ticket-pannelli crea`: a panel only for disputes.

Everything else is in [Tournaments and anticheat](Tornei-e-anticheat.md).

## A support server

1. `/admin-ticket-pannelli modello`: it starts with questions, reasons and answers already there.
2. `/admin-ticket archivio`: a copy of every closed ticket.
3. `/admin-messaggi-tag crea`: ready answers to the usual questions.
4. `/admin-messaggi fissi imposta`: the instructions always stay at the bottom of the channel.
5. Optional: `/admin-ai conoscenza aggiungi` and `/admin-ai staff prima-risposta`.

## When the server has grown

- `/admin-bot politica diagnosi`: understanding why someone can't use a command.
- `/admin-automod calore`: points that fade over time, instead of punishing the first mistake.
- `/admin-backup main`: a second, spare server, see [Backups](Backup.md).
- `/admin-bot-config export`: a copy of all the settings.

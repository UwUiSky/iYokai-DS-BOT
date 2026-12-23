# Tournaments and anticheat

All the commands: [Tournament commands](Comandi-Tornei.md).

## Running a tournament

1. `/admin-torneo crea`: name, game, rules, whether the anticheat is needed. It stays a draft.
2. `/admin-torneo piattaforme`: what people can play on.
3. `/admin-torneo documento`: rules and privacy notice.
4. `/admin-torneo staff`: the alerts channel for the moderators.
5. `/admin-torneo apri`: now people sign up with `/torneo iscriviti`.
6. `/admin-torneo match genera`: groups or knockout, from the participants. Or `/admin-torneo match crea` by hand.
7. `/admin-torneo match inizia` and `/admin-torneo match fine` for each match.
8. `/admin-torneo classifica`: the live leaderboard in the channel.

## For players

| You want to | Command |
|---|---|
| sign up or withdraw | `/torneo iscriviti`, `/torneo ritirati` |
| read what the anticheat collects and decide | `/torneo consenso` |
| change your mind | `/torneo revoca` |
| declare a result | `/torneo risultato`, with the screenshot |
| confirm it or dispute it | `/torneo conferma`, `/torneo contesta` |
| see and delete your data | `/torneo dati`, `/torneo cancella` |

If the two players don't agree the staff decides, with `/admin-torneo match decidi` and a written reason.

## iYokai AC, the anticheat

> **Coming soon.** You will be able to turn it on when its driver has Microsoft's signature. Until then the program doesn't install it.

- It only works on Windows, inside [iYokai Desktop](App-e-Desktop.md).
- It is **declared**: first you read the exact list of what it looks at, then you accept. Without consent it collects nothing.
- It is on **only during the matches** of the tournament, and you can see it.
- It looks at open programs, modules loaded by the game, overlays, signs of faked hardware.
- It doesn't read your files, passwords, chats or other programs' memory.
- The match video stays on **your** PC. You only upload it if a moderator asks.
- A signal isn't a conviction: a person looks at the doubtful cases.

**Bans.** Whoever is found cheating is out of all the bot's tournaments with the anticheat. An admin can let them play in **their own** server with `/admin-torneo whitelist-ac`; in the others the ban stays.

People playing on console or phone don't have the anticheat: the rules written with `/admin-torneo regola` apply.

## What it doesn't do

- It doesn't block a game and doesn't close programs.
- It doesn't guarantee that nobody cheats: it makes it harder and leaves evidence.
- It doesn't ban from the Discord server: the staff decides.

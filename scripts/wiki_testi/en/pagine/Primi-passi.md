# Getting started

This page takes a server from nothing to configured. It takes about ten minutes. Everything you do with commands can also be done from the [web panel](Pannello-web.md).

## 1. Add the bot

1. Open the invite link (you get it from `/utility info`, or from the bot owner).
2. Choose the server and leave the **Administrator** permission on. Moderation, security and backups touch almost the whole server: with fewer permissions some features stop, and they tell you.
3. Optional: add **iYokai Mod**, a second bot that writes the logs and keeps protecting the server. It only asks for the permissions it uses.

## 2. Put the bot's role high up

Server settings → Roles → drag the **iYokai** role above all the roles the bot must give, remove or punish.

Discord doesn't let any bot touch a role, or a member, that is above its own. It is the most common cause of "the bot can't give the role".

## 3. Run the guided setup

Write `/admin-bot setup guidato`. It asks you, one step at a time:

1. the bot's **admin**, **mod** and **ban** roles (who can use the staff commands, see [Roles and permissions](Ruoli-e-permessi.md));
2. the prefix for written commands, if you want one besides `!`;
3. which modules to turn on, category by category.

At the end you see the summary: nothing is saved until you confirm. The same command lets you change your choices later.

To turn a single module on or off, `/admin-bot setup attiva` is enough.

## 4. Choose the channels you need

Almost every module wants to know **where to write**. The first three to set:

| What | Command |
|---|---|
| Server logs | `/admin-log crea-canali` creates a private category by itself, with one channel per type |
| Member reports | `/admin-bot-config canale-report` |
| Welcome | `/admin-benvenuto messaggio` |

The complete list is in [Channels](Canali.md).

## 5. Protect the server

In this order, most important first:

1. `/admin-sicurezza-antinuke enable`: stops anyone deleting channels and roles in bulk.
2. `/admin-sicurezza-antiraid enable`: stops waves of fake accounts.
3. `/admin-sicurezza-verifica setup`: whoever joins must prove they are a person.
4. `/founder backup automatico`: a copy of the structure every so many hours.
5. `/admin-sicurezza score`: gives the server's security a score and says what is missing.

Step-by-step explanations in [Security and verification](Sicurezza.md) and [Backups](Backup.md).

## 6. Turn on the rest

[Tickets](Ticket.md), [Levels](Livelli-ed-economia.md), [Music](Musica.md), [Temporary voice channels](Vocali-temporanei.md), [Roles](Ruoli.md), [Alerts](Avvisi.md): every guide has a "How to set it up" section.

## Changing your mind

| You want to | Command |
|---|---|
| see who changed what | `/admin-bot-config history` |
| go back to the previous value | `/admin-bot-config rollback` |
| save the configuration to a file | `/admin-bot-config export` |
| copy it to another server | `/admin-bot-config import` |
| start from zero | `/admin-bot-config reset` |

`reset` clears the configuration. If you ask to delete **the data too** (levels, coins, cases…), the deletion happens after 30 days, and until then you can cancel it with the same command.

## What the bot doesn't do by itself

- It doesn't turn on modules you haven't chosen.
- It doesn't choose the staff roles: you do.
- It doesn't give roles with powerful permissions (administrator, manage server, ban…) from menus or as rewards, not even if you ask: it would be an open door.

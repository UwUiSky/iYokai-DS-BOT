# Server backups

A copy of roles, channels, permissions and settings, to put back if something goes wrong.

All the commands: [Backup commands](Comandi-Backup.md).

## Making a copy

- **By hand:** `/admin-backup salva` with a name. You can add bans, members with their roles and the latest messages (up to 100 per channel).
- **By itself:** `/founder backup automatico`, every how many hours (from 3 to 168) and how many copies to keep (from 1 to 8). It belongs to the server owner.

`/admin-backup lista` shows the copies and what they contain. Up to 10 copies made by hand are kept; deleted ones stay in the bin for 7 days (`{o:admin-backup elimina:recupera}` in `/admin-backup elimina`).

When the [anti-nuke](Sicurezza.md) finds an attack, the copies from before are protected for 14 days: the new ones, made after the damage, don't delete them.

## Putting a copy back

1. `/admin-backup carica` and choose the copy.
2. Choose the parts: roles, channels, permissions, settings, bans, messages.
3. Read the summary and confirm.
4. `/admin-backup stato` shows how far it has got, `/admin-backup annulla` stops it.

**The bot must be an administrator**, with its role at the top. In a large server it can take hours: Discord limits the speed.

## A spare server

So you aren't left stranded if the server is deleted:

1. In the real server: `/admin-backup main`, then `/admin-backup crea`. You get a code.
2. Create an empty server, invite the bot and write `/admin-backup collega` with the code.
3. From then on the structure and the new messages are copied.
4. If the first server is lost: `/admin-backup promuovi` in the spare one.

## Bringing people back

A bot can't drag anyone in. People who **verified on the web page and gave permission** can be added back with `/admin-backup ripristino utenti`; for the others there is the invite. You choose how with `/admin-backup ripristino modo`.

## More

| You want | Command |
|---|---|
| to copy a channel or a role | `/admin-backup copia canale`, `/admin-backup copia ruolo` |
| to save and load a chat | `/admin-backup chat salva`, `/admin-backup chat carica` |
| a ready-made template | `/admin-backup modello`, `/admin-backup raccolta` |
| a file | `/admin-backup esporta`, `/admin-backup importa` |
| the same bans in two of your servers | `/founder backup sincronia` |
| to decide who can use backups | `/founder backup permessi` |

## The bot owner's copy

Every night the bot owner keeps an **encrypted** copy of every server's data and structure. It is there in case everything is lost. Only they can restore it: if you need it, write to support.

## What it doesn't do

- It doesn't put the same messages back: it writes them again with the author's name and avatar, but they are new messages.
- It doesn't recover boosts, reactions, old invites or expired files.
- It doesn't put back roles above the bot's.

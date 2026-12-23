# Roles and permissions

## The levels

Every staff command asks for a level. You have a level in **two ways**: with a Discord permission, or with the bot role chosen by the admin. One of the two is enough.

| Level | Discord permission that is enough | Or the bot role | What it opens |
|---|---|---|---|
| **Mod** | Timeout Members | mod role | `/mod-sanzioni`, `/mod-casi`, `/mod-canali` |
| **Ban** | Ban Members | ban role | `/mod-ban` |
| **Admin** | Manage Server | admin role | almost all the `/admin-…` ones and the logs |
| **Security** | Administrator | admin role | anti-raid, anti-nuke, verification, panic |
| **Server owner** | — | — | `/founder`: no permission or role replaces it |
| **Bot owner** | — | — | `/owner` and `/owner-radio`, only in their server |

Each command's card gives the level under "Who".

## Choosing the staff roles

`/admin-bot-config staff` shows the roles and changes them (`{o:admin-bot-config staff:admin}`, `{o:admin-bot-config staff:mod}`, `{o:admin-bot-config staff:ban}`). You can also do it with `/admin-bot setup guidato` or from the panel.

Rules the bot enforces:

- only someone who is already an Administrator on Discord can choose the bot's **admin** role, because it also opens security;
- only someone who can time out can choose the **mod** role, and only someone who can ban can choose the **ban** role: nobody can give others a power they don't have.

`/admin-bot-config permessi` tells you a member's level and where it comes from.

## A single permission, for a single action

Do you want a role that can only give warnings, and nothing else? `/mod-sanzioni opzioni azioni` gives a role permission for **one** moderation action, without making it mod.

## Who can't be punished

- The server owner and people with a role equal to or above that of whoever gives the command.
- People with a role equal to or above the bot's: Discord prevents it.
- Immune roles, chosen by the owner with `/founder moderazione immuni`.

## Deciding where and by whom commands can be used

| You want to | Command |
|---|---|
| turn off a command in the whole server | `/admin-bot politica comando` |
| have the bot answer only in certain channels, or never in others | `/admin-bot politica canali` |
| have it ignore a role or a person | `/admin-bot politica ignora` |
| require a role to use a command | `/admin-bot politica ruolo-richiesto` |
| see all the rules | `/admin-bot politica elenco` |
| understand why a command doesn't work | `/admin-bot politica diagnosi` |

`/admin-bot` can't be turned off: there is always a way back. You can write 250 rules in all.

There is Discord's way too: Server settings → Integrations → iYokai, where you choose who sees each command. The two add up: both Discord and the bot must say yes.

## The permissions the bot needs

The invite asks for **Administrator**. If you don't want to give it, these are the permissions by feature:

| Feature | Bot permissions |
|---|---|
| Answering and writing | View Channel, Send Messages, Embed Links, Attach Files, Read Message History |
| Moderation | Kick, Ban, Timeout, Manage Messages, Manage Nicknames |
| Roles, quarantine, verification | Manage Roles, with the bot's role above the others |
| Tickets, temporary voice, counters, channel lockdown | Manage Channels |
| Anti-nuke and logs with the author | View Audit Log |
| Logs and copies of messages | Manage Webhooks |
| Invites | Manage Server |
| Music | Connect and Speak, for the **music bots** |
| Voice: moving and silencing | Move, Mute and Deafen Members |

## The roles the bot gives people

This applies to role menus, level rewards, the shop, verification, birthdays and automatic roles. The bot refuses a role if:

- it is `@everyone` or belongs to an integration;
- it is above the bot's role, or above the role of whoever is choosing it;
- it has a powerful permission: Administrator, Manage Server, Roles, Channels or Webhooks, Ban, Kick, Timeout, Mention Everyone.

`/admin-ruoli diagnosi` explains why the bot can't give a certain role.

## Roles created by the bot

| Role | When it is created | What it is for |
|---|---|---|
| Quarantined | when you turn on the anti-raid or a quarantine is needed | blocks writing, threads, reactions and voice in every channel |
| Muted | at the first `/mod-sanzioni mute`, or chosen with `/mod-sanzioni opzioni muto` | silences beyond the timeout's 28 days too |

Don't give these roles permissions and don't move them above the bot's.

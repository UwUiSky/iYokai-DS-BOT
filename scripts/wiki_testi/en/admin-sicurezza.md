Security in general: how protected the server is, the punishment ladder, panic, the spammer trap and the ban networks between servers. The two main defenses have their own group: [anti-raid](Gruppo-admin-sicurezza-antiraid.md) and [anti-nuke](Gruppo-admin-sicurezza-antinuke.md).

## General check

### score
A score from 0 to 100 with advice on what to fix, most important first. The place to start.

### heatmap
Which roles have dangerous permissions and how many people have them. You often find a forgotten role with "Administrator".

### alt elenco
The alt accounts found by web page verification. It is only a list: the bot doesn't punish anyone for this.

## Punishment ladder (escalation)
A warning at the first violation, then a timeout, then a ban: you decide the steps. It works for AutoMod and, if you want, for warnings given by hand.

### escalation enable
Turns the ladder on. `warn_manuali` also counts `/mod-sanzioni warn`; `moltiplicatore` makes the timeout longer at each relapse past the last step; `azzera_dopo_scatto` starts from zero after each sanction.

### escalation set-step
Defines a step: "at the third violation, a one-hour timeout". With `finestra_giorni` only recent ones count.

### escalation remove-step
Removes one of your steps.

### escalation status
All the steps, the multiplier and after how many days it resets.

### escalation set-reset-days
After how many days without violations the count starts over.

### escalation reset
Resets one person's count. The cases stay.

### escalation disable
Turns the ladder off: violations no longer raise the punishment.

## Panic
The red button: it closes the whole server when something goes wrong.

### panico attiva
Locks the channels and alerts the chosen roles. If you have set up reserved commands, only the owner and trusted people can moderate.

### panico togli
Reopens everything as it was. With reserved commands, only the owner or a trusted person of the anti-nuke can do it.

### panico stato
Whether it is on, who started it and when, with the current choices.

### panico configura
Prepare it **beforehand**: who to alert, which categories to leave open (for example the staff one), after how long it ends, and whether it should start by itself after an attack.

## Spammer trap

### spamtrap
Creates a channel no person has a reason to use: whoever writes there is almost always a bot. You choose the punishment, from deleting the message to a ban, or let the staff decide with buttons. Remember to exempt the staff roles.

## Global bans from the trap
A network you can join: whoever falls into one server's trap is banned in the others too.

### globalban enable
Joins the network. Choose whether to **send** your bans, **receive** the others', or both.

### globalban status
Whether you are in, what you send and receive, and the latest bans that arrived.

### globalban controlla
In how many servers of the network a person was caught. It only gives the number, never which ones.

### globalban disable
Leaves the network.

## Protection network
Different from the previous one: it is about **serious bans decided by people** and stolen accounts.

### rete impostazioni
Whether to receive alerts from other servers, in which channel, whether to show your server's name, and how many hours of timeout to give a stolen account.

### rete ban
Join or leave the ban network. With **proposal only** you decide with a button; with **automatic** the ban applies itself. `annulla` removes one that came from the network.

### rete timeout-togli
When a person has recovered their account, removes the timeout the network gave them.

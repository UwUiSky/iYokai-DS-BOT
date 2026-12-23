How much people earn, what they win, where it is announced. The fine details of **how** they earn are in [`/admin-livelli-guadagno`](Gruppo-admin-livelli-guadagno.md).

## Basic rules

### mostra
All the current rules on one screen.

### xp
XP per message and per voice minute, coins, wait between two messages that count, maximum level, taxes on payments, name and image of the coin. It only changes what you write.

### moltiplicatore
In a channel, or for a role, people earn more (or less). `1` removes the rule.

### escludi
A channel, a category or a role gives no XP. Repeating it puts it back.

### progressi
Turns on missions, streaks, achievements and the pass, and sets the whole server's mission.

## Announcements and look

### annuncio
Where to say that someone leveled up: in the channel, privately, in a chosen channel or nowhere. You can write the text and announce only every so many levels. With `prova` you see it first.

### card
Background and color of the cards for those who haven't chosen any, and whether to allow personal images.

## Rewards

### premi aggiungi
A role for whoever reaches a level, up to 3 per level. You can also ask for a voice level.

### premi elenco
All the rewards, with their numbers.

### premi modo
**Stack**: people keep all the roles. **Replace**: only the highest one stays.

### premi togli
Removes a reward, by number.

### classifica-ruoli
A role for whoever is at the top: first, top 3 or top 10. It updates every hour; whoever drops loses it.

### negozio
Whether to ask "are you sure?" before every purchase.

## Correcting

### membro
Adds, removes or sets a person's XP and level. Reward roles update.

### diagnosi
"Why aren't they getting XP?" It tells you whether the channel is excluded, they are still waiting, or the module is off.

## Resetting and importing

### azzera server
Resets everyone's XP. It makes a copy first and asks you to write the server's name.

### azzera ripristina
Restores a copy made in the last 30 days. Whoever earned more in the meantime keeps it.

### azzera auto
Resets people who leave or get banned, and can reserve manual changes to the owner: against staff abuse.

### azzera importa
Brings XP over from another bot, with a JSON or CSV file. It never takes XP away from anyone.

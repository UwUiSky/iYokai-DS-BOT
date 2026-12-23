Community features: the board of the best messages, birthdays, counters, applications, statistics, quotes and poll weights.

## Board (starboard)
Messages that get enough stars are posted again in a channel: the "best of" the server.

### starboard imposta
Choose the channel, how many stars are needed and, if you want, another emoji. You can decide whether the author's own star counts, whether to include adult channels, and whether only the bot can write on the board. With `canale_auto` every message of a channel goes there without votes.

### starboard soglia
Changes only the number of stars.

### starboard esclusi
Channels nothing is ever taken from, for example the staff ones.

### starboard stato
The current settings, all on one screen.

### starboard disattiva
Turns it off. Messages already posted stay.

## Birthdays

### compleanni canale
Where to post the wishes and with what text. One message a day for everybody; `{users}` becomes the list of people celebrating. Without a channel it turns off.

### compleanni ruolo
A role given to the birthday person for 24 hours. Without a role the feature is removed.

### compleanni membro
Registers a birthday on someone's behalf. Only day and month, never the year. The person can change or delete it themselves.

### compleanni stato
Channel, role, text and how many birthdays are registered.

## Counters
Channels whose name shows a number, for example "Members: 1,240". They update every 10 minutes: that is the pace Discord allows.

### contatori categoria
The quickest way: creates a category with the most used counters, basic or complete.

### contatori crea
A counter of your choice: members, online, people with a role, clock, countdown, channel subscribers, players on a game server, a goal to reach. `{n}` is where the number goes in the name.

### contatori modifica
Changes a counter's name, goal or parameter, using the number from the list.

### contatori elenco
All the counters, with their numbers.

### contatori elimina
Stops updating one. The channel stays: delete it by hand.

### contatori azzera
Stops updating all of them, after you confirm. The channels stay.

## Applications and forms
A window with your questions: to join the staff, ask for a role, sign up for something. Members open it with `/utility modulo`.

### candidature crea
Up to 5 questions separated by `|`; a `+` in front means a long answer. The answers arrive in the chosen channel, with buttons to accept or reject; people who are accepted can get a role.

### candidature elenco
This server's forms.

### candidature elimina
Deletes a form **and all the answers received**.

## Statistics
Messages, voice minutes and members, kept for 90 days. You see them with `/utility-server`. Bots and webhooks don't count, and the text of messages is not saved.

### statistiche impostazioni
Which channels, roles and people to count or exclude, and who can see the numbers. Repeating the same choice removes it. With `online:True` it saves every hour how many people are online.

### statistiche elenco
Active rules and exclusions.

### statistiche ruolo-aggiungi
Gives a role to active people and takes it back from those who stop. You can ask for a second condition. The check runs every 30 minutes.

### statistiche ruolo-elimina
Removes a rule, using the number from the list.

### statistiche diagnosi
If the numbers don't add up: it tells you whether the module is on, what is excluded, which channels the bot can't read and how many messages it counted today.

### statistiche esporta
A ZIP file with statistics, counters and rules.

## More

### citazioni azione
Downloads the saved quotes, loads them back from a file, or deletes them all (after you confirm).

### sondaggi pesi
A role's vote is worth more in polls. Up to 25 roles, weight from 1 to 100.

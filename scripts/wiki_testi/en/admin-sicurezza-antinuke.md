Stops anyone destroying the server **from the inside**: an admin gone rogue, a stolen account, a malicious bot. It counts everyone's dangerous actions and, past the threshold, takes their power away. The bot's role must be **at the top**, otherwise it can't stop those above it.

## Turning on and checking

### enable
Turns the defense on or off and prepares the quarantine role.

### status
Thresholds, punishment, guards and alert channel.

### canale-allarmi
Where the alerts arrive: a channel or a forum that the other admins can't easily delete.

## Thresholds and punishment

### limits
For each type of action, how many are allowed in a few seconds and in an hour. The hourly threshold catches people who destroy things **slowly** so nobody notices.

### punish-action
What happens to whoever goes over the threshold. `ripiego` applies if the first choice isn't enough, for example because they have a role above the bot's.

### recovery
Recreates by itself the channels and roles deleted during the attack. The messages inside don't come back: for those you need backups.

### guardie
Protections that act **at the first move**, without counting: dangerous permissions added to a role, powerful roles given to someone, the server link changed, bots added by people who aren't trusted.

## Trusted people and bots
The owner is always trusted. Everyone else, admins included, is watched.

### trusted-add
Exempts a person, a bot or a webhook. It is better to exempt only from what is needed, with `azione` or with a single category of channels.

### trusted-list
Who is exempt and with what limits. Worth rereading now and then.

### trusted-remove
Takes the trust away.

## After an attack

### casi
The attacks that were stopped: who, what they did, what the bot did. With `numero` you get the details.

### rilascia
If it was a mistake: removes that person's quarantine and puts the roles back. If they have several cases, release them one by one. Roles deleted in the meantime can't come back.

Whoever joins must prove they are a person before seeing the server. You prepare it once: a "verified" role, a channel visible to everyone, `setup` and then `panel`.

## Preparing the verification

### setup
Chooses the method (button, reaction or web page), the role to give, the minimum account age and the captcha. The web page is the only one that recognizes alt accounts and VPNs.

### panel
Posts the message with the button **in the channel where you use the command**. Title, text, color and button label are yours.

### opzioni
The details: an "unverified" role given on joining, up to 3 more roles after verification, the look of the captcha, the web page text, who to alert about alt accounts.

### tempi
When to send a reminder, how much time there is, what to do with people who don't make it. It can ask **only suspicious accounts** to verify, or suspend verification for a few hours. It applies to people who join from now on.

## Helping a person

### manuale
You verify a member yourself, with no checks. For people who can't get through the captcha.

### invia
Sends them the private message with the instructions again. If their messages are closed it tells you.

### tentativi
All of a person's attempts, with the outcome. With `csv:True` a file; without a user, the one for the whole server (once an hour).

## Who always passes and who never does
They also work with the ID of someone who hasn't joined yet.

### whitelist-add
This person skips the checks.

### whitelist-remove
Goes back to the normal checks.

### blacklist-add
This person can never verify, so they never see the server.

### blacklist-remove
Lets them verify again.

## Numbers

### statistiche
Joins, leaves, wrong captchas, successful verifications, people kicked because time ran out. If many fail, the captcha is too hard.

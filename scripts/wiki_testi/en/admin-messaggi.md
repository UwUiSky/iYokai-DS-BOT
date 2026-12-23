Everything the bot writes on your behalf: messages, colored boxes (embeds), scheduled messages and messages that always stay at the bottom of the channel.

## Writing now

### scrivi
Opens a window: you write the text and the bot sends it in the channel. With `rispondi_a` it replies to a specific message.

## Embeds
An embed is a box with a title, color, images and fields. You create it once, save it with a name and reuse it: in the welcome and in alerts too.

### embed crea
Creates it and shows the preview. Nothing is published yet.

### embed modifica
Changes a part or adds a field. If you had already published it, **the message in the channel updates too**. A dash `-` removes that part.

### embed bottoni
Adds buttons: they open a link, or show a tag only to whoever presses them.

### embed pubblica
Sends it to the channel, also together with others (up to 10 in all).

### embed elenco
The saved ones.

### embed colore
The color used when you don't write one.

### embed json
Brings an embed in or out as a file: useful to copy it from another bot or from a site that designs them.

### embed elimina
Deletes the saved one; the message already published stays.

## Scheduled messages

### programmati crea
A message in a while, once or repeating. `salta_se_ultimo` keeps the bot from talking to itself in a quiet channel.

### programmati elenco
Those waiting, with their numbers.

### programmati salta
Skips only the next time of a repeating message.

### programmati annulla
Stops it for good.

## Sticky messages
A message that **always comes back to the bottom** of the channel: handy for rules and instructions that must not get lost. There is one per channel.

### fissi imposta
Your own text, or a ready-made one.

### fissi elenco
The active ones.

### fissi togli
Removes a channel's one.

## Automations

### auto
Four helpers to turn on whenever you want: showing the content of links to server messages, fixing links of sites Discord doesn't show well, publishing announcement channels by itself, allowing link shortening.

### promemoria
The reminders members have set here, to remove the ones that are out of place.

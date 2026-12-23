# Artificial intelligence

The AI is **off** in every server until an admin turns it on and accepts the terms.

All the commands: [AI commands](Comandi-AI.md).

## How to set it up

1. `/admin-ai attiva`: read what is sent outside and confirm.
2. `/admin-ai privacy`: "full" or "no messages". With the second one the text of messages doesn't go to services that could use it to train their models.
3. `/admin-ai limiti`: how many requests per person and per day.
4. `/admin-ai lore`: the server's tone and setting.
5. `/admin-ai canale`: turn it off in the channels where you don't want it.
6. `/admin-ai interruttore`: only turn on the features you need.
7. `/admin-ai stato`: usage and active services.

Starting limits: 20 requests a day and 300 in 30 days per person, 5 images a week.

## What it can do

| For members | Command |
|---|---|
| write, explain, translate, summarize | `/ai scrivi`, `/ai spiega`, `/ai traduci`, `/ai riassumi` |
| create an image | `/ai immagina`, `/ai ingrandisci` |
| talk with a character | `/ai personaggio`, `/ai crea-personaggio` |
| say a sentence aloud | `/ai parla` |

| For the staff | Command |
|---|---|
| the server summary | `/admin-ai riepilogo imposta` |
| flag suspicious messages (the staff decides) | `/admin-ai moderazione` |
| translate a whole channel | `/admin-ai traduzione` |
| search the logs with a question | `/admin-ai staff cerca-log` |
| suggest an AutoMod rule or the channels of a new server | `/admin-ai staff regola`, `/admin-ai costruisci` |
| teach your server's answers | `/admin-ai conoscenza aggiungi` |

| Events | Command |
|---|---|
| World Boss, all together | `/admin-ai boss imposta` |
| Group dungeon | `/admin-ai dungeon avvia` |
| Mysteries with a hidden code | `/admin-ai mistero crea` |

## The rules that never change

- The AI **never punishes** by itself: it flags, and a person decides.
- iYokai **doesn't train models** with your data.
- Anyone can turn the AI off for themselves with `/ai preferenza`.
- Adult images and fake nudes of real people are blocked, always.

## Using your own key

`/admin-bot premium chiave` connects an API key of yours: the limits become yours and the server moves to the VIP level. You write the key in a private window; it is encrypted and can't be read again.

## What it doesn't do

- It can be wrong: don't use it for health, money or law.
- It doesn't see channels the bot can't see.
- If all the free services have used up the day's quota, it asks you to try again later.

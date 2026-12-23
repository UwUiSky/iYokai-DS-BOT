# Games and fun

All the commands: [Game commands](Comandi-Giochi.md).

## How to set it up

1. Turn on the **{m:fun}** module and, for bets, **{m:leveling}** (`/admin-bot setup attiva`).
2. Recommended: a channel only for games. `/admin-bot-config risposte` with `{o:admin-bot-config risposte:canale_bot}` makes the replies given elsewhere private.
3. `/admin-economia limiti`: minimum and maximum bet, wait between one game and the next.

**The bot must be able to:** write, embed links, attach files, use external emojis.

## What there is

| Family | Examples |
|---|---|
| Alone against the house | `/giochi gioca`, `/giochi roulette`, `/giochi sfide blackjack`, `/giochi minato` |
| Against a member | `/giochi sfide tris`, `/giochi sfide forza4`, `/giochi sfide duello`, `/giochi sfide battaglia` |
| In a group, with a shared pot | `/giochi-sala corsa`, `/giochi-sala bingo`, `/giochi-sala bomba` |
| Words and memory | `/giochi quiz avvia`, `/giochi battitura`, `/giochi acronimi`, `/giochi carte avvia` |
| Collections | `/giochi-mondo auto catalogo`, `/giochi-animali compra`, `/giochi-animali pesca lancia` |
| Long ones | `/giochi-mondo fattoria`, `/giochi-mondo avventura`, `/giochi-mondo borsa prezzi` |
| For the whole server | the pixel canvas (`/giochi tela vedi`) and counting |
| Light ones | `/fun ship`, `/fun 8ball`, `/fun joke`, `/fun casuale` |
| Images | `/immagini meme`, `/immagini effetto`, `/immagini gif reazione` |

Bets are in the server's coins, never real money.

## Counting

People take turns counting 1, 2, 3… in the same channel.

1. `/admin-giochi conteggio canale` (up to 10 channels; also in binary, Roman numerals or letters).
2. `/admin-giochi conteggio regole`: what happens to whoever gets it wrong.
3. `/admin-giochi conteggio traguardo`: a role or a message at a certain number.

## The quiz

Ready-made questions are already there. For yours: `/admin-giochi quiz carica` with a CSV or JSON file. Points and time: `/admin-giochi quiz regole`.

## The telephone

`/fun telefono chiama` connects your channel with that of another random server. It is off: turn it on with `/admin-giochi telefono consenso` and `/admin-giochi telefono canale`. You can report and block people who bother you. Only server, time and duration are kept, never the messages.

## The canvas

Each member colors one pixel every 5 minutes. `/admin-giochi tela impostazioni` changes the wait and makes the canvas visible on the site.

## Off until you turn them on

- GIF search and images from communities: `/admin-giochi servizi`.
- The adult card pack: `/admin-giochi carte pacchetti`, only in age-restricted channels.

## Stopping abuse

`/admin-giochi sospensione` stops a person from playing and handles their request for a review. Now and then the bot asks an easy question to people who earn without a break, to find out whether they are a program.

## What it doesn't do

- It doesn't secretly make anyone win: the odds are the same for everyone.
- It doesn't give lost coins back, unless the admin turns the refund on (`/admin-economia-negozio stipendi lotteria`).
- `/fun scherzo` is fake: it doesn't ban or really touch anyone.

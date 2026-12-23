# Levels, coins and clans

People who take part level up and earn coins. Coins are spent in the shop, in games and in clans.

All the commands: [Level and economy commands](Comandi-Livelli-ed-economia.md). The coins are **pretend**: they can't be bought or sold for real money.

## How to set it up

1. Turn on **{m:leveling}** with `/admin-bot setup attiva`.
2. `/admin-livelli annuncio`: where to say that someone leveled up (or nowhere).
3. `/admin-livelli premi aggiungi`: a role for whoever reaches a level. With `/admin-livelli premi modo` people keep all of them or only the highest.
4. `/admin-livelli escludi`: the channels and roles that give no XP (for example `#spam`).
5. `/admin-economia shop-add`: put something up for sale.
6. `/admin-livelli mostra` and `/admin-economia stato`: check the rules.

**The bot must be able to:** manage roles, with its own above the reward ones. A role with powerful permissions is refused.

## How people earn, by default

| What | How much | Rules |
|---|---|---|
| A message | 15 XP | one a minute |
| A minute in voice | 5 XP and 2 coins | at least 2 people, not deafened, not in the AFK channel; 6 hours a day and 2 hours in a row in the same channel at most |
| `/monete daily` | 200 coins | every 24 hours |
| `/monete work` | from 20 to 80 coins | every hour |
| Surprise coins | from 10 to 50 | about once every 200 messages |

Everything can be changed: `/admin-livelli xp`, `/admin-livelli-guadagno messaggi`, `/admin-livelli-guadagno vocale`, `/admin-economia premi`, `/admin-economia drop`.

With the classic curve level 10 takes 1,000 XP, level 20 takes 3,000 and level 50 takes 15,000. The other curves are in `/admin-livelli-guadagno formula`: changing it recalculates everyone's level.

## For members

| You want | Command |
|---|---|
| your card | `/level rank` |
| the leaderboard | `/level leaderboard` |
| how much is missing for a level | `/level calcola` |
| missions, streaks, achievements, pass | `/level progressi` |
| your profile, badges and backgrounds | `/level profilo`, `/level collezione negozio` |
| your balance | `/monete balance` |
| to give coins to someone | `/monete pay` |
| the shop | `/monete shop list`, `/monete shop buy` |
| the bank, safe from thefts | `/monete conto banca` |
| to sell to other members | `/monete mercato vendi` |

The monthly leaderboard isn't reset: every month has its own, and the all-time one stays.

## Coins shrink

Every week 10% of everyone's coins goes to the **server treasury** (`/monete cassa`). It keeps balances from growing forever. The treasury pays for prizes (`/admin-economia assegna-winner`, `/admin-economia assegna-lobby`), raffles and even [Premium](Premium.md).

## The shop

An item can give a role (temporary too), send a text or a code, have limited stock and require a role to buy it. On top of that, with `/admin-economia-negozio`:

- **flash offers** and a **rotating showcase**;
- **recipes**: several items become another one;
- **salaries and taxes** by role;
- **ways to earn** invented by you;
- **events**: a channel where writing gives coins, a code to guess, a raffle.

## Reputation

Points members give each other. It is off: turn it on with `/admin-livelli-rep impostazioni`. Writing "thanks @user" can count too.

## Clans

`/monete-clan crea` founds a clan with a name and a tag of up to 5 characters.

- The clan is born **15,000 coins in debt**. Members have 24 hours to cover it with `/monete-clan tesoreria dona`, otherwise it dissolves.
- Up to 50 members, with 3 deputies and 5 moderators.
- In voice each member brings the clan 10 XP and 4 coins a minute, which drop if they stay in the same channel for hours.
- With voice hours and coins you unlock private channels: `/monete-clan compra-canale`.
- Every month an idle treasury loses 10%.

## Resetting and moving

| You want to | Command |
|---|---|
| correct a person | `/admin-livelli membro`, `/admin-economia monete` |
| reset everyone's XP | `/admin-livelli azzera server` (it makes a copy first) |
| go back | `/admin-livelli azzera ripristina`, within 30 days |
| bring XP over from another bot | `/admin-livelli azzera importa` |
| reset the coins | `/admin-economia azzera` |

`/admin-livelli diagnosi` explains why a person isn't getting XP in a channel.

## What it doesn't do

- It gives no XP for messages written before it was turned on.
- It gives no XP to people alone in voice or only with bots.
- It doesn't carry XP and coins from one server to another.
- Theft between members is off until the admin turns it on.

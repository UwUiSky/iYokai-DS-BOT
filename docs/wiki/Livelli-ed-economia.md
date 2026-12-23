🇬🇧 [Read this page in English](Levels-and-economy.md)

# Livelli, monete e clan

Chi partecipa sale di livello e guadagna monete. Le monete si spendono nel negozio, nei giochi e nei clan.

Tutti i comandi: [Comandi di livelli ed economia](Comandi-Livelli-ed-economia.md). Le monete sono **finte**: non si comprano e non si vendono con soldi veri.

## Come si configura

1. Accendi **Livelli & Economia** con `/admin-bot setup attiva`.
2. `/admin-livelli annuncio`: dove dire che qualcuno è salito di livello (o da nessuna parte).
3. `/admin-livelli premi aggiungi`: un ruolo a chi raggiunge un livello. Con `/admin-livelli premi modo` si tengono tutti o solo il più alto.
4. `/admin-livelli escludi`: i canali e i ruoli che non danno XP (per esempio `#spam`).
5. `/admin-economia shop-add`: metti qualcosa in vendita.
6. `/admin-livelli mostra` e `/admin-economia stato`: controlla le regole.

**Il bot deve poter:** gestire i ruoli, con il suo sopra quelli dei premi. Un ruolo con permessi forti viene rifiutato.

## Come si guadagna, di base

| Cosa | Quanto | Regole |
|---|---|---|
| Messaggio | 15 XP | uno al minuto |
| Un minuto in vocale | 5 XP e 2 monete | almeno 2 persone, non assordati, non nel canale AFK; al massimo 6 ore al giorno e 2 ore di fila nello stesso canale |
| `/monete daily` | 200 monete | ogni 24 ore |
| `/monete work` | da 20 a 80 monete | ogni ora |
| Monete a sorpresa | da 10 a 50 | una volta ogni 200 messaggi circa |

Tutto si cambia: `/admin-livelli xp`, `/admin-livelli-guadagno messaggi`, `/admin-livelli-guadagno vocale`, `/admin-economia premi`, `/admin-economia drop`.

Con la curva classica il livello 10 chiede 1.000 XP, il 20 ne chiede 3.000, il 50 ne chiede 15.000. Le altre curve sono in `/admin-livelli-guadagno formula`: cambiarla ricalcola i livelli di tutti.

## Per i membri

| Vuoi | Comando |
|---|---|
| la tua scheda | `/level rank` |
| la classifica | `/level leaderboard` |
| quanto manca a un livello | `/level calcola` |
| missioni, serie, traguardi, pass | `/level progressi` |
| il profilo, badge e sfondi | `/level profilo`, `/level collezione negozio` |
| il saldo | `/monete balance` |
| dare monete a qualcuno | `/monete pay` |
| il negozio | `/monete shop list`, `/monete shop buy` |
| la banca, al sicuro dai furti | `/monete conto banca` |
| vendere ad altri membri | `/monete mercato vendi` |

La classifica del mese non si azzera: ogni mese ha la sua, quella di sempre resta.

## Le monete calano

Ogni settimana il 10% delle monete di ognuno va nella **cassa del server** (`/monete cassa`). Serve a non far crescere i saldi all'infinito. Con la cassa si pagano premi (`/admin-economia assegna-winner`, `/admin-economia assegna-lobby`), riffe e perfino [Premium](Premium.md).

## Il negozio

Un oggetto può dare un ruolo (anche a tempo), mandare un testo o un codice, avere scorte limitate e chiedere un ruolo per comprarlo. In più, con `/admin-economia-negozio`:

- **offerte lampo** e **vetrina a rotazione**;
- **ricette**: più oggetti ne diventano un altro;
- **stipendi e tasse** per ruolo;
- **comandi di guadagno** inventati da te;
- **eventi**: un canale dove scrivere dà monete, un codice da indovinare, una riffa.

## Reputazione

Punti che i membri si danno tra loro. È spenta: si accende con `/admin-livelli-rep impostazioni`. Può valere anche scrivere «grazie @utente».

## Clan

`/monete-clan crea` fonda un clan con un nome e una sigla fino a 5 caratteri.

- Il clan nasce **in debito di 15.000 monete**. I membri hanno 24 ore per coprirlo con `/monete-clan tesoreria dona`, altrimenti si scioglie.
- Fino a 50 membri, con 3 vice e 5 moderatori.
- In vocale ogni membro porta al clan 10 XP e 4 monete al minuto, che calano se si resta nello stesso canale per ore.
- Con ore di vocale e monete si sbloccano canali privati: `/monete-clan compra-canale`.
- Ogni mese la tesoreria ferma perde il 10%.

## Azzerare e spostare

| Vuoi | Comando |
|---|---|
| correggere una persona | `/admin-livelli membro`, `/admin-economia monete` |
| azzerare gli XP di tutti | `/admin-livelli azzera server` (fa prima una copia) |
| tornare indietro | `/admin-livelli azzera ripristina`, entro 30 giorni |
| portare gli XP da un altro bot | `/admin-livelli azzera importa` |
| azzerare le monete | `/admin-economia azzera` |

`/admin-livelli diagnosi` spiega perché una persona non prende XP in un canale.

## Cosa non fa

- Non dà XP per i messaggi scritti prima dell'accensione.
- Non dà XP a chi sta da solo in vocale o con soli bot.
- Non porta XP e monete da un server all'altro.
- Il furto tra membri è spento finché l'admin non lo accende.

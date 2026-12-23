🇬🇧 [Read this page in English](Games.md)

# Giochi e divertimento

Tutti i comandi: [Comandi dei giochi](Comandi-Giochi.md).

## Come si configura

1. Accendi il modulo **Fun** e, per le puntate, **Livelli & Economia** (`/admin-bot setup attiva`).
2. Consigliato: un canale solo per i giochi. `/admin-bot-config risposte` con `canale_bot` rende private le risposte date altrove.
3. `/admin-economia limiti`: puntata minima e massima, attesa tra una partita e l'altra.

**Il bot deve poter:** scrivere, incorporare link, allegare file, usare emoji esterne.

## Cosa c'è

| Famiglia | Esempi |
|---|---|
| Da soli contro il banco | `/giochi gioca`, `/giochi roulette`, `/giochi sfide blackjack`, `/giochi minato` |
| Contro un membro | `/giochi sfide tris`, `/giochi sfide forza4`, `/giochi sfide duello`, `/giochi sfide battaglia` |
| In gruppo, con un piatto comune | `/giochi-sala corsa`, `/giochi-sala bingo`, `/giochi-sala bomba` |
| Di parole e di memoria | `/giochi quiz avvia`, `/giochi battitura`, `/giochi acronimi`, `/giochi carte avvia` |
| Collezioni | `/giochi-mondo auto catalogo`, `/giochi-animali compra`, `/giochi-animali pesca lancia` |
| Lunghi | `/giochi-mondo fattoria`, `/giochi-mondo avventura`, `/giochi-mondo borsa prezzi` |
| Di tutto il server | la tela di pixel (`/giochi tela vedi`) e il conteggio |
| Leggeri | `/fun ship`, `/fun 8ball`, `/fun joke`, `/fun casuale` |
| Immagini | `/immagini meme`, `/immagini effetto`, `/immagini gif reazione` |

Le puntate sono in monete del server, mai soldi veri.

## Il conteggio

Si conta a turno 1, 2, 3… nello stesso canale.

1. `/admin-giochi conteggio canale` (fino a 10 canali; anche in binario, numeri romani o lettere).
2. `/admin-giochi conteggio regole`: cosa succede a chi sbaglia.
3. `/admin-giochi conteggio traguardo`: un ruolo o un messaggio a un certo numero.

## Il quiz

Le domande pronte ci sono già. Per le tue: `/admin-giochi quiz carica` con un file CSV o JSON. Punti e tempo: `/admin-giochi quiz regole`.

## Il telefono

`/fun telefono chiama` collega il tuo canale con quello di un altro server a caso. È spento: si accende con `/admin-giochi telefono consenso` e `/admin-giochi telefono canale`. Si può segnalare e bloccare chi disturba. Si conservano solo server, ora e durata, mai i messaggi.

## La tela

Ogni membro colora un pixel ogni 5 minuti. `/admin-giochi tela impostazioni` cambia la pausa e rende la tela visibile sul sito.

## Spenti finché non li accendi

- La ricerca di GIF e le immagini dalle comunità: `/admin-giochi servizi`.
- Il pacchetto di carte per adulti: `/admin-giochi carte pacchetti`, solo nei canali con limite d'età.

## Fermare chi abusa

`/admin-giochi sospensione` ferma una persona dai giochi e ascolta la sua richiesta di revisione. Ogni tanto il bot fa una domanda facile a chi guadagna senza sosta, per capire se è un programma.

## Cosa non fa

- Non fa vincere nessuno di nascosto: le probabilità sono uguali per tutti.
- Non restituisce le monete perse, a meno che l'admin non accenda il rimborso (`/admin-economia-negozio stipendi lotteria`).
- `/fun scherzo` è finto: non banna e non tocca davvero nessuno.

<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-games-room.md)

# /giochi-sala

Giochi di gruppo con un **piatto**: tutti mettono la stessa puntata, chi vince prende tutto. Si gioca da 2 a 10 persone (fino a 6 per carte, lotta e combattimento). Uno apre la sala, gli altri entrano con il bottone, poi si comincia. Se non si gioca, le monete tornano a ognuno.

10 comandi · Categoria: [Giochi e divertimento](Comandi-Giochi.md) · Guida: [Giochi](Giochi.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Un solo vincitore](#un-solo-vincitore)**

- [`/giochi-sala bomba`](#giochi-sala-bomba): Taglia il filo giusto: chi fa esplodere la bomba esce, l'ultimo vince.
- [`/giochi-sala tamburo`](#giochi-sala-tamburo): Un tamburo con una sfera rossa: chi la trova esce, l'ultimo prende il piatto.
- [`/giochi-sala corsa`](#giochi-sala-corsa): Corsa di animali: chi arriva primo prende il piatto.
- [`/giochi-sala roulette`](#giochi-sala-roulette): Roulette a più giocatori: una puntata uguale per tutti, un solo giro.
- [`/giochi-sala bingo`](#giochi-sala-bingo): Bingo tra membri: completa una riga della cartella per vincere il piatto.
- [`/giochi-sala carte`](#giochi-sala-carte): Carte a turni: stesso colore o stesso numero, chi finisce le carte vince.

**[Combattimenti](#combattimenti)**

- [`/giochi-sala combattimento`](#giochi-sala-combattimento): Combattimento fino a 6 con regole tue: vite, giri e oggetti.
- [`/giochi-sala lotta`](#giochi-sala-lotta): Lotta fino a 6 con il tuo animale: l'ultimo in piedi prende il piatto.

**[Senza puntata, con premio](#senza-puntata-con-premio)**

- [`/giochi-sala quiz`](#giochi-sala-quiz): Quiz a tempo con premio in monete: cinque domande, quattro risposte.
- [`/giochi-sala impiccato`](#giochi-sala-impiccato): Impiccato di gruppo: indovinate la parola insieme e vincete un premio.

## Un solo vincitore

### /giochi-sala bomba

**Taglia il filo giusto: chi fa esplodere la bomba esce, l'ultimo vince.**

Un filo a testa: chi fa esplodere la bomba esce. Vince l'ultimo.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-sala bomba puntata:50`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `puntata` | sì | Monete da puntare, uguali per tutti (numero intero) | da 1 a 1000000 |

**Quando dice di no, o avvisa:**

- In questo canale c'è già una partita: una alla volta.
- La partita non parte: i giocatori non bastano. Nessuna moneta è stata tolta.

### /giochi-sala tamburo

**Un tamburo con una sfera rossa: chi la trova esce, l'ultimo prende il piatto.**

Il tamburo con una sola sfera rossa: chi la trova esce, l'ultimo prende il piatto.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-sala tamburo puntata:50`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `puntata` | sì | Monete da puntare, uguali per tutti (numero intero) | da 1 a 1000000 |

**Quando dice di no, o avvisa:**

- In questo canale c'è già una partita: una alla volta.
- La partita non parte: i giocatori non bastano. Nessuna moneta è stata tolta.

### /giochi-sala corsa

**Corsa di animali: chi arriva primo prende il piatto.**

Una corsa di animali, decisa dal caso.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-sala corsa puntata:50`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `puntata` | sì | Monete da puntare, uguali per tutti (numero intero) | da 1 a 1000000 |

**Quando dice di no, o avvisa:**

- In questo canale c'è già una partita: una alla volta.
- La partita non parte: i giocatori non bastano. Nessuna moneta è stata tolta.

### /giochi-sala roulette

**Roulette a più giocatori: una puntata uguale per tutti, un solo giro.**

Una puntata uguale per tutti e un giro solo.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-sala roulette puntata:50`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `puntata` | sì | Monete da puntare, uguali per tutti (numero intero) | da 1 a 1000000 |

**Quando dice di no, o avvisa:**

- In questo canale c'è già una partita: una alla volta.
- La partita non parte: i giocatori non bastano. Nessuna moneta è stata tolta.

### /giochi-sala bingo

**Bingo tra membri: completa una riga della cartella per vincere il piatto.**

Una cartella ciascuno: vince chi completa una riga.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-sala bingo puntata:50`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `puntata` | sì | Monete da puntare, uguali per tutti (numero intero) | da 1 a 1000000 |

**Quando dice di no, o avvisa:**

- In questo canale c'è già una partita: una alla volta.
- La partita non parte: i giocatori non bastano. Nessuna moneta è stata tolta.

### /giochi-sala carte

**Carte a turni: stesso colore o stesso numero, chi finisce le carte vince.**

Stesso colore o stesso numero: vince chi finisce le carte.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-sala carte puntata:50`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `puntata` | sì | Monete da puntare, uguali per tutti (numero intero) | da 1 a 1000000 |

**Quando dice di no, o avvisa:**

- In questo canale c'è già una partita: una alla volta.
- La partita non parte: i giocatori non bastano. Nessuna moneta è stata tolta.

## Combattimenti

### /giochi-sala combattimento

**Combattimento fino a 6 con regole tue: vite, giri e oggetti.**

Fino a 6 persone. Decidi vite, giri e se si possono usare pozioni e scudi.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-sala combattimento puntata:50 vite:3 oggetti:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `puntata` | sì | Monete da puntare, uguali per tutti (numero intero) | da 1 a 1000000 |
| `vite` | no | Vite di ciascuno (1-5, di base 3) (numero intero) | da 1 a 5 |
| `giri` | no | Giri massimi (3-20, di base 10) (numero intero) | da 3 a 20 |
| `oggetti` | no | Pozione e scudo ammessi (di base no) (sì o no) |  |

**Quando dice di no, o avvisa:**

- In questo canale c'è già una partita: una alla volta.
- La partita non parte: i giocatori non bastano. Nessuna moneta è stata tolta.

### /giochi-sala lotta

**Lotta fino a 6 con il tuo animale: l'ultimo in piedi prende il piatto.**

Fino a 6, con il proprio animale: serve averne uno.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-sala lotta puntata:50`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `puntata` | sì | Monete da puntare, uguali per tutti (numero intero) | da 1 a 1000000 |

**Quando dice di no, o avvisa:**

- In questo canale c'è già una partita: una alla volta.
- La partita non parte: i giocatori non bastano. Nessuna moneta è stata tolta.

## Senza puntata, con premio

### /giochi-sala quiz

**Quiz a tempo con premio in monete: cinque domande, quattro risposte.**

Cinque domande a tempo: chi risponde bene guadagna monete.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi-sala quiz`

**Quando dice di no, o avvisa:**

- In questo canale c'è già una partita: una alla volta.
- La partita non parte: i giocatori non bastano. Nessuna moneta è stata tolta.

### /giochi-sala impiccato

**Impiccato di gruppo: indovinate la parola insieme e vincete un premio.**

Tutti insieme a indovinare la parola. Se ci riuscite, premio per tutti.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi-sala impiccato`

**Quando dice di no, o avvisa:**

- In questo canale c'è già una partita: una alla volta.
- La partita non parte: i giocatori non bastano. Nessuna moneta è stata tolta.

<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-utility-web.md)

# /utility-web

Cercare cose senza uscire da Discord. Ogni risposta dice da dove vengono i dati.

11 comandi · Categoria: [Utilità](Comandi-Utility.md) · Guida: [Utilità](Utilita.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Cercare](#cercare)**

- [`/utility-web cerca`](#utility-web-cerca): Cerca qualsiasi cosa: una risposta rapida, il web o dei video.
- [`/utility-web wiki`](#utility-web-wiki): Il riassunto di una voce di Wikipedia.
- [`/utility-web dizionario`](#utility-web-dizionario): Il significato di una parola, da Wikizionario.

**[Ogni giorno](#ogni-giorno)**

- [`/utility-web meteo`](#utility-web-meteo): Il meteo di una città: adesso e i prossimi giorni.
- [`/utility-web prezzo`](#utility-web-prezzo): Il prezzo di una criptovaluta.
- [`/utility-web emergenza`](#utility-web-emergenza): I numeri di emergenza di un paese.
- [`/utility-web accorcia`](#utility-web-accorcia): Accorcia un link (se il server ha acceso il comando).

**[Giochi, film e anime](#giochi-film-e-anime)**

- [`/utility-web film`](#utility-web-film): Informazioni su un film o una serie TV.
- [`/utility-web gioco`](#utility-web-gioco): Un gioco di Steam: prezzo, data e generi.
- [`/utility-web scheda`](#utility-web-scheda): La scheda di un Pokémon, anime, carta o giocatore.
- [`/utility-web turni`](#utility-web-turni): Le rotazioni di Splatoon 3 e il reset settimanale di World of Warcraft.

## Cercare

### /utility-web cerca

**Cerca qualsiasi cosa: una risposta rapida, il web o dei video.**

Una domanda qualsiasi: risposta rapida, pagine web o video.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-web cerca domanda:quanto è alto il Fuji`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `domanda` | sì | Cosa cercare (testo) | da 2 a 300 caratteri |
| `tipo` | no | Che tipo di risultato vuoi (testo) | scegli tra: Risposta rapida, Web, Video |

**Quando dice di no, o avvisa:**

- Scrivi almeno due caratteri da cercare.
- Aspetta … secondi prima di cercare ancora (c'è anche un tetto di ricerche al giorno).
- Non ho trovato niente di utile. Prova con altre parole.
- Non c'è nessun servizio con ricerca sul web collegato al bot: il proprietario deve aggiungerne uno. Per ora puoi usare `/utility-web wiki` e gli altri comandi di `/utility-web`.

### /utility-web wiki

**Il riassunto di una voce di Wikipedia.**

Il riassunto di una voce di Wikipedia.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-web wiki cerca:kitsune`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `cerca` | sì | Che cosa cercare (massimo 100 caratteri) (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Non ho trovato nessuna voce, o Wikipedia non risponde: riprova tra poco.

### /utility-web dizionario

**Il significato di una parola, da Wikizionario.**

Il significato di una parola.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-web dizionario parola:effimero`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `parola` | sì | La parola (massimo 50 caratteri) (testo) | da 1 a 50 caratteri |

**Quando dice di no, o avvisa:**

- Non ho trovato la parola, o Wikizionario non risponde: riprova tra poco.

## Ogni giorno

### /utility-web meteo

**Il meteo di una città: adesso e i prossimi giorni.**

Adesso e nei prossimi giorni.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-web meteo citta:Roma`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `citta` | sì | La città (massimo 100 caratteri) (testo) | da 2 a 100 caratteri |

### /utility-web prezzo

**Il prezzo di una criptovaluta.**

Il prezzo di una criptovaluta. Non è un consiglio finanziario.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-web prezzo simbolo:btc valuta:EUR`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `simbolo` | sì | Il simbolo, per esempio btc (scrivi per cercare) (testo) | da 1 a 20 caratteri |
| `valuta` | no | Euro o dollari (di base: euro) (testo) | scegli tra: EUR, USD |

**Quando dice di no, o avvisa:**

- Questo comando non è attivo: manca la chiave del servizio dei prezzi. Le azioni in borsa non sono disponibili senza una fonte con chiave propria.
- Non conosco quel simbolo: scrivi per vedere l'elenco.
- Il servizio dei prezzi non risponde: riprova tra poco.

### /utility-web emergenza

**I numeri di emergenza di un paese.**

I numeri da chiamare in un paese. Controlla sempre anche il sito ufficiale.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-web emergenza paese:Italia`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `paese` | sì | Il paese (scrivi per cercare) (testo) | da 1 a 60 caratteri |

**Quando dice di no, o avvisa:**

- Non ho quel paese nell'elenco.

### /utility-web accorcia

**Accorcia un link (se il server ha acceso il comando).**

Accorcia un link, se il server ha acceso la funzione.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-web accorcia link:https://esempio.it/pagina/molto/lunga`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `link` | sì | Il link da accorciare (massimo 2000 caratteri) (testo) | da 8 a 2000 caratteri |

**Quando dice di no, o avvisa:**

- L'accorciatore di link è spento in questo server. Lo accende un admin con `/admin-messaggi auto`.

## Giochi, film e anime

### /utility-web film

**Informazioni su un film o una serie TV.**

Trama, voto e anno di un film o di una serie.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-web film titolo:Princess Mononoke tipo:film`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `titolo` | sì | Il titolo (massimo 100 caratteri) (testo) | da 1 a 100 caratteri |
| `tipo` | no | Film o serie (di base: serie) (testo) | scegli tra: film, serie |

**Quando dice di no, o avvisa:**

- Non ho trovato niente, o il servizio non risponde: riprova tra poco.

### /utility-web gioco

**Un gioco di Steam: prezzo, data e generi.**

Prezzo, uscita e generi di un gioco su Steam.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-web gioco titolo:Hades`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `titolo` | sì | Il titolo (massimo 100 caratteri) (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Non ho trovato quel gioco su Steam, o il negozio non risponde.

### /utility-web scheda

**La scheda di un Pokémon, anime, carta o giocatore.**

Un Pokémon, un anime, un manga, una carta di Magic o Hearthstone, un giocatore di osu! o Fortnite.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-web scheda tipo:Anime nome:Mushishi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tipo` | sì | Che cosa cercare (testo) | scegli tra: Pokémon, Anime, Manga, Magic: carta, Hearthstone: carta, osu!: giocatore, Fortnite: giocatore |
| `nome` | sì | Il nome (massimo 100 caratteri) (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Questa scheda non è attiva: manca la chiave del servizio o l'owner l'ha spenta.
- Non ho trovato nulla (o il servizio non risponde). Controlla il nome e riprova tra poco.
- Questo contenuto è per adulti: cercalo in un canale con limite d'età.

### /utility-web turni

**Le rotazioni di Splatoon 3 e il reset settimanale di World of Warcraft.**

Le mappe di Splatoon 3 adesso e dopo, e il reset settimanale di World of Warcraft.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-web turni gioco:Splatoon 3: mappe e modalità`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `gioco` | sì | Di quale gioco (testo) | scegli tra: Splatoon 3: mappe e modalità, World of Warcraft: reset settimanale |

**Quando dice di no, o avvisa:**

- La fonte dei turni non risponde in questo momento. Riprova tra poco.

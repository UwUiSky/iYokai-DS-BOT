<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-images.md)

# /immagini

Foto, GIF, meme ed effetti. Dove si può mettere un'immagine, se non la metti il bot usa **la tua foto profilo**; con `utente` quella di un altro.

17 comandi · Categoria: [Giochi e divertimento](Comandi-Giochi.md) · Guida: [Giochi](Giochi.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Modificare un'immagine](#modificare-unimmagine)**

- [`/immagini meme`](#immagini-meme): Genera un meme con testo sopra/sotto.
- [`/immagini effetto`](#immagini-effetto): Effetto sull'avatar: arcobaleno, R.I.P., ricercato, pingato, sepia, neon...
- [`/immagini blur`](#immagini-blur): Applica una sfocatura a un'immagine.
- [`/immagini pixelate`](#immagini-pixelate): Pixela un'immagine.
- [`/immagini grayscale`](#immagini-grayscale): Trasforma un'immagine in scala di grigi.
- [`/immagini invert`](#immagini-invert): Inverte i colori di un'immagine.

**[Guardare qualcosa](#guardare-qualcosa)**

- [`/immagini animal`](#immagini-animal): Mostra immagini casuali di animali (fino a 5).
- [`/immagini foto`](#immagini-foto): Una foto bella da vedere: cibo o buonumore.
- [`/immagini xkcd`](#immagini-xkcd): Una vignetta di xkcd: l'ultima o quella col numero che scegli.
- [`/immagini fusione`](#immagini-fusione): Due Pokémon: il nome fuso e le loro immagini ufficiali affiancate.
- [`/immagini search-image`](#immagini-search-image): Cerca un'immagine SFW su Pixabay.
- [`/immagini post`](#immagini-post): Un'immagine da una comunità Lemmy (spento di base: lo accende l'admin).

**[GIF](#gif)**

- [`/immagini gif azione`](#immagini-gif-azione): Una GIF di azione verso un utente: abbraccio, bacio, schiaffo...
- [`/immagini gif reazione`](#immagini-gif-reazione): Una GIF di reazione: piangi, balli, ridi...
- [`/immagini gif cerca`](#immagini-gif-cerca): Cerca una GIF con le parole (spento di base: serve una chiave del bot).
- [`/immagini gif preferenze`](#immagini-gif-preferenze): Le tue preferenze per le GIF: genere, personaggi preferiti, anime o no.
- [`/immagini gif privacy`](#immagini-gif-privacy): Scegli chi può farti le azioni con le GIF.

## Modificare un'immagine

### /immagini meme

**Genera un meme con testo sopra/sotto.**

Una scritta sopra e una sotto.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/immagini meme top_text:quando il bot bottom_text:funziona al primo colpo image:(file)`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `top_text` | no | Testo in alto (facoltativo) (testo) | da 0 a 100 caratteri |
| `bottom_text` | no | Testo in basso (facoltativo) (testo) | da 0 a 100 caratteri |
| `image` | no | Immagine da usare (facoltativa: senza, usa l'avatar) (file) |  |
| `utente` | no | Usa l'avatar di questo utente invece dell'allegato/del tuo (membro) |  |

**Quando dice di no, o avvisa:**

- Serve almeno un testo (sopra o sotto).
- Non sono riuscito a scaricare l'immagine.
- Non sono riuscito a elaborare questa immagine.

### /immagini effetto

**Effetto sull'avatar: arcobaleno, R.I.P., ricercato, pingato, sepia, neon...**

Undici effetti pronti: arcobaleno, ricercato, lapide, neon, seppia, pixel art…

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/immagini effetto tipo:Ricercato utente:@Luca nome:Luca il Terribile`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tipo` | sì | Che effetto (testo) | scegli tra: Arcobaleno, Lapide R.I.P., Ricercato, Triggered (GIF), Pingato tutti, Specchio, Seppia, Pixel art, Cornice, Vignetta, Neon |
| `image` | no | Immagine (facoltativa: senza, usa l'avatar) (file) |  |
| `utente` | no | Usa l'avatar di questo utente (membro) |  |
| `nome` | no | Nome sul manifesto o sulla lapide (massimo 40) (testo) | da 1 a 40 caratteri |

**Quando dice di no, o avvisa:**

- Non sono riuscito a scaricare l'immagine.
- Non sono riuscito a elaborare questa immagine.

### /immagini blur

**Applica una sfocatura a un'immagine.**

Sfoca. Più alto è il raggio, più è sfocata.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/immagini blur image:(file) raggio:15`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `image` | no | Immagine da elaborare (facoltativa: senza, usa l'avatar) (file) |  |
| `utente` | no | Usa l'avatar di questo utente invece dell'allegato/del tuo (membro) |  |
| `raggio` | no | Intensità della sfocatura (1-50, default 8) (numero intero) |  |

**Quando dice di no, o avvisa:**

- Non sono riuscito a scaricare l'immagine.
- Non sono riuscito a elaborare questa immagine.

### /immagini pixelate

**Pixela un'immagine.**

La fa a quadretti.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/immagini pixelate image:(file) dimensione_blocco:20`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `image` | no | Immagine da elaborare (facoltativa: senza, usa l'avatar) (file) |  |
| `utente` | no | Usa l'avatar di questo utente invece dell'allegato/del tuo (membro) |  |
| `dimensione_blocco` | no | Dimensione dei blocchi (2-100, default 16, più alto = più pixelato) (numero intero) |  |

**Quando dice di no, o avvisa:**

- Non sono riuscito a scaricare l'immagine.
- Non sono riuscito a elaborare questa immagine.

### /immagini grayscale

**Trasforma un'immagine in scala di grigi.**

In bianco e nero.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/immagini grayscale`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `image` | no | Immagine da elaborare (facoltativa: senza, usa l'avatar) (file) |  |
| `utente` | no | Usa l'avatar di questo utente invece dell'allegato/del tuo (membro) |  |

**Quando dice di no, o avvisa:**

- Non sono riuscito a scaricare l'immagine.
- Non sono riuscito a elaborare questa immagine.

### /immagini invert

**Inverte i colori di un'immagine.**

Colori al contrario.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/immagini invert`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `image` | no | Immagine da elaborare (facoltativa: senza, usa l'avatar) (file) |  |
| `utente` | no | Usa l'avatar di questo utente invece dell'allegato/del tuo (membro) |  |

**Quando dice di no, o avvisa:**

- Non sono riuscito a scaricare l'immagine.
- Non sono riuscito a elaborare questa immagine.

## Guardare qualcosa

### /immagini animal

**Mostra immagini casuali di animali (fino a 5).**

Foto di cani, gatti, volpi o uccelli, fino a 5.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/immagini animal specie:Volpe quante:3`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `specie` | sì | Che animale vuoi vedere? (testo) | scegli tra: Cane, Gatto, Volpe, Uccello, Sorpresa |
| `quante` | no | Quante immagini, da 1 a 5 (facoltativo) (numero intero) | da 1 a 5 |

**Quando dice di no, o avvisa:**

- La ricerca immagini non è configurata su questo bot: serve una chiave gratuita di Pixabay (PIXABAY_API_KEY) — vedi .env.example.
- Non sono riuscito a recuperare un'immagine in questo momento. Riprova più tardi.
- Aspetta … secondi prima di una nuova ricerca.

### /immagini foto

**Una foto bella da vedere: cibo o buonumore.**

Una foto di cibo, o una che mette di buonumore.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/immagini foto tema:Cibo`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tema` | sì | Di cosa vuoi una foto (testo) | scegli tra: Cibo, Buonumore |

**Quando dice di no, o avvisa:**

- La ricerca immagini non è configurata su questo bot: serve una chiave gratuita di Pixabay (PIXABAY_API_KEY) — vedi .env.example.
- Aspetta … secondi prima di una nuova ricerca.
- Nessun risultato per questa ricerca (o Pixabay non risponde).

### /immagini xkcd

**Una vignetta di xkcd: l'ultima o quella col numero che scegli.**

La vignetta del giorno o quella con un numero.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/immagini xkcd numero:327`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | no | Il numero della vignetta (facoltativo: senza, l'ultima) (numero intero) | da 1 a 100000 |

**Quando dice di no, o avvisa:**

- Non trovo questa vignetta di xkcd. Riprova con un altro numero.

### /immagini fusione

**Due Pokémon: il nome fuso e le loro immagini ufficiali affiancate.**

Unisce il nome di due Pokémon e mette le immagini affiancate.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/immagini fusione a:Pikachu b:Vulpix`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `a` | sì | Il primo Pokémon (testo) | da 1 a 100 caratteri |
| `b` | sì | Il secondo Pokémon (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Aspetta ancora … secondi prima di riprovare.
- Non trovo uno dei due Pokémon o la loro immagine. Controlla i nomi e riprova.

### /immagini search-image

**Cerca un'immagine SFW su Pixabay.**

Cerca una foto libera da usare. I risultati sono filtrati, adatti a tutti.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/immagini search-image query:tempio giapponese`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `query` | sì | Cosa vuoi cercare? (massimo 100 caratteri) (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- La ricerca immagini non è configurata su questo bot: serve una chiave gratuita di Pixabay (PIXABAY_API_KEY) — vedi .env.example.
- Aspetta … secondi prima di una nuova ricerca.
- Nessun risultato per questa ricerca (o Pixabay non risponde).

### /immagini post

**Un'immagine da una comunità Lemmy (spento di base: lo accende l'admin).**

Un'immagine da una comunità di Lemmy. **Spento** finché lo staff non lo accende: il contenuto è di altri.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/immagini post comunita:memes`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `comunita` | sì | Da quale comunità (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Questo comando è spento in questo server. Un admin lo accende con `/admin-giochi servizi`.
- Questa comunità non è nell'elenco. Scegline una dal completamento.
- Aspetta ancora … secondi prima di riprovare.
- Non ho trovato un'immagine adatta in questa comunità. Riprova più tardi o scegli un'altra.

## GIF

### /immagini gif azione

**Una GIF di azione verso un utente: abbraccio, bacio, schiaffo...**

Un abbraccio, un cinque, uno schiaffo a qualcuno. Rispetta chi ha bloccato queste GIF.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/immagini gif azione nome:abbraccio utente:@Sara`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Quale azione (testo) | da 1 a 100 caratteri |
| `utente` | sì | Verso chi (membro) |  |

**Quando dice di no, o avvisa:**

- Non conosco questa voce: scegli dall'elenco che appare mentre scrivi.
- Il modulo Divertimento è spento in questo server.

### /immagini gif reazione

**Una GIF di reazione: piangi, balli, ridi...**

Come ti senti: ridi, piangi, balli.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/immagini gif reazione nome:balla testo:è venerdì!`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Quale reazione (testo) | da 1 a 100 caratteri |
| `testo` | no | Un testo da mettere accanto alla GIF (massimo 200 caratteri) (testo) | da 1 a 200 caratteri |

**Quando dice di no, o avvisa:**

- Non conosco questa voce: scegli dall'elenco che appare mentre scrivi.
- Il modulo Divertimento è spento in questo server.

### /immagini gif cerca

**Cerca una GIF con le parole (spento di base: serve una chiave del bot).**

Cerca una GIF con le parole. **Spento** di base.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/immagini gif cerca testo:volpe che dorme`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | sì | Cosa cercare (massimo 50 caratteri) (testo) | da 1 a 50 caratteri |
| `tema` | no | Un tema da aggiungere alla ricerca (testo) | scegli tra: Anime, Videogiochi, Animali, Meme, Cibo |

**Quando dice di no, o avvisa:**

- La ricerca di GIF è spenta in questo server, oppure il bot non ha una chiave per farla. Un admin la accende con `/admin-giochi servizi`.
- Non posso cercare questo testo: le GIF di questo bot sono adatte a tutti.
- Aspetta ancora … secondi prima di riprovare.
- Il modulo Divertimento è spento in questo server.

### /immagini gif preferenze

**Le tue preferenze per le GIF: genere, personaggi preferiti, anime o no.**

Che personaggi preferisci vedere: genere, anime o no, fino a 10 preferiti.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/immagini gif preferenze tipo:Solo anime`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `genere` | no | Il genere dei personaggi che preferisci (testo) | scegli tra: Qualsiasi, Femminile, Maschile, Neutro |
| `tipo` | no | Anime, non anime o entrambi (testo) | scegli tra: Entrambi, Solo anime, Solo non anime |
| `aggiungi` | no | Un personaggio preferito da aggiungere (massimo 10) (testo) | da 1 a 100 caratteri |
| `togli` | no | Un personaggio preferito da togliere (testo) | da 1 a 100 caratteri |
| `azzera` | no | Cancella tutte le tue preferenze (sì o no) |  |

**Quando dice di no, o avvisa:**

- Preferenze delle GIF cancellate: le GIF tornano come prima.

### /immagini gif privacy

**Scegli chi può farti le azioni con le GIF.**

Decidi chi può mandarti le GIF di azione: tutti, nessuno, o tutti tranne qualcuno.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/immagini gif privacy modo:Blocca un utente utente:@Luca`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `modo` | sì | Cosa vuoi fare (testo) | scegli tra: Consenti a tutti, Blocca tutti, Blocca un utente, Sblocca un utente, Mostra l'elenco |
| `utente` | no | L'utente (solo per bloccare o sbloccare) (membro) |  |

**Quando dice di no, o avvisa:**

- Scegli anche l'utente.
- Non puoi farlo a te stesso: scegli un altro utente.

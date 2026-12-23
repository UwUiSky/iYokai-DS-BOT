<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-music.md)

# /music

Musica nei canali vocali, da YouTube, Spotify, SoundCloud e altri. Entra in un vocale e scrivi `/music play`. Più bot musicali possono suonare in canali diversi nello stesso momento.

42 comandi · Categoria: [Musica e radio](Comandi-Musica.md) · Guida: [Musica](Musica.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Ascoltare](#ascoltare)**

- [`/music play`](#music-play): Riproduce una canzone o playlist.
- [`/music brano cerca`](#music-brano-cerca): Cerca un brano e scegli tra 10 risultati.
- [`/music genere`](#music-genere): Scegli una playlist per genere dal menu.
- [`/music radio`](#music-radio): Cerca una radio da tutto il mondo e la mette in coda.
- [`/music join`](#music-join): Fa entrare il music bot nel tuo canale, senza suonare.
- [`/music nowplaying`](#music-nowplaying): Mostra la traccia in riproduzione con una barra di avanzamento.
- [`/music history`](#music-history): Mostra gli ultimi brani già suonati.
- [`/music disconnect`](#music-disconnect): Disconnette il music bot dal canale vocale.

**[Comandi del lettore](#comandi-del-lettore)**

- [`/music pause`](#music-pause): Mette in pausa la riproduzione.
- [`/music resume`](#music-resume): Riprende la riproduzione in pausa.
- [`/music skip`](#music-skip): Salta la traccia in riproduzione.
- [`/music previous`](#music-previous): Torna al brano precedente.
- [`/music stop`](#music-stop): Ferma la riproduzione e svuota la coda.
- [`/music volume set`](#music-volume-set): Imposta il volume a un valore specifico (0-200).
- [`/music volume up`](#music-volume-up): Aumenta il volume.
- [`/music volume down`](#music-volume-down): Diminuisce il volume.

**[Dentro il brano](#dentro-il-brano)**

- [`/music brano testo`](#music-brano-testo): Mostra il testo del brano in corso.
- [`/music brano karaoke`](#music-brano-karaoke): Mostra le righe del brano mentre suona, a tempo.
- [`/music brano vai-a`](#music-brano-vai-a): Va a un punto del brano: 1:30, +0:30 avanti, -0:15 indietro.
- [`/music brano ricomincia`](#music-brano-ricomincia): Rifà partire da capo il brano in corso.

**[La coda](#la-coda)**

- [`/music coda mostra`](#music-coda-mostra): Mostra la coda di riproduzione.
- [`/music coda cerca`](#music-coda-cerca): Cerca un brano nella coda per titolo.
- [`/music coda sposta`](#music-coda-sposta): Sposta un brano della coda in un'altra posizione.
- [`/music coda cima`](#music-coda-cima): Porta un brano della coda in cima, subito dopo quello in corso.
- [`/music coda subito`](#music-coda-subito): Fa partire subito un brano della coda, saltando quello in corso.
- [`/music coda salta-a`](#music-coda-salta-a): Salta direttamente al brano numero N della coda.
- [`/music coda togli`](#music-coda-togli): Toglie un brano dalla coda.
- [`/music coda ultimo`](#music-coda-ultimo): Toglie l'ultimo brano che hai messo in coda.
- [`/music coda miei`](#music-coda-miei): Toglie dalla coda tutti i tuoi brani.
- [`/music coda salta`](#music-coda-salta): Toglie dalla coda un intervallo di posizioni e/o i brani di un utente.
- [`/music coda pulisci`](#music-coda-pulisci): Toglie dalla coda i brani di chi non e' piu' nel canale vocale.
- [`/music coda svuota`](#music-coda-svuota): Svuota la coda, senza toccare la traccia in riproduzione.
- [`/music coda ripristina`](#music-coda-ripristina): Rimette in coda i brani salvati del tuo canale vocale (dopo un riavvio).
- [`/music coda anteprime`](#music-coda-anteprime): Mette in coda i brani in anteprima dell'owner del bot.

**[Ripetere e mescolare](#ripetere-e-mescolare)**

- [`/music shuffle`](#music-shuffle): Mescola l'ordine delle tracce in coda.
- [`/music loop track`](#music-loop-track): Attiva/disattiva la ripetizione della traccia corrente.
- [`/music loop queue`](#music-loop-queue): Attiva/disattiva la ripetizione dell'intera coda.
- [`/music nonstop on`](#music-nonstop-on): Attiva il loop continuo sulla coda attuale.
- [`/music nonstop off`](#music-nonstop-off): Disattiva il loop continuo.

**[Effetti sonori](#effetti-sonori)**

- [`/music suono`](#music-suono): Fa partire un effetto sonoro nel tuo canale vocale.
- [`/music suono-altri`](#music-suono-altri): Scegli un suono dalle soundboard di altri server e mandalo in vocale.
- [`/music suono-ferma`](#music-suono-ferma): Ferma il suono appena partito nel tuo canale vocale.

## Ascoltare

### /music play

**Riproduce una canzone o playlist.**

Un titolo, un link o un file audio. Anche una playlist intera. `in_cima:True` lo mette subito dopo il brano in corso; `fonte` sceglie dove cercare.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music play query:lofi hip hop`
- **Esempio:** `/music play query:https://open.spotify.com/playlist/… in_cima:True`
- **Scorciatoia:** `/play`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `query` | no | Nome della canzone, URL, o termine di ricerca (testo) | da 1 a 300 caratteri |
| `in_cima` | no | Metti il brano in cima alla coda, subito dopo quello in corso (sì o no) |  |
| `allegato` | no | Un file audio o video da suonare al posto della ricerca (file) |  |
| `fonte` | no | Dove cercare un titolo senza link (un link vince sempre) (testo) | scegli tra: YouTube, SoundCloud, Spotify, Apple Music, Deezer, Tidal |

**Quando dice di no, o avvisa:**

- Scrivi un titolo o un link, oppure allega un file audio.
- L'allegato deve essere un file audio o video.
- Devi essere in un canale vocale per usare questo comando.

### /music brano cerca

**Cerca un brano e scegli tra 10 risultati.**

Mostra 10 risultati e scegli tu: per quando `play` prende la versione sbagliata.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music brano cerca testo:shiki no uta`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | sì | Titolo o artista da cercare (testo) | da 2 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Qui si cerca per titolo o artista. Per un link usa `/music play`.
- Aspetta … secondi prima di una nuova ricerca.
- Nessun nodo Lavalink è collegato in questo momento per questo music bot. Riprova tra poco; se continua, avvisa lo staff del bot.
- Nessun risultato trovato per questa ricerca.

### /music genere

**Scegli una playlist per genere dal menu.**

Scegli un genere dal menu e parte una playlist già pronta.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music genere`

**Quando dice di no, o avvisa:**

- L'owner non ha ancora scelto nessuna playlist per genere.

### /music radio

**Cerca una radio da tutto il mondo e la mette in coda.**

Una stazione da tutto il mondo.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music radio nome:jazz`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Parte del nome della stazione (2-60 caratteri) (testo) | da 2 a 60 caratteri |

**Quando dice di no, o avvisa:**

- Scrivi da 2 a 60 caratteri, su una riga sola.
- Aspetta … secondi prima di cercare un'altra radio.
- L'elenco delle radio non risponde adesso. Riprova tra poco.
- Nessuna radio trovata per «…».

### /music join

**Fa entrare il music bot nel tuo canale, senza suonare.**

Fa entrare il bot senza suonare.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music join`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Il music bot è già nel tuo canale vocale.
- Nessun nodo Lavalink è collegato in questo momento per questo music bot. Riprova tra poco; se continua, avvisa lo staff del bot.
- Non riesco a raggiungere il tuo canale vocale dall'istanza assegnata.
- Il music bot assegnato a questo server non risulta invitato qui. Contatta lo staff del bot.
- Non c'è nessuna sessione musicale attiva su questo server.
- Devi essere in un canale vocale per usare questo comando.

### /music nowplaying

**Mostra la traccia in riproduzione con una barra di avanzamento.**

Cosa sta suonando, a che punto e chi l'ha messo.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music nowplaying`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- C'è una partita di «indovina la canzone»: i titoli restano segreti fino alla fine.
- Nessuna traccia in riproduzione.
- Annuncio in onda: …
- Devi essere in un canale vocale per usare questo comando.

### /music history

**Mostra gli ultimi brani già suonati.**

Gli ultimi brani suonati, per ritrovarne uno.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music history`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- C'è una partita di «indovina la canzone»: i titoli restano segreti fino alla fine.
- Non è ancora stato suonato nessun brano prima di questo.
- Non sono connesso a nessun canale vocale.

### /music disconnect

**Disconnette il music bot dal canale vocale.**

Fa uscire il bot dal canale.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music disconnect`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non sono connesso a nessun canale vocale.
- Devi essere in un canale vocale per usare questo comando.

## Comandi del lettore

Gli stessi tasti sono sotto il messaggio del brano in corso.

### /music pause

**Mette in pausa la riproduzione.**

Mette in pausa.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music pause`
- **Scorciatoia:** `/pause`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non c'è nessuna traccia in riproduzione.
- Devi essere in un canale vocale per usare questo comando.

### /music resume

**Riprende la riproduzione in pausa.**

Riprende.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music resume`
- **Scorciatoia:** `/resume`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non c'è nessuna riproduzione in pausa.
- Devi essere in un canale vocale per usare questo comando.

### /music skip

**Salta la traccia in riproduzione.**

Passa al prossimo.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music skip`
- **Scorciatoia:** `/skip`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non c'è nessuna traccia in riproduzione.
- Devi essere in un canale vocale per usare questo comando.

### /music previous

**Torna al brano precedente.**

Torna al brano di prima.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music previous`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non c'è un brano precedente.
- Non sono connesso a nessun canale vocale.

### /music stop

**Ferma la riproduzione e svuota la coda.**

Ferma tutto **e svuota la coda**.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music stop`
- **Scorciatoia:** `/stop`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non sono connesso a nessun canale vocale.
- Devi essere in un canale vocale per usare questo comando.

### /music volume set

**Imposta il volume a un valore specifico (0-200).**

Il volume, da 0 a 200. Il server può mettere un massimo.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music volume set level:60`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `level` | sì | Livello del volume, da 0 a 200 (numero intero) | da 0 a 200 |

**Quando dice di no, o avvisa:**

- Non sono connesso a nessun canale vocale.
- Devi essere in un canale vocale per usare questo comando.

### /music volume up

**Aumenta il volume.**

Lo alza, di 10 se non dici quanto.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music volume up`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `amount` | no | Quanto aumentare (default 10) (numero intero) | da 1 a 200 |

**Quando dice di no, o avvisa:**

- Non sono connesso a nessun canale vocale.
- Devi essere in un canale vocale per usare questo comando.

### /music volume down

**Diminuisce il volume.**

Lo abbassa, di 10 se non dici quanto.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music volume down`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `amount` | no | Quanto diminuire (default 10) (numero intero) | da 1 a 200 |

**Quando dice di no, o avvisa:**

- Non sono connesso a nessun canale vocale.
- Devi essere in un canale vocale per usare questo comando.

## Dentro il brano

### /music brano testo

**Mostra il testo del brano in corso.**

Il testo della canzone.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music brano testo`

**Quando dice di no, o avvisa:**

- C'è una partita di «indovina la canzone»: i titoli restano segreti fino alla fine.
- Non c'è nessuna traccia in riproduzione.
- Questo brano è un'anteprima: il testo non si cerca.
- Aspetta … secondi prima di una nuova ricerca.
- Non ho trovato il testo di questo brano.
- Il servizio dei testi (LRCLIB) non risponde in questo momento. Riprova tra poco.

### /music brano karaoke

**Mostra le righe del brano mentre suona, a tempo.**

Le righe si accendono a tempo mentre suona. Non tutte le canzoni ce l'hanno.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music brano karaoke`

**Quando dice di no, o avvisa:**

- C'è già un karaoke in corso in questo server.
- C'è una partita di «indovina la canzone»: i titoli restano segreti fino alla fine.
- Non c'è nessuna traccia in riproduzione.
- Questo brano è un'anteprima: il testo non si cerca.
- Aspetta … secondi prima di una nuova ricerca.
- Non ho trovato il testo di questo brano.
- Il servizio dei testi (LRCLIB) non risponde in questo momento. Riprova tra poco.

### /music brano vai-a

**Va a un punto del brano: 1:30, +0:30 avanti, -0:15 indietro.**

Salta a un punto preciso, o avanti e indietro.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music brano vai-a punto:1:30`
- **Esempio:** `/music brano vai-a punto:+0:30`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `punto` | sì | Minuti e secondi (1:30), oppure con + o - per muoversi dal punto attuale (testo) | da 1 a 12 caratteri |

**Quando dice di no, o avvisa:**

- Punto non valido. Scrivi minuti e secondi (1:30), oppure + o - per muoverti dal punto attuale (+0:30, -0:15).
- Non c'è nessuna traccia in riproduzione.
- Questo brano è una diretta: non si può cambiare punto.

### /music brano ricomincia

**Rifà partire da capo il brano in corso.**

Dall'inizio.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music brano ricomincia`

**Quando dice di no, o avvisa:**

- Non c'è nessuna traccia in riproduzione.
- Questo brano è una diretta: non si può cambiare punto.

## La coda

### /music coda mostra

**Mostra la coda di riproduzione.**

I brani in attesa. Con `file:True` un file con i titoli e i link.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music coda mostra`
- **Scorciatoia:** `/queue`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `file` | no | Sì = la coda come file di testo, con gli indirizzi dei brani (sì o no) |  |

**Quando dice di no, o avvisa:**

- C'è una partita di «indovina la canzone»: i titoli restano segreti fino alla fine.
- Devi essere in un canale vocale per usare questo comando.

### /music coda cerca

**Cerca un brano nella coda per titolo.**

Trova un brano nella coda e la sua posizione.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music coda cerca testo:shiki`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | sì | Parte del titolo da cercare (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Nessun brano in coda contiene questo testo.
- Non sono connesso a nessun canale vocale.

### /music coda sposta

**Sposta un brano della coda in un'altra posizione.**

Cambia il posto di un brano.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music coda sposta da:8 a:2`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `da` | sì | Posizione attuale del brano (da 1) (numero intero) | da 1 a 10000 |
| `a` | sì | Nuova posizione (da 1) (numero intero) | da 1 a 10000 |

**Quando dice di no, o avvisa:**

- Quella posizione non esiste: la coda ha … brani.
- Puoi toccare solo i brani che hai messo tu. DJ e staff possono toccare tutti.

### /music coda cima

**Porta un brano della coda in cima, subito dopo quello in corso.**

Lo mette per primo.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music coda cima posizione:8`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `posizione` | sì | Posizione del brano in coda (da 1) (numero intero) | da 1 a 10000 |

**Quando dice di no, o avvisa:**

- Quella posizione non esiste: la coda ha … brani.
- Puoi toccare solo i brani che hai messo tu. DJ e staff possono toccare tutti.

### /music coda subito

**Fa partire subito un brano della coda, saltando quello in corso.**

Lo fa partire **adesso**, saltando quello in corso.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music coda subito posizione:8`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `posizione` | sì | Posizione del brano in coda (da 1) (numero intero) | da 1 a 10000 |

**Quando dice di no, o avvisa:**

- Far partire subito un brano interrompe quello in corso: lo fanno solo i DJ, lo staff o chi è solo nel canale.
- Quella posizione non esiste: la coda ha … brani.
- Puoi toccare solo i brani che hai messo tu. DJ e staff possono toccare tutti.

### /music coda salta-a

**Salta direttamente al brano numero N della coda.**

Va al brano numero N; quelli prima vengono saltati.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music coda salta-a numero:5`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Posizione nella coda (1 = il prossimo brano) (numero intero) | da 1 a 10000 |

**Quando dice di no, o avvisa:**

- La coda ha … brani: il numero … non c'è.
- Non sono connesso a nessun canale vocale.

### /music coda togli

**Toglie un brano dalla coda.**

Toglie un brano.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music coda togli posizione:3`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `posizione` | sì | Posizione del brano in coda (da 1) (numero intero) | da 1 a 10000 |

**Quando dice di no, o avvisa:**

- Quella posizione non esiste: la coda ha … brani.
- Puoi toccare solo i brani che hai messo tu. DJ e staff possono toccare tutti.

### /music coda ultimo

**Toglie l'ultimo brano che hai messo in coda.**

Toglie l'ultimo che hai messo: «ho sbagliato canzone».

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music coda ultimo`

**Quando dice di no, o avvisa:**

- Non hai nessun brano in coda.

### /music coda miei

**Toglie dalla coda tutti i tuoi brani.**

Toglie tutti i tuoi.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music coda miei`

**Quando dice di no, o avvisa:**

- Non hai nessun brano in coda.

### /music coda salta

**Toglie dalla coda un intervallo di posizioni e/o i brani di un utente.**

Toglie un pezzo di coda, o tutti i brani di una persona.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music coda salta da:3 a:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `da` | no | Prima posizione da togliere (da 1) (numero intero) | da 1 a 10000 |
| `a` | no | Ultima posizione da togliere (compresa) (numero intero) | da 1 a 10000 |
| `utente` | no | Togli solo i brani messi da questo utente (membro) |  |

**Quando dice di no, o avvisa:**

- Questo comando richiede il permesso «Gestisci server».
- Indica almeno un'opzione: da, a oppure utente.
- Non sono connesso a nessun canale vocale.

### /music coda pulisci

**Toglie dalla coda i brani di chi non e' piu' nel canale vocale.**

Toglie i brani di chi è uscito dal vocale.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music coda pulisci`

**Quando dice di no, o avvisa:**

- Questo comando richiede il permesso «Gestisci server».
- Non riesco a leggere chi è nel canale vocale: non ho tolto niente dalla coda. Riprova tra poco.
- Non sono connesso a nessun canale vocale.

### /music coda svuota

**Svuota la coda, senza toccare la traccia in riproduzione.**

Svuota tutto; il brano in corso continua.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music coda svuota`

**Quando dice di no, o avvisa:**

- Non sono connesso a nessun canale vocale.
- La coda è già vuota.
- Devi essere in un canale vocale per usare questo comando.

### /music coda ripristina

**Rimette in coda i brani salvati del tuo canale vocale (dopo un riavvio).**

Dopo un riavvio del bot, rimette i brani che c'erano.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music coda ripristina`

**Quando dice di no, o avvisa:**

- Il server non salva la coda: chi ha «Gestisci server» può accenderlo con `/admin-musica impostazioni` `coda-salvata:sì`.
- Non c'è nessuna coda salvata per questo canale vocale.
- Devi essere in un canale vocale per usare questo comando.

### /music coda anteprime

**Mette in coda i brani in anteprima dell'owner del bot.**

I brani in anteprima scelti dal proprietario del bot.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music coda anteprime`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `brano` | no | Un brano in particolare (vuoto: tutta la playlist Anteprime) (testo) | da 0 a 100 caratteri |

**Quando dice di no, o avvisa:**

- La musica non è disponibile ora.
- Le anteprime non sono disponibili.
- Non trovo questo brano tra le anteprime.

## Ripetere e mescolare

### /music shuffle

**Mescola l'ordine delle tracce in coda.**

Mescola la coda, o solo i tuoi brani. `resta:True` la tiene mescolata anche per quelli nuovi.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music shuffle resta:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `solo_miei` | no | Mescola soltanto i brani che hai messo tu (sì o no) |  |
| `resta` | no | Sì: ogni brano nuovo entra in un posto a caso; no: torna l'ordine normale (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non sono connesso a nessun canale vocale.
- Mescola fisso spento: i brani nuovi tornano in fondo alla coda.
- Non c'è abbastanza in coda da mescolare.
- Mescola fisso acceso: ogni brano nuovo entra in un posto a caso.
- Non hai abbastanza brani tuoi in coda da mescolare.
- Devi essere in un canale vocale per usare questo comando.

### /music loop track

**Attiva/disattiva la ripetizione della traccia corrente.**

Ripete la canzone in corso. Rifallo per spegnerlo.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music loop track`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non sono connesso a nessun canale vocale.
- Devi essere in un canale vocale per usare questo comando.

### /music loop queue

**Attiva/disattiva la ripetizione dell'intera coda.**

Ripete tutta la coda.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music loop queue`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non sono connesso a nessun canale vocale.
- Devi essere in un canale vocale per usare questo comando.

### /music nonstop on

**Attiva il loop continuo sulla coda attuale.**

La coda gira senza fine: per un canale con musica 24 ore su 24.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music nonstop on`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non sono connesso a nessun canale vocale.
- Loop continuo attivato sulla coda attuale. Se il canale resta vuoto esco comunque: restare 24/7 senza ascoltatori è una funzione premium.
- Devi essere in un canale vocale per usare questo comando.

### /music nonstop off

**Disattiva il loop continuo.**

Lo spegne.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music nonstop off`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non sono connesso a nessun canale vocale.
- Devi essere in un canale vocale per usare questo comando.

## Effetti sonori

### /music suono

**Fa partire un effetto sonoro nel tuo canale vocale.**

Un suono della soundboard, nel tuo canale vocale.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music suono nome:quack`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il suono: della soundboard del server o di Discord (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- La musica non è disponibile ora.
- Aspetta ancora … secondi prima del prossimo suono.
- Suono non trovato: sceglilo dall'elenco.
- Questo suono non è disponibile per i tuoi ruoli.
- Il music bot non ha il permesso di usare la soundboard in questo canale.
- Non sono riuscito a far partire il suono. Riprova tra poco.

### /music suono-altri

**Scegli un suono dalle soundboard di altri server e mandalo in vocale.**

Un suono di altri server, se loro lo condividono e il tuo lo permette.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music suono-altri cerca:applauso`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `cerca` | no | Una parte del nome del suono (massimo 50 caratteri) (testo) | da 1 a 50 caratteri |

**Quando dice di no, o avvisa:**

- Nessun suono disponibile: i server devono aver scelto di mettere a disposizione i loro suoni (`/admin-musica suono-condividi`) e il bot deve essere presente.

### /music suono-ferma

**Ferma il suono appena partito nel tuo canale vocale.**

Lo interrompe.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music suono-ferma`

**Quando dice di no, o avvisa:**

- La musica non è disponibile ora.

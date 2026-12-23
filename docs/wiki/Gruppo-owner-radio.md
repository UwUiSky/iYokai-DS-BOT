<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-owner-radio.md)

# /owner-radio

La radio e le fonti della musica. **Solo per il proprietario del bot**, con il codice a 6 cifre dove serve.

16 comandi · Categoria: [Proprietario del bot](Comandi-Owner.md) · Guida: [Proprietario del bot](Proprietario-del-bot.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[La radio](#la-radio)**

- [`/owner-radio start`](#owner-radio-start): Entra nella radio condivisa, nel punto in cui si trova ora.
- [`/owner-radio stop`](#owner-radio-stop): Esce dalla radio su questo server.
- [`/owner-radio list-tracks`](#owner-radio-list-tracks): Mostra la playlist della radio.
- [`/owner-radio add-track`](#owner-radio-add-track): Aggiunge una traccia alla playlist della radio.
- [`/owner-radio add-local`](#owner-radio-add-local): Aggiunge un file inedito alla playlist della radio.
- [`/owner-radio remove-track`](#owner-radio-remove-track): Rimuove una traccia dalla playlist della radio.
- [`/owner-radio cartella`](#owner-radio-cartella): Cartella dell'owner: elenco, rilettura, anteprime.

**[Fonti e ricerche](#fonti-e-ricerche)**

- [`/owner-radio fonti`](#owner-radio-fonti): Mostra lo stato delle fonti musicali (accesa, chiavi sì/no, pausa).
- [`/owner-radio sorgente`](#owner-radio-sorgente): Accende o spegne una fonte musicale a bot acceso.
- [`/owner-radio genere`](#owner-radio-genere): Playlist del menu /music genere.
- [`/owner-radio blocca-parola`](#owner-radio-blocca-parola): Parole vietate nei titoli in tutto il bot.
- [`/owner-radio paese`](#owner-radio-paese): Paese delle ricerche musicali (di base nessuno).

**[Se la musica non va](#se-la-musica-non-va)**

- [`/owner-radio stato`](#owner-radio-stato): Quanti player musicali stanno suonando ora.
- [`/owner-radio nodi`](#owner-radio-nodi): Mostra i nodi Lavalink di ogni bot musicale (senza password).
- [`/owner-radio riconnetti`](#owner-radio-riconnetti): Ricollega i nodi Lavalink caduti.
- [`/owner-radio log`](#owner-radio-log): Coda del log del Lavalink locale (senza chiavi).

## La radio

### /owner-radio start

**Entra nella radio condivisa, nel punto in cui si trova ora.**

La fa partire nel tuo canale, nel punto in cui è per tutti.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner-radio start`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Devi essere in un canale vocale per usare questo comando.
- La radio è già attiva su questo server. Usa `/owner-radio stop` per fermarla prima.
- La playlist della radio è vuota. Usa `/owner-radio add-track` o `/owner-radio add-local` prima.

### /owner-radio stop

**Esce dalla radio su questo server.**

Esce dalla radio in questo server.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner-radio stop`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- La radio non è attiva su questo server.

### /owner-radio list-tracks

**Mostra la playlist della radio.**

I brani, con il numero.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner-radio list-tracks`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- La playlist della radio è vuota. Usa `/owner-radio add-track` o `/owner-radio add-local`.

### /owner-radio add-track

**Aggiunge una traccia alla playlist della radio.**

Aggiunge un brano da un link o da una ricerca.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner-radio add-track query:shiki no uta codice:123456`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `query` | sì | URL o ricerca (testo) | da 1 a 500 caratteri |
| `label` | no | Nome descrittivo (facoltativo) (testo) | da 1 a 200 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Per i file della cartella inediti usa `/owner-radio add-local`.
- Nessun risultato trovato per questa ricerca.

### /owner-radio add-local

**Aggiunge un file inedito alla playlist della radio.**

Aggiunge un file dalla cartella degli inediti.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner-radio add-local filename:brano.mp3 label:Inedito codice:123456`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `filename` | sì | File nella cartella inediti (testo) | da 1 a 255 caratteri |
| `label` | no | Nome descrittivo (facoltativo) (testo) | da 1 a 200 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- MAIN_RADIO_LOCAL_FOLDER non è configurata — nessuna cartella inediti impostata su questa istanza.
- Nome file non valido.
- Impossibile trovare o leggere `…` nella cartella inediti — verifica che il nodo Lavalink locale sia attivo e che il file esista lì.

### /owner-radio remove-track

**Rimuove una traccia dalla playlist della radio.**

Lo toglie.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner-radio remove-track track_id:7 codice:123456`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `track_id` | sì | ID della traccia (numero intero) |  |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner-radio cartella

**Cartella dell'owner: elenco, rilettura, anteprime.**

Rilegge la cartella dei tuoi brani, e accende o spegne le anteprime per tutti.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner-radio cartella azione:Rileggi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: Elenco, Rileggi, Anteprime on, Anteprime off |

**Quando dice di no, o avvisa:**

- Questo comando è solo per il proprietario del bot.
- La cartella dei brani non è impostata: scrivi MUSICA_CARTELLA_OWNER nel file .env e riavvia il bot.
- Nessun brano nella cartella. Metti file audio (mp3, flac, ogg, opus, wav, m4a, aac) e rileggila.
- Non sono riuscito a leggere la cartella: guarda il log del bot.

## Fonti e ricerche

### /owner-radio fonti

**Mostra lo stato delle fonti musicali (accesa, chiavi sì/no, pausa).**

Quali fonti sono accese. Le chiavi non si vedono mai.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner-radio fonti`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

### /owner-radio sorgente

**Accende o spegne una fonte musicale a bot acceso.**

Ne accende o spegne una senza riavviare.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner-radio sorgente fonte:SoundCloud stato:Spenta codice:123456`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `fonte` | sì | La fonte (testo) | scegli tra: YouTube, SoundCloud, Bandcamp, Link diretti, Twitch, Vimeo, Spotify, Apple Music, Tidal, Deezer, Yandex Music |
| `stato` | sì | Accesa, spenta o come da ambiente (testo) | scegli tra: Accesa, Spenta, Da ambiente |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner-radio genere

**Playlist del menu /music genere.**

Le playlist del menu `/music genere`.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner-radio genere azione:Elenco`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Aggiungi, togli o elenco (testo) | scegli tra: Aggiungi, Togli, Elenco |
| `genere` | no | Il genere (testo) | da 0 a 30 caratteri |
| `titolo` | no | Nome della playlist (testo) | da 0 a 80 caratteri |
| `link` | no | Link https (testo) | da 0 a 300 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Nessuna playlist per genere.
- Genere o titolo non validi: 2-30 e 1-80 caratteri, lettere, numeri e punteggiatura semplice.
- Servono un titolo e un link https di una playlist o di un album di una fonte nota (e raggiungibile).

### /owner-radio blocca-parola

**Parole vietate nei titoli in tutto il bot.**

Parole vietate nei titoli, ovunque.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner-radio blocca-parola azione:Elenco`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Aggiungi, togli o elenco (testo) | scegli tra: Aggiungi, Togli, Elenco |
| `parola` | no | La parola (2-60 caratteri) (testo) | da 0 a 60 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner-radio paese

**Paese delle ricerche musicali (di base nessuno).**

Da che paese risultano le ricerche. `-` toglie il limite.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner-radio paese codice:IT`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | no | 2 lettere (es. IT); «-» toglie il limite (testo) | da 1 a 2 caratteri |

**Quando dice di no, o avvisa:**

- Questo comando è solo per il proprietario del bot.
- Nessun limite globale: i brani sono ascoltabili in tutto il mondo.

## Se la musica non va

### /owner-radio stato

**Quanti player musicali stanno suonando ora.**

Quanti canali stanno suonando.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner-radio stato`

### /owner-radio nodi

**Mostra i nodi Lavalink di ogni bot musicale (senza password).**

I collegamenti ai motori della musica.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner-radio nodi`

### /owner-radio riconnetti

**Ricollega i nodi Lavalink caduti.**

Ricollega quelli caduti.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner-radio riconnetti`

**Quando dice di no, o avvisa:**

- Aspetta un minuto tra due riconnessioni.

### /owner-radio log

**Coda del log del Lavalink locale (senza chiavi).**

Le ultime righe del registro del motore, senza chiavi.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner-radio log`

**Quando dice di no, o avvisa:**

- Il file di log non è impostato: scrivi il percorso in LAVALINK_LOG_FILE.
- Non riesco a leggere il file di log di Lavalink.

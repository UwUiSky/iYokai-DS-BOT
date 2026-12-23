<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-music-playlist.md)

# /music-playlist

Le **tue** playlist, che ti seguono in ogni server, e quelle del server, uguali per tutti.

18 comandi · Categoria: [Musica e radio](Comandi-Musica.md) · Guida: [Musica](Musica.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Creare e ascoltare](#creare-e-ascoltare)**

- [`/music-playlist salva`](#music-playlist-salva): Salva la coda del tuo canale come playlist.
- [`/music-playlist crea`](#music-playlist-crea): Crea una playlist vuota.
- [`/music-playlist carica`](#music-playlist-carica): Mette in coda una tua playlist salvata.
- [`/music-playlist elenco`](#music-playlist-elenco): Le tue playlist salvate, o i brani di una.

**[Modificare](#modificare)**

- [`/music-playlist aggiungi`](#music-playlist-aggiungi): Aggiunge un brano (o un link) a una tua playlist.
- [`/music-playlist togli`](#music-playlist-togli): Toglie un brano da una tua playlist.
- [`/music-playlist aggiorna`](#music-playlist-aggiorna): Rilegge il link da cui hai salvato una playlist.
- [`/music-playlist rinomina`](#music-playlist-rinomina): Cambia il nome di una tua playlist.
- [`/music-playlist elimina`](#music-playlist-elimina): Cancella una tua playlist salvata.

**[Condividere](#condividere)**

- [`/music-playlist condividi`](#music-playlist-condividi): Crea un codice per condividere una tua playlist.
- [`/music-playlist ricevi`](#music-playlist-ricevi): Salva una copia di una playlist condivisa con un codice.
- [`/music-playlist collabora`](#music-playlist-collabora): Chi può modificare una tua playlist.
- [`/music-playlist esporta`](#music-playlist-esporta): Scarica una tua playlist come file.
- [`/music-playlist importa`](#music-playlist-importa): Salva una playlist da un file esportato.

**[Playlist del server](#playlist-del-server)**

- [`/music-playlist server-elenco`](#music-playlist-server-elenco): Le playlist del server.
- [`/music-playlist server-carica`](#music-playlist-server-carica): Mette in coda una playlist del server.
- [`/music-playlist server-salva`](#music-playlist-server-salva): Salva la coda come playlist del server.
- [`/music-playlist server-elimina`](#music-playlist-server-elimina): Cancella una playlist del server.

## Creare e ascoltare

### /music-playlist salva

**Salva la coda del tuo canale come playlist.**

Salva la coda di adesso, o una playlist da un link. Se il nome esiste già la sostituisce.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music-playlist salva nome:studio`
- **Esempio:** `/music-playlist salva nome:studio link:https://open.spotify.com/playlist/…`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della playlist (se esiste già, viene sostituita) (testo) | da 1 a 50 caratteri |
| `link` | no | Un link https (di una playlist o di un brano) da salvare al posto della coda (testo) | da 1 a 300 caratteri |

**Quando dice di no, o avvisa:**

- La musica non è disponibile ora.
- C'è una partita di «indovina la canzone»: i titoli restano segreti fino alla fine.
- Non c'è niente da salvare: la coda è vuota.
- Serve un link che inizia con https:// (massimo 300 caratteri).
- Piano: aspetta qualche secondo prima di cercare un altro brano.

### /music-playlist crea

**Crea una playlist vuota.**

Una playlist vuota, da riempire.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music-playlist crea nome:studio`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della nuova playlist (testo) | da 1 a 50 caratteri |

### /music-playlist carica

**Mette in coda una tua playlist salvata.**

La mette in coda.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music-playlist carica nome:studio`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della playlist (testo) | da 1 a 50 caratteri |
| `di` | no | Il proprietario, per una playlist condivisa con te come collaboratore (membro) |  |

**Quando dice di no, o avvisa:**

- La musica non è disponibile ora.
- Non hai una playlist con questo nome.

### /music-playlist elenco

**Le tue playlist salvate, o i brani di una.**

Le tue playlist, o i brani di una con il loro numero.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music-playlist elenco nome:studio`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | no | Una playlist di cui vedere i brani (vuoto = l'elenco delle playlist) (testo) | da 1 a 50 caratteri |
| `pagina` | no | Pagina dei brani (da 1) (numero intero) | da 1 a 50 |
| `di` | no | Il proprietario, per una playlist condivisa con te come collaboratore (membro) |  |

**Quando dice di no, o avvisa:**

- Non hai playlist salvate. Mettine una in coda e salvala con il comando salva.
- Non hai una playlist con questo nome.

## Modificare

### /music-playlist aggiungi

**Aggiunge un brano (o un link) a una tua playlist.**

Un brano, o tutto un link. I doppioni si saltano.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music-playlist aggiungi nome:studio brano:shiki no uta`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della playlist (testo) | da 1 a 50 caratteri |
| `brano` | sì | Titolo o link del brano (testo) | da 1 a 300 caratteri |
| `di` | no | Il proprietario, se la playlist è sua e ti ha messo tra i collaboratori (membro) |  |

**Quando dice di no, o avvisa:**

- Piano: aspetta qualche secondo prima di cercare un altro brano.
- Non hai una playlist con questo nome.
- Nessun nodo Lavalink è collegato in questo momento per questo music bot. Riprova tra poco; se continua, avvisa lo staff del bot.
- Nessun risultato trovato per questa ricerca.

### /music-playlist togli

**Toglie un brano da una tua playlist.**

Toglie il brano con quel numero.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music-playlist togli nome:studio posizione:4`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della playlist (testo) | da 1 a 50 caratteri |
| `posizione` | sì | Numero del brano (lo vedi con /music-playlist elenco) (numero intero) | da 1 a 200 |
| `di` | no | Il proprietario, se la playlist è sua e ti ha messo tra i collaboratori (membro) |  |

### /music-playlist aggiorna

**Rilegge il link da cui hai salvato una playlist.**

Rilegge il link da cui l'avevi salvata: se la playlist originale è cambiata, cambia anche la tua.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music-playlist aggiorna nome:studio`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della playlist salvata da un link (testo) | da 1 a 50 caratteri |

**Quando dice di no, o avvisa:**

- Questa playlist non è stata salvata da un link: non c'è niente da rileggere.
- Piano: aspetta qualche secondo prima di cercare un altro brano.
- Nessun nodo Lavalink è collegato in questo momento per questo music bot. Riprova tra poco; se continua, avvisa lo staff del bot.
- Nessun risultato trovato per questa ricerca.

### /music-playlist rinomina

**Cambia il nome di una tua playlist.**

Cambia nome.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music-playlist rinomina nome:studio nuovo:concentrazione`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome attuale (testo) | da 1 a 50 caratteri |
| `nuovo` | sì | Nuovo nome (testo) | da 1 a 50 caratteri |

### /music-playlist elimina

**Cancella una tua playlist salvata.**

La cancella.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music-playlist elimina nome:studio`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della playlist (testo) | da 1 a 50 caratteri |

## Condividere

### /music-playlist condividi

**Crea un codice per condividere una tua playlist.**

Un codice di 8 caratteri: chi lo scrive in `ricevi` ne ha una **copia**. Il codice si può cambiare o togliere.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music-playlist condividi nome:studio`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della playlist (testo) | da 1 a 50 caratteri |
| `nuovo` | no | Crea un codice nuovo: il vecchio smette di valere (sì o no) |  |
| `revoca` | no | Togli il codice: nessuno potrà più usarlo (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non hai una playlist con questo nome.

### /music-playlist ricevi

**Salva una copia di una playlist condivisa con un codice.**

Salva la copia di una playlist condivisa.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music-playlist ricevi codice:AB12CD34`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | sì | Il codice di 8 caratteri che ti ha dato chi condivide la playlist (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Piano: aspetta qualche secondo prima di cercare un altro brano.
- Codice non valido o non più attivo.

### /music-playlist collabora

**Chi può modificare una tua playlist.**

Qualcuno può modificare la **stessa** playlist con te. Senza utente mostra chi può.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music-playlist collabora nome:studio utente:@Sara`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della tua playlist (testo) | da 1 a 50 caratteri |
| `utente` | no | La persona da aggiungere o togliere (membro) |  |
| `togli` | no | Togli la persona invece di aggiungerla (sì o no) |  |

**Quando dice di no, o avvisa:**

- Chi può modificare **…**: …
- Nessuno oltre a te può modificare **…**.

### /music-playlist esporta

**Scarica una tua playlist come file.**

La scarica come file, da tenere al sicuro.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music-playlist esporta nome:studio`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della playlist (testo) | da 1 a 50 caratteri |

**Quando dice di no, o avvisa:**

- Non hai una playlist con questo nome.

### /music-playlist importa

**Salva una playlist da un file esportato.**

Ricarica il file.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music-playlist importa file:(file) nome:studio`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `file` | sì | Il file .json esportato (file) |  |
| `nome` | sì | Nome da dare alla playlist (testo) | da 1 a 50 caratteri |

**Quando dice di no, o avvisa:**

- Il file supera … KB.
- Non riesco a leggere il file.

## Playlist del server

### /music-playlist server-elenco

**Le playlist del server.**

Quelle disponibili per tutti.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music-playlist server-elenco`

**Quando dice di no, o avvisa:**

- Il server non ha playlist salvate. Chi ha «Gestisci server» può salvarne una con `/music-playlist server-salva`.

### /music-playlist server-carica

**Mette in coda una playlist del server.**

La mette in coda.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music-playlist server-carica nome:serata`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della playlist del server (testo) | da 1 a 50 caratteri |

**Quando dice di no, o avvisa:**

- La musica non è disponibile ora.
- Il server non ha una playlist con questo nome.

### /music-playlist server-salva

**Salva la coda come playlist del server.**

Salva la coda come playlist del server. Serve «Gestire il server».

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music-playlist server-salva nome:serata`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della playlist del server (se esiste già, viene sostituita) (testo) | da 1 a 50 caratteri |

**Quando dice di no, o avvisa:**

- Per le playlist del server serve il permesso «Gestisci server».
- La musica non è disponibile ora.
- C'è una partita di «indovina la canzone»: i titoli restano segreti fino alla fine.
- Non c'è niente da salvare: la coda è vuota.
- Il server ha già … playlist: cancellane una prima di salvarne un'altra.

### /music-playlist server-elimina

**Cancella una playlist del server.**

La cancella. Serve «Gestire il server».

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/music-playlist server-elimina nome:serata`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della playlist del server (testo) | da 1 a 50 caratteri |

**Quando dice di no, o avvisa:**

- Per le playlist del server serve il permesso «Gestisci server».

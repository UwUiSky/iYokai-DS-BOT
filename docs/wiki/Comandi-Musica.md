<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

# Comandi: Musica e radio

65 comandi. Come si configura e si usa: [Musica e radio](Musica.md). Come leggere le schede: [Come si leggono i comandi](Come-si-leggono-i-comandi.md).

| Comando | Cosa fa |
|---|---|
| [`/music brano cerca`](#music-brano-cerca) | Cerca un brano e scegli tra 10 risultati. |
| [`/music brano karaoke`](#music-brano-karaoke) | Mostra le righe del brano mentre suona, a tempo. |
| [`/music brano ricomincia`](#music-brano-ricomincia) | Rifà partire da capo il brano in corso. |
| [`/music brano testo`](#music-brano-testo) | Mostra il testo del brano in corso. |
| [`/music brano vai-a`](#music-brano-vai-a) | Va a un punto del brano: 1:30, +0:30 avanti, -0:15 indietro. |
| [`/music coda anteprime`](#music-coda-anteprime) | Mette in coda i brani in anteprima dell'owner del bot. |
| [`/music coda cerca`](#music-coda-cerca) | Cerca un brano nella coda per titolo. |
| [`/music coda cima`](#music-coda-cima) | Porta un brano della coda in cima, subito dopo quello in corso. |
| [`/music coda miei`](#music-coda-miei) | Toglie dalla coda tutti i tuoi brani. |
| [`/music coda mostra`](#music-coda-mostra) | Mostra la coda di riproduzione. |
| [`/music coda pulisci`](#music-coda-pulisci) | Toglie dalla coda i brani di chi non e' piu' nel canale vocale. |
| [`/music coda ripristina`](#music-coda-ripristina) | Rimette in coda i brani salvati del tuo canale vocale (dopo un riavvio). |
| [`/music coda salta`](#music-coda-salta) | Toglie dalla coda un intervallo di posizioni e/o i brani di un utente. |
| [`/music coda salta-a`](#music-coda-salta-a) | Salta direttamente al brano numero N della coda. |
| [`/music coda sposta`](#music-coda-sposta) | Sposta un brano della coda in un'altra posizione. |
| [`/music coda subito`](#music-coda-subito) | Fa partire subito un brano della coda, saltando quello in corso. |
| [`/music coda svuota`](#music-coda-svuota) | Svuota la coda, senza toccare la traccia in riproduzione. |
| [`/music coda togli`](#music-coda-togli) | Toglie un brano dalla coda. |
| [`/music coda ultimo`](#music-coda-ultimo) | Toglie l'ultimo brano che hai messo in coda. |
| [`/music disconnect`](#music-disconnect) | Disconnette il music bot dal canale vocale. |
| [`/music genere`](#music-genere) | Scegli una playlist per genere dal menu. |
| [`/music history`](#music-history) | Mostra gli ultimi brani già suonati. |
| [`/music join`](#music-join) | Fa entrare il music bot nel tuo canale, senza suonare. |
| [`/music loop queue`](#music-loop-queue) | Attiva/disattiva la ripetizione dell'intera coda. |
| [`/music loop track`](#music-loop-track) | Attiva/disattiva la ripetizione della traccia corrente. |
| [`/music nonstop off`](#music-nonstop-off) | Disattiva il loop continuo. |
| [`/music nonstop on`](#music-nonstop-on) | Attiva il loop continuo sulla coda attuale. |
| [`/music nowplaying`](#music-nowplaying) | Mostra la traccia in riproduzione con una barra di avanzamento. |
| [`/music pause`](#music-pause) | Mette in pausa la riproduzione. |
| [`/music play`](#music-play) | Riproduce una canzone o playlist. |
| [`/music previous`](#music-previous) | Torna al brano precedente. |
| [`/music radio`](#music-radio) | Cerca una radio da tutto il mondo e la mette in coda. |
| [`/music resume`](#music-resume) | Riprende la riproduzione in pausa. |
| [`/music shuffle`](#music-shuffle) | Mescola l'ordine delle tracce in coda. |
| [`/music skip`](#music-skip) | Salta la traccia in riproduzione. |
| [`/music stop`](#music-stop) | Ferma la riproduzione e svuota la coda. |
| [`/music suono`](#music-suono) | Fa partire un effetto sonoro nel tuo canale vocale. |
| [`/music suono-altri`](#music-suono-altri) | Scegli un suono dalle soundboard di altri server e mandalo in vocale. |
| [`/music suono-ferma`](#music-suono-ferma) | Ferma il suono appena partito nel tuo canale vocale. |
| [`/music volume down`](#music-volume-down) | Diminuisce il volume. |
| [`/music volume set`](#music-volume-set) | Imposta il volume a un valore specifico (0-200). |
| [`/music volume up`](#music-volume-up) | Aumenta il volume. |
| [`/music-playlist aggiorna`](#music-playlist-aggiorna) | Rilegge il link da cui hai salvato una playlist. |
| [`/music-playlist aggiungi`](#music-playlist-aggiungi) | Aggiunge un brano (o un link) a una tua playlist. |
| [`/music-playlist carica`](#music-playlist-carica) | Mette in coda una tua playlist salvata. |
| [`/music-playlist collabora`](#music-playlist-collabora) | Chi può modificare una tua playlist. |
| [`/music-playlist condividi`](#music-playlist-condividi) | Crea un codice per condividere una tua playlist. |
| [`/music-playlist crea`](#music-playlist-crea) | Crea una playlist vuota. |
| [`/music-playlist elenco`](#music-playlist-elenco) | Le tue playlist salvate, o i brani di una. |
| [`/music-playlist elimina`](#music-playlist-elimina) | Cancella una tua playlist salvata. |
| [`/music-playlist esporta`](#music-playlist-esporta) | Scarica una tua playlist come file. |
| [`/music-playlist importa`](#music-playlist-importa) | Salva una playlist da un file esportato. |
| [`/music-playlist ricevi`](#music-playlist-ricevi) | Salva una copia di una playlist condivisa con un codice. |
| [`/music-playlist rinomina`](#music-playlist-rinomina) | Cambia il nome di una tua playlist. |
| [`/music-playlist salva`](#music-playlist-salva) | Salva la coda del tuo canale come playlist. |
| [`/music-playlist server-carica`](#music-playlist-server-carica) | Mette in coda una playlist del server. |
| [`/music-playlist server-elenco`](#music-playlist-server-elenco) | Le playlist del server. |
| [`/music-playlist server-elimina`](#music-playlist-server-elimina) | Cancella una playlist del server. |
| [`/music-playlist server-salva`](#music-playlist-server-salva) | Salva la coda come playlist del server. |
| [`/music-playlist togli`](#music-playlist-togli) | Toglie un brano da una tua playlist. |
| [`/admin-musica canale-richieste`](#admin-musica-canale-richieste) | Canale dove si scrive un titolo per metterlo in coda, con il player. |
| [`/admin-musica impostazioni`](#admin-musica-impostazioni) | Cambia le impostazioni musicali del server. |
| [`/admin-musica riepilogo`](#admin-musica-riepilogo) | Mostra tutte le impostazioni musicali del server. |
| [`/admin-musica suono-condividi`](#admin-musica-suono-condividi) | Scegli se i suoni del server si usano in altri server e viceversa. |
| [`/admin-musica suono-ruoli`](#admin-musica-suono-ruoli) | Chi può usare un suono: ruoli consentiti o vietati. |

## music

### /music brano cerca

Cerca un brano e scegli tra 10 risultati.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music brano cerca testo:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | sì | Titolo o artista da cercare (testo) | da 2 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Qui si cerca per titolo o artista. Per un link usa `/music play`.
- Aspetta … secondi prima di una nuova ricerca.
- Nessun nodo Lavalink è collegato in questo momento per questo music bot. Riprova tra poco; se continua, avvisa lo staff del bot.
- Nessun risultato trovato per questa ricerca.

### /music brano karaoke

Mostra le righe del brano mentre suona, a tempo.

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

### /music brano ricomincia

Rifà partire da capo il brano in corso.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music brano ricomincia`

**Quando dice di no, o avvisa:**

- Non c'è nessuna traccia in riproduzione.
- Questo brano è una diretta: non si può cambiare punto.

### /music brano testo

Mostra il testo del brano in corso.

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

### /music brano vai-a

Va a un punto del brano: 1:30, +0:30 avanti, -0:15 indietro.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music brano vai-a punto:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `punto` | sì | Minuti e secondi (1:30), oppure con + o - per muoversi dal punto attuale (testo) | da 1 a 12 caratteri |

**Quando dice di no, o avvisa:**

- Punto non valido. Scrivi minuti e secondi (1:30), oppure + o - per muoverti dal punto attuale (+0:30, -0:15).
- Non c'è nessuna traccia in riproduzione.
- Questo brano è una diretta: non si può cambiare punto.

### /music coda anteprime

Mette in coda i brani in anteprima dell'owner del bot.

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

### /music coda cerca

Cerca un brano nella coda per titolo.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music coda cerca testo:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | sì | Parte del titolo da cercare (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Nessun brano in coda contiene questo testo.
- Non sono connesso a nessun canale vocale.

### /music coda cima

Porta un brano della coda in cima, subito dopo quello in corso.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music coda cima posizione:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `posizione` | sì | Posizione del brano in coda (da 1) (numero intero) | da 1 a 10000 |

**Quando dice di no, o avvisa:**

- Quella posizione non esiste: la coda ha … brani.
- Puoi toccare solo i brani che hai messo tu. DJ e staff possono toccare tutti.

### /music coda miei

Toglie dalla coda tutti i tuoi brani.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music coda miei`

**Quando dice di no, o avvisa:**

- Non hai nessun brano in coda.

### /music coda mostra

Mostra la coda di riproduzione.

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

### /music coda pulisci

Toglie dalla coda i brani di chi non e' piu' nel canale vocale.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music coda pulisci`

**Quando dice di no, o avvisa:**

- Questo comando richiede il permesso «Gestisci server».
- Non riesco a leggere chi è nel canale vocale: non ho tolto niente dalla coda. Riprova tra poco.
- Non sono connesso a nessun canale vocale.

### /music coda ripristina

Rimette in coda i brani salvati del tuo canale vocale (dopo un riavvio).

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music coda ripristina`

**Quando dice di no, o avvisa:**

- Il server non salva la coda: chi ha «Gestisci server» può accenderlo con ``/admin-musica impostazioni` coda-salvata:sì`.
- Non c'è nessuna coda salvata per questo canale vocale.
- Devi essere in un canale vocale per usare questo comando.

### /music coda salta

Toglie dalla coda un intervallo di posizioni e/o i brani di un utente.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music coda salta`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `da` | no | Prima posizione da togliere (da 1) (numero intero) | da 1 a 10000 |
| `a` | no | Ultima posizione da togliere (compresa) (numero intero) | da 1 a 10000 |
| `utente` | no | Togli solo i brani messi da questo utente (membro) |  |

**Quando dice di no, o avvisa:**

- Questo comando richiede il permesso «Gestisci server».
- Indica almeno un'opzione: da, a oppure utente.
- Non sono connesso a nessun canale vocale.

### /music coda salta-a

Salta direttamente al brano numero N della coda.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music coda salta-a numero:10`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Posizione nella coda (1 = il prossimo brano) (numero intero) | da 1 a 10000 |

**Quando dice di no, o avvisa:**

- La coda ha … brani: il numero … non c'è.
- Non sono connesso a nessun canale vocale.

### /music coda sposta

Sposta un brano della coda in un'altra posizione.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music coda sposta da:10 a:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `da` | sì | Posizione attuale del brano (da 1) (numero intero) | da 1 a 10000 |
| `a` | sì | Nuova posizione (da 1) (numero intero) | da 1 a 10000 |

**Quando dice di no, o avvisa:**

- Quella posizione non esiste: la coda ha … brani.
- Puoi toccare solo i brani che hai messo tu. DJ e staff possono toccare tutti.

### /music coda subito

Fa partire subito un brano della coda, saltando quello in corso.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music coda subito posizione:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `posizione` | sì | Posizione del brano in coda (da 1) (numero intero) | da 1 a 10000 |

**Quando dice di no, o avvisa:**

- Far partire subito un brano interrompe quello in corso: lo fanno solo i DJ, lo staff o chi è solo nel canale.
- Quella posizione non esiste: la coda ha … brani.
- Puoi toccare solo i brani che hai messo tu. DJ e staff possono toccare tutti.

### /music coda svuota

Svuota la coda, senza toccare la traccia in riproduzione.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music coda svuota`

**Quando dice di no, o avvisa:**

- Non sono connesso a nessun canale vocale.
- La coda è già vuota.
- Devi essere in un canale vocale per usare questo comando.

### /music coda togli

Toglie un brano dalla coda.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music coda togli posizione:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `posizione` | sì | Posizione del brano in coda (da 1) (numero intero) | da 1 a 10000 |

**Quando dice di no, o avvisa:**

- Quella posizione non esiste: la coda ha … brani.
- Puoi toccare solo i brani che hai messo tu. DJ e staff possono toccare tutti.

### /music coda ultimo

Toglie l'ultimo brano che hai messo in coda.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music coda ultimo`

**Quando dice di no, o avvisa:**

- Non hai nessun brano in coda.

### /music disconnect

Disconnette il music bot dal canale vocale.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music disconnect`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non sono connesso a nessun canale vocale.
- Devi essere in un canale vocale per usare questo comando.

### /music genere

Scegli una playlist per genere dal menu.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music genere`

**Quando dice di no, o avvisa:**

- L'owner non ha ancora scelto nessuna playlist per genere.

### /music history

Mostra gli ultimi brani già suonati.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music history`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- C'è una partita di «indovina la canzone»: i titoli restano segreti fino alla fine.
- Non è ancora stato suonato nessun brano prima di questo.
- Non sono connesso a nessun canale vocale.

### /music join

Fa entrare il music bot nel tuo canale, senza suonare.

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

### /music loop queue

Attiva/disattiva la ripetizione dell'intera coda.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music loop queue`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non sono connesso a nessun canale vocale.
- Devi essere in un canale vocale per usare questo comando.

### /music loop track

Attiva/disattiva la ripetizione della traccia corrente.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music loop track`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non sono connesso a nessun canale vocale.
- Devi essere in un canale vocale per usare questo comando.

### /music nonstop off

Disattiva il loop continuo.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music nonstop off`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non sono connesso a nessun canale vocale.
- Devi essere in un canale vocale per usare questo comando.

### /music nonstop on

Attiva il loop continuo sulla coda attuale.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music nonstop on`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non sono connesso a nessun canale vocale.
- Loop continuo attivato sulla coda attuale. Se il canale resta vuoto esco comunque: restare 24/7 senza ascoltatori è una funzione premium.
- Devi essere in un canale vocale per usare questo comando.

### /music nowplaying

Mostra la traccia in riproduzione con una barra di avanzamento.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music nowplaying`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- C'è una partita di «indovina la canzone»: i titoli restano segreti fino alla fine.
- Nessuna traccia in riproduzione.
- Annuncio in onda: …
- Devi essere in un canale vocale per usare questo comando.

### /music pause

Mette in pausa la riproduzione.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music pause`
- **Scorciatoia:** `/pause`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non c'è nessuna traccia in riproduzione.
- Devi essere in un canale vocale per usare questo comando.

### /music play

Riproduce una canzone o playlist.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music play`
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

### /music previous

Torna al brano precedente.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music previous`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non c'è un brano precedente.
- Non sono connesso a nessun canale vocale.

### /music radio

Cerca una radio da tutto il mondo e la mette in coda.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music radio nome:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Parte del nome della stazione (2-60 caratteri) (testo) | da 2 a 60 caratteri |

**Quando dice di no, o avvisa:**

- Scrivi da 2 a 60 caratteri, su una riga sola.
- Aspetta … secondi prima di cercare un'altra radio.
- L'elenco delle radio non risponde adesso. Riprova tra poco.
- Nessuna radio trovata per «…».

### /music resume

Riprende la riproduzione in pausa.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music resume`
- **Scorciatoia:** `/resume`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non c'è nessuna riproduzione in pausa.
- Devi essere in un canale vocale per usare questo comando.

### /music shuffle

Mescola l'ordine delle tracce in coda.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music shuffle`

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

### /music skip

Salta la traccia in riproduzione.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music skip`
- **Scorciatoia:** `/skip`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non c'è nessuna traccia in riproduzione.
- Devi essere in un canale vocale per usare questo comando.

### /music stop

Ferma la riproduzione e svuota la coda.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music stop`
- **Scorciatoia:** `/stop`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non sono connesso a nessun canale vocale.
- Devi essere in un canale vocale per usare questo comando.

### /music suono

Fa partire un effetto sonoro nel tuo canale vocale.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music suono nome:testo`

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

Scegli un suono dalle soundboard di altri server e mandalo in vocale.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music suono-altri`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `cerca` | no | Una parte del nome del suono (massimo 50 caratteri) (testo) | da 1 a 50 caratteri |

**Quando dice di no, o avvisa:**

- Nessun suono disponibile: i server devono aver scelto di mettere a disposizione i loro suoni (`/admin-musica suono-condividi`) e il bot deve essere presente.

### /music suono-ferma

Ferma il suono appena partito nel tuo canale vocale.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music suono-ferma`

**Quando dice di no, o avvisa:**

- La musica non è disponibile ora.

### /music volume down

Diminuisce il volume.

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

### /music volume set

Imposta il volume a un valore specifico (0-200).

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music volume set level:10`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `level` | sì | Livello del volume, da 0 a 200 (numero intero) | da 0 a 200 |

**Quando dice di no, o avvisa:**

- Non sono connesso a nessun canale vocale.
- Devi essere in un canale vocale per usare questo comando.

### /music volume up

Aumenta il volume.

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

## music-playlist

### /music-playlist aggiorna

Rilegge il link da cui hai salvato una playlist.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music-playlist aggiorna nome:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della playlist salvata da un link (testo) | da 1 a 50 caratteri |

**Quando dice di no, o avvisa:**

- Questa playlist non è stata salvata da un link: non c'è niente da rileggere.
- Piano: aspetta qualche secondo prima di cercare un altro brano.
- Nessun nodo Lavalink è collegato in questo momento per questo music bot. Riprova tra poco; se continua, avvisa lo staff del bot.
- Nessun risultato trovato per questa ricerca.

### /music-playlist aggiungi

Aggiunge un brano (o un link) a una tua playlist.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music-playlist aggiungi nome:testo brano:testo`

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

### /music-playlist carica

Mette in coda una tua playlist salvata.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music-playlist carica nome:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della playlist (testo) | da 1 a 50 caratteri |
| `di` | no | Il proprietario, per una playlist condivisa con te come collaboratore (membro) |  |

**Quando dice di no, o avvisa:**

- La musica non è disponibile ora.
- Non hai una playlist con questo nome.

### /music-playlist collabora

Chi può modificare una tua playlist.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music-playlist collabora nome:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della tua playlist (testo) | da 1 a 50 caratteri |
| `utente` | no | La persona da aggiungere o togliere (membro) |  |
| `togli` | no | Togli la persona invece di aggiungerla (sì o no) |  |

**Quando dice di no, o avvisa:**

- Chi può modificare **…**: …
- Nessuno oltre a te può modificare **…**.

### /music-playlist condividi

Crea un codice per condividere una tua playlist.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music-playlist condividi nome:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della playlist (testo) | da 1 a 50 caratteri |
| `nuovo` | no | Crea un codice nuovo: il vecchio smette di valere (sì o no) |  |
| `revoca` | no | Togli il codice: nessuno potrà più usarlo (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non hai una playlist con questo nome.

### /music-playlist crea

Crea una playlist vuota.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music-playlist crea nome:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della nuova playlist (testo) | da 1 a 50 caratteri |

### /music-playlist elenco

Le tue playlist salvate, o i brani di una.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music-playlist elenco`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | no | Una playlist di cui vedere i brani (vuoto = l'elenco delle playlist) (testo) | da 1 a 50 caratteri |
| `pagina` | no | Pagina dei brani (da 1) (numero intero) | da 1 a 50 |
| `di` | no | Il proprietario, per una playlist condivisa con te come collaboratore (membro) |  |

**Quando dice di no, o avvisa:**

- Non hai playlist salvate. Mettine una in coda e salvala con il comando salva.
- Non hai una playlist con questo nome.

### /music-playlist elimina

Cancella una tua playlist salvata.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music-playlist elimina nome:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della playlist (testo) | da 1 a 50 caratteri |

### /music-playlist esporta

Scarica una tua playlist come file.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music-playlist esporta nome:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della playlist (testo) | da 1 a 50 caratteri |

**Quando dice di no, o avvisa:**

- Non hai una playlist con questo nome.

### /music-playlist importa

Salva una playlist da un file esportato.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music-playlist importa file:(file) nome:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `file` | sì | Il file .json esportato (file) |  |
| `nome` | sì | Nome da dare alla playlist (testo) | da 1 a 50 caratteri |

**Quando dice di no, o avvisa:**

- Il file supera … KB.
- Non riesco a leggere il file.

### /music-playlist ricevi

Salva una copia di una playlist condivisa con un codice.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music-playlist ricevi codice:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | sì | Il codice di 8 caratteri che ti ha dato chi condivide la playlist (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Piano: aspetta qualche secondo prima di cercare un altro brano.
- Codice non valido o non più attivo.

### /music-playlist rinomina

Cambia il nome di una tua playlist.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music-playlist rinomina nome:testo nuovo:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome attuale (testo) | da 1 a 50 caratteri |
| `nuovo` | sì | Nuovo nome (testo) | da 1 a 50 caratteri |

### /music-playlist salva

Salva la coda del tuo canale come playlist.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music-playlist salva nome:testo`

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

### /music-playlist server-carica

Mette in coda una playlist del server.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music-playlist server-carica nome:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della playlist del server (testo) | da 1 a 50 caratteri |

**Quando dice di no, o avvisa:**

- La musica non è disponibile ora.
- Il server non ha una playlist con questo nome.

### /music-playlist server-elenco

Le playlist del server.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music-playlist server-elenco`

**Quando dice di no, o avvisa:**

- Il server non ha playlist salvate. Chi ha «Gestisci server» può salvarne una con `/music-playlist server-salva`.

### /music-playlist server-elimina

Cancella una playlist del server.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music-playlist server-elimina nome:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della playlist del server (testo) | da 1 a 50 caratteri |

**Quando dice di no, o avvisa:**

- Per le playlist del server serve il permesso «Gestisci server».

### /music-playlist server-salva

Salva la coda come playlist del server.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music-playlist server-salva nome:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della playlist del server (se esiste già, viene sostituita) (testo) | da 1 a 50 caratteri |

**Quando dice di no, o avvisa:**

- Per le playlist del server serve il permesso «Gestisci server».
- La musica non è disponibile ora.
- C'è una partita di «indovina la canzone»: i titoli restano segreti fino alla fine.
- Non c'è niente da salvare: la coda è vuota.
- Il server ha già … playlist: cancellane una prima di salvarne un'altra.

### /music-playlist togli

Toglie un brano da una tua playlist.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/music-playlist togli nome:testo posizione:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della playlist (testo) | da 1 a 50 caratteri |
| `posizione` | sì | Numero del brano (lo vedi con /music-playlist elenco) (numero intero) | da 1 a 200 |
| `di` | no | Il proprietario, se la playlist è sua e ti ha messo tra i collaboratori (membro) |  |

## admin-musica

### /admin-musica canale-richieste

Canale dove si scrive un titolo per metterlo in coda, con il player.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-musica canale-richieste`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Canale testuale delle richieste (canale) | tipo: testo, annunci |
| `disattiva` | no | Togli il canale (sì o no) |  |

**Quando dice di no, o avvisa:**

- Canale delle richieste: <#…>.
- Nessun canale delle richieste. Indica `canale` per sceglierne uno.
- Mi servono i permessi Vedi canale, Invia messaggi e Incorpora link in ….
- Non riesco a scrivere in quel canale.

### /admin-musica impostazioni

Cambia le impostazioni musicali del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-musica impostazioni`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `volume_massimo` | no | Volume massimo permesso (0-200) (numero intero) | da 0 a 200 |
| `durata_massima` | no | Durata massima di un brano in minuti (0 = nessun limite) (numero intero) | da 0 a 1440 |
| `resta_a_coda_finita` | no | A coda finita il bot resta nel canale invece di uscire (sì o no) |  |
| `canale_vocale` | no | Permetti la musica solo in questo canale vocale (canale) | tipo: vocale |
| `tutti_i_canali` | no | Togli la restrizione: la musica è permessa in ogni canale vocale (sì o no) |  |
| `attesa_uscita` | no | Minuti di attesa prima di uscire a coda finita (0 = predefinita) (numero intero) | da 0 a 60 |
| `parole_vietate` | no | Parole non ammesse nei titoli, separate da virgola; «-» toglie l'elenco (testo) | da 0 a 300 caratteri |
| `solo_siti_conosciuti` | no | Accetta solo link di siti conosciuti (sì o no) |  |
| `ricerca_predefinita` | no | Dove cercare un titolo scritto senza link (i link vincono sempre) (testo) | scegli tra: Automatica (YouTube, poi SoundCloud), YouTube, SoundCloud, Spotify, Apple Music, Deezer, Tidal |
| `coda` | no | Ordine dei brani: normale (come arrivano) o equa (a giro tra gli utenti) (testo) | scegli tra: Normale (come arrivano), Equa (a giro tra gli utenti) |
| `annunci` | no | Annuncia nel canale scelto il brano che parte (spenti di base) (sì o no) |  |
| `canale_annunci` | no | Canale dove mandare gli annunci «ora in riproduzione» (canale) | tipo: testo, annunci |
| `playlist_di_riserva` | no | Playlist del server che parte quando la coda finisce («-» la toglie) (testo) | da 1 a 50 caratteri |
| `playlist_del_giorno` | no | Tiene la playlist «Oggi» con i brani suonati nel giorno (sì o no) |  |
| `coda_salvata` | no | Salva la coda per ritrovarla dopo un riavvio (/music coda ripristina) (sì o no) |  |
| `prezzo_jukebox` | no | Monete per mettere un brano in coda, alla cassa del server (0 = spento) (numero intero) | da 0 a 100000 |
| `modalita_dj` | no | Solo DJ, staff o chi è solo nel canale comandano coda e player (spenta di base) (sì o no) |  |
| `ruolo_dj` | no | Ruolo dei DJ (ruolo) |  |
| `togli_ruolo_dj` | no | Togli il ruolo DJ (sì o no) |  |
| `voto_salto` | no | Percentuale degli ascoltatori che serve per saltare un brano (1-100, di base 50) (numero intero) | da 1 a 100 |
| `pausa_canale_vuoto` | no | Metti in pausa quando nel canale non resta nessuno, riprendi al rientro (sì o no) |  |
| `stato_bot` | no | Mostra il titolo del brano come stato dei music bot (sì o no) |  |
| `paese` | no | Paese delle ricerche (2 lettere, es. TR): scarta i brani non ascoltabili; «-» toglie il filtro (testo) | da 1 a 2 caratteri |
| `solo_audio` | no | Nelle ricerche per titolo, prima le versioni senza «video ufficiale» (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non hai cambiato nulla: indica almeno un'opzione. Per vedere i valori attuali usa `/admin-musica riepilogo`.

### /admin-musica riepilogo

Mostra tutte le impostazioni musicali del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-musica riepilogo`

### /admin-musica suono-condividi

Scegli se i suoni del server si usano in altri server e viceversa.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-musica suono-condividi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `condividi` | no | Gli altri server possono usare i suoni della tua soundboard (di base no) (sì o no) |  |
| `usa_esterni` | no | I tuoi membri possono usare i suoni di altri server (di base sì) (sì o no) |  |

### /admin-musica suono-ruoli

Chi può usare un suono: ruoli consentiti o vietati.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-musica suono-ruoli suono:testo modo:Consenti a questo ruolo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `suono` | sì | Il suono (testo) | da 1 a 100 caratteri |
| `modo` | sì | Cosa fare (testo) | scegli tra: Consenti a questo ruolo, Vieta a questo ruolo, Togli il ruolo dall'elenco, Mostra l'elenco |
| `ruolo` | no | Il ruolo (non serve per «Mostra») (ruolo) |  |

**Quando dice di no, o avvisa:**

- Suono non trovato: sceglilo dall'elenco.
- Scegli anche il ruolo.
- Non si può usare @everyone: scegli un ruolo vero.
- Questo suono ha già … ruoli: togline uno prima.

<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-music.md)

# /admin-musica

Le regole della musica nel server.

5 comandi · Categoria: [Musica e radio](Comandi-Musica.md) · Guida: [Musica](Musica.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Impostazioni](#impostazioni)**

- [`/admin-musica impostazioni`](#admin-musica-impostazioni): Cambia le impostazioni musicali del server.
- [`/admin-musica riepilogo`](#admin-musica-riepilogo): Mostra tutte le impostazioni musicali del server.
- [`/admin-musica canale-richieste`](#admin-musica-canale-richieste): Canale dove si scrive un titolo per metterlo in coda, con il player.

**[Effetti sonori](#effetti-sonori)**

- [`/admin-musica suono-ruoli`](#admin-musica-suono-ruoli): Chi può usare un suono: ruoli consentiti o vietati.
- [`/admin-musica suono-condividi`](#admin-musica-suono-condividi): Scegli se i suoni del server si usano in altri server e viceversa.

## Impostazioni

### /admin-musica impostazioni

**Cambia le impostazioni musicali del server.**

Volume massimo, durata massima di un brano, in quale vocale si può suonare, parole vietate, siti permessi, cosa fare a coda finita, dove annunciare i brani. Cambia solo ciò che scrivi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-musica impostazioni volume_massimo:100 durata_massima:15`
- **Esempio:** `/admin-musica impostazioni canale_vocale:#Musica resta_a_coda_finita:True`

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

**Mostra tutte le impostazioni musicali del server.**

Tutte le impostazioni in una schermata.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-musica riepilogo`

### /admin-musica canale-richieste

**Canale dove si scrive un titolo per metterlo in coda, con il player.**

Un canale dove basta **scrivere il titolo** per metterlo in coda, con il lettore sempre in vista. Serve «Gestire i messaggi», così il bot lo tiene pulito.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-musica canale-richieste canale:#richieste-musica`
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

## Effetti sonori

### /admin-musica suono-ruoli

**Chi può usare un suono: ruoli consentiti o vietati.**

Chi può usare un suono.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-musica suono-ruoli suono:quack modo:Vieta a questo ruolo ruolo:@Nuovo`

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

### /admin-musica suono-condividi

**Scegli se i suoni del server si usano in altri server e viceversa.**

Se gli altri server possono usare i vostri suoni, e i tuoi membri i loro.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-musica suono-condividi condividi:True usa_esterni:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `condividi` | no | Gli altri server possono usare i suoni della tua soundboard (di base no) (sì o no) |  |
| `usa_esterni` | no | I tuoi membri possono usare i suoni di altri server (di base sì) (sì o no) |  |

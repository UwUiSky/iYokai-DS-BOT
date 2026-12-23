🇬🇧 [Read this page in English](Music.md)

# Musica e radio

Tutti i comandi: [Comandi della musica](Comandi-Musica.md).

## Come funziona

iYokai non entra in vocale: comanda **cinque bot musicali** (iYokai Music 1-5). Così nello stesso server la musica può suonare in cinque canali vocali diversi nello stesso momento.

## Come si configura

1. Invita nel server almeno **un** bot musicale. Ogni bot invitato è un canale in più che può suonare. I link sono nel riepilogo di `/admin-bot setup guidato`.
2. Accendi il modulo **Music** con `/admin-bot setup attiva`.
3. Dai ai bot musicali **Connettersi** e **Parlare** nei canali vocali.
4. `/admin-musica impostazioni`: volume massimo, durata massima, canale vocale obbligato, uscita automatica…
5. `/admin-musica riepilogo` per vedere tutto.

## Usarla

Entra in vocale, poi:

| Vuoi | Comando |
|---|---|
| mettere un brano, un link o una playlist | `/play` (o `/music play`) |
| scegliere tra 10 risultati | `/music brano cerca` |
| vedere, spostare, togliere dalla coda | `/music coda mostra`, `/music coda sposta`, `/music coda togli` |
| pausa, salta, ferma | `/pause`, `/skip`, `/stop` |
| ripetere | `/music loop track`, `/music loop queue` |
| il testo | `/music brano testo`, `/music brano karaoke` |
| una radio dal mondo | `/music radio` |
| le tue playlist | `/music-playlist salva`, `/music-playlist carica` |
| un effetto sonoro | `/music suono` |

Fonti: YouTube, SoundCloud, Spotify, Apple Music, Deezer, Tidal, Bandcamp, Vimeo, Twitch e file allegati. Quali sono accese lo decide il proprietario del bot. Di Spotify, Apple Music, Deezer e Tidal si legge il **titolo** e si cerca lo stesso brano dove si può ascoltare.

## Il canale delle richieste

`/admin-musica canale-richieste`: in quel canale basta scrivere un titolo. Un messaggio sempre aggiornato fa da lettore, con i bottoni pausa, salta, stop, mescola e ripeti.

## Chi comanda

- Di base chiunque sia nel canale. Per saltare il brano di un altro serve il voto di metà degli ascoltatori (`voto_salto`).
- **Modalità DJ** (`modalita_dj`): coda e lettore li comanda solo chi ha il ruolo DJ, lo staff, o chi è da solo nel canale.
- **Coda equa** (`coda`): i brani si alternano tra le persone, così nessuno la riempie da solo.
- **Jukebox** (`prezzo_jukebox`): ogni brano costa monete, che vanno alla cassa del server.

## Cosa non fa

- Non scarica e non regala brani: li suona soltanto.
- Non suona senza qualcuno nel canale: va in pausa quando resta vuoto e riprende al rientro.
- Con cinque canali già occupati, il sesto deve aspettare.
- Un brano bloccato nel paese del server può non partire: si prova un'altra versione, ma non sempre c'è.

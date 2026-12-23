# Mappa dei documenti

| Cartella | Per chi | Cosa c'è |
|---|---|---|
| [`wiki/`](wiki/Home.md) | chi usa il bot | ogni funzione, canale, ruolo, permesso e comando, in italiano e in [inglese](wiki/Home-EN.md). Si parte dall'[indice](wiki/Indice.md) |
| [`guide/`](guide/LEGGIMI.md) | chi lo installa | da zero all'avvio, compilare Desktop, Android, anticheat e sito |
| [`comandi/`](comandi/it.md) | tutti | l'elenco secco dei comandi, un file per lingua |
| `sviluppo/` | chi scrive il codice | vedi sotto |

## Sviluppo

| File | Cosa c'è |
|---|---|
| [DA_FARE.md](sviluppo/DA_FARE.md) | cosa resta da fare |
| [DECISIONI.md](sviluppo/DECISIONI.md) | le scelte prese, con la data. Nel codice si citano come «D123» |
| [LIMITI.md](sviluppo/LIMITI.md) | limiti di Discord e delle librerie, con la lista di controllo |
| [VERIFICA_LIVE.md](sviluppo/VERIFICA_LIVE.md) | le prove da fare su Discord |
| [COLLAUDO.md](sviluppo/COLLAUDO.md) | lo strumento che le propone una per una |
| [REGOLE_PROVE_DAL_VIVO.md](sviluppo/REGOLE_PROVE_DAL_VIVO.md) | regole per segreti e prove vere |
| [PANNELLO_COPERTURA.md](sviluppo/PANNELLO_COPERTURA.md) | quali impostazioni ci sono nel pannello |
| [CONTRATTO_API_AC.md](sviluppo/CONTRATTO_API_AC.md) | come anticheat e bot si parlano |
| [INTENT_PRIVILEGIATI.md](sviluppo/INTENT_PRIVILEGIATI.md) | testi per la richiesta a Discord |
| [servizi_ai](sviluppo/servizi_ai.md), [servizi_gif](sviluppo/servizi_gif.md), [servizi_giochi](sviluppo/servizi_giochi.md), [servizi_nsfw](sviluppo/servizi_nsfw.md) | limiti e condizioni dei servizi esterni |
| [music-lavalink](sviluppo/music-lavalink.md), [immagini-sandbox](sviluppo/immagini-sandbox.md), [verifica_vpn](sviluppo/verifica_vpn.md), [parole_bandite](sviluppo/parole_bandite.md) | come funzionano queste parti |

## Vicino al codice

[Cartelle di `core/`](../core/LEGGIMI.md) · [Desktop](../desktop/README.md) · [Firma del Desktop](../desktop/costruzione/FIRMA.md) · [Firma del driver](../ac_driver/docs/FIRMA_DRIVER.md) · [Servizio di sistema](../deploy/systemd/README.md) · [PostgreSQL](../deploy/postgres/README.md) · [Lavalink](../deploy/lavalink/README.md)

## Cosa si scrive a mano e cosa no

`comandi/` e le pagine della wiki che iniziano con «Pagina generata» si rifanno con uno script: [guida 12](guide/12-prove.md). Le pagine inglesi della wiki nascono da `scripts/wiki_testi/en/`. Tutto il resto è scritto a mano.

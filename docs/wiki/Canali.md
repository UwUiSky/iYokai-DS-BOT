🇬🇧 [Read this page in English](Channels.md)

# Canali

Quali canali usa il bot, con quale comando si scelgono e che permessi vogliono. Nessuno è obbligatorio: senza canale, quella funzione resta ferma o risponde dove l'hai chiamata.

In ogni canale scelto il bot deve poter **vedere, scrivere e incorporare link**. Per i canali dello staff togli «Vedere il canale» a `@everyone`.

## Canali dello staff (privati)

| Canale | Comando | Cosa ci arriva |
|---|---|---|
| Log | `/admin-log crea-canali`, `/admin-log crea-forum` o `/admin-log canale` | ingressi, messaggi cancellati, vocali, impostazioni, sanzioni |
| Un solo evento da parte | `/admin-log rotta` | per esempio solo i ban |
| Segnalazioni | `/admin-bot-config canale-report` | `/utility report` e il menu «Segnala messaggio» |
| Allarmi di sicurezza | `/admin-sicurezza-antiraid alert-channel` | raid e attacchi (anti-raid e anti-nuke) |
| Allarmi dell'anti-nuke da parte | `/admin-sicurezza-antinuke canale-allarmi` | anche un forum |
| Azioni AutoMod | `/admin-automod log-channel` | cosa è stato cancellato e perché |
| Tentativi di verifica | `/admin-sicurezza-verifica setup`, opzione `log_channel` | riusciti e falliti |
| Appelli ai ban | `/mod-ban appelli canale` | con i bottoni Accetta e Rifiuta |
| Archivio dei ticket | `/admin-ticket archivio` | la copia di ogni ticket chiuso |
| Staff dei tornei | `/admin-torneo staff` | avvisi dell'anticheat |

## Canali per tutti

| Canale | Comando | Nota |
|---|---|---|
| Benvenuto e addio | `/admin-benvenuto messaggio`, `/admin-benvenuto addio` | |
| Verifica | `/admin-sicurezza-verifica panel` nel canale scelto | deve essere l'unico visibile a chi non è verificato |
| Ruoli | `/admin-ruoli-menu canale` lo crea già in sola lettura | |
| Apertura ticket | `/admin-ticket-pannelli pubblica` nel canale scelto | meglio in sola lettura |
| Suggerimenti | `/admin-bot-config canale-suggerimenti` | |
| Bacheca | `/admin-moduli starboard imposta` | i messaggi con abbastanza stelle |
| Compleanni | `/admin-moduli compleanni canale` | |
| Level up | `/admin-livelli annuncio` | |
| Richieste musicali | `/admin-musica canale-richieste` | si scrive il titolo e parte |
| Conteggio | `/admin-giochi conteggio canale` | |
| Avvisi delle dirette | si sceglie in ogni avviso, vedi [Avvisi](Avvisi.md) | |
| Comandi del bot | `/admin-bot-config risposte`, opzione `canale_bot` | |

## Canali vocali

| Canale | Comando | Nota |
|---|---|---|
| Generatore di stanze | `/admin-vocali crea` | chi entra riceve una stanza sua |
| Contatori | `/admin-moduli contatori crea` | canali chiusi il cui nome mostra un numero |
| Musica solo qui | `/admin-musica impostazioni`, opzione `canale_vocale` | |

## Canali speciali

| Canale | Comando | Attenzione |
|---|---|---|
| Trappola | `/admin-sicurezza spamtrap` | chi ci scrive viene bannato: scrivilo chiaro nel canale |
| Shadowban | `/mod-sanzioni shadowban canali` | i soli due canali che vede chi è in shadowban |
| Solo immagini | `/admin-automod-filtri canale-media` | |
| Pulito ogni tanto | `/admin-automod pulizia` | |

## Categorie

| Categoria | Comando |
|---|---|
| Ticket | `/admin-ticket setup` o la categoria di ogni pannello |
| ModMail | `/admin-ticket modmail attiva` |
| Stanze temporanee | `/admin-vocali setup` |

Discord permette al massimo 50 canali per categoria. Per i ticket si possono dare categorie di riserva con `/admin-ticket-opzioni canale`.

## Se un canale viene cancellato

Il bot se ne accorge, avvisa una volta il proprietario del server e dopo 7 giorni toglie il canale dalla configurazione. `/admin-bot-config pulisci` mostra cosa sta per essere tolto.

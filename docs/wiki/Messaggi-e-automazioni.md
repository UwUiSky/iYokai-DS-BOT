🇬🇧 [Read this page in English](Messages-and-automations.md)

# Messaggi e automazioni

Benvenuto, embed, messaggi programmati, comandi inventati da te e risposte automatiche.

Tutti i comandi: [Comandi dei messaggi](Comandi-Messaggi.md).

**Il bot deve poter:** scrivere, incorporare link e allegare file nei canali scelti; gestire i webhook per alcune funzioni; gestire i ruoli se un messaggio ne dà uno.

## Benvenuto e addio

1. `/admin-benvenuto messaggio`: accendi, scegli il canale e scrivi il testo. Puoi usare i segnaposto, per esempio `{user}`, `{server}`, `{membercount}`.
2. `/admin-benvenuto immagine`: aggiungi una card con avatar e nome.
3. `/admin-benvenuto anteprima`: guarda il risultato senza aspettare qualcuno.
4. Facoltativi: `/admin-benvenuto addio`, `/admin-benvenuto boost`, `/admin-benvenuto extra` (messaggio in privato, testi a caso, reazioni, avviso di ban).

Se usi la verifica, metti il benvenuto in un canale che i nuovi **vedono**.

## Embed

Un embed è un riquadro colorato con titolo, testo e immagini.

1. `/admin-messaggi embed crea` con un nome: vedi subito l'anteprima.
2. `/admin-messaggi embed bottoni`: aggiungi link o bottoni.
3. `/admin-messaggi embed pubblica`: mandalo in un canale.
4. `/admin-messaggi embed modifica`: cambia anche il messaggio già pubblicato.

Dal [pannello web](Pannello-web.md) c'è l'editor con l'anteprima dal vivo.

## Messaggi programmati e fissi

| Vuoi | Comando |
|---|---|
| un messaggio tra due ore, o ogni giorno alle 9 | `/admin-messaggi programmati crea` |
| saltare solo la prossima volta | `/admin-messaggi programmati salta` |
| un messaggio che resta sempre in fondo al canale | `/admin-messaggi fissi imposta` |
| far scrivere al bot un testo adesso | `/admin-messaggi scrivi` |

## Comandi personalizzati (tag)

Un **tag** è un nome con una risposta. Si usa scrivendo `!nome` oppure `/utility-server tag usa`.

1. `/admin-messaggi-tag crea`: nome e testo; se vuoi, un ruolo da dare o togliere.
2. `/admin-messaggi-tag prefisso`: aggiungi un altro simbolo oltre a `!`.
3. `/admin-messaggi-tag opzioni`: chi può usarlo, dove risponde, se si cancella da solo.
4. `/admin-messaggi-tag azioni`: fino a 3 azioni sicure (ruolo, reazione, messaggio).

Un tag può partire da solo con `/admin-automazioni inneschi aggiungi` (una reazione, un orario, un ruolo dato) e può diventare un vero comando con la barra con `/admin-automazioni slash pubblica`.

`/admin-messaggi-tag creatori` permette a un ruolo di creare i propri tag.

## Risposte automatiche

`/admin-automazioni risposte crea`: quando qualcuno scrive una certa parola, il bot risponde. Si limita a un canale o a un ruolo, e `/admin-automazioni risposte escludi` lascia fuori chi vuoi.

## Altri aiuti

- `/admin-messaggi auto`: mostra il contenuto quando qualcuno incolla il link di un messaggio, corregge i link dei social che non si vedono, pubblica da solo nei canali annunci.
- `/admin-automazioni programma`: un'azione tra qualche ora (dare un ruolo, sbloccare un canale).

## Cosa non fa

- Un tag non può bannare, espellere o dare ruoli con permessi forti.
- Il bot non scrive a nome di un membro: si vede sempre che è il bot.
- Le menzioni a tutti dentro un tag non avvisano nessuno.

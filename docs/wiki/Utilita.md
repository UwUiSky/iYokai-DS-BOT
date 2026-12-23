🇬🇧 [Read this page in English](Utilities.md)

# Utilità

Tutti i comandi: [Comandi di utilità](Comandi-Utility.md).

## Per tutti

| Vuoi | Comando |
|---|---|
| trovare un comando | `/help`, scrivendo cosa vuoi fare |
| un promemoria | `/utility reminder set` |
| proporre un'idea allo staff | `/utility suggest` |
| segnalare qualcuno | `/utility report` |
| la scheda di un membro, un ruolo, il server | `/utility scheda utente`, `/utility scheda ruolo`, `/utility scheda server` |
| registrare il compleanno | `/utility-server compleanno imposta` |
| chi ti ha invitato e chi hai invitato | `/utility-server inviti utente` |
| meteo, Wikipedia, film, giochi | `/utility-web meteo`, `/utility-web wiki`, `/utility-web film`, `/utility-web gioco` |
| la tua lingua | `/utility lingua` |
| i tuoi dati | `/utility privacy esporta`: vedi [Privacy](Privacy.md) |

## Per lo staff

### Sondaggi

- `/utility-server sondaggi crea`: il sondaggio di Discord, fino a 10 risposte.
- `/utility-server sondaggi bottoni`: fino a 20, anche anonimo o con ruoli richiesti.

### Eventi con iscrizioni

`/utility-server eventi crea`: titolo, data, posti, promemoria. Chi si iscrive quando i posti sono finiti va in lista d'attesa.

### Suggerimenti

1. `/admin-bot-config canale-suggerimenti` sceglie il canale.
2. Ogni `/utility suggest` diventa un messaggio con i voti e lo staff decide con i bottoni.

### Giveaway

`/admin-giveaway guidato` chiede tutto un passo alla volta. `/admin-giveaway avvia` fa tutto in un comando: requisiti, ruoli esclusi, ingressi extra, ruolo al vincitore. Per estrarre di nuovo usa il menu col tasto destro «Riestrai giveaway»: vedi [Menu col tasto destro](Menu-tasto-destro.md).

### Bacheca delle stelle

`/admin-moduli starboard imposta`: i messaggi con almeno 3 ⭐ vengono copiati nel canale scelto.

### Contatori

`/admin-moduli contatori crea`: un canale vocale il cui nome mostra un numero (membri, online, boost, ticket, iscritti YouTube…). Discord permette 2 cambi di nome ogni 10 minuti, quindi il numero si aggiorna con calma.

### Compleanni

`/admin-moduli compleanni canale` per gli auguri, `/admin-moduli compleanni ruolo` per il ruolo di 24 ore. Si salvano solo giorno e mese, mai l'anno.

### Candidature

1. `/admin-moduli candidature crea`: titolo, canale delle risposte, domande, ruolo da dare a chi viene accettato.
2. I membri compilano con `/utility modulo`.
3. Lo staff accetta o rifiuta con i bottoni.

### Inviti

Modulo **Inviti**: `/admin-inviti impostazioni` dice chi entra e con quale link. `/admin-inviti etichetta` dà un ruolo a chi entra con un certo codice.

### Statistiche

`/utility serverstats` per i numeri, `/admin-moduli statistiche ruolo-aggiungi` per dare un ruolo a chi è attivo. Si contano solo le somme per giorno, mai i testi.

## Cosa non fa

- `/utility snipe messaggio` mostra solo messaggi cancellati da poco, se il modulo è acceso.
- Un promemoria in privato non arriva a chi ha i messaggi privati chiusi: usa `nel_canale`.

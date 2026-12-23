🇬🇧 [Read this page in English](Artificial-intelligence.md)

# Intelligenza artificiale

L'AI è **spenta** in ogni server finché un admin non la accende e accetta le condizioni.

Tutti i comandi: [Comandi dell'AI](Comandi-AI.md).

## Come si configura

1. `/admin-ai attiva`: leggi cosa viene mandato fuori e conferma.
2. `/admin-ai privacy`: «completa» oppure «senza messaggi». Con la seconda il testo dei messaggi non va ai servizi che potrebbero usarlo per addestrare i loro modelli.
3. `/admin-ai limiti`: quante richieste per persona e per giorno.
4. `/admin-ai lore`: tono e ambientazione del server.
5. `/admin-ai canale`: spegnila nei canali dove non la vuoi.
6. `/admin-ai interruttore`: accendi solo le funzioni che ti servono.
7. `/admin-ai stato`: consumi e servizi attivi.

Limiti di partenza: 20 richieste al giorno e 300 in 30 giorni per persona, 5 immagini a settimana.

## Cosa può fare

| Per i membri | Comando |
|---|---|
| scrivere, spiegare, tradurre, riassumere | `/ai scrivi`, `/ai spiega`, `/ai traduci`, `/ai riassumi` |
| creare un'immagine | `/ai immagina`, `/ai ingrandisci` |
| parlare con un personaggio | `/ai personaggio`, `/ai crea-personaggio` |
| dire una frase a voce | `/ai parla` |

| Per lo staff | Comando |
|---|---|
| il riepilogo del server | `/admin-ai riepilogo imposta` |
| segnalare messaggi sospetti (decide lo staff) | `/admin-ai moderazione` |
| tradurre un canale intero | `/admin-ai traduzione` |
| cercare nei log con una domanda | `/admin-ai staff cerca-log` |
| proporre una regola AutoMod o i canali di un server nuovo | `/admin-ai staff regola`, `/admin-ai costruisci` |
| insegnare le risposte del tuo server | `/admin-ai conoscenza aggiungi` |

| Eventi | Comando |
|---|---|
| World Boss, tutti insieme | `/admin-ai boss imposta` |
| Dungeon di gruppo | `/admin-ai dungeon avvia` |
| Misteri con un codice nascosto | `/admin-ai mistero crea` |

## Le regole che non cambiano

- L'AI **non punisce mai** da sola: segnala, e una persona decide.
- iYokai **non addestra modelli** con i tuoi dati.
- Ogni persona può spegnere l'AI per sé con `/ai preferenza`.
- Le immagini per adulti e il finto nudo di persone vere sono bloccati, sempre.

## Usare la tua chiave

`/admin-bot premium chiave` collega una chiave API tua: i limiti diventano i tuoi e il server passa al livello VIP. La chiave si scrive in una finestra privata, viene cifrata e non si rilegge più.

## Cosa non fa

- Può sbagliare: non usarla per salute, soldi o legge.
- Non vede i canali che il bot non vede.
- Se tutti i servizi gratuiti hanno finito la quota del giorno, risponde di riprovare più tardi.

<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-ai.md)

# /ai

Le funzioni con l'intelligenza artificiale. Funzionano solo se lo staff le ha accese. L'AI **può sbagliare**: controlla le cose importanti. Ci sono limiti al giorno.

17 comandi · Categoria: [Intelligenza artificiale](Comandi-AI.md) · Guida: [Intelligenza artificiale](Intelligenza-artificiale.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Scrivere e capire](#scrivere-e-capire)**

- [`/ai scrivi`](#ai-scrivi): Scrive un testo che chiedi: una poesia, una spiegazione, una risposta.
- [`/ai traduci`](#ai-traduci): Traduce un testo nella lingua che scegli.
- [`/ai riassumi`](#ai-riassumi): Riassunto degli ultimi messaggi di un canale.
- [`/ai spiega`](#ai-spiega): Spiega in parole semplici un messaggio (dal suo link).
- [`/ai stile`](#ai-stile): Un messaggio nuovo scritto come scrivi tu (o come chi lo permette).

**[Immagini e voce](#immagini-e-voce)**

- [`/ai immagina`](#ai-immagina): Genera un'immagine da una descrizione.
- [`/ai ingrandisci`](#ai-ingrandisci): Ingrandisce e ripulisce un'immagine che carichi.
- [`/ai pacchetto`](#ai-pacchetto): Compra 5 immagini AI in più con le monete del server.
- [`/ai parla`](#ai-parla): Yokai dice una frase a voce, in questo canale o in privato.

**[Personaggi e storie](#personaggi-e-storie)**

- [`/ai personaggio`](#ai-personaggio): Parla con un personaggio AI del server.
- [`/ai crea-personaggio`](#ai-crea-personaggio): Crea un personaggio AI con cui chattare.
- [`/ai lore`](#ai-lore): Scheda di lore su un nome, un luogo o uno yokai.
- [`/ai frammenti`](#ai-frammenti): I frammenti di lore che hai raccolto.
- [`/ai mistero`](#ai-mistero): Rispondi a un mistero del server con il codice.
- [`/ai spirito`](#ai-spirito): Il tuo spirito Yokai: cresce con la tua attività.

**[Le tue scelte](#le-tue-scelte)**

- [`/ai preferenza`](#ai-preferenza): Le tue scelte sull'AI: risposte per te e stile imitabile dagli altri.
- [`/ai avviso`](#ai-avviso): Segui fino a 3 parole: ti avviso quando se ne parla molto.

## Scrivere e capire

### /ai scrivi

**Scrive un testo che chiedi: una poesia, una spiegazione, una risposta.**

Chiedi un testo o fai una domanda: una poesia, una spiegazione, un'idea.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/ai scrivi richiesta:un annuncio breve per la serata film di venerdì`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `richiesta` | sì | Cosa vuoi che scriva (testo) | da 3 a 500 caratteri |
| `privato` | no | Sì: solo tu vedi la risposta (sì o no) |  |
| `a_voce` | no | Sì: anche un vocale in privato (sì o no) |  |

### /ai traduci

**Traduce un testo nella lingua che scegli.**

Traduce in un'altra lingua.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/ai traduci testo:Good evening everyone lingua:italiano`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | sì | Il testo da tradurre (testo) | da 1 a 1500 caratteri |
| `lingua` | sì | Lingua di arrivo (testo) | da 2 a 5 caratteri |

**Quando dice di no, o avvisa:**

- Lingua non riconosciuta: scegli dall'elenco.

### /ai riassumi

**Riassunto degli ultimi messaggi di un canale.**

Cosa mi sono perso? Il riassunto degli ultimi messaggi di un canale.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/ai riassumi messaggi:100`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Il canale (vuoto: questo) (canale) | tipo: testo, annunci |
| `messaggi` | no | Quanti messaggi leggere (numero intero) | da 10 a 200 |

**Quando dice di no, o avvisa:**

- Non puoi leggere quel canale.
- Non riesco a leggere quel canale.
- Nessun messaggio da riassumere.

### /ai spiega

**Spiega in parole semplici un messaggio (dal suo link).**

Spiega un messaggio con parole semplici.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/ai spiega link:(link del messaggio)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `link` | sì | Link del messaggio (tasto destro → Copia link) (testo) | da 20 a 200 caratteri |

**Quando dice di no, o avvisa:**

- Serve il link di un messaggio di questo server.
- Non puoi leggere quel messaggio.
- Il messaggio non ha testo da spiegare.
- Messaggio non trovato.

### /ai stile

**Un messaggio nuovo scritto come scrivi tu (o come chi lo permette).**

Scrive un messaggio **come lo scriveresti tu**, o come un'altra persona se lo ha permesso.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/ai stile argomento:gli auguri di Natale`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `argomento` | sì | Di cosa deve parlare il messaggio (testo) | da 3 a 200 caratteri |
| `di` | no | Un'altra persona che ha permesso il suo stile (vuoto: tu) (membro) |  |

**Quando dice di no, o avvisa:**

- Non trovo messaggi recenti di questa persona in questo canale da usare come esempio.
- Questa persona non ha permesso il suo stile: si accende con `/ai preferenza`, opzione «stile» su Sì.

## Immagini e voce

### /ai immagina

**Genera un'immagine da una descrizione.**

Disegna quello che descrivi.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/ai immagina descrizione:una volpe a nove code sotto la neve`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `descrizione` | sì | Cosa disegnare (testo) | da 3 a 500 caratteri |

**Quando dice di no, o avvisa:**

- Il servizio non ha restituito un'immagine.
- Il servizio non ha restituito un'immagine valida.

### /ai ingrandisci

**Ingrandisce e ripulisce un'immagine che carichi.**

Rende più grande e pulita una tua immagine.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/ai ingrandisci immagine:(file)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `immagine` | sì | PNG, JPEG, WEBP o GIF (fino a 8 MB) (file) |  |

**Quando dice di no, o avvisa:**

- Serve un'immagine PNG, JPEG, WEBP o GIF fino a 8 MB.
- Non riesco a scaricare l'immagine.

### /ai pacchetto

**Compra 5 immagini AI in più con le monete del server.**

Cinque immagini in più, pagate con le monete del server.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/ai pacchetto`

**Quando dice di no, o avvisa:**

- In questo server i pacchetti di immagini non sono in vendita.
- Servono … monete.

### /ai parla

**Yokai dice una frase a voce, in questo canale o in privato.**

Una frase detta a voce dal bot.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/ai parla testo:Buonanotte a tutti privato:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | sì | Cosa dire (testo) | da 3 a 300 caratteri |
| `lingua` | no | In che lingua parlare (vuoto: la riconosco dal testo) (testo) | scegli tra: inglese, spagnolo, francese, hindi, italiano, giapponese, portoghese |
| `privato` | no | Sì: il vocale arriva solo a te, nei messaggi privati (sì o no) |  |

**Quando dice di no, o avvisa:**

- La voce di Yokai non è accesa in questo server.
- Si usa in un canale di testo di un server.
- Non riesco a scriverti in privato: hai chiuso i messaggi privati dai membri di questo server.

## Personaggi e storie

### /ai personaggio

**Parla con un personaggio AI del server.**

Parla con un personaggio del server.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/ai personaggio nome:Kuro messaggio:Cosa hai visto stanotte?`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il personaggio (testo) | da 1 a 40 caratteri |
| `messaggio` | sì | Cosa gli dici (testo) | da 1 a 1000 caratteri |

**Quando dice di no, o avvisa:**

- Personaggio non disponibile in questo server.

### /ai crea-personaggio

**Crea un personaggio AI con cui chattare.**

Ne inventi uno tuo: si apre una finestra per nome e carattere.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/ai crea-personaggio`

### /ai lore

**Scheda di lore su un nome, un luogo o uno yokai.**

Una scheda su uno yokai, un luogo o un nome, nel mondo del server.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/ai lore argomento:kitsune`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `argomento` | sì | Di cosa vuoi la scheda (testo) | da 2 a 100 caratteri |

### /ai frammenti

**I frammenti di lore che hai raccolto.**

I pezzi di storia che hai raccolto.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/ai frammenti`

### /ai mistero

**Rispondi a un mistero del server con il codice.**

C'è un codice nascosto nel server? Se lo trovi, scrivilo qui.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/ai mistero codice:LUNA7`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | sì | Il codice che hai trovato (testo) | da 3 a 60 caratteri |

**Quando dice di no, o avvisa:**

- Piano: un tentativo ogni pochi secondi.
- Troppi tentativi: riprova tra un po'.
- Non è il codice giusto.

### /ai spirito

**Il tuo spirito Yokai: cresce con la tua attività.**

Il tuo spirito Yokai: cresce con la tua attività degli ultimi 30 giorni. Conta solo i numeri, **mai** i messaggi.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/ai spirito scelta:voce`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `scelta` | no | Vuoi un altro spirito? Scegli cosa ti rappresenta (vuoto: lo decide la tua attività) (testo) | scegli tra: scrittura, voce, costanza, monete, automatico |

## Le tue scelte

### /ai preferenza

**Le tue scelte sull'AI: risposte per te e stile imitabile dagli altri.**

Spegni l'assistente per te, ovunque, e decidi se gli altri possono imitare il tuo stile (di base no).

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/ai preferenza acceso:False`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `acceso` | no | Sì: l'assistente ti risponde. No: per te resta spento (sì o no) |  |
| `stile` | no | Sì: gli altri possono chiedere un messaggio scritto nel tuo stile (di partenza no) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Indica almeno una scelta.

### /ai avviso

**Segui fino a 3 parole: ti avviso quando se ne parla molto.**

Segui fino a 3 parole: ti avviso quando se ne parla molto.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/ai avviso azione:aggiungi parola:torneo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: aggiungi, togli, elenco |
| `parola` | no | La parola (per aggiungi e togli) (testo) | da 2 a 30 caratteri |

**Quando dice di no, o avvisa:**

- Si usa dentro un server.
- nessuna parola.
- Scrivi una parola o due, senza simboli.

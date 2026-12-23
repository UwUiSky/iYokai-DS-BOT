<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-ai.md)

# /admin-ai

Accendere l'AI, decidere cosa può fare, quanto può spendere e quali messaggi può leggere. Finché non usi `attiva`, è **tutto spento**.

32 comandi · Categoria: [Intelligenza artificiale](Comandi-AI.md) · Guida: [Intelligenza artificiale](Intelligenza-artificiale.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Accendere e controllare](#accendere-e-controllare)**

- [`/admin-ai attiva`](#admin-ai-attiva): Accende o spegne l'AI (serve consenso)
- [`/admin-ai stato`](#admin-ai-stato): Stato dell'AI: fornitori e uso del mese
- [`/admin-ai interruttore`](#admin-ai-interruttore): Spegne o riaccende una funzione dell'AI
- [`/admin-ai canale`](#admin-ai-canale): Spegne o riaccende l'AI in un canale.
- [`/admin-ai funzioni`](#admin-ai-funzioni): Funzioni automatiche: menzione, bandiere
- [`/admin-ai limiti`](#admin-ai-limiti): Tetto di spesa e quote dell'AI
- [`/admin-ai privacy`](#admin-ai-privacy): Messaggi all'AI, memoria e lunghezza
- [`/admin-ai vietate`](#admin-ai-vietate): Parole o argomenti che l'AI deve rifiutare.

**[Carattere e conoscenza](#carattere-e-conoscenza)**

- [`/admin-ai lore`](#admin-ai-lore): Tono e ambientazione del server
- [`/admin-ai conoscenza aggiungi`](#admin-ai-conoscenza-aggiungi): Aggiunge una voce alla conoscenza
- [`/admin-ai conoscenza elenco`](#admin-ai-conoscenza-elenco): Le voci della base di conoscenza.
- [`/admin-ai conoscenza togli`](#admin-ai-conoscenza-togli): Toglie una voce dalla base di conoscenza.
- [`/admin-ai personaggio`](#admin-ai-personaggio): Installa, toglie o cancella un personaggio

**[Aiuto allo staff](#aiuto-allo-staff)**

- [`/admin-ai moderazione`](#admin-ai-moderazione): L'AI segnala allo staff messaggi sospetti
- [`/admin-ai staff regola`](#admin-ai-staff-regola): Chiedi una regola AutoMod: la attivi tu
- [`/admin-ai staff cerca-log`](#admin-ai-staff-cerca-log): Cerca nei log con una domanda
- [`/admin-ai staff incidente`](#admin-ai-staff-incidente): Riassume gli ultimi eventi di sicurezza
- [`/admin-ai staff prima-risposta`](#admin-ai-staff-prima-risposta): Prima risposta AI in un pannello ticket
- [`/admin-ai staff riassunto-ticket`](#admin-ai-staff-riassunto-ticket): Riassunto AI nel log a ticket chiuso
- [`/admin-ai costruisci`](#admin-ai-costruisci): L'AI propone ruoli e canali; confermi tu

**[Automatismi nei canali](#automatismi-nei-canali)**

- [`/admin-ai traduzione`](#admin-ai-traduzione): Traduce ogni messaggio di un canale
- [`/admin-ai riepilogo imposta`](#admin-ai-riepilogo-imposta): Riepilogo: canale, ora, frequenza, letture
- [`/admin-ai riepilogo anteprima`](#admin-ai-riepilogo-anteprima): Mostra a te il riepilogo di adesso
- [`/admin-ai voce imposta`](#admin-ai-voce-imposta): Voce: accesa, tono, canali e momenti
- [`/admin-ai voce parla`](#admin-ai-voce-parla): Yokai dice un annuncio a voce

**[Giochi di gruppo](#giochi-di-gruppo)**

- [`/admin-ai boss imposta`](#admin-ai-boss-imposta): Canale, giorni, ora e premi del boss
- [`/admin-ai boss avvia`](#admin-ai-boss-avvia): Fa comparire subito il World Boss.
- [`/admin-ai dungeon avvia`](#admin-ai-dungeon-avvia): Avvia un dungeon di gruppo in un canale.
- [`/admin-ai dungeon storie`](#admin-ai-dungeon-storie): Storie di dungeon pronte per il tema
- [`/admin-ai mistero crea`](#admin-ai-mistero-crea): Nasconde un mistero con codice e premio
- [`/admin-ai mistero elenco`](#admin-ai-mistero-elenco): I misteri del server (codice segreto)
- [`/admin-ai mistero togli`](#admin-ai-mistero-togli): Toglie un mistero.

## Accendere e controllare

### /admin-ai attiva

**Accende o spegne l'AI (serve consenso)**

Accende o spegne tutto. Accendendola dai il consenso per il server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai attiva acceso:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `acceso` | sì | Sì per accendere, no per spegnere (sì o no) |  |

### /admin-ai stato

**Stato dell'AI: fornitori e uso del mese**

È accesa? Quanto è stata usata questo mese?

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai stato`

### /admin-ai interruttore

**Spegne o riaccende una funzione dell'AI**

Spegne una sola funzione.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai interruttore funzione:immagina acceso:False`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `funzione` | sì | La funzione (testo) | scegli tra: scrivi, chiedi, traduci, riassumi, spiega, stile, immagina, ricerca, ticket, giochi |
| `acceso` | sì | Sì o no (sì o no) |  |

### /admin-ai canale

**Spegne o riaccende l'AI in un canale.**

La spegne o la riaccende in un canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai canale canale:#serio acceso:False`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Il canale (canale) | tipo: testo, annunci |
| `acceso` | sì | Sì: l'AI lavora qui; no: spenta qui (sì o no) |  |

**Quando dice di no, o avvisa:**

- Al massimo … canali con l'AI spenta.

### /admin-ai funzioni

**Funzioni automatiche: menzione, bandiere**

Due automatismi: rispondere quando il bot viene menzionato, tradurre con una bandiera come reazione.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai funzioni funzione:bandiere acceso:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `funzione` | sì | menzione: risponde se nominato; bandiere: traduce (testo) | scegli tra: menzione, bandiere |
| `acceso` | sì | Sì o no (sì o no) |  |

### /admin-ai limiti

**Tetto di spesa e quote dell'AI**

Quanto spendere al mese (in centesimi), quante richieste a persona e quante immagini.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai limiti tetto_euro_cent:500 utente_giorno:20 immagini_settimana:5`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tetto_euro_cent` | no | Spesa massima al mese, in centesimi (numero intero) | da 0 a 1000000 |
| `utente_giorno` | no | Richieste al giorno a persona (0 = libero) (numero intero) | da 0 a 10000 |
| `utente_30_giorni` | no | Richieste gratis ogni 30 giorni (0 = libero) (numero intero) | da 0 a 100000 |
| `funzione_giorno` | no | Richieste al giorno per funzione (0 = libero) (numero intero) | da 0 a 100000 |
| `immagini_settimana` | no | Immagini a settimana a persona (0 = libero) (numero intero) | da 0 a 1000 |
| `prezzo_pacchetto` | no | Monete per 5 immagini extra (0 = no) (numero intero) | da 0 a 100000000 |

**Quando dice di no, o avvisa:**

- Indica almeno un valore. Lo stato attuale è in `/admin-ai stato`.

### /admin-ai privacy

**Messaggi all'AI, memoria e lunghezza**

Se l'AI può leggere i messaggi per i riassunti o solo le richieste, per quanti minuti ricorda la conversazione, quanto sono lunghe le risposte.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai privacy livello:senza_messaggi memoria_minuti:0 lunghezza:corta`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `livello` | no | completa: anche riassunti; senza_messaggi: solo richieste (testo) | scegli tra: completa, senza_messaggi |
| `memoria_minuti` | no | Minuti di memoria della conversazione (0 = nessuna) (numero intero) | da 0 a 1440 |
| `lunghezza` | no | Lunghezza delle risposte (testo) | scegli tra: corta, media, lunga |

**Quando dice di no, o avvisa:**

- Indica almeno un valore.

### /admin-ai vietate

**Parole o argomenti che l'AI deve rifiutare.**

Parole o argomenti da rifiutare sempre.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai vietate azione:aggiungi parola:politica`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: aggiungi, togli, elenco |
| `parola` | no | Parola o frase (per aggiungi e togli) (testo) | da 2 a 60 caratteri |

**Quando dice di no, o avvisa:**

- Al massimo … voci.

## Carattere e conoscenza

### /admin-ai lore

**Tono e ambientazione del server**

Il tono del server: un tema pronto o un testo tuo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai lore tema:yokai nomi_a_tema:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tema` | sì | Un tema pronto (testo) | scegli tra: yokai, fantasy, cyberpunk, horror, spazio, pirati, nessuno |
| `testo` | no | Testo tuo: 1000 caratteri, 2000 con Premium (testo) | da 1 a 2000 caratteri |
| `nomi_a_tema` | no | Sì: il tema dà nome a monete e livelli (sì o no) |  |

### /admin-ai conoscenza aggiungi

**Aggiunge una voce alla conoscenza**

Insegna qualcosa sul server (orari, regole, ruoli): si apre una finestra. L'AI lo userà per rispondere.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai conoscenza aggiungi`

### /admin-ai conoscenza elenco

**Le voci della base di conoscenza.**

Cosa sa già.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai conoscenza elenco`

### /admin-ai conoscenza togli

**Toglie una voce dalla base di conoscenza.**

Le fa dimenticare una voce.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai conoscenza togli numero:3`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero della voce (da elenco) (numero intero) | da 1 a 2000000000 |

### /admin-ai personaggio

**Installa, toglie o cancella un personaggio**

Installa, toglie o cancella un personaggio creato dai membri.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai personaggio azione:installa nome:Kuro`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: installa, togli, cancella |
| `nome` | sì | Il personaggio (testo) | da 1 a 40 caratteri |

## Aiuto allo staff

L'AI **propone**, decide sempre una persona.

### /admin-ai moderazione

**L'AI segnala allo staff messaggi sospetti**

Segnala allo staff i messaggi sospetti di un canale. Non punisce mai da sola.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai moderazione canale:#generale acceso:True avvisi:#staff`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Canale da sorvegliare (canale) | tipo: testo, annunci |
| `acceso` | sì | Sì o no (sì o no) |  |
| `avvisi` | no | Dove mandare le segnalazioni (vuoto: log) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Al massimo … canali.

### /admin-ai staff regola

**Chiedi una regola AutoMod: la attivi tu**

Descrivi una regola a parole, la prepara, e tu la attivi con un bottone.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai staff regola richiesta:niente link dai nuovi membri`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `richiesta` | sì | Es.: niente link dai nuovi membri (testo) | da 3 a 300 caratteri |

**Quando dice di no, o avvisa:**

- Non ho trovato un filtro adatto. AutoMod ha: link, spam di messaggi, emoji, maiuscole, menzioni di massa, zalgo, phishing.

### /admin-ai staff cerca-log

**Cerca nei log con una domanda**

Fai una domanda sui registri.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai staff cerca-log domanda:cosa è successo a @Luca ieri?`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `domanda` | sì | Es.: cosa è successo a @Mario ieri? (testo) | da 3 a 300 caratteri |

### /admin-ai staff incidente

**Riassume gli ultimi eventi di sicurezza**

Il riassunto degli ultimi eventi di sicurezza, per capire un attacco in fretta.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai staff incidente ore:24`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ore` | no | Quante ore indietro guardare (di base 24) (numero intero) | da 1 a 168 |

### /admin-ai staff prima-risposta

**Prima risposta AI in un pannello ticket**

Nei ticket di un pannello l'AI dà una prima risposta, in attesa dello staff.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai staff prima-risposta pannello:Supporto attiva:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello dei ticket (testo) | da 1 a 50 caratteri |
| `attiva` | sì | Sì: l'AI risponde una volta, lo staff vede (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nessun pannello chiamato **…**.

### /admin-ai staff riassunto-ticket

**Riassunto AI nel log a ticket chiuso**

Quando un ticket si chiude, un riassunto nel registro.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai staff riassunto-ticket pannello:Supporto attiva:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello dei ticket (testo) | da 1 a 50 caratteri |
| `attiva` | sì | Sì: alla chiusura il riassunto va nel log (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nessun pannello chiamato **…**.

### /admin-ai costruisci

**L'AI propone ruoli e canali; confermi tu**

Descrivi il server che vorresti: propone ruoli e canali, e crea **solo** dopo la tua conferma.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai costruisci descrizione:community per tornei con zona staff e canali vocali`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `descrizione` | sì | Che server vuoi? es. 'community di tornei' (testo) | da 10 a 500 caratteri |

**Quando dice di no, o avvisa:**

- L'AI non ha dato una proposta leggibile: riprova con altre parole.

## Automatismi nei canali

### /admin-ai traduzione

**Traduce ogni messaggio di un canale**

Traduce ogni messaggio di un canale. Senza lingua si spegne.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai traduzione canale:#international lingua:italiano`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Il canale (canale) | tipo: testo, annunci |
| `lingua` | no | Lingua di arrivo (vuoto: spegne) (testo) | da 2 a 5 caratteri |

**Quando dice di no, o avvisa:**

- Lingua non riconosciuta: scegli dall'elenco.

### /admin-ai riepilogo imposta

**Riepilogo: canale, ora, frequenza, letture**

Il riassunto della giornata o della settimana. Di base solo numeri; con `leggi_canale` riassume anche un canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai riepilogo imposta attivo:True canale:#novita ora:9 frequenza:settimana`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | no | Sì: pubblica il riepilogo. No: spento (sì o no) |  |
| `canale` | no | Dove pubblicarlo (canale) | tipo: testo, annunci |
| `ora` | no | Ora di pubblicazione (fuso di Roma) (numero intero) | da 0 a 23 |
| `frequenza` | no | Ogni giorno o ogni lunedì (testo) | scegli tra: giorno, settimana |
| `leggi_canale` | no | Aggiunge o toglie un canale da riassumere (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Al massimo … canali.

### /admin-ai riepilogo anteprima

**Mostra a te il riepilogo di adesso**

Lo mostra solo a te.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai riepilogo anteprima`

### /admin-ai voce imposta

**Voce: accesa, tono, canali e momenti**

La voce del bot: tono, canali, e quando parla (benvenuti, livelli, buongiorno…).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai voce imposta attiva:True tono:dolce`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attiva` | no | Sì: la voce è accesa nel server (sì o no) |  |
| `tono` | no | Tono della voce (piccante solo NSFW) (testo) | scegli tra: dolce, scherzosa, provocante, piccante |
| `saluti_canale` | no | Aggiunge o toglie un canale dei saluti (canale) | tipo: testo, annunci |
| `evento` | no | Cosa dire a voce (testo) | scegli tra: Saluti, Benvenuto, Compleanni, Livelli, Giveaway, Promemoria, Buongiorno, Dungeon, Boss, Ticket, Radio, Annunci dei brani |
| `acceso` | no | Sì: lo dice (spento di base) (sì o no) |  |
| `canale` | no | Canale del buongiorno (canale) | tipo: testo, annunci |
| `ora` | no | Ora del buongiorno (UTC) (numero intero) | da 0 a 23 |

**Quando dice di no, o avvisa:**

- Al massimo 10 canali per i saluti.

### /admin-ai voce parla

**Yokai dice un annuncio a voce**

Fa dire un annuncio.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai voce parla testo:Il torneo sta per iniziare! canale:#annunci`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | sì | Cosa dire (testo) | da 3 a 300 caratteri |
| `canale` | no | Dove (vuoto: qui) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Scegli un canale di testo.

## Giochi di gruppo

### /admin-ai boss imposta

**Canale, giorni, ora e premi del boss**

Il World Boss: un nemico che tutto il server batte insieme. Scegli canale, giorni e ora.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai boss imposta canale:#eventi giorni:ven ora:21 acceso:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Dove compare il boss (canale) | tipo: testo, annunci |
| `giorni` | no | Giorni: ven, lun,gio, ogni giorno (testo) | da 2 a 40 caratteri |
| `ora` | no | Ora di comparsa (0-23) (numero intero) | da 0 a 23 |
| `fuso` | no | Fuso orario, es. Europe/Rome (testo) | da 3 a 40 caratteri |
| `acceso` | no | Boss a orario acceso o spento (sì o no) |  |
| `rete` | no | Partecipa ai boss di rete (sì o no) |  |
| `ruolo` | no | Ruolo a tempo per chi colpisce di più (ruolo) |  |
| `ruolo_ore` | no | Quante ore dura il ruolo (numero intero) | da 1 a 168 |

**Quando dice di no, o avvisa:**

- Non capisco i giorni: scrivi per esempio «ven» o «lun,gio».
- Fuso orario sconosciuto: usa un nome come Europe/Rome.

### /admin-ai boss avvia

**Fa comparire subito il World Boss.**

Lo fa comparire subito.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai boss avvia`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Dove compare (vuoto: il canale scelto) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Scegli un canale di testo.

### /admin-ai dungeon avvia

**Avvia un dungeon di gruppo in un canale.**

Un'avventura di gruppo raccontata dall'AI.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai dungeon avvia canale:#eventi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Dove giocare (vuoto: questo canale) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Scegli un canale di testo.

### /admin-ai dungeon storie

**Storie di dungeon pronte per il tema**

Quante storie sono già pronte per il tema del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai dungeon storie`

### /admin-ai mistero crea

**Nasconde un mistero con codice e premio**

Nasconde un codice nel server: chi lo trova fa vincere tutti.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai mistero crea premio:XP ai membri attivi xp:200`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `premio` | sì | Premio: XP ai membri o canale segreto (testo) | scegli tra: XP ai membri attivi, Canale segreto |
| `xp` | no | Quanti XP (premio XP, al massimo 500) (numero intero) | da 1 a 500 |
| `canale` | no | Il canale segreto (premio canale) (canale) | tipo: testo, annunci |
| `ore` | no | Quante ore resta aperto il canale (numero intero) | da 1 a 168 |

**Quando dice di no, o avvisa:**

- Per il canale segreto scegli quale canale aprire.

### /admin-ai mistero elenco

**I misteri del server (codice segreto)**

I misteri e i loro codici. Solo per te: non farli vedere.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai mistero elenco`

**Quando dice di no, o avvisa:**

- Nessun mistero.

### /admin-ai mistero togli

**Toglie un mistero.**

Ne cancella uno.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-ai mistero togli numero:1`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero nell'elenco (numero intero) | da 1 a 2000000000 |

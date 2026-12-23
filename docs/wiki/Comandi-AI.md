<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

# Comandi: Intelligenza artificiale

49 comandi. Come si configura e si usa: [Intelligenza artificiale](Intelligenza-artificiale.md). Come leggere le schede: [Come si leggono i comandi](Come-si-leggono-i-comandi.md).

| Comando | Cosa fa |
|---|---|
| [`/ai avviso`](#ai-avviso) | Segui fino a 3 parole: ti avviso quando se ne parla molto. |
| [`/ai crea-personaggio`](#ai-crea-personaggio) | Crea un personaggio AI con cui chattare. |
| [`/ai frammenti`](#ai-frammenti) | I frammenti di lore che hai raccolto. |
| [`/ai immagina`](#ai-immagina) | Genera un'immagine da una descrizione. |
| [`/ai ingrandisci`](#ai-ingrandisci) | Ingrandisce e ripulisce un'immagine che carichi. |
| [`/ai lore`](#ai-lore) | Scheda di lore su un nome, un luogo o uno yokai. |
| [`/ai mistero`](#ai-mistero) | Rispondi a un mistero del server con il codice. |
| [`/ai pacchetto`](#ai-pacchetto) | Compra 5 immagini AI in più con le monete del server. |
| [`/ai parla`](#ai-parla) | Yokai dice una frase a voce, in questo canale o in privato. |
| [`/ai personaggio`](#ai-personaggio) | Parla con un personaggio AI del server. |
| [`/ai preferenza`](#ai-preferenza) | Le tue scelte sull'AI: risposte per te e stile imitabile dagli altri. |
| [`/ai riassumi`](#ai-riassumi) | Riassunto degli ultimi messaggi di un canale. |
| [`/ai scrivi`](#ai-scrivi) | Scrive un testo che chiedi: una poesia, una spiegazione, una risposta. |
| [`/ai spiega`](#ai-spiega) | Spiega in parole semplici un messaggio (dal suo link). |
| [`/ai spirito`](#ai-spirito) | Il tuo spirito Yokai: cresce con la tua attività. |
| [`/ai stile`](#ai-stile) | Un messaggio nuovo scritto come scrivi tu (o come chi lo permette). |
| [`/ai traduci`](#ai-traduci) | Traduce un testo nella lingua che scegli. |
| [`/admin-ai attiva`](#admin-ai-attiva) | Accende o spegne l'AI (serve consenso) |
| [`/admin-ai boss avvia`](#admin-ai-boss-avvia) | Fa comparire subito il World Boss. |
| [`/admin-ai boss imposta`](#admin-ai-boss-imposta) | Canale, giorni, ora e premi del boss |
| [`/admin-ai canale`](#admin-ai-canale) | Spegne o riaccende l'AI in un canale. |
| [`/admin-ai conoscenza aggiungi`](#admin-ai-conoscenza-aggiungi) | Aggiunge una voce alla conoscenza |
| [`/admin-ai conoscenza elenco`](#admin-ai-conoscenza-elenco) | Le voci della base di conoscenza. |
| [`/admin-ai conoscenza togli`](#admin-ai-conoscenza-togli) | Toglie una voce dalla base di conoscenza. |
| [`/admin-ai costruisci`](#admin-ai-costruisci) | L'AI propone ruoli e canali; confermi tu |
| [`/admin-ai dungeon avvia`](#admin-ai-dungeon-avvia) | Avvia un dungeon di gruppo in un canale. |
| [`/admin-ai dungeon storie`](#admin-ai-dungeon-storie) | Storie di dungeon pronte per il tema |
| [`/admin-ai funzioni`](#admin-ai-funzioni) | Funzioni automatiche: menzione, bandiere |
| [`/admin-ai interruttore`](#admin-ai-interruttore) | Spegne o riaccende una funzione dell'AI |
| [`/admin-ai limiti`](#admin-ai-limiti) | Tetto di spesa e quote dell'AI |
| [`/admin-ai lore`](#admin-ai-lore) | Tono e ambientazione del server |
| [`/admin-ai mistero crea`](#admin-ai-mistero-crea) | Nasconde un mistero con codice e premio |
| [`/admin-ai mistero elenco`](#admin-ai-mistero-elenco) | I misteri del server (codice segreto) |
| [`/admin-ai mistero togli`](#admin-ai-mistero-togli) | Toglie un mistero. |
| [`/admin-ai moderazione`](#admin-ai-moderazione) | L'AI segnala allo staff messaggi sospetti |
| [`/admin-ai personaggio`](#admin-ai-personaggio) | Installa, toglie o cancella un personaggio |
| [`/admin-ai privacy`](#admin-ai-privacy) | Messaggi all'AI, memoria e lunghezza |
| [`/admin-ai riepilogo anteprima`](#admin-ai-riepilogo-anteprima) | Mostra a te il riepilogo di adesso |
| [`/admin-ai riepilogo imposta`](#admin-ai-riepilogo-imposta) | Riepilogo: canale, ora, frequenza, letture |
| [`/admin-ai staff cerca-log`](#admin-ai-staff-cerca-log) | Cerca nei log con una domanda |
| [`/admin-ai staff incidente`](#admin-ai-staff-incidente) | Riassume gli ultimi eventi di sicurezza |
| [`/admin-ai staff prima-risposta`](#admin-ai-staff-prima-risposta) | Prima risposta AI in un pannello ticket |
| [`/admin-ai staff regola`](#admin-ai-staff-regola) | Chiedi una regola AutoMod: la attivi tu |
| [`/admin-ai staff riassunto-ticket`](#admin-ai-staff-riassunto-ticket) | Riassunto AI nel log a ticket chiuso |
| [`/admin-ai stato`](#admin-ai-stato) | Stato dell'AI: fornitori e uso del mese |
| [`/admin-ai traduzione`](#admin-ai-traduzione) | Traduce ogni messaggio di un canale |
| [`/admin-ai vietate`](#admin-ai-vietate) | Parole o argomenti che l'AI deve rifiutare. |
| [`/admin-ai voce imposta`](#admin-ai-voce-imposta) | Voce: accesa, tono, canali e momenti |
| [`/admin-ai voce parla`](#admin-ai-voce-parla) | Yokai dice un annuncio a voce |

## ai

### /ai avviso

Segui fino a 3 parole: ti avviso quando se ne parla molto.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/ai avviso azione:aggiungi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: aggiungi, togli, elenco |
| `parola` | no | La parola (per aggiungi e togli) (testo) | da 2 a 30 caratteri |

**Quando dice di no, o avvisa:**

- Si usa dentro un server.
- nessuna parola.
- Scrivi una parola o due, senza simboli.

### /ai crea-personaggio

Crea un personaggio AI con cui chattare.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/ai crea-personaggio`

### /ai frammenti

I frammenti di lore che hai raccolto.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/ai frammenti`

### /ai immagina

Genera un'immagine da una descrizione.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/ai immagina descrizione:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `descrizione` | sì | Cosa disegnare (testo) | da 3 a 500 caratteri |

**Quando dice di no, o avvisa:**

- Il servizio non ha restituito un'immagine.
- Il servizio non ha restituito un'immagine valida.

### /ai ingrandisci

Ingrandisce e ripulisce un'immagine che carichi.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/ai ingrandisci immagine:(file)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `immagine` | sì | PNG, JPEG, WEBP o GIF (fino a 8 MB) (file) |  |

**Quando dice di no, o avvisa:**

- Serve un'immagine PNG, JPEG, WEBP o GIF fino a 8 MB.
- Non riesco a scaricare l'immagine.

### /ai lore

Scheda di lore su un nome, un luogo o uno yokai.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/ai lore argomento:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `argomento` | sì | Di cosa vuoi la scheda (testo) | da 2 a 100 caratteri |

### /ai mistero

Rispondi a un mistero del server con il codice.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/ai mistero codice:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | sì | Il codice che hai trovato (testo) | da 3 a 60 caratteri |

**Quando dice di no, o avvisa:**

- Piano: un tentativo ogni pochi secondi.
- Troppi tentativi: riprova tra un po'.
- Non è il codice giusto.

### /ai pacchetto

Compra 5 immagini AI in più con le monete del server.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/ai pacchetto`

**Quando dice di no, o avvisa:**

- In questo server i pacchetti di immagini non sono in vendita.
- Servono … monete.

### /ai parla

Yokai dice una frase a voce, in questo canale o in privato.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/ai parla testo:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | sì | Cosa dire (testo) | da 3 a 300 caratteri |
| `lingua` | no | In che lingua parlare (vuoto: la riconosco dal testo) (testo) | scegli tra: inglese, spagnolo, francese, hindi, italiano, giapponese, portoghese |
| `privato` | no | Sì: il vocale arriva solo a te, nei messaggi privati (sì o no) |  |

**Quando dice di no, o avvisa:**

- La voce di Yokai non è accesa in questo server.
- Si usa in un canale di testo di un server.
- Non riesco a scriverti in privato: hai chiuso i messaggi privati dai membri di questo server.

### /ai personaggio

Parla con un personaggio AI del server.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/ai personaggio nome:testo messaggio:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il personaggio (testo) | da 1 a 40 caratteri |
| `messaggio` | sì | Cosa gli dici (testo) | da 1 a 1000 caratteri |

**Quando dice di no, o avvisa:**

- Personaggio non disponibile in questo server.

### /ai preferenza

Le tue scelte sull'AI: risposte per te e stile imitabile dagli altri.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/ai preferenza`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `acceso` | no | Sì: l'assistente ti risponde. No: per te resta spento (sì o no) |  |
| `stile` | no | Sì: gli altri possono chiedere un messaggio scritto nel tuo stile (di partenza no) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Indica almeno una scelta.

### /ai riassumi

Riassunto degli ultimi messaggi di un canale.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/ai riassumi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Il canale (vuoto: questo) (canale) | tipo: testo, annunci |
| `messaggi` | no | Quanti messaggi leggere (numero intero) | da 10 a 200 |

**Quando dice di no, o avvisa:**

- Non puoi leggere quel canale.
- Non riesco a leggere quel canale.
- Nessun messaggio da riassumere.

### /ai scrivi

Scrive un testo che chiedi: una poesia, una spiegazione, una risposta.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/ai scrivi richiesta:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `richiesta` | sì | Cosa vuoi che scriva (testo) | da 3 a 500 caratteri |
| `privato` | no | Sì: solo tu vedi la risposta (sì o no) |  |
| `a_voce` | no | Sì: anche un vocale in privato (sì o no) |  |

### /ai spiega

Spiega in parole semplici un messaggio (dal suo link).

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/ai spiega link:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `link` | sì | Link del messaggio (tasto destro → Copia link) (testo) | da 20 a 200 caratteri |

**Quando dice di no, o avvisa:**

- Serve il link di un messaggio di questo server.
- Non puoi leggere quel messaggio.
- Il messaggio non ha testo da spiegare.
- Messaggio non trovato.

### /ai spirito

Il tuo spirito Yokai: cresce con la tua attività.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/ai spirito`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `scelta` | no | Vuoi un altro spirito? Scegli cosa ti rappresenta (vuoto: lo decide la tua attività) (testo) | scegli tra: scrittura, voce, costanza, monete, automatico |

### /ai stile

Un messaggio nuovo scritto come scrivi tu (o come chi lo permette).

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/ai stile argomento:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `argomento` | sì | Di cosa deve parlare il messaggio (testo) | da 3 a 200 caratteri |
| `di` | no | Un'altra persona che ha permesso il suo stile (vuoto: tu) (membro) |  |

**Quando dice di no, o avvisa:**

- Non trovo messaggi recenti di questa persona in questo canale da usare come esempio.
- Questa persona non ha permesso il suo stile: si accende con `/ai preferenza`, opzione «stile» su Sì.

### /ai traduci

Traduce un testo nella lingua che scegli.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/ai traduci testo:testo lingua:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | sì | Il testo da tradurre (testo) | da 1 a 1500 caratteri |
| `lingua` | sì | Lingua di arrivo (testo) | da 2 a 5 caratteri |

**Quando dice di no, o avvisa:**

- Lingua non riconosciuta: scegli dall'elenco.

## admin-ai

### /admin-ai attiva

Accende o spegne l'AI (serve consenso)

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai attiva acceso:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `acceso` | sì | Sì per accendere, no per spegnere (sì o no) |  |

### /admin-ai boss avvia

Fa comparire subito il World Boss.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai boss avvia`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Dove compare (vuoto: il canale scelto) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Scegli un canale di testo.

### /admin-ai boss imposta

Canale, giorni, ora e premi del boss

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai boss imposta`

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

### /admin-ai canale

Spegne o riaccende l'AI in un canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai canale canale:#canale acceso:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Il canale (canale) | tipo: testo, annunci |
| `acceso` | sì | Sì: l'AI lavora qui; no: spenta qui (sì o no) |  |

**Quando dice di no, o avvisa:**

- Al massimo … canali con l'AI spenta.

### /admin-ai conoscenza aggiungi

Aggiunge una voce alla conoscenza

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai conoscenza aggiungi`

### /admin-ai conoscenza elenco

Le voci della base di conoscenza.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai conoscenza elenco`

### /admin-ai conoscenza togli

Toglie una voce dalla base di conoscenza.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai conoscenza togli numero:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero della voce (da elenco) (numero intero) | da 1 a 2000000000 |

### /admin-ai costruisci

L'AI propone ruoli e canali; confermi tu

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai costruisci descrizione:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `descrizione` | sì | Che server vuoi? es. 'community di tornei' (testo) | da 10 a 500 caratteri |

**Quando dice di no, o avvisa:**

- L'AI non ha dato una proposta leggibile: riprova con altre parole.

### /admin-ai dungeon avvia

Avvia un dungeon di gruppo in un canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai dungeon avvia`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Dove giocare (vuoto: questo canale) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Scegli un canale di testo.

### /admin-ai dungeon storie

Storie di dungeon pronte per il tema

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai dungeon storie`

### /admin-ai funzioni

Funzioni automatiche: menzione, bandiere

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai funzioni funzione:menzione acceso:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `funzione` | sì | menzione: risponde se nominato; bandiere: traduce (testo) | scegli tra: menzione, bandiere |
| `acceso` | sì | Sì o no (sì o no) |  |

### /admin-ai interruttore

Spegne o riaccende una funzione dell'AI

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai interruttore funzione:scrivi acceso:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `funzione` | sì | La funzione (testo) | scegli tra: scrivi, chiedi, traduci, riassumi, spiega, stile, immagina, ricerca, ticket, giochi |
| `acceso` | sì | Sì o no (sì o no) |  |

### /admin-ai limiti

Tetto di spesa e quote dell'AI

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai limiti`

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

### /admin-ai lore

Tono e ambientazione del server

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai lore tema:yokai`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tema` | sì | Un tema pronto (testo) | scegli tra: yokai, fantasy, cyberpunk, horror, spazio, pirati, nessuno |
| `testo` | no | Testo tuo: 1000 caratteri, 2000 con Premium (testo) | da 1 a 2000 caratteri |
| `nomi_a_tema` | no | Sì: il tema dà nome a monete e livelli (sì o no) |  |

### /admin-ai mistero crea

Nasconde un mistero con codice e premio

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai mistero crea premio:XP ai membri attivi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `premio` | sì | Premio: XP ai membri o canale segreto (testo) | scegli tra: XP ai membri attivi, Canale segreto |
| `xp` | no | Quanti XP (premio XP, al massimo 500) (numero intero) | da 1 a 500 |
| `canale` | no | Il canale segreto (premio canale) (canale) | tipo: testo, annunci |
| `ore` | no | Quante ore resta aperto il canale (numero intero) | da 1 a 168 |

**Quando dice di no, o avvisa:**

- Per il canale segreto scegli quale canale aprire.

### /admin-ai mistero elenco

I misteri del server (codice segreto)

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai mistero elenco`

**Quando dice di no, o avvisa:**

- Nessun mistero.

### /admin-ai mistero togli

Toglie un mistero.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai mistero togli numero:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero nell'elenco (numero intero) | da 1 a 2000000000 |

### /admin-ai moderazione

L'AI segnala allo staff messaggi sospetti

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai moderazione canale:#canale acceso:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Canale da sorvegliare (canale) | tipo: testo, annunci |
| `acceso` | sì | Sì o no (sì o no) |  |
| `avvisi` | no | Dove mandare le segnalazioni (vuoto: log) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Al massimo … canali.

### /admin-ai personaggio

Installa, toglie o cancella un personaggio

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai personaggio azione:installa nome:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: installa, togli, cancella |
| `nome` | sì | Il personaggio (testo) | da 1 a 40 caratteri |

### /admin-ai privacy

Messaggi all'AI, memoria e lunghezza

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai privacy`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `livello` | no | completa: anche riassunti; senza_messaggi: solo richieste (testo) | scegli tra: completa, senza_messaggi |
| `memoria_minuti` | no | Minuti di memoria della conversazione (0 = nessuna) (numero intero) | da 0 a 1440 |
| `lunghezza` | no | Lunghezza delle risposte (testo) | scegli tra: corta, media, lunga |

**Quando dice di no, o avvisa:**

- Indica almeno un valore.

### /admin-ai riepilogo anteprima

Mostra a te il riepilogo di adesso

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai riepilogo anteprima`

### /admin-ai riepilogo imposta

Riepilogo: canale, ora, frequenza, letture

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai riepilogo imposta`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | no | Sì: pubblica il riepilogo. No: spento (sì o no) |  |
| `canale` | no | Dove pubblicarlo (canale) | tipo: testo, annunci |
| `ora` | no | Ora di pubblicazione (fuso di Roma) (numero intero) | da 0 a 23 |
| `frequenza` | no | Ogni giorno o ogni lunedì (testo) | scegli tra: giorno, settimana |
| `leggi_canale` | no | Aggiunge o toglie un canale da riassumere (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Al massimo … canali.

### /admin-ai staff cerca-log

Cerca nei log con una domanda

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai staff cerca-log domanda:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `domanda` | sì | Es.: cosa è successo a @Mario ieri? (testo) | da 3 a 300 caratteri |

### /admin-ai staff incidente

Riassume gli ultimi eventi di sicurezza

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai staff incidente`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ore` | no | Quante ore indietro guardare (di base 24) (numero intero) | da 1 a 168 |

### /admin-ai staff prima-risposta

Prima risposta AI in un pannello ticket

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai staff prima-risposta pannello:testo attiva:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello dei ticket (testo) | da 1 a 50 caratteri |
| `attiva` | sì | Sì: l'AI risponde una volta, lo staff vede (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nessun pannello chiamato **…**.

### /admin-ai staff regola

Chiedi una regola AutoMod: la attivi tu

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai staff regola richiesta:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `richiesta` | sì | Es.: niente link dai nuovi membri (testo) | da 3 a 300 caratteri |

**Quando dice di no, o avvisa:**

- Non ho trovato un filtro adatto. AutoMod ha: link, spam di messaggi, emoji, maiuscole, menzioni di massa, zalgo, phishing.

### /admin-ai staff riassunto-ticket

Riassunto AI nel log a ticket chiuso

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai staff riassunto-ticket pannello:testo attiva:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pannello` | sì | Il pannello dei ticket (testo) | da 1 a 50 caratteri |
| `attiva` | sì | Sì: alla chiusura il riassunto va nel log (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nessun pannello chiamato **…**.

### /admin-ai stato

Stato dell'AI: fornitori e uso del mese

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai stato`

### /admin-ai traduzione

Traduce ogni messaggio di un canale

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai traduzione canale:#canale`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Il canale (canale) | tipo: testo, annunci |
| `lingua` | no | Lingua di arrivo (vuoto: spegne) (testo) | da 2 a 5 caratteri |

**Quando dice di no, o avvisa:**

- Lingua non riconosciuta: scegli dall'elenco.

### /admin-ai vietate

Parole o argomenti che l'AI deve rifiutare.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai vietate azione:aggiungi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: aggiungi, togli, elenco |
| `parola` | no | Parola o frase (per aggiungi e togli) (testo) | da 2 a 60 caratteri |

**Quando dice di no, o avvisa:**

- Al massimo … voci.

### /admin-ai voce imposta

Voce: accesa, tono, canali e momenti

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai voce imposta`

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

Yokai dice un annuncio a voce

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-ai voce parla testo:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | sì | Cosa dire (testo) | da 3 a 300 caratteri |
| `canale` | no | Dove (vuoto: qui) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Scegli un canale di testo.

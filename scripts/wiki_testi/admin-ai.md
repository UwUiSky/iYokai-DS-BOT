Accendere l'AI, decidere cosa può fare, quanto può spendere e quali messaggi può leggere. Finché non usi `attiva`, è **tutto spento**.

## Accendere e controllare

### attiva
Accende o spegne tutto. Accendendola dai il consenso per il server.
> /admin-ai attiva acceso:True

### stato
È accesa? Quanto è stata usata questo mese?

### interruttore
Spegne una sola funzione.
> /admin-ai interruttore funzione:immagina acceso:False

### canale
La spegne o la riaccende in un canale.
> /admin-ai canale canale:#serio acceso:False

### funzioni
Due automatismi: rispondere quando il bot viene menzionato, tradurre con una bandiera come reazione.
> /admin-ai funzioni funzione:bandiere acceso:True

### limiti
Quanto spendere al mese (in centesimi), quante richieste a persona e quante immagini.
> /admin-ai limiti tetto_euro_cent:500 utente_giorno:20 immagini_settimana:5

### privacy
Se l'AI può leggere i messaggi per i riassunti o solo le richieste, per quanti minuti ricorda la conversazione, quanto sono lunghe le risposte.
> /admin-ai privacy livello:senza_messaggi memoria_minuti:0 lunghezza:corta

### vietate
Parole o argomenti da rifiutare sempre.
> /admin-ai vietate azione:aggiungi parola:politica

## Carattere e conoscenza

### lore
Il tono del server: un tema pronto o un testo tuo.
> /admin-ai lore tema:yokai nomi_a_tema:True

### conoscenza aggiungi
Insegna qualcosa sul server (orari, regole, ruoli): si apre una finestra. L'AI lo userà per rispondere.

### conoscenza elenco
Cosa sa già.

### conoscenza togli
Le fa dimenticare una voce.
> /admin-ai conoscenza togli numero:3

### personaggio
Installa, toglie o cancella un personaggio creato dai membri.
> /admin-ai personaggio azione:installa nome:Kuro

## Aiuto allo staff

L'AI **propone**, decide sempre una persona.

### moderazione
Segnala allo staff i messaggi sospetti di un canale. Non punisce mai da sola.
> /admin-ai moderazione canale:#generale acceso:True avvisi:#staff

### staff regola
Descrivi una regola a parole, la prepara, e tu la attivi con un bottone.
> /admin-ai staff regola richiesta:niente link dai nuovi membri

### staff cerca-log
Fai una domanda sui registri.
> /admin-ai staff cerca-log domanda:cosa è successo a @Luca ieri?

### staff incidente
Il riassunto degli ultimi eventi di sicurezza, per capire un attacco in fretta.
> /admin-ai staff incidente ore:24

### staff prima-risposta
Nei ticket di un pannello l'AI dà una prima risposta, in attesa dello staff.
> /admin-ai staff prima-risposta pannello:Supporto attiva:True

### staff riassunto-ticket
Quando un ticket si chiude, un riassunto nel registro.
> /admin-ai staff riassunto-ticket pannello:Supporto attiva:True

### costruisci
Descrivi il server che vorresti: propone ruoli e canali, e crea **solo** dopo la tua conferma.
> /admin-ai costruisci descrizione:community per tornei con zona staff e canali vocali

## Automatismi nei canali

### traduzione
Traduce ogni messaggio di un canale. Senza lingua si spegne.
> /admin-ai traduzione canale:#international lingua:italiano

### riepilogo imposta
Il riassunto della giornata o della settimana. Di base solo numeri; con `leggi_canale` riassume anche un canale.
> /admin-ai riepilogo imposta attivo:True canale:#novita ora:9 frequenza:settimana

### riepilogo anteprima
Lo mostra solo a te.

### voce imposta
La voce del bot: tono, canali, e quando parla (benvenuti, livelli, buongiorno…).
> /admin-ai voce imposta attiva:True tono:dolce

### voce parla
Fa dire un annuncio.
> /admin-ai voce parla testo:Il torneo sta per iniziare! canale:#annunci

## Giochi di gruppo

### boss imposta
Il World Boss: un nemico che tutto il server batte insieme. Scegli canale, giorni e ora.
> /admin-ai boss imposta canale:#eventi giorni:ven ora:21 acceso:True

### boss avvia
Lo fa comparire subito.

### dungeon avvia
Un'avventura di gruppo raccontata dall'AI.
> /admin-ai dungeon avvia canale:#eventi

### dungeon storie
Quante storie sono già pronte per il tema del server.

### mistero crea
Nasconde un codice nel server: chi lo trova fa vincere tutti.
> /admin-ai mistero crea premio:XP ai membri attivi xp:200

### mistero elenco
I misteri e i loro codici. Solo per te: non farli vedere.

### mistero togli
Ne cancella uno.
> /admin-ai mistero togli numero:1

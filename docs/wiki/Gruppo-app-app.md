<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-iYokai-App.md)

# iYokai App

**iYokai App** si installa **sul tuo account**, non su un server: i comandi funzionano ovunque, anche in privato e dove il bot non c'è (tranne `/canale`, vedi sotto). Con `privata:True` la risposta la vedi solo tu.

66 comandi · Categoria: [iYokai App e iYokai Desktop](Comandi-App-utente.md) · Guida: [App e Desktop](App-e-Desktop.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Per iniziare](#per-iniziare)**

- [`/trova`](#trova): Cerca una funzione di iYokai App: comandi e menu sul messaggio.
- [`/assistente`](#assistente): Il tuo assistente personale: chiedi come fare una cosa.
- [`/profilo`](#profilo): La scheda di un utente; il tuo profilo globale e la rank card.

**[Promemoria e note](#promemoria-e-note)**

- [`/promemoria crea`](#promemoria-crea): Ti scrivo in DM tra il tempo che scegli.
- [`/promemoria elenco`](#promemoria-elenco): Mostra i tuoi promemoria in sospeso.
- [`/promemoria annulla`](#promemoria-annulla): Annulla un tuo promemoria.
- [`/note aggiungi`](#note-aggiungi): Aggiunge una nota, o una voce a una lista.
- [`/note elenco`](#note-elenco): Mostra le tue note, o una lista.
- [`/note rimuovi`](#note-rimuovi): Toglie una nota o una voce di lista.
- [`/segnalibri elenco`](#segnalibri-elenco): Mostra i tuoi segnalibri, i più recenti prima.
- [`/segnalibri rimuovi`](#segnalibri-rimuovi): Toglie un segnalibro.

**[Nel canale dove sei](#nel-canale-dove-sei)**

- [`/canale riassumi`](#canale-riassumi): Riassume gli ultimi messaggi del canale.
- [`/canale traduci`](#canale-traduci): Traduce gli ultimi messaggi del canale nella tua lingua.
- [`/canale cerca`](#canale-cerca): Cerca un testo negli ultimi messaggi del canale.
- [`/canale promemoria`](#canale-promemoria): Il bot scrive un promemoria in questo canale tra il tempo che scegli.

**[Risposte pronte](#risposte-pronte)**

- [`/risposta salva`](#risposta-salva): Salva una risposta pronta (testo, o embed con titolo, colore e immagine).
- [`/risposta usa`](#risposta-usa): Scrive una tua risposta pronta come risposta dell'app.
- [`/risposta elenco`](#risposta-elenco): Le tue risposte pronte.
- [`/risposta rimuovi`](#risposta-rimuovi): Toglie una risposta pronta.

**[Strumenti](#strumenti)**

- [`/strumenti calcola`](#strumenti-calcola): Calcola un'espressione, es. (2+3)*4 o sqrt(16).
- [`/strumenti converti`](#strumenti-converti): Converte lunghezze, pesi, volumi, velocità, dati e temperature.
- [`/strumenti fuso`](#strumenti-fuso): Che ora è in un altro fuso orario.
- [`/strumenti colore`](#strumenti-colore): Mostra un colore in HEX, RGB e HSL.
- [`/strumenti qr`](#strumenti-qr): Crea un codice QR da un testo o un link.

**[Svago](#svago)**

- [`/divertimento dado`](#divertimento-dado): Tira un dado, o una formula come 3d6+2.
- [`/divertimento moneta`](#divertimento-moneta): Lancia una moneta: testa o croce.
- [`/divertimento numero`](#divertimento-numero): Un numero a caso in un intervallo.
- [`/divertimento scegli`](#divertimento-scegli): Scelgo a caso tra le opzioni che scrivi.
- [`/divertimento palla8`](#divertimento-palla8): Fai una domanda alla palla magica 8.
- [`/divertimento forbici`](#divertimento-forbici): Carta, forbici, sasso contro il bot.
- [`/divertimento barzelletta`](#divertimento-barzelletta): Racconta una barzelletta a caso.
- [`/divertimento curiosita`](#divertimento-curiosita): Mostra una curiosità a caso.
- [`/divertimento citazione`](#divertimento-citazione): Mostra una citazione a caso.
- [`/divertimento casuale`](#divertimento-casuale): Preferiresti, argomento, consiglio, oggetto magico.
- [`/divertimento ship`](#divertimento-ship): Calcola la compatibilità tra due utenti.
- [`/divertimento valuta`](#divertimento-valuta): Valuta qualcosa da 0 a 10.
- [`/divertimento testo`](#divertimento-testo): Scrivi un testo in uno stile speciale.
- [`/divertimento meme`](#divertimento-meme): Un meme con testo sopra e sotto, su un'immagine o su un avatar.
- [`/divertimento effetto`](#divertimento-effetto): Effetto sull'avatar: arcobaleno, R.I.P., ricercato, triggered.
- [`/divertimento animale`](#divertimento-animale): Mostra l'immagine di un animale a caso.
- [`/divertimento immagine`](#divertimento-immagine): Cerca un'immagine adatta a tutti su Pixabay.

**[Musica](#musica)**

- [`/playlist crea`](#playlist-crea): Crea una playlist vuota.
- [`/playlist aggiungi`](#playlist-aggiungi): Aggiunge un brano a una tua playlist.
- [`/playlist mostra`](#playlist-mostra): Mostra i brani di una tua playlist.
- [`/playlist elenco`](#playlist-elenco): Le tue playlist.
- [`/playlist togli`](#playlist-togli): Toglie un brano da una tua playlist.
- [`/playlist elimina`](#playlist-elimina): Elimina una tua playlist.
- [`/radio ora`](#radio-ora): Cosa suona adesso nella radio iYokai, con il link per cercare il testo.

**[iYokai Desktop e Android](#iyokai-desktop-e-android)**

- [`/desktop collega`](#desktop-collega): Collega iYokai Desktop: scrivi il codice breve che mostra il programma.
- [`/desktop stato`](#desktop-stato): Come è collegato iYokai Desktop e quali avvisi hai.
- [`/desktop avvisi`](#desktop-avvisi): Accendi o spegni gli avvisi per menzioni e risposte sul programma.
- [`/desktop parole`](#desktop-parole): Le parole chiave che ti avvisano (separate da virgole; vuoto le toglie).
- [`/desktop dispositivi`](#desktop-dispositivi): I dispositivi collegati a iYokai Desktop: guardali e scollegali.
- [`/desktop staff`](#desktop-staff): Dai o togli a un dispositivo il permesso di agire sui server dove sei staff.
- [`/desktop scollega`](#desktop-scollega): Revoca il codice: il programma non entra più.

**[Le tue impostazioni](#le-tue-impostazioni)**

- [`/impostazioni mostra`](#impostazioni-mostra): Le tue impostazioni di adesso.
- [`/impostazioni lingua`](#impostazioni-lingua): Italiano o inglese per le risposte che vedi solo tu.
- [`/impostazioni risposte`](#impostazioni-risposte): Le risposte dei comandi le vedi solo tu, o le vedono tutti.
- [`/impostazioni dm`](#impostazioni-dm): L'app può scriverti in DM (promemoria, ricordamelo)?
- [`/impostazioni profilo`](#impostazioni-profilo): Gli altri vedono il tuo profilo globale (livello, clan, medaglie).
- [`/impostazioni storico`](#impostazioni-storico): Salvare i tuoi ultimi comandi (spegnere cancella lo storico).
- [`/storico elenco`](#storico-elenco): I tuoi ultimi comandi.
- [`/storico azzera`](#storico-azzera): Cancella il tuo storico dei comandi.

**[Chiedere aiuto](#chiedere-aiuto)**

- [`/supporto apri`](#supporto-apri): Apri una richiesta di assistenza con lo staff di iYokai.
- [`/supporto rispondi`](#supporto-rispondi): Scrivi allo staff nella tua richiesta aperta.
- [`/supporto elenco`](#supporto-elenco): Le tue ultime richieste di assistenza.

## Per iniziare

### /trova

**Cerca una funzione di iYokai App: comandi e menu sul messaggio.**

Non sai che comando usare? Scrivi cosa vuoi fare.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/trova cosa:tradurre un messaggio`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `cosa` | sì | Cosa vuoi fare, con parole tue (testo) | da 2 a 100 caratteri |

### /assistente

**Il tuo assistente personale: chiedi come fare una cosa.**

Fai una domanda su come si fa una cosa, anche con risposta a voce.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/assistente domanda:come creo un promemoria?`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `domanda` | sì | La tua domanda (testo) | da 2 a 500 caratteri |
| `a_voce` | no | Sì: anche un vocale in privato (sì o no) |  |

### /profilo

**La scheda di un utente; il tuo profilo globale e la rank card.**

Il tuo profilo globale: livello, clan, medaglie. Con `carta:True` l'immagine.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/profilo carta:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | no | Di chi (vuoto: tu) (membro) |  |
| `carta` | no | Mostra anche la rank card globale come immagine (sì o no) |  |

## Promemoria e note

### /promemoria crea

**Ti scrivo in DM tra il tempo che scegli.**

Ti scrive in privato tra il tempo che scegli.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/promemoria crea durata:30m testo:spegnere il forno`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `durata` | sì | Tra quanto, es. 30m, 2h, 7d (testo) | da 2 a 10 caratteri |
| `testo` | sì | Cosa ricordarti (testo) | da 1 a 1500 caratteri |

**Quando dice di no, o avvisa:**

- Hai spento i messaggi diretti dall'app: riaccendili con `/impostazioni dm`.
- Hai già … promemoria: annullane uno con `/promemoria annulla`.

### /promemoria elenco

**Mostra i tuoi promemoria in sospeso.**

Quelli in attesa.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Si scrive:** `/promemoria elenco`

**Quando dice di no, o avvisa:**

- Nessun promemoria in sospeso.

### /promemoria annulla

**Annulla un tuo promemoria.**

Ne toglie uno.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/promemoria annulla numero:2`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero del promemoria (da /promemoria elenco) (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Non trovo un tuo promemoria con questo numero.

### /note aggiungi

**Aggiunge una nota, o una voce a una lista.**

Una nota, o una voce in una lista.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/note aggiungi testo:latte lista:spesa`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | sì | Cosa scrivere (testo) | da 1 a 500 caratteri |
| `lista` | no | Il nome della lista (vuoto: le note) (testo) | da 1 a 30 caratteri |

### /note elenco

**Mostra le tue note, o una lista.**

Le tue note, o una lista.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/note elenco lista:spesa`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `lista` | no | Il nome della lista (vuoto: le note e l'elenco delle liste) (testo) | da 1 a 30 caratteri |

### /note rimuovi

**Toglie una nota o una voce di lista.**

Ne toglie una.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/note rimuovi numero:3`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero (da /note elenco) (numero intero) | da 1 a 9007199254740991 |

### /segnalibri elenco

**Mostra i tuoi segnalibri, i più recenti prima.**

I messaggi che hai salvato dal menu del messaggio, «Salva nei segnalibri».

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Si scrive:** `/segnalibri elenco`

### /segnalibri rimuovi

**Toglie un segnalibro.**

Ne toglie uno.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/segnalibri rimuovi numero:3`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero del segnalibro (da /segnalibri elenco) (numero intero) | da 1 a 2147483647 |

## Nel canale dove sei

Questi quattro sono l'eccezione: funzionano solo nei server dove c'è **anche il bot iYokai**, e solo nei canali che puoi leggere anche tu.

### /canale riassumi

**Riassume gli ultimi messaggi del canale.**

Il riassunto degli ultimi messaggi.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/canale riassumi messaggi:50`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `messaggi` | no | Quanti messaggi leggere (5-100) (numero intero) | da 5 a 100 |
| `pubblica` | no | Mostra la risposta a tutti nel canale (sì o no) |  |

**Quando dice di no, o avvisa:**

- Questa funzione serve il bot iYokai in questo server, con il permesso di leggere e scrivere in questo canale, e tu devi poter leggere questo canale. Qui non è possibile.
- Non ci sono messaggi da usare qui.

### /canale traduci

**Traduce gli ultimi messaggi del canale nella tua lingua.**

Li traduce nella tua lingua.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/canale traduci messaggi:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `messaggi` | no | Quanti messaggi tradurre (2-20) (numero intero) | da 2 a 20 |
| `pubblica` | no | Mostra la risposta a tutti nel canale (sì o no) |  |

**Quando dice di no, o avvisa:**

- Questa funzione serve il bot iYokai in questo server, con il permesso di leggere e scrivere in questo canale, e tu devi poter leggere questo canale. Qui non è possibile.
- Non ci sono messaggi da usare qui.

### /canale cerca

**Cerca un testo negli ultimi messaggi del canale.**

Trova una parola negli ultimi messaggi.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/canale cerca testo:orario`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | sì | Cosa cercare (testo) | da 2 a 100 caratteri |
| `messaggi` | no | Quanti messaggi guardare (10-200) (numero intero) | da 10 a 200 |
| `pubblica` | no | Mostra la risposta a tutti nel canale (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non ho trovato «…» negli ultimi … messaggi del canale.
- Questa funzione serve il bot iYokai in questo server, con il permesso di leggere e scrivere in questo canale, e tu devi poter leggere questo canale. Qui non è possibile.

### /canale promemoria

**Il bot scrive un promemoria in questo canale tra il tempo che scegli.**

Un promemoria **nel canale**, non in privato.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/canale promemoria durata:1h testo:Si comincia!`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `durata` | sì | Tra quanto, es. 30m, 2h, 7d (testo) | da 2 a 10 caratteri |
| `testo` | sì | Cosa ricordare (testo) | da 1 a 1500 caratteri |

**Quando dice di no, o avvisa:**

- Non puoi scrivere in questo canale, quindi il bot non ci scrive per te.
- Hai già … promemoria: annullane uno con `/promemoria annulla`.
- Questa funzione serve il bot iYokai in questo server, con il permesso di leggere e scrivere in questo canale, e tu devi poter leggere questo canale. Qui non è possibile.

## Risposte pronte

Testi che scrivi spesso, richiamati con un nome.

### /risposta salva

**Salva una risposta pronta (testo, o embed con titolo, colore e immagine).**

Ne salva una, anche con titolo e colore.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/risposta salva nome:orari testo:Sono attivo dalle 18 alle 22`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il nome per richiamarla (lettere, numeri, - e _) (testo) | da 1 a 32 caratteri |
| `testo` | sì | Il testo della risposta (testo) | da 1 a 2000 caratteri |
| `titolo` | no | Titolo dell'embed (facoltativo) (testo) | da 0 a 256 caratteri |
| `colore` | no | Colore dell'embed, es. #ff8800 (facoltativo) (testo) | da 0 a 20 caratteri |
| `immagine` | no | Indirizzo https di un'immagine per l'embed (facoltativo) (testo) | da 0 a 300 caratteri |

### /risposta usa

**Scrive una tua risposta pronta come risposta dell'app.**

La scrive nella chat.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/risposta usa nome:orari`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il nome della risposta (testo) | da 1 a 32 caratteri |
| `privata` | no | Solo tu la vedi (di base la vedono tutti) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non trovo una tua risposta chiamata `…`.

### /risposta elenco

**Le tue risposte pronte.**

Quelle che hai.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Si scrive:** `/risposta elenco`

**Quando dice di no, o avvisa:**

- Non hai risposte pronte. Creane una con `/risposta salva`.

### /risposta rimuovi

**Toglie una risposta pronta.**

Ne toglie una.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/risposta rimuovi nome:orari`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il nome della risposta (testo) | da 1 a 32 caratteri |

## Strumenti

### /strumenti calcola

**Calcola un'espressione, es. (2+3)*4 o sqrt(16).**

Una calcolatrice.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/strumenti calcola espressione:(2+3)*4`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `espressione` | sì | Numeri, + - * / ** % ( ), sqrt, abs, round, pi (testo) | da 1 a 100 caratteri |

### /strumenti converti

**Converte lunghezze, pesi, volumi, velocità, dati e temperature.**

Chilometri, chili, gradi e altre misure.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/strumenti converti valore:10 da:km a:mi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `valore` | sì | Il numero da convertire (numero) | da -1000000000000.0 a 1000000000000.0 |
| `da` | sì | Unità di partenza, es. km (testo) | da 1 a 10 caratteri |
| `a` | sì | Unità di arrivo, es. mi (testo) | da 1 a 10 caratteri |

### /strumenti fuso

**Che ora è in un altro fuso orario.**

Che ora è da un'altra parte.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/strumenti fuso a:Asia/Tokyo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `a` | sì | Fuso di arrivo, es. Asia/Tokyo (testo) | da 1 a 40 caratteri |
| `da` | no | Fuso di partenza (vuoto: UTC) (testo) | da 1 a 40 caratteri |
| `ora` | no | Ora di oggi nel fuso di partenza, HH:MM (vuoto: adesso) (testo) | da 3 a 5 caratteri |

### /strumenti colore

**Mostra un colore in HEX, RGB e HSL.**

Fa vedere un colore e i suoi codici.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/strumenti colore codice:#C24A3A`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | sì | Es. #ff8800, f80 o rgb(255,136,0) (testo) | da 1 a 30 caratteri |

### /strumenti qr

**Crea un codice QR da un testo o un link.**

Crea un codice QR.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/strumenti qr testo:https://esempio.it`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | sì | Il testo o il link (fino a 300 caratteri) (testo) | da 1 a 300 caratteri |

## Svago

### /divertimento dado

**Tira un dado, o una formula come 3d6+2.**

Un dado o una formula.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/divertimento dado formula:3d6+2`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `facce` | no | Facce del dado (2-1000) (numero intero) | da 2 a 1000 |
| `formula` | no | Formula da gioco di ruolo, al posto delle facce (testo) | da 2 a 20 caratteri |
| `privata` | no | Solo tu (sì o no) |  |

### /divertimento moneta

**Lancia una moneta: testa o croce.**

Testa o croce.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Si scrive:** `/divertimento moneta`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `privata` | no | Solo tu vedi la risposta (sì o no) |  |

### /divertimento numero

**Un numero a caso in un intervallo.**

Un numero a caso.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/divertimento numero minimo:1 massimo:50`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `minimo` | no | Estremo più basso (numero intero) | da -1000000 a 1000000 |
| `massimo` | no | Estremo più alto (numero intero) | da -1000000 a 1000000 |
| `privata` | no | Solo tu (sì o no) |  |

### /divertimento scegli

**Scelgo a caso tra le opzioni che scrivi.**

Sceglie tra le tue opzioni.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/divertimento scegli opzioni:pizza, sushi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `opzioni` | sì | Opzioni separate da virgola (da 2 a 20) (testo) | da 3 a 500 caratteri |
| `privata` | no | Solo tu (sì o no) |  |

### /divertimento palla8

**Fai una domanda alla palla magica 8.**

La palla magica.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/divertimento palla8 domanda:Pioverà?`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `domanda` | sì | La tua domanda (testo) | da 1 a 300 caratteri |
| `privata` | no | Solo tu (sì o no) |  |

### /divertimento forbici

**Carta, forbici, sasso contro il bot.**

Sasso, carta, forbici contro il bot.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Si scrive:** `/divertimento forbici scelta:Sasso`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `scelta` | sì | Sasso, carta o forbici (testo) | scegli tra: Sasso, Carta, Forbici |
| `privata` | no | Solo tu (sì o no) |  |

### /divertimento barzelletta

**Racconta una barzelletta a caso.**

Una barzelletta.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Si scrive:** `/divertimento barzelletta`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tema` | no | Un tema (facoltativo) (testo) | scegli tra: Papà, Videogiochi, Informatica, Chuck |
| `privata` | no | Solo tu (sì o no) |  |

### /divertimento curiosita

**Mostra una curiosità a caso.**

Una curiosità.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Si scrive:** `/divertimento curiosita`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `animale` | no | Curiosità su gatti o cani (facoltativo) (testo) | scegli tra: Gatti, Cani |
| `privata` | no | Solo tu (sì o no) |  |

### /divertimento citazione

**Mostra una citazione a caso.**

Una citazione.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Si scrive:** `/divertimento citazione`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `privata` | no | Solo tu (sì o no) |  |

### /divertimento casuale

**Preferiresti, argomento, consiglio, oggetto magico.**

Un argomento, un consiglio, un «preferiresti».

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Si scrive:** `/divertimento casuale tipo:Preferiresti…?`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tipo` | sì | Cosa vuoi (testo) | scegli tra: Preferiresti…?, Argomento di conversazione, Consiglio, Oggetto magico |
| `privata` | no | Solo tu (sì o no) |  |

### /divertimento ship

**Calcola la compatibilità tra due utenti.**

La compatibilità tra due persone, per ridere.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/divertimento ship utente1:@Luca utente2:@Sara`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente1` | sì | Il primo utente (membro) |  |
| `utente2` | sì | Il secondo utente (membro) |  |
| `privata` | no | Solo tu (sì o no) |  |

### /divertimento valuta

**Valuta qualcosa da 0 a 10.**

Un voto da 0 a 10.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/divertimento valuta cosa:la pizza con l'ananas`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `cosa` | sì | Cosa vuoi far valutare (testo) | da 1 a 200 caratteri |
| `privata` | no | Solo tu (sì o no) |  |

### /divertimento testo

**Scrivi un testo in uno stile speciale.**

Riscrive una frase con caratteri speciali.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Si scrive:** `/divertimento testo stile:Largo testo:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `stile` | sì | Come trasformare il testo (testo) | scegli tra: Largo, Corsivo, Corsivo grassetto, Gotico, Gotico grassetto, Doppio, Maiuscoletto, Emoji, Applauso, Separato, Owo |
| `testo` | sì | Il testo (massimo 500 caratteri) (testo) | da 1 a 500 caratteri |
| `privata` | no | Solo tu (sì o no) |  |

### /divertimento meme

**Un meme con testo sopra e sotto, su un'immagine o su un avatar.**

Un meme con le tue scritte.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/divertimento meme alto:quando il bot basso:funziona immagine:(file)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `alto` | no | Testo in alto (testo) | da 0 a 100 caratteri |
| `basso` | no | Testo in basso (testo) | da 0 a 100 caratteri |
| `immagine` | no | Immagine (senza: il tuo avatar) (file) |  |
| `utente` | no | Usa l'avatar di questo utente (membro) |  |
| `privata` | no | Solo tu (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non sono riuscito a scaricare l'immagine.
- Non sono riuscito a elaborare questa immagine.

### /divertimento effetto

**Effetto sull'avatar: arcobaleno, R.I.P., ricercato, triggered.**

Un effetto su una foto profilo.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Si scrive:** `/divertimento effetto tipo:Arcobaleno`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tipo` | sì | Che effetto (testo) | scegli tra: Arcobaleno, Lapide R.I.P., Ricercato, Triggered (GIF) |
| `immagine` | no | Immagine (senza: avatar) (file) |  |
| `utente` | no | Usa l'avatar di questo utente (membro) |  |
| `nome` | no | Nome sul manifesto o sulla lapide (massimo 40) (testo) | da 1 a 40 caratteri |
| `privata` | no | Solo tu (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non sono riuscito a scaricare l'immagine.
- Non sono riuscito a elaborare questa immagine.

### /divertimento animale

**Mostra l'immagine di un animale a caso.**

La foto di un animale.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Si scrive:** `/divertimento animale specie:Cane`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `specie` | sì | Che animale vuoi vedere? (testo) | scegli tra: Cane, Gatto, Volpe |
| `privata` | no | Solo tu (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non sono riuscito a recuperare un'immagine adesso. Riprova più tardi.

### /divertimento immagine

**Cerca un'immagine adatta a tutti su Pixabay.**

Cerca una foto adatta a tutti.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/divertimento immagine cerca:volpe nella neve`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `cerca` | sì | Cosa vuoi cercare? (testo) | da 1 a 100 caratteri |
| `privata` | no | Solo tu (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nessun risultato per questa ricerca (o Pixabay non risponde).

## Musica

### /playlist crea

**Crea una playlist vuota.**

Una playlist tua, la stessa di `/music-playlist`.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/playlist crea nome:studio`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il nome (lettere, numeri, - e _) (testo) | da 1 a 32 caratteri |

### /playlist aggiungi

**Aggiunge un brano a una tua playlist.**

Aggiunge un brano.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/playlist aggiungi nome:studio brano:shiki no uta`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | La playlist (testo) | da 1 a 32 caratteri |
| `brano` | sì | Titolo e artista del brano (testo) | da 1 a 100 caratteri |

### /playlist mostra

**Mostra i brani di una tua playlist.**

I suoi brani.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/playlist mostra nome:studio`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | La playlist (testo) | da 1 a 32 caratteri |

### /playlist elenco

**Le tue playlist.**

Tutte le tue.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Si scrive:** `/playlist elenco`

**Quando dice di no, o avvisa:**

- Non hai playlist. Creane una con `/playlist crea`.

### /playlist togli

**Toglie un brano da una tua playlist.**

Toglie un brano.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/playlist togli nome:studio posizione:4`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | La playlist (testo) | da 1 a 32 caratteri |
| `posizione` | sì | Il numero del brano (lo vedi con /playlist mostra) (numero intero) | da 1 a 50 |

### /playlist elimina

**Elimina una tua playlist.**

La cancella.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/playlist elimina nome:studio`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | La playlist (testo) | da 1 a 32 caratteri |

### /radio ora

**Cosa suona adesso nella radio iYokai, con il link per cercare il testo.**

Cosa suona adesso la radio iYokai.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Si scrive:** `/radio ora`

**Quando dice di no, o avvisa:**

- La radio iYokai è spenta adesso.

## iYokai Desktop e Android

### /desktop collega

**Collega iYokai Desktop: scrivi il codice breve che mostra il programma.**

Collega il programma al tuo account. **Non usare mai un codice dato da qualcun altro**: vedrebbe i tuoi avvisi.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/desktop collega codice:AB12CD34`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | no | Il codice breve mostrato dal programma (ABC-DEF); vuoto: crea un codice lungo da incollare a mano (testo) | da 0 a 12 caratteri |
| `nome` | no | Solo senza codice: il nome del dispositivo (predefinito: Programma) (testo) | da 0 a 40 caratteri |

**Quando dice di no, o avvisa:**

- Il nome del dispositivo deve avere da 1 a 40 caratteri: lettere, cifre, spazi e . ( ) - _ (niente simboli speciali).
- Troppi tentativi. Aspetta un minuto e riprova.
- Codice non valido, scaduto o già usato. Chiedine uno nuovo al programma (vale 5 minuti).

### /desktop stato

**Come è collegato iYokai Desktop e quali avvisi hai.**

Com'è collegato e quali avvisi hai.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Si scrive:** `/desktop stato`

### /desktop avvisi

**Accendi o spegni gli avvisi per menzioni e risposte sul programma.**

Accende o spegne gli avvisi sul computer.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/desktop avvisi acceso:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `acceso` | sì | Sì: ti avviso; no: non salvo più nulla (sì o no) |  |

### /desktop parole

**Le parole chiave che ti avvisano (separate da virgole; vuoto le toglie).**

Parole che ti fanno arrivare un avviso.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/desktop parole parole:torneo, iyokai`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `parole` | no | Fino a 10 parole, da 2 a 30 lettere (testo) | da 0 a 400 caratteri |

### /desktop dispositivi

**I dispositivi collegati a iYokai Desktop: guardali e scollegali.**

I tuoi dispositivi, per scollegarne uno.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Si scrive:** `/desktop dispositivi`

**Quando dice di no, o avvisa:**

- Nessun dispositivo è collegato a iYokai Desktop.

### /desktop staff

**Dai o togli a un dispositivo il permesso di agire sui server dove sei staff.**

Permette a un dispositivo di agire nei server dove sei staff. A ogni azione il bot ricontrolla i tuoi permessi.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Si scrive:** `/desktop staff dispositivo:testo acceso:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `dispositivo` | sì | Il dispositivo (testo) |  |
| `acceso` | sì | Sì: può agire (con conferma); no: solo i tuoi avvisi (sì o no) |  |

**Quando dice di no, o avvisa:**

- Dispositivo non trovato (forse è già scollegato).

### /desktop scollega

**Revoca il codice: il programma non entra più.**

Toglie il codice: il programma non entra più.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Si scrive:** `/desktop scollega`

## Le tue impostazioni

### /impostazioni mostra

**Le tue impostazioni di adesso.**

Come sono adesso.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Si scrive:** `/impostazioni mostra`

### /impostazioni lingua

**Italiano o inglese per le risposte che vedi solo tu.**

La lingua delle risposte che vedi solo tu.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Si scrive:** `/impostazioni lingua lingua:Italiano`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `lingua` | sì | La lingua; «server» torna a quella del server (testo) | scegli tra: Italiano, English, Server |

### /impostazioni risposte

**Le risposte dei comandi le vedi solo tu, o le vedono tutti.**

Se le risposte le vedi solo tu o tutti.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/impostazioni risposte private:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `private` | sì | Sì: solo tu (consigliato). No: tutti nel canale (sì o no) |  |

### /impostazioni dm

**L'app può scriverti in DM (promemoria, ricordamelo)?**

Se l'app può scriverti in privato. Serve per i promemoria.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/impostazioni dm attivi:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivi` | sì | Sì: promemoria e avvisi in DM. No: niente DM (sì o no) |  |

### /impostazioni profilo

**Gli altri vedono il tuo profilo globale (livello, clan, medaglie).**

Se gli altri possono vedere il tuo profilo.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/impostazioni profilo visibile:False`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `visibile` | sì | Sì: chi guarda il tuo profilo vede anche i dati di tutti i server. No: solo tu (sì o no) |  |

### /impostazioni storico

**Salvare i tuoi ultimi comandi (spegnere cancella lo storico).**

Se ricordare i tuoi ultimi comandi. Spegnerlo cancella anche quelli già salvati.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/impostazioni storico attivo:False`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | sì | Sì: salvo gli ultimi comandi. No: non salvo e cancello quelli che ho (sì o no) |  |

### /storico elenco

**I tuoi ultimi comandi.**

I tuoi ultimi comandi, tenuti al massimo 90 giorni.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Si scrive:** `/storico elenco`

**Quando dice di no, o avvisa:**

- Lo storico è spento: accendilo con `/impostazioni storico`.
- Lo storico è vuoto: comparirà dai prossimi comandi.

### /storico azzera

**Cancella il tuo storico dei comandi.**

Li cancella.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Si scrive:** `/storico azzera`

## Chiedere aiuto

### /supporto apri

**Apri una richiesta di assistenza con lo staff di iYokai.**

Una richiesta allo staff di iYokai. Ti rispondono in privato.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/supporto apri oggetto:Desktop non si collega testo:Mi dice codice scaduto`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `oggetto` | sì | Di cosa si tratta, in breve (testo) | da 3 a 80 caratteri |
| `testo` | sì | Spiega il problema (testo) | da 10 a 1500 caratteri |

**Quando dice di no, o avvisa:**

- Hai già 3 richieste aperte: aspetta la risposta dello staff.

### /supporto rispondi

**Scrivi allo staff nella tua richiesta aperta.**

Aggiunge qualcosa a una richiesta aperta.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Esempio:** `/supporto rispondi numero:8 testo:Ora funziona, grazie!`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero della richiesta (numero intero) | da 1 a 2147483647 |
| `testo` | sì | Cosa vuoi aggiungere (testo) | da 1 a 1500 caratteri |

**Quando dice di no, o avvisa:**

- Non trovo una tua richiesta aperta con questo numero.

### /supporto elenco

**Le tue ultime richieste di assistenza.**

Le tue richieste.

- **Chi:** tutti
- **Dove:** ovunque, dopo aver installato iYokai App sul tuo account
- **Si scrive:** `/supporto elenco`

**Quando dice di no, o avvisa:**

- Non hai richieste di assistenza.

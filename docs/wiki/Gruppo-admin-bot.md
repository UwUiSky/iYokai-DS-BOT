<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-bot.md)

# /admin-bot

Le impostazioni generali: quali moduli sono accesi, in che lingua parla il bot, dove risponde, i nomi brevi dei comandi, il premium. È il primo gruppo da aprire dopo aver invitato il bot.

24 comandi · Categoria: [Configurazione del bot](Comandi-Configurazione.md) · Guida: [Primi passi](Primi-passi.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Primo avvio e moduli](#primo-avvio-e-moduli)**

- [`/admin-bot setup guidato`](#admin-bot-setup-guidato): Primo setup o modifica del setup, passo per passo e con riepilogo.
- [`/admin-bot setup wizard`](#admin-bot-setup-wizard): Configura passo-passo ruoli e moduli del bot, una categoria alla volta.
- [`/admin-bot setup attiva`](#admin-bot-setup-attiva): Attiva o disattiva i moduli del bot, per categoria.
- [`/admin-bot setup identita-bot`](#admin-bot-setup-identita-bot): Nome e logo degli altri bot di iYokai in questo server.

**[Lingua](#lingua)**

- [`/admin-bot lingua set`](#admin-bot-lingua-set): Imposta la lingua di questo server.
- [`/admin-bot lingua show`](#admin-bot-lingua-show): Mostra la lingua impostata per questo server.

**[Nomi brevi (alias)](#nomi-brevi-alias)**

- [`/admin-bot alias aggiungi`](#admin-bot-alias-aggiungi): Crea o cambia un alias: un nome breve per un comando.
- [`/admin-bot alias togli`](#admin-bot-alias-togli): Toglie un alias (uno di base si spegne soltanto qui).
- [`/admin-bot alias elenco`](#admin-bot-alias-elenco): Mostra gli alias del server.
- [`/admin-bot alias prefisso`](#admin-bot-alias-prefisso): Mostra o aggiunge un prefisso a «!» per alias e comandi personalizzati.

**[Dove e per chi risponde (politica)](#dove-e-per-chi-risponde-politica)**

- [`/admin-bot politica comando`](#admin-bot-politica-comando): Spegne o riaccende un singolo comando.
- [`/admin-bot politica canali`](#admin-bot-politica-canali): Dove il bot risponde ai comandi.
- [`/admin-bot politica ruolo-richiesto`](#admin-bot-politica-ruolo-richiesto): Chi usa un comando deve avere un certo ruolo.
- [`/admin-bot politica ignora`](#admin-bot-politica-ignora): Il bot ignora un ruolo o un utente.
- [`/admin-bot politica elenco`](#admin-bot-politica-elenco): Mostra la politica dei comandi e, se vuoi, azzera un elenco.
- [`/admin-bot politica diagnosi`](#admin-bot-politica-diagnosi): Scopre perché un comando non funziona qui.

**[Premium](#premium)**

- [`/admin-bot premium stato`](#admin-bot-premium-stato): Mostra come è sbloccato il premium in questo server.
- [`/admin-bot premium assegna`](#admin-bot-premium-assegna): Metti uno dei tuoi posti premium su questo server.
- [`/admin-bot premium togli-posto`](#admin-bot-premium-togli-posto): Togli il tuo posto premium da questo server.
- [`/admin-bot premium riscatta`](#admin-bot-premium-riscatta): Riscatta un codice premium per questo server.
- [`/admin-bot premium sblocca`](#admin-bot-premium-sblocca): Sblocca un modulo premium per 30 giorni con le monete della cassa del server.
- [`/admin-bot premium aspetto`](#admin-bot-premium-aspetto): Avatar, banner e descrizione del bot in questo server (premium).
- [`/admin-bot premium marchio`](#admin-bot-premium-marchio): Usa un bot con il tuo nome e il tuo avatar (premium).
- [`/admin-bot premium chiave`](#admin-bot-premium-chiave): Usa la tua chiave API per i servizi AI: dà il livello VIP.

## Primo avvio e moduli

Un **modulo** è una funzione del bot (musica, ticket, livelli…). Quelli spenti non fanno niente.

### /admin-bot setup guidato

**Primo setup o modifica del setup, passo per passo e con riepilogo.**

La strada consigliata per iniziare. Un passo alla volta scegli lingua, ruoli dello staff e moduli; alla fine vedi il riepilogo e **solo lì** si salva. Si può rifare quando vuoi: parte dalle scelte già fatte.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot setup guidato`

**Quando dice di no, o avvisa:**

- Nessun modulo disponibile per il wizard al momento. Usa `/admin-bot setup attiva`.
- Questa procedura funziona solo in un server.
- Non hai più il permesso per questa procedura. Non è stato salvato niente.

### /admin-bot setup wizard

**Configura passo-passo ruoli e moduli del bot, una categoria alla volta.**

Come il guidato, ma passa in rassegna **tutte** le categorie di moduli una per una. Più lungo, più completo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot setup wizard`

**Quando dice di no, o avvisa:**

- Nessun modulo disponibile per il wizard al momento. Usa `/admin-bot setup attiva`.

### /admin-bot setup attiva

**Attiva o disattiva i moduli del bot, per categoria.**

Accende o spegne i moduli di una categoria da un menu. Quelli già accesi sono preselezionati: togli la spunta per spegnerli e premi **Salva configurazione**. Senza categoria mostra solo l'elenco.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot setup attiva categoria:Musica`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `categoria` | no | Categoria da configurare. Senza scelta: elenco di sola lettura. (testo) | scegli tra: Moderazione, Sicurezza, AutoMod, Log, Utility, Community, Ticket, Vocali, Musica, Livelli ed economia, Fun |

**Quando dice di no, o avvisa:**

- Nessun modulo risulta registrato in questa categoria.
- Questa categoria ha troppi moduli per una sola schermata. Contatta lo sviluppatore.

### /admin-bot setup identita-bot

**Nome e logo degli altri bot di iYokai in questo server.**

Dà un nome e un logo, solo in questo server, agli altri bot di iYokai (Mod, Creator, NSFW, App). I bot musicali restano «iYokai Music». Con `originale:True` torna tutto normale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot setup identita-bot bot:iYokai Mod nome:Guardiano`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `bot` | no | Quale bot (senza scelta: l'elenco di come sono ora) (testo) | scegli tra: iYokai Mod, iYokai Creator, iYokai NSFW, iYokai App |
| `nome` | no | Nome da mostrare solo in questo server (massimo 32 caratteri) (testo) | da 1 a 32 caratteri |
| `logo` | no | Logo solo per questo server: PNG, JPEG, GIF o WEBP (massimo 8 MB) (file) |  |
| `originale` | no | Torna al nome e al logo originali (sì o no) |  |

**Quando dice di no, o avvisa:**

- Per cambiare nome e logo dei bot serve il permesso «Gestisci server».
- Il logo può pesare al massimo 8 MB.
- Il logo non è valido o non ha passato i controlli: usa un PNG, JPEG, GIF o WEBP normale.
- Nessun altro bot di iYokai (Mod, Creator, NSFW, App) è collegato a questo server.

## Lingua

### /admin-bot lingua set

**Imposta la lingua di questo server.**

La lingua dei messaggi pubblici del bot in questo server. Le risposte private seguono la lingua di Discord di chi usa il comando.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot lingua set language:Italiano`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `language` | sì | Codice lingua (testo) | scegli tra: Italiano, English, Deutsch, Español, Français, 日本語, 한국어, Русский, Українська, 简体中文 |

### /admin-bot lingua show

**Mostra la lingua impostata per questo server.**

Dice quale lingua è impostata adesso.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot lingua show`

## Nomi brevi (alias)

Un alias fa partire un comando scrivendo nel canale: `!p titolo` invece di `/music play`.

### /admin-bot alias aggiungi

**Crea o cambia un alias: un nome breve per un comando.**

Crea la sigla, o cambia quella che c'è già.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot alias aggiungi alias:suona comando:music play`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `alias` | sì | Il nome breve, es. p (si scrive col prefisso: !p) (testo) | da 1 a 16 caratteri |
| `comando` | sì | Il comando vero, es. «music play» (testo) | da 1 a 100 caratteri |

### /admin-bot alias togli

**Toglie un alias (uno di base si spegne soltanto qui).**

Toglie una sigla tua. Una sigla di base non si cancella: si spegne solo in questo server, e rifacendo il comando torna accesa.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot alias togli alias:suona`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `alias` | sì | L'alias da togliere (se era spento, torna acceso) (testo) | da 1 a 16 caratteri |

### /admin-bot alias elenco

**Mostra gli alias del server.**

Tutte le sigle del server, quelle di base e le tue.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot alias elenco`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pagina` | no | La pagina dell'elenco (numero intero) | da 1 a 100 |

### /admin-bot alias prefisso

**Mostra o aggiunge un prefisso a «!» per alias e comandi personalizzati.**

Aggiunge un secondo simbolo oltre a `!`, che vale sempre. Senza opzioni dice quali sono attivi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot alias prefisso simbolo:?`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `simbolo` | no | Il prefisso in più (1-5 simboli, es. //). Vuoto = mostra quelli attuali (testo) | da 0 a 5 caratteri |
| `spegni` | no | Sì = togli il prefisso in più (resta «!») (sì o no) |  |

## Dove e per chi risponde (politica)

Le regole non valgono per il proprietario e per chi ha «Gestire il server», così non ci si può chiudere fuori.

### /admin-bot politica comando

**Spegne o riaccende un singolo comando.**

Spegne **un solo** comando lasciando acceso il resto del modulo. Con `acceso:True` lo riaccende.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot politica comando comando:immagini meme acceso:False`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `comando` | sì | Il comando, es. «immagini meme» (testo) | da 1 a 100 caratteri |
| `acceso` | no | Sì = riaccendi, No = spegni (sì o no) |  |

**Quando dice di no, o avvisa:**

- I comandi di `/admin-bot` (politica compresa) e `/owner` non si spengono mai.
- Non esiste un comando `…`: scegline uno dall'elenco.
- Troppe voci: il massimo è ….

### /admin-bot politica canali

**Dove il bot risponde ai comandi.**

Due regole possibili: i comandi funzionano **solo** in quel canale, oppure **mai** lì. Vale anche per una categoria intera.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot politica canali regola:solo in questo canale:#comandi-bot`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `regola` | sì | Solo in questo canale, o mai in questo canale (testo) | scegli tra: solo in questo, mai in questo |
| `canale` | sì | Canale o categoria (canale) | tipo: palco, vocale, testo, annunci, categoria, forum, thread |
| `togli` | no | Sì = togli la regola (sì o no) |  |

**Quando dice di no, o avvisa:**

- Troppe voci: il massimo è ….

### /admin-bot politica ruolo-richiesto

**Chi usa un comando deve avere un certo ruolo.**

Per usare un comando, o un gruppo intero, bisogna avere un ruolo. Se ne metti più di uno ne basta uno.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot politica ruolo-richiesto comando:fun ruolo:@Livello 5`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `comando` | sì | Il comando o il gruppo, es. «fun» o «immagini meme» (testo) | da 1 a 100 caratteri |
| `ruolo` | sì | Chi ha questo ruolo può usarlo (con più ruoli, basta averne uno) (ruolo) |  |
| `togli` | no | Sì = togli il ruolo dai richiesti (sì o no) |  |

**Quando dice di no, o avvisa:**

- I comandi di `/admin-bot` (politica compresa) e `/owner` non si spengono mai.
- Non esiste un comando `…`: scegline uno dall'elenco.
- Troppe voci: il massimo è ….

### /admin-bot politica ignora

**Il bot ignora un ruolo o un utente.**

Il bot non risponde più ai comandi di una persona o di chi ha un ruolo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot politica ignora utente:@Luca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | no | Ruolo da ignorare (ruolo) |  |
| `utente` | no | Utente da ignorare (membro) |  |
| `togli` | no | Sì = togli la regola (sì o no) |  |

**Quando dice di no, o avvisa:**

- Scegli il canale, il ruolo o l'utente a cui applicare la regola.
- Troppe voci: il massimo è ….

### /admin-bot politica elenco

**Mostra la politica dei comandi e, se vuoi, azzera un elenco.**

Tutte le regole attive. Con `azzera` ne svuota un tipo in un colpo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot politica elenco`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azzera` | no | Elenco da svuotare (vuoto = solo mostra) (testo) | scegli tra: comandi spenti, solo canali, mai canali, ruoli ignorati, utenti ignorati, ruoli richiesti |

### /admin-bot politica diagnosi

**Scopre perché un comando non funziona qui.**

«Perché questo comando non va?» Controlla modulo, livello, premium e regole, e dice la causa con il comando per risolverla. Da usare prima di chiedere aiuto.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot politica diagnosi comando:music play`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `comando` | sì | Il comando da controllare, es. «immagini meme» (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Non esiste un comando `…`: scegline uno dall'elenco.

## Premium

Come funziona in generale: [Premium](Premium.md).

### /admin-bot premium stato

**Mostra come è sbloccato il premium in questo server.**

Dice se il server è premium, per quale motivo e fino a quando.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot premium stato`

### /admin-bot premium assegna

**Metti uno dei tuoi posti premium su questo server.**

Mette su questo server uno dei posti premium del tuo abbonamento.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot premium assegna`

### /admin-bot premium togli-posto

**Togli il tuo posto premium da questo server.**

Libera il posto, per spostarlo su un altro server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot premium togli-posto`

### /admin-bot premium riscatta

**Riscatta un codice premium per questo server.**

Usa un codice ricevuto.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot premium riscatta codice:YOKAI-ABCD-EFGH-JKMN`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | sì | Il codice che hai ricevuto, es. YOKAI-ABCD-EFGH-JKMN (testo) | da 1 a 40 caratteri |

**Quando dice di no, o avvisa:**

- Questo codice non esiste o è già stato usato.
- Troppi codici sbagliati di fila: riprova tra qualche minuto.

### /admin-bot premium sblocca

**Sblocca un modulo premium per 30 giorni con le monete della cassa del server.**

Compra **un solo modulo** premium per 30 giorni con le monete della cassa del server. Mostra il prezzo e chiede conferma.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot premium sblocca modulo:music`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `modulo` | sì | Il modulo premium da sbloccare (costa 1.000.000 coin dalla cassa) (testo) | da 1 a 100 caratteri |

### /admin-bot premium aspetto

**Avatar, banner e descrizione del bot in questo server (premium).**

Cambia avatar, banner e descrizione del bot solo in questo server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot premium aspetto descrizione:Il guardiano di questo server`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `avatar` | no | Immagine PNG, JPEG, GIF o WEBP (massimo 8 MB) (file) |  |
| `banner` | no | Immagine PNG, JPEG, GIF o WEBP (massimo 8 MB) (file) |  |
| `descrizione` | no | La descrizione del profilo del bot in questo server (testo) | da 1 a 190 caratteri |
| `togli` | no | Cosa togliere e riportare come nel resto di Discord (testo) | scegli tra: avatar, banner, descrizione, tutto |

**Quando dice di no, o avvisa:**

- L'immagine è troppo grande: al massimo 8 MB.
- Non riesco a scaricare l'immagine da Discord: allegala di nuovo e riprova.

### /admin-bot premium marchio

**Usa un bot con il tuo nome e il tuo avatar (premium).**

Fa rispondere un bot **tuo**, con il tuo nome e il tuo avatar, al posto di iYokai. Si collega con il token del tuo bot, che si scrive in una finestra privata. Da qui si vede anche lo stato, gli ultimi errori e si accende o spegne.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot premium marchio azione:stato`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: stato, risincronizza i comandi, ultimi errori, collega bot (token), testo di stato, accendi, spegni, scollega |
| `testo` | no | Solo per «testo di stato»: la frase da mostrare (vuoto = nessuna) (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Collega il tuo bot
- Token del bot
- Nessun bot con marchio collegato. Crea un'applicazione su discord.com/developers, copia il token del suo bot e scegli «collega bot».
- Il bot con marchio proprio è una funzione premium: questo server non l'ha sbloccata (vedi `/admin-bot premium stato`).
- Questi strumenti sono solo del proprietario del server o di chi ha collegato il bot con marchio.
- Nessun errore registrato dal bot con marchio. (Il registro si svuota al riavvio del bot.)

### /admin-bot premium chiave

**Usa la tua chiave API per i servizi AI: dà il livello VIP.**

Usa una tua chiave dei servizi AI, per il server o solo per te: dà il livello VIP dell'AI. La chiave è conservata cifrata e non viene più mostrata.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot premium chiave azione:Metti una chiave ambito:Questo server`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Metti, togli o elenca le chiavi (testo) | scegli tra: Metti una chiave, Togli, Elenca |
| `ambito` | sì | Per questo server o solo per te (testo) | scegli tra: Questo server, Solo io |
| `servizio` | no | Il servizio (es. gemini); vuoto = tutti, solo per «togli» (testo) | da 1 a 40 caratteri |

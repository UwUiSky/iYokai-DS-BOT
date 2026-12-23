<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

# Comandi: Configurazione del bot

69 comandi. Come si configura e si usa: [Configurazione del bot](Primi-passi.md). Come leggere le schede: [Come si leggono i comandi](Come-si-leggono-i-comandi.md).

| Comando | Cosa fa |
|---|---|
| [`/admin-bot alias aggiungi`](#admin-bot-alias-aggiungi) | Crea o cambia un alias: un nome breve per un comando. |
| [`/admin-bot alias elenco`](#admin-bot-alias-elenco) | Mostra gli alias del server. |
| [`/admin-bot alias prefisso`](#admin-bot-alias-prefisso) | Mostra o aggiunge un prefisso a «!» per alias e comandi personalizzati. |
| [`/admin-bot alias togli`](#admin-bot-alias-togli) | Toglie un alias (uno di base si spegne soltanto qui). |
| [`/admin-bot lingua set`](#admin-bot-lingua-set) | Imposta la lingua di questo server. |
| [`/admin-bot lingua show`](#admin-bot-lingua-show) | Mostra la lingua impostata per questo server. |
| [`/admin-bot politica canali`](#admin-bot-politica-canali) | Dove il bot risponde ai comandi. |
| [`/admin-bot politica comando`](#admin-bot-politica-comando) | Spegne o riaccende un singolo comando. |
| [`/admin-bot politica diagnosi`](#admin-bot-politica-diagnosi) | Scopre perché un comando non funziona qui. |
| [`/admin-bot politica elenco`](#admin-bot-politica-elenco) | Mostra la politica dei comandi e, se vuoi, azzera un elenco. |
| [`/admin-bot politica ignora`](#admin-bot-politica-ignora) | Il bot ignora un ruolo o un utente. |
| [`/admin-bot politica ruolo-richiesto`](#admin-bot-politica-ruolo-richiesto) | Chi usa un comando deve avere un certo ruolo. |
| [`/admin-bot premium aspetto`](#admin-bot-premium-aspetto) | Avatar, banner e descrizione del bot in questo server (premium). |
| [`/admin-bot premium assegna`](#admin-bot-premium-assegna) | Metti uno dei tuoi posti premium su questo server. |
| [`/admin-bot premium chiave`](#admin-bot-premium-chiave) | Usa la tua chiave API per i servizi AI: dà il livello VIP. |
| [`/admin-bot premium marchio`](#admin-bot-premium-marchio) | Usa un bot con il tuo nome e il tuo avatar (premium). |
| [`/admin-bot premium riscatta`](#admin-bot-premium-riscatta) | Riscatta un codice premium per questo server. |
| [`/admin-bot premium sblocca`](#admin-bot-premium-sblocca) | Sblocca un modulo premium per 30 giorni con le monete della cassa del server. |
| [`/admin-bot premium stato`](#admin-bot-premium-stato) | Mostra come è sbloccato il premium in questo server. |
| [`/admin-bot premium togli-posto`](#admin-bot-premium-togli-posto) | Togli il tuo posto premium da questo server. |
| [`/admin-bot setup attiva`](#admin-bot-setup-attiva) | Attiva o disattiva i moduli del bot, per categoria. |
| [`/admin-bot setup guidato`](#admin-bot-setup-guidato) | Primo setup o modifica del setup, passo per passo e con riepilogo. |
| [`/admin-bot setup identita-bot`](#admin-bot-setup-identita-bot) | Nome e logo degli altri bot di iYokai in questo server. |
| [`/admin-bot setup wizard`](#admin-bot-setup-wizard) | Configura passo-passo ruoli e moduli del bot, una categoria alla volta. |
| [`/admin-bot-config canale-report`](#admin-bot-config-canale-report) | Imposta il canale delle segnalazioni. |
| [`/admin-bot-config canale-suggerimenti`](#admin-bot-config-canale-suggerimenti) | Imposta il canale dei suggerimenti. |
| [`/admin-bot-config export`](#admin-bot-config-export) | Esporta la configurazione di questo server in un file. |
| [`/admin-bot-config history`](#admin-bot-config-history) | Mostra le ultime modifiche alla configurazione. |
| [`/admin-bot-config import`](#admin-bot-config-import) | Importa una configurazione da un file esportato con /admin-bot-config export. |
| [`/admin-bot-config nickname-bot`](#admin-bot-config-nickname-bot) | Cambia il nome del bot in questo server. |
| [`/admin-bot-config permessi`](#admin-bot-config-permessi) | Mostra il livello di permesso di un membro e perché. |
| [`/admin-bot-config pulisci`](#admin-bot-config-pulisci) | Canali e ruoli cancellati: cosa si pulirà dalla configurazione e quando (dopo 7 giorni). |
| [`/admin-bot-config reset`](#admin-bot-config-reset) | Azzera la configurazione di questo server (e, a richiesta, tutti i dati dopo 30 giorni). |
| [`/admin-bot-config risposte`](#admin-bot-config-risposte) | Risposte del bot: private, cancellate dopo un po', colori. |
| [`/admin-bot-config rollback`](#admin-bot-config-rollback) | Ripristina il valore precedente di una modifica. |
| [`/admin-bot-config sincronizza`](#admin-bot-config-sincronizza) | Riscrive i permessi dei comandi di questo server. |
| [`/admin-bot-config staff`](#admin-bot-config-staff) | Ruoli admin, mod e ban del bot: elenco e scelta. |
| [`/admin-moduli candidature crea`](#admin-moduli-candidature-crea) | Crea un modulo o una candidatura. |
| [`/admin-moduli candidature elenco`](#admin-moduli-candidature-elenco) | I moduli di questo server. |
| [`/admin-moduli candidature elimina`](#admin-moduli-candidature-elimina) | Elimina un modulo e le sue risposte. |
| [`/admin-moduli citazioni azione`](#admin-moduli-citazioni-azione) | Esporta, importa o elimina le citazioni (JSON). |
| [`/admin-moduli compleanni canale`](#admin-moduli-compleanni-canale) | Scegli il canale degli auguri (vuoto per spegnerli). |
| [`/admin-moduli compleanni membro`](#admin-moduli-compleanni-membro) | Registra il compleanno di un membro (solo giorno e mese). |
| [`/admin-moduli compleanni ruolo`](#admin-moduli-compleanni-ruolo) | Un ruolo per 24 ore a chi compie gli anni (vuoto per toglierlo). |
| [`/admin-moduli compleanni stato`](#admin-moduli-compleanni-stato) | Come sono impostati gli auguri di compleanno. |
| [`/admin-moduli contatori azzera`](#admin-moduli-contatori-azzera) | Smetti di aggiornare tutti i contatori (i canali restano). |
| [`/admin-moduli contatori categoria`](#admin-moduli-contatori-categoria) | Crea una categoria con i contatori più usati. |
| [`/admin-moduli contatori crea`](#admin-moduli-contatori-crea) | Crea un canale che mostra un numero. |
| [`/admin-moduli contatori elenco`](#admin-moduli-contatori-elenco) | Mostra i contatori del server. |
| [`/admin-moduli contatori elimina`](#admin-moduli-contatori-elimina) | Smetti di aggiornare un contatore (il canale resta). |
| [`/admin-moduli contatori modifica`](#admin-moduli-contatori-modifica) | Cambia l'etichetta o l'obiettivo di un contatore. |
| [`/admin-moduli sondaggi pesi`](#admin-moduli-sondaggi-pesi) | Dai un peso al voto di un ruolo nei sondaggi (max 25 ruoli). |
| [`/admin-moduli starboard disattiva`](#admin-moduli-starboard-disattiva) | Spegni la bacheca. |
| [`/admin-moduli starboard esclusi`](#admin-moduli-starboard-esclusi) | Canali che non finiscono mai in bacheca (al massimo 25). |
| [`/admin-moduli starboard imposta`](#admin-moduli-starboard-imposta) | Scegli il canale della bacheca e la soglia di stelle. |
| [`/admin-moduli starboard soglia`](#admin-moduli-starboard-soglia) | Cambia quante stelle servono per finire in bacheca. |
| [`/admin-moduli starboard stato`](#admin-moduli-starboard-stato) | Come è impostata la bacheca. |
| [`/admin-moduli statistiche diagnosi`](#admin-moduli-statistiche-diagnosi) | Perché le statistiche non si contano? |
| [`/admin-moduli statistiche elenco`](#admin-moduli-statistiche-elenco) | Mostra regole ed esclusioni delle statistiche. |
| [`/admin-moduli statistiche esporta`](#admin-moduli-statistiche-esporta) | Esporta in un file ZIP le statistiche, i contatori e le regole del server. |
| [`/admin-moduli statistiche impostazioni`](#admin-moduli-statistiche-impostazioni) | Filtri delle statistiche: canali, membri, ruoli, chi le vede. |
| [`/admin-moduli statistiche ruolo-aggiungi`](#admin-moduli-statistiche-ruolo-aggiungi) | Dai un ruolo a chi è attivo e toglilo a chi smette. |
| [`/admin-moduli statistiche ruolo-elimina`](#admin-moduli-statistiche-ruolo-elimina) | Elimina una regola dei ruoli per attività. |
| [`/founder backup automatico`](#founder-backup-automatico) | Copie automatiche della struttura a intervalli. |
| [`/founder backup permessi`](#founder-backup-permessi) | Chi può creare e chi può caricare i backup (solo l'owner). |
| [`/founder backup sincronia`](#founder-backup-sincronia) | Tieni uguali ban e ruoli con un altro tuo server. |
| [`/founder backup sincronia-canali`](#founder-backup-sincronia-canali) | Copia i messaggi tra due canali tuoi, in una o in due direzioni. |
| [`/founder moderazione immuni`](#founder-moderazione-immuni) | Ruoli che la moderazione manuale non tocca (solo il proprietario). |
| [`/help`](#help) | Scrivi cosa vuoi fare: ti mostro i comandi giusti. |

## admin-bot

### /admin-bot alias aggiungi

Crea o cambia un alias: un nome breve per un comando.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot alias aggiungi alias:testo comando:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `alias` | sì | Il nome breve, es. p (si scrive col prefisso: !p) (testo) | da 1 a 16 caratteri |
| `comando` | sì | Il comando vero, es. «music play» (testo) | da 1 a 100 caratteri |

### /admin-bot alias elenco

Mostra gli alias del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot alias elenco`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pagina` | no | La pagina dell'elenco (numero intero) | da 1 a 100 |

### /admin-bot alias prefisso

Mostra o aggiunge un prefisso a «!» per alias e comandi personalizzati.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot alias prefisso`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `simbolo` | no | Il prefisso in più (1-5 simboli, es. //). Vuoto = mostra quelli attuali (testo) | da 0 a 5 caratteri |
| `spegni` | no | Sì = togli il prefisso in più (resta «!») (sì o no) |  |

### /admin-bot alias togli

Toglie un alias (uno di base si spegne soltanto qui).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot alias togli alias:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `alias` | sì | L'alias da togliere (se era spento, torna acceso) (testo) | da 1 a 16 caratteri |

### /admin-bot lingua set

Imposta la lingua di questo server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot lingua set language:Italiano`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `language` | sì | Codice lingua (testo) | scegli tra: Italiano, English, Deutsch, Español, Français, 日本語, 한국어, Русский, Українська, 简体中文 |

### /admin-bot lingua show

Mostra la lingua impostata per questo server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot lingua show`

### /admin-bot politica canali

Dove il bot risponde ai comandi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot politica canali regola:solo in questo canale:#canale`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `regola` | sì | Solo in questo canale, o mai in questo canale (testo) | scegli tra: solo in questo, mai in questo |
| `canale` | sì | Canale o categoria (canale) | tipo: palco, vocale, testo, annunci, categoria, forum, thread |
| `togli` | no | Sì = togli la regola (sì o no) |  |

**Quando dice di no, o avvisa:**

- Troppe voci: il massimo è ….

### /admin-bot politica comando

Spegne o riaccende un singolo comando.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot politica comando comando:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `comando` | sì | Il comando, es. «immagini meme» (testo) | da 1 a 100 caratteri |
| `acceso` | no | Sì = riaccendi, No = spegni (sì o no) |  |

**Quando dice di no, o avvisa:**

- I comandi di `/admin-bot` (politica compresa) e `/owner` non si spengono mai.
- Non esiste un comando `…`: scegline uno dall'elenco.
- Troppe voci: il massimo è ….

### /admin-bot politica diagnosi

Scopre perché un comando non funziona qui.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot politica diagnosi comando:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `comando` | sì | Il comando da controllare, es. «immagini meme» (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Non esiste un comando `…`: scegline uno dall'elenco.

### /admin-bot politica elenco

Mostra la politica dei comandi e, se vuoi, azzera un elenco.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot politica elenco`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azzera` | no | Elenco da svuotare (vuoto = solo mostra) (testo) | scegli tra: comandi spenti, solo canali, mai canali, ruoli ignorati, utenti ignorati, ruoli richiesti |

### /admin-bot politica ignora

Il bot ignora un ruolo o un utente.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot politica ignora`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | no | Ruolo da ignorare (ruolo) |  |
| `utente` | no | Utente da ignorare (membro) |  |
| `togli` | no | Sì = togli la regola (sì o no) |  |

**Quando dice di no, o avvisa:**

- Scegli il canale, il ruolo o l'utente a cui applicare la regola.
- Troppe voci: il massimo è ….

### /admin-bot politica ruolo-richiesto

Chi usa un comando deve avere un certo ruolo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot politica ruolo-richiesto comando:testo ruolo:@ruolo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `comando` | sì | Il comando o il gruppo, es. «fun» o «immagini meme» (testo) | da 1 a 100 caratteri |
| `ruolo` | sì | Chi ha questo ruolo può usarlo (con più ruoli, basta averne uno) (ruolo) |  |
| `togli` | no | Sì = togli il ruolo dai richiesti (sì o no) |  |

**Quando dice di no, o avvisa:**

- I comandi di `/admin-bot` (politica compresa) e `/owner` non si spengono mai.
- Non esiste un comando `…`: scegline uno dall'elenco.
- Troppe voci: il massimo è ….

### /admin-bot premium aspetto

Avatar, banner e descrizione del bot in questo server (premium).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot premium aspetto`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `avatar` | no | Immagine PNG, JPEG, GIF o WEBP (massimo 8 MB) (file) |  |
| `banner` | no | Immagine PNG, JPEG, GIF o WEBP (massimo 8 MB) (file) |  |
| `descrizione` | no | La descrizione del profilo del bot in questo server (testo) | da 1 a 190 caratteri |
| `togli` | no | Cosa togliere e riportare come nel resto di Discord (testo) | scegli tra: avatar, banner, descrizione, tutto |

**Quando dice di no, o avvisa:**

- L'immagine è troppo grande: al massimo 8 MB.
- Non riesco a scaricare l'immagine da Discord: allegala di nuovo e riprova.

### /admin-bot premium assegna

Metti uno dei tuoi posti premium su questo server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot premium assegna`

### /admin-bot premium chiave

Usa la tua chiave API per i servizi AI: dà il livello VIP.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot premium chiave azione:Metti una chiave ambito:Questo server`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Metti, togli o elenca le chiavi (testo) | scegli tra: Metti una chiave, Togli, Elenca |
| `ambito` | sì | Per questo server o solo per te (testo) | scegli tra: Questo server, Solo io |
| `servizio` | no | Il servizio (es. gemini); vuoto = tutti, solo per «togli» (testo) | da 1 a 40 caratteri |

### /admin-bot premium marchio

Usa un bot con il tuo nome e il tuo avatar (premium).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot premium marchio azione:stato`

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

### /admin-bot premium riscatta

Riscatta un codice premium per questo server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot premium riscatta codice:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | sì | Il codice che hai ricevuto, es. YOKAI-ABCD-EFGH-JKMN (testo) | da 1 a 40 caratteri |

**Quando dice di no, o avvisa:**

- Questo codice non esiste o è già stato usato.
- Troppi codici sbagliati di fila: riprova tra qualche minuto.

### /admin-bot premium sblocca

Sblocca un modulo premium per 30 giorni con le monete della cassa del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot premium sblocca modulo:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `modulo` | sì | Il modulo premium da sbloccare (costa 1.000.000 coin dalla cassa) (testo) | da 1 a 100 caratteri |

### /admin-bot premium stato

Mostra come è sbloccato il premium in questo server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot premium stato`

### /admin-bot premium togli-posto

Togli il tuo posto premium da questo server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot premium togli-posto`

### /admin-bot setup attiva

Attiva o disattiva i moduli del bot, per categoria.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot setup attiva`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `categoria` | no | Categoria da configurare. Senza scelta: elenco di sola lettura. (testo) | scegli tra: Moderazione, Sicurezza, AutoMod, Log, Utility, Community, Ticket, Vocali, Musica, Livelli ed economia, Fun |

**Quando dice di no, o avvisa:**

- Nessun modulo risulta registrato in questa categoria.
- Questa categoria ha troppi moduli per una sola schermata. Contatta lo sviluppatore.

### /admin-bot setup guidato

Primo setup o modifica del setup, passo per passo e con riepilogo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot setup guidato`

**Quando dice di no, o avvisa:**

- Nessun modulo disponibile per il wizard al momento. Usa `/admin-bot setup attiva`.
- Questa procedura funziona solo in un server.
- Non hai più il permesso per questa procedura. Non è stato salvato niente.

### /admin-bot setup identita-bot

Nome e logo degli altri bot di iYokai in questo server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot setup identita-bot`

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

### /admin-bot setup wizard

Configura passo-passo ruoli e moduli del bot, una categoria alla volta.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot setup wizard`

**Quando dice di no, o avvisa:**

- Nessun modulo disponibile per il wizard al momento. Usa `/admin-bot setup attiva`.

## admin-bot-config

### /admin-bot-config canale-report

Imposta il canale delle segnalazioni.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot-config canale-report channel:#canale`
- **Modulo da accendere:** Moderazione — Report (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | Il canale dove arriveranno le segnalazioni (canale) | tipo: testo, annunci |

### /admin-bot-config canale-suggerimenti

Imposta il canale dei suggerimenti.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot-config canale-suggerimenti channel:#canale`
- **Modulo da accendere:** Suggestions (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | Il canale dove pubblicare i suggerimenti (canale) | tipo: testo, annunci |
| `decisi` | no | Dove copiare i suggerimenti decisi (facoltativo) (canale) | tipo: testo, annunci |
| `anonimi` | no | I suggerimenti non mostrano l'autore (lo vedono solo gli admin, col registro) (sì o no) |  |
| `soglia` | no | Voti 👍 per cambiare il colore del suggerimento (0 = spento) (numero intero) | da 0 a 10000 |
| `colore` | no | Il colore a soglia raggiunta, #RRGGBB (testo) | da 7 a 7 caratteri |
| `esito` | no | La decisione modifica il messaggio o ne scrive uno nuovo (testo) | scegli tra: modifica il messaggio, messaggio nuovo |
| `solo_da` | no | Accetta /utility suggest solo da questo canale (rimettilo uguale per toglierlo) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Il colore va scritto come #RRGGBB, per esempio #FFD700.

### /admin-bot-config export

Esporta la configurazione di questo server in un file.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot-config export`

**Quando dice di no, o avvisa:**

- La configurazione è troppo grande per un file di Discord: non riesco a esportarla.

### /admin-bot-config history

Mostra le ultime modifiche alla configurazione.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot-config history`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `limit` | no | Quante voci mostrare (default 10, massimo 25) (numero intero) | da 1 a 25 |
| `chi` | no | Solo le modifiche fatte da questa persona (membro) |  |
| `tipo` | no | Solo questo tipo di modifica (testo) | scegli tra: module, setting, reset, import |
| `dal` | no | Dal giorno (es. 2026-10-01 o 01/10/2026) (testo) | da 1 a 20 caratteri |
| `al` | no | Fino al giorno compreso (stesso formato) (testo) | da 1 a 20 caratteri |
| `voce` | no | Numero di una voce: mostra il valore prima e dopo (numero intero) | da 1 a 9007199254740991 |
| `come_csv` | no | Scarica le voci trovate (fino a 5000) come file CSV (sì o no) |  |

**Quando dice di no, o avvisa:**

- Data non valida: scrivila come 2026-10-01 oppure 01/10/2026.
- Nessuna modifica registrata con questi filtri.
- Il file è troppo grande per Discord: restringi i filtri.
- Voce non trovata in questo server.

### /admin-bot-config import

Importa una configurazione da un file esportato con /admin-bot-config export.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot-config import file:(file)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `file` | sì | Il file .json prodotto da /admin-bot-config export (file) |  |

**Quando dice di no, o avvisa:**

- Il file è troppo grande per essere una configurazione esportata.
- Il file non è un JSON valido (probabilmente non prodotto da `/admin-bot-config export`).
- Il server non è ancora caricato del tutto: riprova tra poco.

### /admin-bot-config nickname-bot

Cambia il nome del bot in questo server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot-config nickname-bot`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | no | Il nuovo nome (massimo 32 caratteri); vuoto = torna al nome normale (testo) | da 1 a 32 caratteri |

### /admin-bot-config permessi

Mostra il livello di permesso di un membro e perché.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot-config permessi membro:@utente`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Il membro da controllare (membro) |  |

### /admin-bot-config pulisci

Canali e ruoli cancellati: cosa si pulirà dalla configurazione e quando (dopo 7 giorni).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot-config pulisci`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `subito` | no | Solo il proprietario del server: pulisce subito, dopo la tua conferma (sì o no) |  |

**Quando dice di no, o avvisa:**

- Il server non è ancora caricato del tutto: riprova tra poco.
- Solo il proprietario del server può pulire subito.
- Niente da pulire: ogni canale e ruolo della configurazione esiste ancora.

### /admin-bot-config reset

Azzera la configurazione di questo server (e, a richiesta, tutti i dati dopo 30 giorni).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot-config reset`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `anche_i_dati` | no | Solo il proprietario del server: chiede di cancellare TUTTI i dati del bot dopo 30 giorni (sì o no) |  |
| `annulla_dati` | no | Annulla la richiesta di cancellazione dei dati (proprietario del server o del bot) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Solo il proprietario del server o del bot può annullare la richiesta.
- Per questo server c'è una richiesta di cancellazione di tutti i dati: avverrà …. Solo il proprietario del server o del bot può annullarla.

### /admin-bot-config risposte

Risposte del bot: private, cancellate dopo un po', colori.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot-config risposte`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `solo_private` | no | Sì = tutte le risposte del bot in questo server sono private (sì o no) |  |
| `cancella_dopo` | no | Cancella le risposte pubbliche dopo questi secondi (0 = mai, massimo 600) (numero intero) | da 0 a 600 |
| `colore_successo` | no | Colore dei messaggi di successo, es. #2ECC71 («base» = torna normale; premium) (testo) | da 1 a 7 caratteri |
| `colore_errore` | no | Colore dei messaggi di errore, es. #E74C3C («base» = torna normale; premium) (testo) | da 1 a 7 caratteri |
| `canale_bot` | no | Fuori da questo canale le risposte dei comandi diventano private (canale) | tipo: testo, annunci |
| `senza_canale_bot` | no | Sì = togli il canale dei bot (le risposte tornano come prima) (sì o no) |  |
| `comandi_canale_bot` | no | Solo questi comandi: «fun, giochi» (non scritto = tutti, «tutti» = toglie l'elenco) (testo) | da 1 a 600 caratteri |

**Quando dice di no, o avvisa:**

- Il canale non è valido.
- Risposte del bot in questo server: - Sempre private: **…** - Cancellazione automatica: **…** secondi (0 = mai) - Colore successo: **…** · colore errore: **…**
- Canale dei bot: **…** (fuori da lì le risposte sono private) · comandi: **…**

### /admin-bot-config rollback

Ripristina il valore precedente di una modifica.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot-config rollback entry_id:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `entry_id` | sì | ID della voce di storico (mostrato da /admin-bot-config history) (numero intero) |  |

**Quando dice di no, o avvisa:**

- Nessuna voce di storico trovata con questo ID in questo server.

### /admin-bot-config sincronizza

Riscrive i permessi dei comandi di questo server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot-config sincronizza`

**Quando dice di no, o avvisa:**

- Hai appena sincronizzato: riprova tra … secondi.
- Una sincronizzazione è già in corso per questo server.

### /admin-bot-config staff

Ruoli admin, mod e ban del bot: elenco e scelta.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot-config staff`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `admin` | no | Il ruolo che gestisce il bot (apre i gruppi admin); serve «Amministratore» (ruolo) |  |
| `mod` | no | Il ruolo dei moderatori (sanzioni, casi, canali) (ruolo) |  |
| `ban` | no | Il ruolo che può anche bannare (ruolo) |  |
| `togli` | no | Togli il ruolo scelto per questo livello (testo) | scegli tra: admin, mod, ban |

**Quando dice di no, o avvisa:**

- Per lo stesso livello scegli un ruolo oppure «togli», non tutte e due.

## admin-moduli

### /admin-moduli candidature crea

Crea un modulo o una candidatura.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli candidature crea nome:testo titolo:testo canale:#canale domande:testo`
- **Modulo da accendere:** Moduli e candidature (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome corto, senza spazi (testo) | da 1 a 32 caratteri |
| `titolo` | sì | Titolo della finestra (massimo 45 caratteri) (testo) | da 1 a 45 caratteri |
| `canale` | sì | Dove arrivano le candidature (solo staff) (canale) | tipo: testo, annunci |
| `domande` | sì | Fino a 5 domande separate da \|; un + davanti vuol dire risposta lunga (testo) | da 1 a 1000 caratteri |
| `ruolo` | no | Ruolo dato a chi viene accettato (facoltativo) (ruolo) |  |

**Quando dice di no, o avvisa:**

- Il nome può avere solo lettere minuscole (a-z), cifre, - e _, senza spazi.
- In … al bot servono i permessi per vedere, scrivere e incorporare link.

### /admin-moduli candidature elenco

I moduli di questo server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli candidature elenco`
- **Modulo da accendere:** Moduli e candidature (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessun modulo: creane uno con `/admin-moduli candidature crea`.

### /admin-moduli candidature elimina

Elimina un modulo e le sue risposte.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli candidature elimina nome:testo`
- **Modulo da accendere:** Moduli e candidature (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il modulo da eliminare (testo) | da 1 a 32 caratteri |

### /admin-moduli citazioni azione

Esporta, importa o elimina le citazioni (JSON).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli citazioni azione azione:esporta`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: esporta, importa, elimina tutte |
| `file` | no | Il file JSON da importare (solo per «importa») (file) |  |

**Quando dice di no, o avvisa:**

- Ecco le citazioni del server.
- Allega un file JSON esportato da questo comando (massimo 1 MiB).

### /admin-moduli compleanni canale

Scegli il canale degli auguri (vuoto per spegnerli).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli compleanni canale`
- **Modulo da accendere:** Compleanni (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Dove fare gli auguri (canale) | tipo: testo, annunci |
| `messaggio` | no | Il testo, con {users} al posto dei festeggiati (massimo 500 caratteri) (testo) | da 1 a 500 caratteri |

**Quando dice di no, o avvisa:**

- Auguri di compleanno spenti.
- In … al bot servono i permessi per vedere e scrivere.

### /admin-moduli compleanni membro

Registra il compleanno di un membro (solo giorno e mese).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli compleanni membro membro:@utente giorno:10 mese:10`
- **Modulo da accendere:** Compleanni (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Di chi (membro) |  |
| `giorno` | sì | Il giorno (numero intero) | da 1 a 31 |
| `mese` | sì | Il mese (1-12) (numero intero) | da 1 a 12 |

**Quando dice di no, o avvisa:**

- I bot non hanno il compleanno.
- Il … … non esiste.

### /admin-moduli compleanni ruolo

Un ruolo per 24 ore a chi compie gli anni (vuoto per toglierlo).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli compleanni ruolo`
- **Modulo da accendere:** Compleanni (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | no | Il ruolo del compleanno (ruolo) |  |

### /admin-moduli compleanni stato

Come sono impostati gli auguri di compleanno.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli compleanni stato`
- **Modulo da accendere:** Compleanni (`/admin-bot setup attiva`)

### /admin-moduli contatori azzera

Smetti di aggiornare tutti i contatori (i canali restano).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli contatori azzera`
- **Modulo da accendere:** Contatori (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Il server non ha contatori.

### /admin-moduli contatori categoria

Crea una categoria con i contatori più usati.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli contatori categoria modello:Base: membri, bot, online, boost`
- **Modulo da accendere:** Contatori (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `modello` | sì | Quali contatori creare (testo) | scegli tra: Base: membri, bot, online, boost, Completo: base più ruoli, canali, emoji |
| `nome` | no | Il nome della categoria (testo) | da 1 a 60 caratteri |

**Quando dice di no, o avvisa:**

- Per creare la categoria serve il permesso «Gestisci canali», a te e a me.
- Mancano i posti: servono … contatori e il massimo per server è …. Eliminane qualcuno.
- Non riesco a creare il canale: al bot serve il permesso «Gestire i canali».

### /admin-moduli contatori crea

Crea un canale che mostra un numero.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli contatori crea tipo:testo`
- **Modulo da accendere:** Contatori (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tipo` | sì | Cosa mostrare (scrivi per cercare) (testo) | da 1 a 20 caratteri |
| `canale` | no | Un canale vocale tuo; se non lo scegli ne creo uno chiuso a tutti (canale) | tipo: vocale |
| `etichetta` | no | Nome del canale: {n} numero, {breve} come 1,2K; {membri} {bot} {online}... per più numeri (testo) | da 1 a 80 caratteri |
| `obiettivo` | no | Il numero da raggiungere (solo per il tipo obiettivo) (numero intero) | da 1 a 10000000 |
| `ruolo` | no | Il ruolo (per i tipi «con» e «senza» ruolo) (ruolo) |  |
| `parametro` | no | Fuso o data (orologio, conto alla rovescia), canale YouTube o Twitch, indirizzo del gioco (testo) | da 1 a 200 caratteri |
| `traguardi` | no | Obiettivi uno dopo l'altro, separati da virgola: 1000,2000,5000 (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Tipo di contatore sconosciuto: scrivi nel campo per cercarlo tra quelli proposti.
- Per l'obiettivo indica il numero da raggiungere.
- Quel canale è già un contatore.
- Questo server ha già … contatori: eliminane uno.
- I traguardi sono da 1 a 10 numeri separati da virgola (da 1 a 10.000.000), e valgono solo per il tipo obiettivo.
- Per rinominare … al bot serve il permesso «Gestire i canali» su quel canale.
- Per collegare un contatore a … serve il permesso «Gestire i canali» anche a te su quel canale: il bot lo rinominerebbe al tuo posto.
- Non riesco a creare il canale: al bot serve il permesso «Gestire i canali».

### /admin-moduli contatori elenco

Mostra i contatori del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli contatori elenco`
- **Modulo da accendere:** Contatori (`/admin-bot setup attiva`)

### /admin-moduli contatori elimina

Smetti di aggiornare un contatore (il canale resta).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli contatori elimina numero:10`
- **Modulo da accendere:** Contatori (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero mostrato da /admin-moduli contatori elenco (numero intero) | da 1 a 2000000000 |

### /admin-moduli contatori modifica

Cambia l'etichetta o l'obiettivo di un contatore.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli contatori modifica numero:10`
- **Modulo da accendere:** Contatori (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero mostrato da /admin-moduli contatori elenco (numero intero) | da 1 a 2000000000 |
| `etichetta` | no | Il nuovo nome del canale (con il posto del numero) (testo) | da 1 a 80 caratteri |
| `obiettivo` | no | Il nuovo obiettivo (numero intero) | da 1 a 10000000 |
| `traguardi` | no | Nuovi traguardi uno dopo l'altro: 1000,2000,5000 (testo) | da 1 a 100 caratteri |
| `parametro` | no | Il nuovo fuso, data, canale o indirizzo (testo) | da 1 a 200 caratteri |

**Quando dice di no, o avvisa:**

- Non c'è un contatore con quel numero.
- Dimmi cosa cambiare: etichetta, obiettivo, traguardi o parametro.
- I traguardi sono da 1 a 10 numeri separati da virgola (da 1 a 10.000.000), e valgono solo per il tipo obiettivo.

### /admin-moduli sondaggi pesi

Dai un peso al voto di un ruolo nei sondaggi (max 25 ruoli).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli sondaggi pesi azione:imposta`
- **Modulo da accendere:** Poll (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: imposta, togli, elenco |
| `ruolo` | no | Il ruolo (serve per imposta e togli) (ruolo) |  |
| `peso` | no | Quanto vale il voto di chi ha il ruolo, da 1 a 100 (numero intero) | da 1 a 100 |

**Quando dice di no, o avvisa:**

- Nessun peso impostato: ogni voto vale 1.
- Servono il ruolo e, per imposta, anche il peso.
- Peso tolto.

### /admin-moduli starboard disattiva

Spegni la bacheca.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli starboard disattiva`
- **Modulo da accendere:** Starboard (`/admin-bot setup attiva`)

### /admin-moduli starboard esclusi

Canali che non finiscono mai in bacheca (al massimo 25).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli starboard esclusi canale:#canale`
- **Modulo da accendere:** Starboard (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Il canale da escludere o riammettere (canale) | tipo: palco, vocale, testo, annunci, categoria, forum, thread |
| `togli` | no | Riammette il canale (sì o no) |  |

### /admin-moduli starboard imposta

Scegli il canale della bacheca e la soglia di stelle.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli starboard imposta canale:#canale`
- **Modulo da accendere:** Starboard (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Il canale dove finiscono i messaggi più votati (canale) | tipo: testo, annunci |
| `soglia` | no | Quante stelle servono (predefinito 3) (numero intero) | da 1 a 25 |
| `emoji` | no | L'emoji da contare (predefinita ⭐) (testo) | da 1 a 64 caratteri |
| `nsfw` | no | Includere anche i canali vietati ai minori? (non cambia se vuoto) (sì o no) |  |
| `voto_autore` | no | Conta anche la stella dell'autore? (non cambia se vuoto) (sì o no) |  |
| `blocca` | no | Solo il bot scrive nella bacheca? (non cambia se vuoto) (sì o no) |  |
| `canale_auto` | no | Ogni messaggio di questo canale va in bacheca, senza stelle (canale) | tipo: testo, annunci |
| `senza_auto` | no | Spegni il canale che manda tutto in bacheca (sì o no) |  |

**Quando dice di no, o avvisa:**

- L'emoji non è valida: serve una sola emoji.
- Nel canale … al bot servono i permessi per scrivere e incorporare link.
- Il canale che manda tutto in bacheca non può essere la bacheca stessa.
- Per bloccare la bacheca al bot serve «Gestire i permessi» in ….
- Non sono riuscito a cambiare i permessi di ….

### /admin-moduli starboard soglia

Cambia quante stelle servono per finire in bacheca.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli starboard soglia numero:10`
- **Modulo da accendere:** Starboard (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Stelle necessarie (numero intero) | da 1 a 25 |

### /admin-moduli starboard stato

Come è impostata la bacheca.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli starboard stato`
- **Modulo da accendere:** Starboard (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- La bacheca non era impostata.

### /admin-moduli statistiche diagnosi

Perché le statistiche non si contano?

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli statistiche diagnosi`
- **Modulo da accendere:** Server Stats (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Il modulo Server Stats non è attivo su questo server. Un amministratore può attivarlo con `/admin-bot setup attiva`.

### /admin-moduli statistiche elenco

Mostra regole ed esclusioni delle statistiche.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli statistiche elenco`
- **Modulo da accendere:** Server Stats (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Il modulo Server Stats non è attivo su questo server. Un amministratore può attivarlo con `/admin-bot setup attiva`.

### /admin-moduli statistiche esporta

Esporta in un file ZIP le statistiche, i contatori e le regole del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli statistiche esporta`
- **Modulo da accendere:** Server Stats (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Il file è troppo grande per Discord: riprova con meno giorni di dati (si tengono 90 giorni) o scrivi al supporto.
- Il modulo Server Stats non è attivo su questo server. Un amministratore può attivarlo con `/admin-bot setup attiva`.

### /admin-moduli statistiche impostazioni

Filtri delle statistiche: canali, membri, ruoli, chi le vede.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli statistiche impostazioni`
- **Modulo da accendere:** Server Stats (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Canale o categoria da escludere (o da rimettere se già nell'elenco) (canale) | tipo: palco, vocale, testo, annunci, categoria, forum, thread |
| `ruolo` | no | Ruolo da escludere (o da rimettere se già nell'elenco) (ruolo) |  |
| `membro` | no | Membro da escludere dalle statistiche (o da rimettere) (membro) |  |
| `modo_canali` | no | Elenco dei canali: «escludi» li toglie, «solo» conta soltanto quelli (testo) | scegli tra: Escludi questi, Conta solo questi |
| `modo_ruoli` | no | Elenco dei ruoli: «escludi» li toglie, «solo» conta soltanto chi li ha (testo) | scegli tra: Escludi questi, Conta solo questi |
| `ruolo_vista` | no | Ruolo che può guardare le statistiche (o da togliere); vuoto = tutti (ruolo) |  |
| `online` | no | Salva ogni ora quanti membri sono online (stima, per il grafico) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non puoi usare @everyone: scegli un ruolo vero.
- Il modulo Server Stats non è attivo su questo server. Un amministratore può attivarlo con `/admin-bot setup attiva`.

### /admin-moduli statistiche ruolo-aggiungi

Dai un ruolo a chi è attivo e toglilo a chi smette.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli statistiche ruolo-aggiungi ruolo:@ruolo metrica:Messaggi soglia:10`
- **Modulo da accendere:** Server Stats (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | sì | Il ruolo da dare (ruolo) |  |
| `metrica` | sì | Cosa contare (testo) | scegli tra: Messaggi, Minuti in vocale |
| `soglia` | sì | Quanto serve nel periodo (numero intero) | da 1 a 1000000 |
| `giorni` | no | Periodo in giorni (da 1 a 90) (numero intero) | da 1 a 90 |
| `togli` | no | Togli il ruolo a chi scende sotto la soglia (sì) (sì o no) |  |
| `metrica2` | no | Seconda condizione: cosa contare (facoltativa) (testo) | scegli tra: Messaggi, Minuti in vocale |
| `soglia2` | no | Quanto serve per la seconda condizione (numero intero) | da 1 a 1000000 |
| `unione` | no | Servono tutte e due le condizioni, o basta una (testo) | scegli tra: Tutte e due, Basta una |

**Quando dice di no, o avvisa:**

- Questo ruolo non si può assegnare.
- La seconda condizione ha bisogno di tutte e due le opzioni: metrica2 e soglia2.
- Non puoi scegliere un ruolo uguale o superiore al tuo.
- Il mio ruolo più alto è sotto quello scelto: spostami più in alto e riprova.
- Hai già … regole: eliminane una prima.
- Il modulo Server Stats non è attivo su questo server. Un amministratore può attivarlo con `/admin-bot setup attiva`.

### /admin-moduli statistiche ruolo-elimina

Elimina una regola dei ruoli per attività.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-moduli statistiche ruolo-elimina regola:10`
- **Modulo da accendere:** Server Stats (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `regola` | sì | Il numero della regola (lo trovi in /admin-moduli statistiche elenco) (numero intero) | da 1 a 2000000000 |

**Quando dice di no, o avvisa:**

- Il modulo Server Stats non è attivo su questo server. Un amministratore può attivarlo con `/admin-bot setup attiva`.

## founder

### /founder backup automatico

Copie automatiche della struttura a intervalli.

- **Chi:** solo il proprietario del server
- **Dove:** nel server
- **Si scrive:** `/founder backup automatico`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ore` | no | Ogni quante ore (3-168); vuoto con «spegni» per fermarle (numero intero) | da 3 a 168 |
| `copie` | no | Quante copie automatiche tenere (1-8): la più vecchia si sovrascrive (numero intero) | da 1 a 8 |
| `spegni` | no | Ferma le copie automatiche (sì o no) |  |

**Quando dice di no, o avvisa:**

- Copie automatiche accese: ogni … ore, ne tengo …. La più vecchia automatica viene sovrascritta; le copie fatte a mano non si toccano.
- Le copie automatiche non sono attive. Accendile con `ore:`.

### /founder backup permessi

Chi può creare e chi può caricare i backup (solo l'owner).

- **Chi:** solo il proprietario del server
- **Dove:** nel server
- **Si scrive:** `/founder backup permessi livello:Gli admin creano e caricano`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `livello` | sì | Chi può fare cosa (testo) | scegli tra: Gli admin creano e caricano, Gli admin creano, solo l'owner carica, Solo l'owner crea e carica |

**Quando dice di no, o avvisa:**

- Solo l'owner del server sceglie il livello.

### /founder backup sincronia

Tieni uguali ban e ruoli con un altro tuo server.

- **Chi:** solo il proprietario del server
- **Dove:** nel server
- **Si scrive:** `/founder backup sincronia azione:Attiva o aggiorna`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: Attiva o aggiorna, Disattiva, Elenco |
| `server` | no | ID dell'altro server (per «attiva» e «disattiva») (testo) | da 15 a 21 caratteri |
| `ban` | no | Copia ban e sban (sì o no) |  |
| `ruoli` | no | Copia i ruoli dati e tolti (per nome) (sì o no) |  |

**Quando dice di no, o avvisa:**

- La sincronia la gestisce solo l'owner del server.
- Scrivi l'ID dell'altro server nell'opzione «server».
- Non sono in quel server: invitami prima.
- Devi essere l'owner di entrambi i server.

### /founder backup sincronia-canali

Copia i messaggi tra due canali tuoi, in una o in due direzioni.

- **Chi:** solo il proprietario del server
- **Dove:** nel server
- **Si scrive:** `/founder backup sincronia-canali azione:Attiva`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: Attiva, Disattiva, Elenco |
| `canale` | no | Il canale di QUESTO server (canale) | tipo: testo, annunci |
| `altro_canale` | no | ID dell'altro canale (anche di un altro tuo server) (testo) | da 15 a 21 caratteri |
| `direzione` | no | Verso dove vanno i messaggi (per «attiva») (testo) | scegli tra: Da questo canale all'altro, Dall'altro canale a questo, In tutte e due le direzioni |

**Quando dice di no, o avvisa:**

- La sincronia la gestisce solo l'owner del server.
- Nessuna sincronia tra questi canali.
- Scegli un canale di testo di questo server e l'ID di un altro canale di testo, diverso dal primo.
- Devi essere l'owner di entrambi i server.
- Non riesco a creare il webhook in …: serve il permesso «Gestire i webhook» (e al massimo 15 webhook per canale).
- Uno dei due server ha già … direzioni di sincronia.

### /founder moderazione immuni

Ruoli che la moderazione manuale non tocca (solo il proprietario).

- **Chi:** solo il proprietario del server
- **Dove:** nel server
- **Si scrive:** `/founder moderazione immuni azione:Aggiungi ruolo:@ruolo`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Aggiungere o togliere (testo) | scegli tra: Aggiungi, Togli |
| `ruolo` | sì | Il ruolo (ruolo) |  |

**Quando dice di no, o avvisa:**

- I ruoli immuni li sceglie solo il proprietario del server.
- everyone non può essere immune.

## help

### /help

Scrivi cosa vuoi fare: ti mostro i comandi giusti.

- **Chi:** tutti
- **Dove:** nel server e nei messaggi privati del bot
- **Si scrive:** `/help`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `domanda` | no | Cosa vuoi fare? (vuoto: pannello dei comandi) (testo) | da 1 a 500 caratteri |
| `cerca` | no | Sì: cerca la risposta sul web e ti riassume le fonti (sì o no) |  |

**Quando dice di no, o avvisa:**

- Scrivi almeno una parola per cercare, oppure lascia vuoto per il pannello.

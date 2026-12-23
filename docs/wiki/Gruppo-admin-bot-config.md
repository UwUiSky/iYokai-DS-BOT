<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-bot-config.md)

# /admin-bot-config

Chi comanda, dove arrivano segnalazioni e suggerimenti, come si presenta il bot, e lo **storico** di ogni modifica: quasi tutto si può annullare.

13 comandi · Categoria: [Configurazione del bot](Comandi-Configurazione.md) · Guida: [Primi passi](Primi-passi.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Staff e permessi](#staff-e-permessi)**

- [`/admin-bot-config staff`](#admin-bot-config-staff): Ruoli admin, mod e ban del bot: elenco e scelta.
- [`/admin-bot-config permessi`](#admin-bot-config-permessi): Mostra il livello di permesso di un membro e perché.
- [`/admin-bot-config sincronizza`](#admin-bot-config-sincronizza): Riscrive i permessi dei comandi di questo server.

**[Canali di servizio](#canali-di-servizio)**

- [`/admin-bot-config canale-report`](#admin-bot-config-canale-report): Imposta il canale delle segnalazioni.
- [`/admin-bot-config canale-suggerimenti`](#admin-bot-config-canale-suggerimenti): Imposta il canale dei suggerimenti.

**[Come si presenta il bot](#come-si-presenta-il-bot)**

- [`/admin-bot-config nickname-bot`](#admin-bot-config-nickname-bot): Cambia il nome del bot in questo server.
- [`/admin-bot-config risposte`](#admin-bot-config-risposte): Risposte del bot: private, cancellate dopo un po', colori.

**[Storico e ritorno indietro](#storico-e-ritorno-indietro)**

- [`/admin-bot-config history`](#admin-bot-config-history): Mostra le ultime modifiche alla configurazione.
- [`/admin-bot-config rollback`](#admin-bot-config-rollback): Ripristina il valore precedente di una modifica.
- [`/admin-bot-config export`](#admin-bot-config-export): Esporta la configurazione di questo server in un file.
- [`/admin-bot-config import`](#admin-bot-config-import): Importa una configurazione da un file esportato con /admin-bot-config export.

**[Pulire e azzerare](#pulire-e-azzerare)**

- [`/admin-bot-config pulisci`](#admin-bot-config-pulisci): Canali e ruoli cancellati: cosa si pulirà dalla configurazione e quando (dopo 7 giorni).
- [`/admin-bot-config reset`](#admin-bot-config-reset): Azzera la configurazione di questo server (e, a richiesta, tutti i dati dopo 30 giorni).

## Staff e permessi

### /admin-bot-config staff

**Ruoli admin, mod e ban del bot: elenco e scelta.**

Sceglie i ruoli **admin**, **mod** e **ban** del bot, così lo staff può usare i comandi anche senza i permessi di Discord. Senza opzioni mostra quelli attuali. Per scegliere il ruolo admin serve «Amministratore».

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot-config staff mod:@Moderatore ban:@Moderatore anziano`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `admin` | no | Il ruolo che gestisce il bot (apre i gruppi admin); serve «Amministratore» (ruolo) |  |
| `mod` | no | Il ruolo dei moderatori (sanzioni, casi, canali) (ruolo) |  |
| `ban` | no | Il ruolo che può anche bannare (ruolo) |  |
| `togli` | no | Togli il ruolo scelto per questo livello (testo) | scegli tra: admin, mod, ban |

**Quando dice di no, o avvisa:**

- Per lo stesso livello scegli un ruolo oppure «togli», non tutte e due.

### /admin-bot-config permessi

**Mostra il livello di permesso di un membro e perché.**

Dice che livello ha un membro e **perché**: da quale ruolo o permesso gli arriva.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot-config permessi membro:@Luca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Il membro da controllare (membro) |  |

### /admin-bot-config sincronizza

**Riscrive i permessi dei comandi di questo server.**

Riscrive in Discord chi può vedere i comandi. Da usare se un comando non compare a chi dovrebbe.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot-config sincronizza`

**Quando dice di no, o avvisa:**

- Hai appena sincronizzato: riprova tra … secondi.
- Una sincronizzazione è già in corso per questo server.

## Canali di servizio

### /admin-bot-config canale-report

**Imposta il canale delle segnalazioni.**

Dove arrivano le segnalazioni di `/utility report` e del menu «Segnala messaggio». Scegli un canale solo dello staff.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot-config canale-report channel:#segnalazioni`
- **Modulo da accendere:** Moderazione — Report (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | Il canale dove arriveranno le segnalazioni (canale) | tipo: testo, annunci |

### /admin-bot-config canale-suggerimenti

**Imposta il canale dei suggerimenti.**

Dove si pubblicano i suggerimenti, con i voti. Puoi copiarne le decisioni in un altro canale, nasconderne l'autore, far cambiare colore a chi raggiunge abbastanza voti e accettarli solo da un canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot-config canale-suggerimenti channel:#idee decisi:#idee-decise soglia:10`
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

## Come si presenta il bot

### /admin-bot-config nickname-bot

**Cambia il nome del bot in questo server.**

Il nome del bot in questo server. Vuoto: torna quello normale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot-config nickname-bot nome:Volpe`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | no | Il nuovo nome (massimo 32 caratteri); vuoto = torna al nome normale (testo) | da 1 a 32 caratteri |

### /admin-bot-config risposte

**Risposte del bot: private, cancellate dopo un po', colori.**

Per tenere puliti i canali: risposte tutte private, cancellate dopo qualche secondo, o private solo fuori dal canale dei bot. I colori dei messaggi sono premium.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot-config risposte canale_bot:#comandi-bot`
- **Esempio:** `/admin-bot-config risposte cancella_dopo:30`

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

## Storico e ritorno indietro

### /admin-bot-config history

**Mostra le ultime modifiche alla configurazione.**

Le ultime modifiche: chi, quando, cosa. Si filtra per persona, tipo e date; con `voce` si vede il valore prima e dopo; con `come_csv:True` si scarica.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot-config history chi:@Luca limit:25`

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

### /admin-bot-config rollback

**Ripristina il valore precedente di una modifica.**

Annulla una modifica, con il numero preso dallo storico. Anche il ritorno indietro finisce nello storico, quindi si può annullare a sua volta.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot-config rollback entry_id:128`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `entry_id` | sì | ID della voce di storico (mostrato da /admin-bot-config history) (numero intero) |  |

**Quando dice di no, o avvisa:**

- Nessuna voce di storico trovata con questo ID in questo server.

### /admin-bot-config export

**Esporta la configurazione di questo server in un file.**

Un file con tutta la configurazione: moduli, impostazioni, lingua. Buona abitudine prima di grandi cambiamenti.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-bot-config export`

**Quando dice di no, o avvisa:**

- La configurazione è troppo grande per un file di Discord: non riesco a esportarla.

### /admin-bot-config import

**Importa una configurazione da un file esportato con /admin-bot-config export.**

Applica un file esportato, anche da un altro server. **Sostituisce tutto** quello che c'è. Canali e ruoli si ritrovano per nome; quelli che qui non esistono si saltano e il bot li elenca. Si annulla con `rollback`.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-bot-config import file:(file)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `file` | sì | Il file .json prodotto da /admin-bot-config export (file) |  |

**Quando dice di no, o avvisa:**

- Il file è troppo grande per essere una configurazione esportata.
- Il file non è un JSON valido (probabilmente non prodotto da `/admin-bot-config export`).
- Il server non è ancora caricato del tutto: riprova tra poco.

## Pulire e azzerare

### /admin-bot-config pulisci

**Canali e ruoli cancellati: cosa si pulirà dalla configurazione e quando (dopo 7 giorni).**

Mostra canali e ruoli cancellati che la configurazione cita ancora, e quando verranno tolti: il bot aspetta 7 giorni, così un ripristino li ritrova. Con `subito:True` il proprietario può farlo adesso.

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

**Azzera la configurazione di questo server (e, a richiesta, tutti i dati dopo 30 giorni).**

Spegne tutti i moduli e azzera le impostazioni, dopo una conferma: si può annullare con `rollback`. Con `anche_i_dati:True` il proprietario chiede di cancellare **tutti i dati** del server dopo 30 giorni; fino ad allora si ferma con `annulla_dati:True`.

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

<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-backup.md)

# /admin-backup

Salvare il server e rimetterlo a posto. Una copia contiene ruoli, canali e permessi; se vuoi anche ban, soprannomi e gli ultimi messaggi. Caricare una copia **aggiunge** ciò che manca: quello che c'è già, con lo stesso nome, si riusa.

21 comandi · Categoria: [Backup del server](Comandi-Backup.md) · Guida: [Backup](Backup.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Salvare e ricaricare](#salvare-e-ricaricare)**

- [`/admin-backup salva`](#admin-backup-salva): Salva una copia datata della struttura di questo server.
- [`/admin-backup lista`](#admin-backup-lista): Le copie salvate, con la data; con un numero, cosa contiene una copia.
- [`/admin-backup carica`](#admin-backup-carica): Ricarica in questo server una copia salvata, scegliendo le parti.
- [`/admin-backup stato`](#admin-backup-stato): Avanzamento dell'ultimo caricamento in questo server.
- [`/admin-backup annulla`](#admin-backup-annulla): Ferma il caricamento in corso (ciò che è già fatto resta).
- [`/admin-backup elimina`](#admin-backup-elimina): Elimina una copia salvata, o tutte (con conferma).
- [`/admin-backup registro`](#admin-backup-registro): Chi ha usato backup, modelli e sincronie (ultimi 20, 365 giorni).

**[Un canale, un ruolo, una chat](#un-canale-un-ruolo-una-chat)**

- [`/admin-backup copia canale`](#admin-backup-copia-canale): Copia un canale con i permessi; una categoria con i suoi canali.
- [`/admin-backup copia ruolo`](#admin-backup-copia-ruolo): Copia un ruolo con i permessi e, a scelta, i permessi nei canali.
- [`/admin-backup chat salva`](#admin-backup-chat-salva): Salva gli ultimi messaggi di un canale (fino a 1000) per ricaricarli dopo.
- [`/admin-backup chat carica`](#admin-backup-chat-carica): Ricarica una chat salvata in un canale, anche diverso.

**[File e modelli](#file-e-modelli)**

- [`/admin-backup esporta`](#admin-backup-esporta): Esporta struttura, canali, ruoli, ban o reazioni in un file.
- [`/admin-backup importa`](#admin-backup-importa): Importa la struttura da un file JSON, scegliendo cosa applicare.
- [`/admin-backup modello`](#admin-backup-modello): Modelli: pronti, tuoi o di Discord. Elenco, scheda, uso e condivisione.
- [`/admin-backup raccolta`](#admin-backup-raccolta): Raccolta pubblica di modelli: elenco, voto, uso e proposta.

**[Un secondo server di riserva](#un-secondo-server-di-riserva)**

- [`/admin-backup main`](#admin-backup-main): Registra questo server come 'main' per il Backup System.
- [`/admin-backup crea`](#admin-backup-crea): Prepara il backup: codice di collegamento e link per il nuovo server.
- [`/admin-backup collega`](#admin-backup-collega): Collega QUESTO server come backup, con il codice ricevuto dal server principale.
- [`/admin-backup ripristino modo`](#admin-backup-ripristino-modo): Scegli come questo server gestisce il restore utenti via OAuth2.
- [`/admin-backup ripristino utenti`](#admin-backup-ripristino-utenti): Ripristina in QUESTO server gli utenti dell'ultimo snapshot di un altro server.
- [`/admin-backup promuovi`](#admin-backup-promuovi): Promuove QUESTO server (finora backup) a nuovo main, se il main originale è perso.

## Salvare e ricaricare

### /admin-backup salva

**Salva una copia datata della struttura di questo server.**

Fa una copia adesso. Un'idea: farla prima di ogni grande cambiamento.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-backup salva nome:prima-del-restyling`
- **Esempio:** `/admin-backup salva nome:completa ban:True membri:True messaggi:50`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della copia (testo) | da 1 a 50 caratteri |
| `ban` | no | Salva anche la lista dei ban (sì o no) |  |
| `membri` | no | Salva anche nickname e ruoli dei membri (sì o no) |  |
| `messaggi` | no | Salva anche gli ultimi N messaggi di ogni canale di testo (0-100) (numero intero) | da 0 a 100 |
| `thread` | no | Salva anche i thread pubblici e i post dei forum (nome e primo messaggio) (sì o no) |  |

**Quando dice di no, o avvisa:**

- La copia supera 10 MiB: salvala con meno messaggi o senza membri.
- Ci sono già … copie: eliminane una con `/admin-backup elimina`.
- Mi serve il permesso «Banna membri» per leggere i ban.

### /admin-backup lista

**Le copie salvate, con la data; con un numero, cosa contiene una copia.**

Le copie che hai; con un numero, cosa contiene.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-backup lista copia:4`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `copia` | no | Numero di una copia: ne mostra il contenuto senza caricarla (numero intero) | almeno 1 |

**Quando dice di no, o avvisa:**

- Nessuna copia salvata: usa `/admin-backup salva`.
- Copia non trovata.

### /admin-backup carica

**Ricarica in questo server una copia salvata, scegliendo le parti.**

Ricarica una copia, scegliendo le parti. Dopo un attacco usa `ultima_automatica:True` (solo il proprietario).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-backup carica copia:4`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `copia` | no | Numero della copia (da /admin-backup lista) (numero intero) | almeno 1 |
| `ultima_automatica` | no | Dopo un attacco: la copia automatica più recente, solo la struttura (solo il proprietario) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Indica il numero di una copia, oppure `ultima_automatica:sì`: una cosa sola.
- Copia non trovata: guarda `/admin-backup lista`.
- Questa è una chat salvata: usa `/admin-backup chat carica`.
- La copia automatica dopo un attacco la carica solo il proprietario del server.
- Non c'è nessuna copia automatica. Accendile con `/founder backup automatico` (da 3 ore).

### /admin-backup stato

**Avanzamento dell'ultimo caricamento in questo server.**

A che punto è il caricamento.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-backup stato`

**Quando dice di no, o avvisa:**

- Nessun caricamento in questo server.

### /admin-backup annulla

**Ferma il caricamento in corso (ciò che è già fatto resta).**

Lo ferma. Ciò che è già fatto resta.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-backup annulla`

**Quando dice di no, o avvisa:**

- Nessun caricamento in corso.

### /admin-backup elimina

**Elimina una copia salvata, o tutte (con conferma).**

Cancella una copia. Per 7 giorni si può ancora riprendere, con `recupera:True`.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-backup elimina copia:4`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `copia` | no | Numero della copia (da /admin-backup lista) (numero intero) | almeno 1 |
| `tutte` | no | Elimina tutte le copie del server (sì o no) |  |
| `recupera` | no | Riprende le copie eliminate da meno di 7 giorni (sì o no) |  |

**Quando dice di no, o avvisa:**

- Copie recuperate: ….
- Scrivi il numero di una copia oppure scegli «tutte»: non tutte e due.
- Copia non trovata.

### /admin-backup registro

**Chi ha usato backup, modelli e sincronie (ultimi 20, 365 giorni).**

Chi ha usato le copie.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-backup registro`

**Quando dice di no, o avvisa:**

- Registro vuoto.

## Un canale, un ruolo, una chat

### /admin-backup copia canale

**Copia un canale con i permessi; una categoria con i suoi canali.**

Il doppione di un canale con i suoi permessi, o di una categoria intera.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-backup copia canale canale:#generale nome:generale-2`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Canale o categoria da copiare (canale) | tipo: palco, vocale, testo, annunci, categoria, forum, thread |
| `nome` | no | Nome della copia (se vuoto, lo stesso) (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Discord ha rifiutato la copia: controlla i miei permessi.

### /admin-backup copia ruolo

**Copia un ruolo con i permessi e, a scelta, i permessi nei canali.**

Il doppione di un ruolo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-backup copia ruolo ruolo:@Moderatore nome:Moderatore in prova permessi_canali:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | sì | Ruolo da copiare (ruolo) |  |
| `nome` | no | Nome della copia (se vuoto, lo stesso) (testo) | da 1 a 100 caratteri |
| `permessi_canali` | no | Copia anche i permessi del ruolo nei canali (sì o no) |  |

**Quando dice di no, o avvisa:**

- Discord ha rifiutato la copia: controlla i miei permessi.

### /admin-backup chat salva

**Salva gli ultimi messaggi di un canale (fino a 1000) per ricaricarli dopo.**

Gli ultimi messaggi di un canale, fino a 1000.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-backup chat salva canale:#generale quanti:500`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Canale da salvare (se vuoto, questo) (canale) | tipo: testo, annunci |
| `quanti` | no | Quanti messaggi (1-1000) (numero intero) | da 1 a 1000 |
| `nome` | no | Nome della copia (testo) | da 1 a 50 caratteri |

**Quando dice di no, o avvisa:**

- Scegli un canale di testo.
- Troppi dati: salva meno messaggi.
- Ci sono già … copie: eliminane una con `/admin-backup elimina`.
- Non riesco a leggere quel canale: controlla i miei permessi.

### /admin-backup chat carica

**Ricarica una chat salvata in un canale, anche diverso.**

Li riscrive, anche in un altro canale. I file allegati valgono circa un giorno; poi resta solo il link.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-backup chat carica copia:5 canale:#archivio`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `copia` | sì | Numero della chat salvata (da /admin-backup lista) (numero intero) | almeno 1 |
| `canale` | no | Canale dove ricaricarla (se vuoto, questo) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Chat salvata non trovata: guarda `/admin-backup lista`.
- Scegli un canale di testo.
- Non posso usare un webhook in quel canale: serve «Gestisci webhook» e meno di 15 webhook.
- C'è già un caricamento in corso: guarda `/admin-backup stato` o fermalo con `/admin-backup annulla`.

## File e modelli

### /admin-backup esporta

**Esporta struttura, canali, ruoli, ban o reazioni in un file.**

Un file con la struttura, i canali, i ruoli, i ban o le reazioni a un messaggio.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-backup esporta cosa:Struttura del server`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `cosa` | sì | Cosa esportare (testo) | scegli tra: Struttura del server, Tutti i canali, Tutti i ruoli, Un canale con i permessi, Un ruolo con i permessi, Ban con i motivi, Reazioni a un messaggio |
| `formato` | no | JSON o CSV (la struttura intera è sempre JSON) (testo) | scegli tra: JSON, CSV |
| `canale` | no | Per «un canale»: il canale (canale) | tipo: palco, vocale, testo, annunci, categoria, forum, thread |
| `ruolo` | no | Per «un ruolo»: il ruolo (ruolo) |  |
| `messaggio` | no | Per «reazioni»: link o ID del messaggio (testo) | da 1 a 120 caratteri |

**Quando dice di no, o avvisa:**

- Il file supera 10 MiB.
- Discord ha rifiutato la lettura: controlla i miei permessi.
- Scrivi nell'opzione «messaggio» il link o l'ID del messaggio.
- Canale del messaggio non trovato in questo server.
- Scegli un canale di testo, vocale, annunci, palco o forum nell'opzione «canale».
- Scegli il ruolo nell'opzione «ruolo».
- Messaggio non trovato.

### /admin-backup importa

**Importa la struttura da un file JSON, scegliendo cosa applicare.**

Legge quel file e fa scegliere cosa applicare.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-backup importa file:(file)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `file` | sì | File JSON esportato con /admin-backup esporta (al massimo 10 MiB) (file) |  |

**Quando dice di no, o avvisa:**

- Il file supera 10 MiB.
- File non valido, il server non è stato toccato: …
- Non riesco a leggere il file: riprova.

### /admin-backup modello

**Modelli: pronti, tuoi o di Discord. Elenco, scheda, uso e condivisione.**

Un modello è una copia **senza** persone, ban e messaggi, da riusare o condividere. Ce ne sono di già pronti.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-backup modello azione:Elenco dei modelli`
- **Esempio:** `/admin-backup modello azione:Pubblica una copia come modello copia:4`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: Elenco dei modelli, Scheda di un modello, Pubblica una copia come modello, Usa un modello in questo server, Ritira il codice di un modello |
| `copia` | no | Per «pubblica» e «ritira»: numero della copia (da /admin-backup lista) (numero intero) | almeno 1 |
| `codice` | no | Per «usa» e «scheda»: nome di un modello pronto, codice o link discord.new (testo) | da 2 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Scrivi il numero della copia nell'opzione «copia».
- Modello non trovato: controlla il codice.

### /admin-backup raccolta

**Raccolta pubblica di modelli: elenco, voto, uso e proposta.**

La raccolta pubblica: cerca, vota, usa, proponi il tuo. Le proposte vengono controllate prima.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-backup raccolta azione:Elenco dei modelli approvati cerca:gaming`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: Elenco dei modelli approvati, Vota un modello, Usa un modello, Proponi una tua copia, Le mie proposte |
| `modello` | no | Numero del modello nella raccolta (numero intero) | da 1 a 2147483647 |
| `copia` | no | Per «proponi»: numero della tua copia (numero intero) | almeno 1 |
| `nome` | no | Per «proponi»: nome del modello (testo) | da 3 a 60 caratteri |
| `descrizione` | no | Per «proponi»: a cosa serve (testo) | da 0 a 300 caratteri |
| `cerca` | no | Per «elenco»: testo da cercare (testo) | da 0 a 40 caratteri |

**Quando dice di no, o avvisa:**

- `#…` …: …
- Questo server non ha proposte.
- Modello non trovato (o non ancora approvato).
- Per proporre scrivi il numero della copia (da `/admin-backup lista`) e un nome.
- Proposta non valida: …
- Hai già troppe proposte in attesa di revisione. Aspetta la decisione.

## Un secondo server di riserva

Se il server viene distrutto o chiuso, ne hai già uno pronto. Si aggiorna da solo ogni 6 ore.

### /admin-backup main

**Registra questo server come 'main' per il Backup System.**

Passo 1, nel server principale: dice al bot «questo è l'originale».

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-backup main`

### /admin-backup crea

**Prepara il backup: codice di collegamento e link per il nuovo server.**

Passo 2, sempre nel principale: ti dà un codice e i link per preparare il server nuovo. Un bot non può crearlo da solo: lo fai tu.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-backup crea modello:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `modello` | no | Crea anche un link modello di server (ruoli e canali già pronti) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Serve il permesso Amministratore.
- Devi prima registrare questo server con `/admin-backup main`.
- C'è già una copia in coda o in corso per questo server: attendi che finisca prima di prepararne un'altra.

### /admin-backup collega

**Collega QUESTO server come backup, con il codice ricevuto dal server principale.**

Passo 3, nel server **nuovo**: scrivi il codice.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-backup collega codice:AB12CD34`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | sì | Codice dato da /admin-backup crea nel server principale (testo) | da 4 a 24 caratteri |

**Quando dice di no, o avvisa:**

- Serve il permesso Amministratore.
- **iYokai Creator** non è in questo server: invitalo (il link è in `/admin-backup crea`) e rilancia il comando.
- Server collegato come backup (job `#…`). Il Creator copia la struttura e gli ultimi 50 messaggi di ogni canale: riceverai un DM quando ha finito, poi lo tiene aggiornato.

### /admin-backup ripristino modo

**Scegli come questo server gestisce il restore utenti via OAuth2.**

Come riportare le persone: con un permesso dato prima (rientrano da sole), o con un semplice invito.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-backup ripristino modo modalita:OAuth solo al bisogno (default, server esistenti)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `modalita` | sì | Come raccogliere il consenso per il restore automatico (testo) | scegli tra: OAuth al momento della verifica (server nuovi), OAuth solo al bisogno (default, server esistenti), Solo invito classico (nessun token salvato) |
| `auto_invito_nuovi_membri` | no | Solo con invito classico: DM automatico ai nuovi membri con il link di backup (sì o no) |  |

### /admin-backup ripristino utenti

**Ripristina in QUESTO server gli utenti dell'ultimo snapshot di un altro server.**

Riporta le persone nel server nuovo. Chi era uscito da solo non viene disturbato.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-backup ripristino utenti server_di_origine:123456789012345678`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `server_di_origine` | sì | ID del server (main originale) da cui ripristinare gli utenti (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Questo server non è registrato come backup di quello indicato. Il restore è permesso solo dal server di origine verso il suo backup designato (vedi `/admin-backup main` e `/admin-backup crea`).
- Nessuno snapshot trovato per quel server — nessun utente da ripristinare.
- L'ID del server di origine deve essere un numero.
- C'è già un ripristino in corso per questo server: attendi che finisca.

### /admin-backup promuovi

**Promuove QUESTO server (finora backup) a nuovo main, se il main originale è perso.**

Il principale è perso: quello di riserva prende il suo posto.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-backup promuovi`

**Quando dice di no, o avvisa:**

- Questo server non risulta registrato come backup di nessun main — non c'è nulla da promuovere.
- Il server principale … esiste ancora e iYokai è dentro: non risulta perso. Se promuovi questo server a principale, il collegamento con quello vecchio si scioglie e dovrai crearne uno nuovo. Vuoi promuoverlo davvero?

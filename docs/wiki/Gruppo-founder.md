<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-founder.md)

# /founder

Le scelte che restano **solo al proprietario del server**: nemmeno chi ha «Amministratore» può usarle. Così un account dello staff rubato non può toccarle.

5 comandi · Categoria: [Configurazione del bot](Comandi-Configurazione.md) · Guida: [Primi passi](Primi-passi.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Protezione](#protezione)**

- [`/founder moderazione immuni`](#founder-moderazione-immuni): Ruoli che la moderazione manuale non tocca (solo il proprietario).

**[Backup](#backup)**

- [`/founder backup permessi`](#founder-backup-permessi): Chi può creare e chi può caricare i backup (solo l'owner).
- [`/founder backup automatico`](#founder-backup-automatico): Copie automatiche della struttura a intervalli.
- [`/founder backup sincronia`](#founder-backup-sincronia): Tieni uguali ban e ruoli con un altro tuo server.
- [`/founder backup sincronia-canali`](#founder-backup-sincronia-canali): Copia i messaggi tra due canali tuoi, in una o in due direzioni.

## Protezione

### /founder moderazione immuni

**Ruoli che la moderazione manuale non tocca (solo il proprietario).**

I ruoli scelti non possono essere puniti a mano da nessuno, tranne che da te. Per lo staff di fiducia.

- **Chi:** solo il proprietario del server
- **Dove:** nel server
- **Esempio:** `/founder moderazione immuni azione:Aggiungi ruolo:@Fondatori`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Aggiungere o togliere (testo) | scegli tra: Aggiungi, Togli |
| `ruolo` | sì | Il ruolo (ruolo) |  |

**Quando dice di no, o avvisa:**

- I ruoli immuni li sceglie solo il proprietario del server.
- everyone non può essere immune.

## Backup

### /founder backup permessi

**Chi può creare e chi può caricare i backup (solo l'owner).**

Decide chi può creare e chi può **caricare** un backup. Caricarne uno riscrive il server: la scelta più prudente è lasciarlo solo a te.

- **Chi:** solo il proprietario del server
- **Dove:** nel server
- **Esempio:** `/founder backup permessi livello:Gli admin creano, solo l'owner carica`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `livello` | sì | Chi può fare cosa (testo) | scegli tra: Gli admin creano e caricano, Gli admin creano, solo l'owner carica, Solo l'owner crea e carica |

**Quando dice di no, o avvisa:**

- Solo l'owner del server sceglie il livello.

### /founder backup automatico

**Copie automatiche della struttura a intervalli.**

Una copia della struttura ogni tot ore. Tiene le ultime `copie` e sovrascrive la più vecchia.

- **Chi:** solo il proprietario del server
- **Dove:** nel server
- **Esempio:** `/founder backup automatico ore:24 copie:5`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ore` | no | Ogni quante ore (3-168); vuoto con «spegni» per fermarle (numero intero) | da 3 a 168 |
| `copie` | no | Quante copie automatiche tenere (1-8): la più vecchia si sovrascrive (numero intero) | da 1 a 8 |
| `spegni` | no | Ferma le copie automatiche (sì o no) |  |

**Quando dice di no, o avvisa:**

- Copie automatiche accese: ogni … ore, ne tengo …. La più vecchia automatica viene sovrascritta; le copie fatte a mano non si toccano.
- Le copie automatiche non sono attive. Accendile con `ore:`.

### /founder backup sincronia

**Tieni uguali ban e ruoli con un altro tuo server.**

Tiene uguali ban e ruoli tra due server **tuoi**. Vale nei due sensi e da adesso in poi; i ruoli si abbinano per nome.

- **Chi:** solo il proprietario del server
- **Dove:** nel server
- **Esempio:** `/founder backup sincronia azione:Attiva o aggiorna server:123456789012345678`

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

**Copia i messaggi tra due canali tuoi, in una o in due direzioni.**

Copia i messaggi tra due canali tuoi, anche di server diversi, con nome e avatar di chi ha scritto. I messaggi dei bot non si copiano, per evitare giri senza fine.

- **Chi:** solo il proprietario del server
- **Dove:** nel server
- **Esempio:** `/founder backup sincronia-canali azione:Attiva canale:#annunci altro_canale:123456789012345678 direzione:Da questo canale all'altro`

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

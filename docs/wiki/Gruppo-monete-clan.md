<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-coins-clan.md)

# /monete-clan

I clan (gilde): un gruppo con sigla, tesoreria, canali privati e una classifica. Il Capo Clan può nominare vice e moderatori.

14 comandi · Categoria: [Livelli, monete e clan](Comandi-Livelli-ed-economia.md) · Guida: [Livelli, monete e clan](Livelli-ed-economia.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Entrare e uscire](#entrare-e-uscire)**

- [`/monete-clan crea`](#monete-clan-crea): Crea una nuova gilda/clan.
- [`/monete-clan invita`](#monete-clan-invita): Invita un membro nella tua gilda.
- [`/monete-clan lascia`](#monete-clan-lascia): Lascia la gilda di cui fai parte.
- [`/monete-clan espelli`](#monete-clan-espelli): Espelli un membro dalla tua gilda.
- [`/monete-clan promuovi`](#monete-clan-promuovi): Cambia il ruolo di un membro della tua gilda.
- [`/monete-clan sciogli`](#monete-clan-sciogli): Sciogli la tua gilda.

**[Informazioni](#informazioni)**

- [`/monete-clan info`](#monete-clan-info): Mostra le informazioni di una gilda.
- [`/monete-clan membri`](#monete-clan-membri): Mostra i membri di una gilda.
- [`/monete-clan classifica`](#monete-clan-classifica): Classifica delle gilde per XP (mensile o totale).

**[Tesoreria](#tesoreria)**

- [`/monete-clan tesoreria dona`](#monete-clan-tesoreria-dona): Dona coin personali alla tesoreria della tua gilda.
- [`/monete-clan tesoreria trasferisci`](#monete-clan-tesoreria-trasferisci): Trasferisci coin dalla tesoreria a un'altra TUA gilda (anche su un altro server).

**[Migliorare il clan](#migliorare-il-clan)**

- [`/monete-clan compra-canale`](#monete-clan-compra-canale): Sblocca un nuovo canale extra per la tua gilda.
- [`/monete-clan boost gilda`](#monete-clan-boost-gilda): Acquista un boost ×2 per 24h per TUTTI i membri, dalla tesoreria.
- [`/monete-clan boost individuale`](#monete-clan-boost-individuale): Acquista un boost personale ×2 per 24h sul tuo tick vocale di gilda.

## Entrare e uscire

### /monete-clan crea

**Crea una nuova gilda/clan.**

Fonda un clan. Nasce in debito: la tesoreria va riempita entro il tempo scritto nella risposta, altrimenti il clan si scioglie da solo. Non puoi essere già in un altro.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete-clan crea tag:KITSU name:Volpi della Luna`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tag` | sì | Tag della gilda (1-5 caratteri, niente emoji né spazi) (testo) | da 1 a 5 caratteri |
| `name` | sì | Nome completo della gilda (testo) | da 1 a 64 caratteri |

**Quando dice di no, o avvisa:**

- Fai già parte di una gilda in questo server — lasciala prima di crearne una nuova.
- Il tag `…` è già usato da un'altra gilda in questo server.
- Questo server ha già il massimo di gilde (…). Prima deve scioglierne una qualcuno.
- Puoi creare una sola gilda ogni … ore. Riprova più tardi.
- Non ho i permessi per creare una categoria in questo server.
- Creazione della categoria fallita — riprova più tardi.

### /monete-clan invita

**Invita un membro nella tua gilda.**

Manda un invito, che scade. L'altro deve accettare.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/monete-clan invita membro:@Sara`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Il membro da invitare nella tua gilda (membro) |  |

**Quando dice di no, o avvisa:**

- Non fai parte di nessuna gilda in questo server.
- Solo il Capo Clan, il Co-Owner o un Admin Clan possono invitare nuovi membri.
- Non puoi invitare un bot in una gilda.
- … fa già parte di una gilda in questo server.
- La gilda ha già raggiunto il limite di **…** membri.

### /monete-clan lascia

**Lascia la gilda di cui fai parte.**

Esci dal clan.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete-clan lascia`

**Quando dice di no, o avvisa:**

- Non fai parte di nessuna gilda in questo server.
- Il Capo Clan non può lasciare la gilda — usa `/monete-clan sciogli` per scioglierla.

### /monete-clan espelli

**Espelli un membro dalla tua gilda.**

Fai uscire un membro. Solo chi ha un grado abbastanza alto.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/monete-clan espelli membro:@Luca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Il membro da espellere dalla tua gilda (membro) |  |

**Quando dice di no, o avvisa:**

- Non fai parte di nessuna gilda in questo server.
- Solo il Capo Clan, il Co-Owner o un Admin Clan possono espellere membri.
- … non fa parte della tua gilda.
- Il Capo Clan non può essere espulso — usa `/monete-clan sciogli` per sciogliere la gilda.
- Un Admin Clan non può espellere un altro Admin Clan né il Co-Owner — serve il Capo Clan.

### /monete-clan promuovi

**Cambia il ruolo di un membro della tua gilda.**

Cambia il grado: vice (`co_owner`), `admin`, `mod` o membro.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/monete-clan promuovi membro:@Sara ruolo:mod`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Il membro a cui cambiare ruolo (membro) |  |
| `ruolo` | sì | Il nuovo ruolo da assegnare (testo) | scegli tra: co_owner, admin, mod, member |

**Quando dice di no, o avvisa:**

- Non fai parte di nessuna gilda in questo server.
- Solo il Capo Clan può cambiare il ruolo dei membri.
- Il Capo Clan non può cambiare il proprio ruolo.
- … non fa parte della tua gilda.
- La gilda ha già raggiunto il limite di **…** ….
- La gilda ha già un Co-Owner: riportalo prima a un altro ruolo.

### /monete-clan sciogli

**Sciogli la tua gilda.**

Chiude il clan per sempre.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Si scrive:** `/monete-clan sciogli`

**Quando dice di no, o avvisa:**

- Non fai parte di nessuna gilda in questo server.
- Solo il Capo Clan può sciogliere la gilda.

## Informazioni

### /monete-clan info

**Mostra le informazioni di una gilda.**

La scheda: membri, XP, tesoreria e cosa manca al prossimo canale. Senza sigla, il tuo.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete-clan info tag:KITSU`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tag` | no | Tag della gilda (facoltativo: la tua, se non specificato) (testo) | da 1 a 5 caratteri |

**Quando dice di no, o avvisa:**

- Nessuna gilda trovata.
- Non fai parte di nessuna gilda in questo server.
- Super (exp e coin) ×… fino a <t:…:R>

### /monete-clan membri

**Mostra i membri di una gilda.**

Chi c'è e con quale grado.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete-clan membri`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tag` | no | Tag della gilda (facoltativo: la tua, se non specificato) (testo) | da 1 a 5 caratteri |

**Quando dice di no, o avvisa:**

- Nessuna gilda trovata.
- Non fai parte di nessuna gilda in questo server.

### /monete-clan classifica

**Classifica delle gilde per XP (mensile o totale).**

I clan per XP, del mese o di sempre.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete-clan classifica period:Questo mese`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `period` | no | Questo mese o di sempre (testo) | scegli tra: Questo mese, Di sempre |

**Quando dice di no, o avvisa:**

- Nessuna gilda ha guadagnato XP questo mese in questo server.
- Nessuna gilda in questo server ancora.

## Tesoreria

### /monete-clan tesoreria dona

**Dona coin personali alla tesoreria della tua gilda.**

Le tue monete vanno al clan. Non si riprendono.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete-clan tesoreria dona importo:500`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `importo` | sì | Quante coin donare (dal tuo saldo personale) (numero intero) | da 1 a 1000000000 |

**Quando dice di no, o avvisa:**

- Non fai parte di nessuna gilda in questo server.
- Non hai abbastanza coin personali — servono **…**.

### /monete-clan tesoreria trasferisci

**Trasferisci coin dalla tesoreria a un'altra TUA gilda (anche su un altro server).**

Sposta monete verso un **altro clan tuo**, anche in un altro server.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/monete-clan tesoreria trasferisci tag_destinazione:LUNA importo:1000`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tag_destinazione` | sì | Tag dell'altra gilda di cui sei Capo Clan (anche su un server diverso) (testo) | da 1 a 5 caratteri |
| `importo` | sì | Quante coin trasferire dalla tesoreria di questa gilda (numero intero) | da 1 a 1000000000 |

**Quando dice di no, o avvisa:**

- Non fai parte di nessuna gilda in questo server.
- Solo il Capo Clan può trasferire la tesoreria verso un'altra tua gilda.
- Non sei Capo Clan di nessun'altra gilda con tag `…` (su nessun server).
- Hai più di una gilda con tag `…` (su server diversi) — rinomina il tag di una delle due per distinguerle prima di trasferire.
- La tesoreria di **…** non basta — servono **…** coin (ne avete **…**).

## Migliorare il clan

### /monete-clan compra-canale

**Sblocca un nuovo canale extra per la tua gilda.**

Sblocca un canale privato del clan. Servono monete in tesoreria **e** ore passate insieme in vocale: quante, lo dice `info`.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/monete-clan compra-canale tipo:vocale nome:Tana`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tipo` | sì | Tipo di canale da creare (testo) | scegli tra: testuale, vocale, forum |
| `nome` | no | Nome del canale (facoltativo: generato dal tag della gilda se non specificato) (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Non fai parte di nessuna gilda in questo server.
- Solo il Capo Clan, il Co-Owner o un Admin Clan possono acquistare nuovi canali.
- La tua gilda ha già sbloccato tutti i canali extra disponibili.
- Servono **…** ore vocali accumulate dalla gilda per il prossimo canale (ne avete accumulate **…**).
- La tesoreria della gilda non basta — servono **…** coin (ne avete **…**).
- La categoria della tua gilda non esiste più su Discord — contatta lo staff.
- L'acquisto non è andato a buon fine: la tesoreria o i canali sbloccati sono cambiati nel frattempo. Riprova.

### /monete-clan boost gilda

**Acquista un boost ×2 per 24h per TUTTI i membri, dalla tesoreria.**

Raddoppia per 24 ore esperienza, monete o entrambe per **tutto** il clan. Paga la tesoreria.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/monete-clan boost gilda tipo:Exp: ×2 ai punti esperienza (60000 coin)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tipo` | sì | Cosa raddoppia: exp, coin o entrambi (super) (testo) | scegli tra: Exp: ×2 ai punti esperienza (60000 coin), Coin: ×2 alle coin (60000 coin), Super: exp e coin insieme (100000 coin) |

**Quando dice di no, o avvisa:**

- Non fai parte di nessuna gilda in questo server.
- Solo il Capo Clan, il Co-Owner o un Admin Clan possono acquistare il boost di gilda.
- Questa gilda non esiste più.
- La tesoreria della gilda non basta — servono **…** coin (ne avete **…**).

### /monete-clan boost individuale

**Acquista un boost personale ×2 per 24h sul tuo tick vocale di gilda.**

Lo stesso, solo per te.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete-clan boost individuale tipo:Coin: ×2 alle coin (6000 coin)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tipo` | sì | Cosa raddoppia: exp, coin o entrambi (super) (testo) | scegli tra: Exp: ×2 ai punti esperienza (6000 coin), Coin: ×2 alle coin (6000 coin), Super: exp e coin insieme (10000 coin) |

**Quando dice di no, o avvisa:**

- Non fai parte di nessuna gilda in questo server.
- Non fai più parte di questa gilda.
- Non hai abbastanza coin personali — servono **…**.

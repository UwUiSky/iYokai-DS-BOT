<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-level.md)

# /level

Quello che vedi e fai **tu**: la tua scheda, la classifica, il profilo, gli amici. Livelli e monete valgono dentro un server. Le regole le decide lo staff con [`/admin-livelli`](Gruppo-admin-livelli.md).

25 comandi · Categoria: [Livelli, monete e clan](Comandi-Livelli-ed-economia.md) · Guida: [Livelli, monete e clan](Livelli-ed-economia.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Livello e classifica](#livello-e-classifica)**

- [`/level rank`](#level-rank): Mostra la rank card: livello, XP, posizione e coin.
- [`/level leaderboard`](#level-leaderboard): Mostra la classifica del server.
- [`/level calcola`](#level-calcola): Quanti messaggi o minuti in vocale mancano per arrivare a un livello.
- [`/level premi`](#level-premi): Mostra i ruoli-premio dei livelli e i moltiplicatori di XP attivi.
- [`/level livelli-recenti`](#level-livelli-recenti): Gli ultimi 25 level-up del server.
- [`/level progressi`](#level-progressi): Missioni, serie, traguardi e pass di 90 giorni, in un menu.

**[Profilo](#profilo)**

- [`/level profilo`](#level-profilo): Mostra il profilo di un membro; con «presentazione» cambi il tuo.
- [`/level righe`](#level-righe): Scegli quali righe mostrare nel tuo riepilogo e in che ordine.
- [`/level collezione negozio`](#level-collezione-negozio): Mostra badge e sfondi in vendita e quelli che hai.
- [`/level collezione compra`](#level-collezione-compra): Compra un badge o uno sfondo con le tue coin.
- [`/level collezione equipaggia`](#level-collezione-equipaggia): Metti un badge o uno sfondo sul tuo profilo (senza oggetto lo togli).
- [`/level movimenti`](#level-movimenti): Gli ultimi movimenti delle tue monete (si tengono 30 giorni).

**[Reputazione](#reputazione)**

- [`/level rep dai`](#level-rep-dai): Dai punti reputazione a un membro.
- [`/level rep togli`](#level-rep-togli): Togli punti reputazione a un membro (solo chi ha il ruolo scelto dal server).
- [`/level rep mostra`](#level-rep-mostra): Reputazione e posizione di un membro (senza nome: la tua).
- [`/level rep classifica`](#level-rep-classifica): Classifica della reputazione del server.
- [`/level rep registro`](#level-rep-registro): Chi ha dato o tolto reputazione (la tua; lo staff può vedere quella di altri).

**[Amici e matrimonio](#amici-e-matrimonio)**

- [`/level sociale amico`](#level-sociale-amico): Chiedi a un membro di diventare tuo amico (tra amici i pagamenti non hanno tassa).
- [`/level sociale amici`](#level-sociale-amici): I tuoi amici, e togline uno.
- [`/level sociale sposa`](#level-sociale-sposa): Proponi il matrimonio (200 monete a testa alla cassa); va mantenuto.
- [`/level sociale mantieni`](#level-sociale-mantieni): Mantieni vivo il tuo matrimonio (vale 14 giorni).
- [`/level sociale divorzia`](#level-sociale-divorzia): Chiudi il tuo matrimonio.

**[Tranquillità e dati](#tranquillità-e-dati)**

- [`/level sociale blocca`](#level-sociale-blocca): Blocca un utente: niente richieste, regali, pagamenti o sfide da lui.
- [`/level sociale sblocca`](#level-sociale-sblocca): Togli un utente dai bloccati (senza nome: l'elenco dei bloccati).
- [`/level sociale azzera-dati`](#level-sociale-azzera-dati): Cancella i tuoi dati di gioco in questo server (monete, animali, pesci...).

## Livello e classifica

### /level rank

**Mostra la rank card: livello, XP, posizione e coin.**

La tua scheda come immagine: livello, XP, posizione, monete. Puoi cambiarne colore, tema e sfondo, e la scelta resta salvata. Puoi guardare quella di un altro, ma non modificarla.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/level rank`
- **Esempio:** `/level rank colore:#C24A3A tema:Notte`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | no | Il membro di cui vedere la card (facoltativo) (membro) |  |
| `colore` | no | Il tuo colore, es. #FF8800 (resta salvato) (testo) | da 1 a 20 caratteri |
| `tema` | no | Lo sfondo della tua card (resta salvato) (testo) | scegli tra: Scuro, Chiaro, Notte |
| `reimposta` | no | Torna al colore, al tema e allo sfondo di base (sì o no) |  |
| `sfondo` | no | Un'immagine tua come sfondo di card e profilo (PNG, JPEG, WEBP; max 8 MB) (file) |  |
| `colore_testo` | no | Colore del nome e dell'anello dell'avatar, es. #FFFFFF (resta salvato) (testo) | da 1 a 7 caratteri |
| `velo` | no | Quanto il pannello copre lo sfondo, da 0 (si vede tutto) a 100 (resta salvato) (numero intero) | da 0 a 100 |
| `sfondo_pronto` | no | Uno sfondo già pronto (al posto di un'immagine tua) (testo) | da 1 a 20 caratteri |

### /level leaderboard

**Mostra la classifica del server.**

La classifica: per XP, monete, minuti in vocale o reazioni; di questa settimana, del mese o di sempre. Fino a 100 posizioni.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/level leaderboard metric:XP period:Questo mese posizioni:20`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `metric` | sì | XP, XP da messaggi o vocale, coin, minuti in vocale o reazioni (questi: di sempre) (testo) | scegli tra: XP, Coin, XP da messaggi, XP da vocale, Minuti in vocale, Reazioni messe, Reazioni ricevute |
| `period` | sì | Questa settimana, questo mese o di sempre (testo) | scegli tra: Questa settimana, Questo mese, Di sempre |
| `posizioni` | no | Quante posizioni mostrare, da 10 a 100 (a pagine) (numero intero) | da 10 a 100 |
| `solo_presenti` | no | Sì = niente chi ha lasciato il server (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nessun dato ancora disponibile per questa classifica.

### /level calcola

**Quanti messaggi o minuti in vocale mancano per arrivare a un livello.**

Quanti messaggi o minuti in vocale mancano per un livello. Il conto non considera i moltiplicatori.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/level calcola livello:20`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `livello` | sì | Il livello che vuoi raggiungere (numero intero) | da 1 a 1000 |
| `member` | no | Di chi fare il calcolo (facoltativo) (membro) |  |

**Quando dice di no, o avvisa:**

- Il livello massimo di questo server è ….

### /level premi

**Mostra i ruoli-premio dei livelli e i moltiplicatori di XP attivi.**

I ruoli che si vincono a ogni livello e dove, in questo momento, si guadagna di più.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level premi`

**Quando dice di no, o avvisa:**

- Questo server non ha ruoli-premio né moltiplicatori di XP.

### /level livelli-recenti

**Gli ultimi 25 level-up del server.**

Gli ultimi 25 passaggi di livello del server.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level livelli-recenti`

**Quando dice di no, o avvisa:**

- Nessun level-up registrato finora su questo server.

### /level progressi

**Missioni, serie, traguardi e pass di 90 giorni, in un menu.**

Missioni, giorni di fila, traguardi e pass di 90 giorni in un menu. Con `carta:True` il tuo profilo di tutti i server insieme, come immagine.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level progressi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `carta` | no | Sì = il tuo profilo globale come immagine, uguale in tutti i server (sì o no) |  |

## Profilo

### /level profilo

**Mostra il profilo di un membro; con «presentazione» cambi il tuo.**

La scheda pubblica di una persona. Con `presentazione` scrivi la tua, fino a 140 caratteri.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/level profilo presentazione:Volpe notturna, amo i giochi da tavolo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | no | Il membro di cui vedere il profilo (facoltativo) (membro) |  |
| `presentazione` | no | La tua presentazione, al massimo 140 caratteri (testo) | da 1 a 140 caratteri |
| `cancella_presentazione` | no | Togli la tua presentazione (sì o no) |  |

**Quando dice di no, o avvisa:**

- La presentazione si cambia solo sul proprio profilo.
- Questa presentazione contiene parole che il server non permette.

### /level righe

**Scegli quali righe mostrare nel tuo riepilogo e in che ordine.**

Quali righe mostrare nel tuo riepilogo e in che ordine.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/level righe scelta:monete,banca,partner`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `scelta` | no | Righe, con la virgola: monete,banca,animali,partner,prestigio,amici (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Scrivi righe note separate da virgola, senza ripeterle: ….

### /level collezione negozio

**Mostra badge e sfondi in vendita e quelli che hai.**

Badge e sfondi in vendita, e quelli che hai già. Si pagano in monete del gioco, mai con soldi veri.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level collezione negozio`

### /level collezione compra

**Compra un badge o uno sfondo con le tue coin.**

Compra un badge o uno sfondo.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/level collezione compra oggetto_scelto:🌙 Luna (300 coin)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `oggetto_scelto` | sì | Cosa comprare (testo) | scegli tra: ⭐ Stella (150 coin), 🔥 Fiamma (200 coin), 🐱 Gatto (250 coin), 🌙 Luna (300 coin), 💜 Cuore viola (600 coin), ⚔️ Spade incrociate (800 coin), 👑 Corona (5000 coin), 🐉 Drago (8000 coin), 🎨 Tramonto (200 coin), 🎨 Oceano (200 coin), 🎨 Foresta (300 coin), 🎨 Notte profonda (700 coin), 🎨 Aurora (900 coin), 🎨 Oro (4000 coin) |

### /level collezione equipaggia

**Metti un badge o uno sfondo sul tuo profilo (senza oggetto lo togli).**

Lo mette sul profilo. Senza oggetto lo toglie.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/level collezione equipaggia tipo:Badge oggetto_scelto:🌙 Luna (300 coin)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tipo` | sì | Badge o sfondo (testo) | scegli tra: Badge, Sfondo |
| `oggetto_scelto` | no | Cosa mettere (vuoto = toglilo) (testo) | scegli tra: ⭐ Stella (150 coin), 🔥 Fiamma (200 coin), 🐱 Gatto (250 coin), 🌙 Luna (300 coin), 💜 Cuore viola (600 coin), ⚔️ Spade incrociate (800 coin), 👑 Corona (5000 coin), 🐉 Drago (8000 coin), 🎨 Tramonto (200 coin), 🎨 Oceano (200 coin), 🎨 Foresta (300 coin), 🎨 Notte profonda (700 coin), 🎨 Aurora (900 coin), 🎨 Oro (4000 coin), ✨ Scintilla (premio), ☄️ Cometa (premio), 🎨 Alba (premio), 🦅 Aquila (premio), 🎨 Cosmo (premio), 🏵️ Sigillo del pass (premio), 🎨 Zenit (premio), 🏆 Trofeo del pass (premio) |

### /level movimenti

**Gli ultimi movimenti delle tue monete (si tengono 30 giorni).**

Le tue entrate e uscite degli ultimi 30 giorni: utile se le monete non tornano.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level movimenti`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pagina` | no | Quale pagina (15 movimenti per pagina) (numero intero) | da 1 a 100 |

**Quando dice di no, o avvisa:**

- Nessun movimento negli ultimi 30 giorni.

## Reputazione

Punti di stima tra membri. Funziona solo se il server l'ha accesa.

### /level rep dai

**Dai punti reputazione a un membro.**

Dà punti a qualcuno, con un motivo se vuoi. Il server decide quanti e ogni quanto.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/level rep dai membro:@Luca motivo:mi ha aiutato col bot`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Chi li riceve (membro) |  |
| `punti` | no | Quanti punti (il massimo lo sceglie il server) (numero intero) | da 1 a 10 |
| `motivo` | no | Perché (facoltativo) (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Non puoi dare né togliere reputazione a te stesso o a un bot.
- La reputazione non è attiva in questo server.
- Non puoi dare reputazione: il server richiede un ruolo che non hai, o te l'ha escluso.
- Questo membro non può ricevere reputazione.
- Solo chi ha il ruolo scelto dal server può togliere reputazione.

### /level rep togli

**Togli punti reputazione a un membro (solo chi ha il ruolo scelto dal server).**

Toglie punti. Solo chi ha il ruolo scelto dal server.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/level rep togli membro:@Luca motivo:scherzo pesante`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | A chi li togli (membro) |  |
| `punti` | no | Quanti punti (numero intero) | da 1 a 10 |
| `motivo` | no | Perché (facoltativo) (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Non puoi dare né togliere reputazione a te stesso o a un bot.
- La reputazione non è attiva in questo server.
- Non puoi dare reputazione: il server richiede un ruolo che non hai, o te l'ha escluso.
- Questo membro non può ricevere reputazione.
- Solo chi ha il ruolo scelto dal server può togliere reputazione.

### /level rep mostra

**Reputazione e posizione di un membro (senza nome: la tua).**

I punti e la posizione di una persona, o i tuoi.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level rep mostra`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | no | Di chi (membro) |  |

### /level rep classifica

**Classifica della reputazione del server.**

Chi ha più reputazione.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level rep classifica`

**Quando dice di no, o avvisa:**

- Non c'è ancora niente da mostrare.

### /level rep registro

**Chi ha dato o tolto reputazione (la tua; lo staff può vedere quella di altri).**

Chi ti ha dato o tolto punti. Lo staff può vedere anche quello degli altri.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level rep registro`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | no | Di chi (solo lo staff) (membro) |  |

**Quando dice di no, o avvisa:**

- Il registro degli altri lo vede solo lo staff.
- Non c'è ancora niente da mostrare.

## Amici e matrimonio

### /level sociale amico

**Chiedi a un membro di diventare tuo amico (tra amici i pagamenti non hanno tassa).**

Chiede l'amicizia; l'altro deve accettare. Tra amici i pagamenti non hanno tassa.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/level sociale amico membro:@Sara`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | A chi lo chiedi (membro) |  |

**Quando dice di no, o avvisa:**

- Non puoi sfidare te stesso né un bot.
- Questa persona non accetta niente da te.

### /level sociale amici

**I tuoi amici, e togline uno.**

L'elenco, e il modo per toglierne uno.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level sociale amici`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `togli` | no | Un amico da togliere (membro) |  |

### /level sociale sposa

**Proponi il matrimonio (200 monete a testa alla cassa); va mantenuto.**

Una proposta: se l'altro accetta, 200 monete a testa vanno alla cassa del server. Va tenuto vivo.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/level sociale sposa membro:@Sara`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | A chi lo proponi (membro) |  |

**Quando dice di no, o avvisa:**

- Non puoi sfidare te stesso né un bot.
- Questa persona non accetta niente da te.

### /level sociale mantieni

**Mantieni vivo il tuo matrimonio (vale 14 giorni).**

Rinnova il matrimonio per altri 14 giorni.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level sociale mantieni`

### /level sociale divorzia

**Chiudi il tuo matrimonio.**

Lo chiude.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level sociale divorzia`

## Tranquillità e dati

### /level sociale blocca

**Blocca un utente: niente richieste, regali, pagamenti o sfide da lui.**

Una persona non può più mandarti richieste, regali, pagamenti o sfide.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/level sociale blocca membro:@Luca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Chi blocchi (membro) |  |

**Quando dice di no, o avvisa:**

- Non puoi sfidare te stesso né un bot.

### /level sociale sblocca

**Togli un utente dai bloccati (senza nome: l'elenco dei bloccati).**

La toglie dai bloccati. Senza nome mostra l'elenco.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level sociale sblocca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | no | Chi sblocchi (membro) |  |

### /level sociale azzera-dati

**Cancella i tuoi dati di gioco in questo server (monete, animali, pesci...).**

Cancella **i tuoi** dati di gioco di questo server: monete, animali, pesci. Non si torna indietro.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/level sociale azzera-dati conferma:AZZERA`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `conferma` | sì | Scrivi AZZERA per confermare (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Per confermare scrivi ….

<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

# Comandi: Livelli, monete e clan

164 comandi. Come si configura e si usa: [Livelli, monete e clan](Livelli-ed-economia.md). Come leggere le schede: [Come si leggono i comandi](Come-si-leggono-i-comandi.md).

| Comando | Cosa fa |
|---|---|
| [`/level calcola`](#level-calcola) | Quanti messaggi o minuti in vocale mancano per arrivare a un livello. |
| [`/level collezione compra`](#level-collezione-compra) | Compra un badge o uno sfondo con le tue coin. |
| [`/level collezione equipaggia`](#level-collezione-equipaggia) | Metti un badge o uno sfondo sul tuo profilo (senza oggetto lo togli). |
| [`/level collezione negozio`](#level-collezione-negozio) | Mostra badge e sfondi in vendita e quelli che hai. |
| [`/level leaderboard`](#level-leaderboard) | Mostra la classifica del server. |
| [`/level livelli-recenti`](#level-livelli-recenti) | Gli ultimi 25 level-up del server. |
| [`/level movimenti`](#level-movimenti) | Gli ultimi movimenti delle tue monete (si tengono 30 giorni). |
| [`/level premi`](#level-premi) | Mostra i ruoli-premio dei livelli e i moltiplicatori di XP attivi. |
| [`/level profilo`](#level-profilo) | Mostra il profilo di un membro; con «presentazione» cambi il tuo. |
| [`/level progressi`](#level-progressi) | Missioni, serie, traguardi e pass di 90 giorni, in un menu. |
| [`/level rank`](#level-rank) | Mostra la rank card: livello, XP, posizione e coin. |
| [`/level rep classifica`](#level-rep-classifica) | Classifica della reputazione del server. |
| [`/level rep dai`](#level-rep-dai) | Dai punti reputazione a un membro. |
| [`/level rep mostra`](#level-rep-mostra) | Reputazione e posizione di un membro (senza nome: la tua). |
| [`/level rep registro`](#level-rep-registro) | Chi ha dato o tolto reputazione (la tua; lo staff può vedere quella di altri). |
| [`/level rep togli`](#level-rep-togli) | Togli punti reputazione a un membro (solo chi ha il ruolo scelto dal server). |
| [`/level righe`](#level-righe) | Scegli quali righe mostrare nel tuo riepilogo e in che ordine. |
| [`/level sociale amici`](#level-sociale-amici) | I tuoi amici, e togline uno. |
| [`/level sociale amico`](#level-sociale-amico) | Chiedi a un membro di diventare tuo amico (tra amici i pagamenti non hanno tassa). |
| [`/level sociale azzera-dati`](#level-sociale-azzera-dati) | Cancella i tuoi dati di gioco in questo server (monete, animali, pesci...). |
| [`/level sociale blocca`](#level-sociale-blocca) | Blocca un utente: niente richieste, regali, pagamenti o sfide da lui. |
| [`/level sociale divorzia`](#level-sociale-divorzia) | Chiudi il tuo matrimonio. |
| [`/level sociale mantieni`](#level-sociale-mantieni) | Mantieni vivo il tuo matrimonio (vale 14 giorni). |
| [`/level sociale sblocca`](#level-sociale-sblocca) | Togli un utente dai bloccati (senza nome: l'elenco dei bloccati). |
| [`/level sociale sposa`](#level-sociale-sposa) | Proponi il matrimonio (200 monete a testa alla cassa); va mantenuto. |
| [`/monete attese`](#monete-attese) | Quando potrai di nuovo usare daily e work. |
| [`/monete balance`](#monete-balance) | Mostra i tuoi coin. |
| [`/monete cassa`](#monete-cassa) | Mostra il saldo della cassa del server. |
| [`/monete conto banca`](#monete-conto-banca) | La tua banca: vedi, deposita o preleva (i furti toccano solo i contanti). |
| [`/monete conto deposito`](#monete-conto-deposito) | Blocca monete della banca per 7 giorni e ricevi il 10% in più (ECO-005). |
| [`/monete conto dimettiti`](#monete-conto-dimettiti) | Lascia il lavoro e ricomincia da stagista. |
| [`/monete conto guadagni`](#monete-conto-guadagni) | Come si guadagnano monete in questo server. |
| [`/monete conto lavoro`](#monete-conto-lavoro) | Il tuo lavoro attuale e quanto manca alla promozione. |
| [`/monete conto lotteria`](#monete-conto-lotteria) | Compra biglietti della lotteria di oggi o guarda le ultime estrazioni. |
| [`/monete conto potenzia`](#monete-conto-potenzia) | Potenzia il lavoro o il premio periodico: più livelli, più monete. |
| [`/monete conto prestigio`](#monete-conto-prestigio) | Ricomincia da capo per un bonus permanente (+5% a lavoro e premio per livello). |
| [`/monete conto rimborso`](#monete-conto-rimborso) | Riscuoti una parte delle tue perdite nei giochi, se il server la rimborsa. |
| [`/monete conto voto`](#monete-conto-voto) | Riscatta il premio per aver votato il bot, o scegli il riscatto automatico. |
| [`/monete daily`](#monete-daily) | Riscuoti la ricompensa giornaliera. |
| [`/monete inventario`](#monete-inventario) | Gli oggetti che hai comprato. |
| [`/monete lascia`](#monete-lascia) | Lascia delle monete in questo canale: le prende chi arriva prima. |
| [`/monete mensile`](#monete-mensile) | Riscuoti il premio del mese. |
| [`/monete mercato accetta`](#monete-mercato-accetta) | Accetta l'offerta di un membro sul tuo annuncio (senza membro: vedi le offerte). |
| [`/monete mercato compra`](#monete-mercato-compra) | Compra un annuncio al prezzo indicato. |
| [`/monete mercato dona`](#monete-mercato-dona) | Dona monete o un oggetto al fondo premi del server. |
| [`/monete mercato elenco`](#monete-mercato-elenco) | Gli annunci del mercato (anche solo di un membro). |
| [`/monete mercato fondo`](#monete-mercato-fondo) | Gli oggetti donati al fondo premi del server. |
| [`/monete mercato offri`](#monete-mercato-offri) | Fai un'offerta più bassa: le monete restano in custodia finché non risponde. |
| [`/monete mercato ritira`](#monete-mercato-ritira) | Ritira un tuo annuncio (o una tua offerta): oggetto e monete tornano a chi spettano. |
| [`/monete mercato vendi`](#monete-mercato-vendi) | Metti un tuo oggetto in vendita agli altri membri. |
| [`/monete oggetto`](#monete-oggetto) | La scheda di un oggetto del negozio. |
| [`/monete pay`](#monete-pay) | Trasferisci coin a un altro utente. |
| [`/monete regala`](#monete-regala) | Regala un oggetto del tuo inventario a un altro membro. |
| [`/monete rischio avventura`](#monete-rischio-avventura) | Un'uscita a rischio più prudente: paga meno, riesce più spesso. |
| [`/monete rischio bersaglio`](#monete-rischio-bersaglio) | Un bersaglio compare dopo qualche secondo: clicca in tempo. |
| [`/monete rischio cerca`](#monete-rischio-cerca) | Cerca monete in un luogo a scelta. |
| [`/monete rischio coccole`](#monete-rischio-coccole) | Coccola il bot: ti lascia qualche moneta. |
| [`/monete rischio colpo`](#monete-rischio-colpo) | Un colpo rischioso: paga alta se va bene, multa se va male. |
| [`/monete rischio elemosina`](#monete-rischio-elemosina) | Chiedi l'elemosina: una piccola cifra, a volte niente. |
| [`/monete rischio furto`](#monete-rischio-furto) | Prova a rubare dei contanti a un membro (solo se il server lo permette). |
| [`/monete rischio gratta`](#monete-rischio-gratta) | Gratta e vinci: un biglietto da 20 monete, scegli una casella. |
| [`/monete rischio guadagna`](#monete-rischio-guadagna) | Usa un comando di guadagno creato dal server (senza nome: l'elenco). |
| [`/monete rischio meme`](#monete-rischio-meme) | Pubblica un meme: il tipo che scegli cambia rischio e premio. |
| [`/monete rischio scava`](#monete-rischio-scava) | Scava in cerca di monete (a volte un tesoro). |
| [`/monete rischio scrigno`](#monete-rischio-scrigno) | Apri uno scrigno a sorpresa per 100 monete. |
| [`/monete riscuoti`](#monete-riscuoti) | Riscuoti lo stipendio dei tuoi ruoli (e paga le tasse). |
| [`/monete settimanale`](#monete-settimanale) | Riscuoti il premio della settimana. |
| [`/monete shop buy`](#monete-shop-buy) | Acquista un oggetto dello shop. |
| [`/monete shop crea`](#monete-shop-crea) | Crea un oggetto da altri oggetti con una ricetta. |
| [`/monete shop list`](#monete-shop-list) | Mostra gli oggetti disponibili nello shop. |
| [`/monete shop ricette`](#monete-shop-ricette) | Le ricette del server: cosa si crea con cosa. |
| [`/monete usa`](#monete-usa) | Usa un oggetto del tuo inventario. |
| [`/monete vendi`](#monete-vendi) | Rivendi un oggetto per metà del suo prezzo. |
| [`/monete work`](#monete-work) | Lavora per guadagnare qualche coin. |
| [`/monete-clan boost gilda`](#monete-clan-boost-gilda) | Acquista un boost ×2 per 24h per TUTTI i membri, dalla tesoreria. |
| [`/monete-clan boost individuale`](#monete-clan-boost-individuale) | Acquista un boost personale ×2 per 24h sul tuo tick vocale di gilda. |
| [`/monete-clan classifica`](#monete-clan-classifica) | Classifica delle gilde per XP (mensile o totale). |
| [`/monete-clan compra-canale`](#monete-clan-compra-canale) | Sblocca un nuovo canale extra per la tua gilda. |
| [`/monete-clan crea`](#monete-clan-crea) | Crea una nuova gilda/clan. |
| [`/monete-clan espelli`](#monete-clan-espelli) | Espelli un membro dalla tua gilda. |
| [`/monete-clan info`](#monete-clan-info) | Mostra le informazioni di una gilda. |
| [`/monete-clan invita`](#monete-clan-invita) | Invita un membro nella tua gilda. |
| [`/monete-clan lascia`](#monete-clan-lascia) | Lascia la gilda di cui fai parte. |
| [`/monete-clan membri`](#monete-clan-membri) | Mostra i membri di una gilda. |
| [`/monete-clan promuovi`](#monete-clan-promuovi) | Cambia il ruolo di un membro della tua gilda. |
| [`/monete-clan sciogli`](#monete-clan-sciogli) | Sciogli la tua gilda. |
| [`/monete-clan tesoreria dona`](#monete-clan-tesoreria-dona) | Dona coin personali alla tesoreria della tua gilda. |
| [`/monete-clan tesoreria trasferisci`](#monete-clan-tesoreria-trasferisci) | Trasferisci coin dalla tesoreria a un'altra TUA gilda (anche su un altro server). |
| [`/admin-livelli annuncio`](#admin-livelli-annuncio) | Dove e quando annunciare i level-up. |
| [`/admin-livelli azzera auto`](#admin-livelli-azzera-auto) | Azzera chi esce o viene bannato; blocca XP e azzeramenti al proprietario. |
| [`/admin-livelli azzera importa`](#admin-livelli-azzera-importa) | Carica gli XP da un file JSON o CSV esportato da un altro bot. |
| [`/admin-livelli azzera ripristina`](#admin-livelli-azzera-ripristina) | Rimette gli XP di una copia di sicurezza (valida 30 giorni). |
| [`/admin-livelli azzera server`](#admin-livelli-azzera-server) | Azzera gli XP di tutto il server (prima fa una copia di sicurezza). |
| [`/admin-livelli card`](#admin-livelli-card) | Mostra o nascondi in questo server gli sfondi con immagine di card e profili. |
| [`/admin-livelli classifica-ruoli`](#admin-livelli-classifica-ruoli) | Un ruolo al primo della classifica XP, ai primi 3 o ai primi 10 (aggiornato ogni ora). |
| [`/admin-livelli diagnosi`](#admin-livelli-diagnosi) | Spiega perché un membro non prende XP in un canale. |
| [`/admin-livelli escludi`](#admin-livelli-escludi) | Un canale, una categoria o un ruolo non dà XP (rifallo per toglierlo). |
| [`/admin-livelli membro`](#admin-livelli-membro) | Modifica XP e livello di un membro. |
| [`/admin-livelli moltiplicatore`](#admin-livelli-moltiplicatore) | XP moltiplicati in un canale o per un ruolo (fattore 1 = toglie la regola). |
| [`/admin-livelli mostra`](#admin-livelli-mostra) | Mostra le impostazioni dei livelli di questo server. |
| [`/admin-livelli negozio`](#admin-livelli-negozio) | Chiedi conferma prima di ogni acquisto nel negozio (si può spegnere). |
| [`/admin-livelli premi aggiungi`](#admin-livelli-premi-aggiungi) | Assegna un ruolo a chi raggiunge un livello. |
| [`/admin-livelli premi elenco`](#admin-livelli-premi-elenco) | Mostra i ruoli-premio configurati su questo server. |
| [`/admin-livelli premi modo`](#admin-livelli-premi-modo) | Ruoli-premio: tienili tutti o tieni solo quello più alto. |
| [`/admin-livelli premi togli`](#admin-livelli-premi-togli) | Rimuove un ruolo-premio configurato. |
| [`/admin-livelli progressi`](#admin-livelli-progressi) | Accende o spegne missioni, serie, traguardi e pass, e fissa l'obiettivo del server. |
| [`/admin-livelli xp`](#admin-livelli-xp) | Quanti XP e coin si guadagnano, e come si sommano i moltiplicatori. |
| [`/admin-livelli-guadagno canali`](#admin-livelli-guadagno-canali) | Dà XP in tutti i canali tranne gli esclusi, oppure solo in quelli dell'elenco. |
| [`/admin-livelli-guadagno comandi`](#admin-livelli-guadagno-comandi) | Accende o spegne l'XP per l'uso dei comandi slash (di base spento). |
| [`/admin-livelli-guadagno contesti`](#admin-livelli-guadagno-contesti) | Se thread, post dei forum e chat dei canali vocali danno XP. |
| [`/admin-livelli-guadagno formula`](#admin-livelli-guadagno-formula) | Sceglie la curva dei livelli e ricalcola i livelli di tutti. |
| [`/admin-livelli-guadagno messaggi`](#admin-livelli-guadagno-messaggi) | XP per messaggio: fisso o a parola, più il bonus per messaggi lunghi o con immagini. |
| [`/admin-livelli-guadagno prefissi`](#admin-livelli-guadagno-prefissi) | Prefissi di altri bot: i messaggi che iniziano così non danno XP. |
| [`/admin-livelli-guadagno reazioni`](#admin-livelli-guadagno-reazioni) | XP per le reazioni messe e ricevute (di base spento). |
| [`/admin-livelli-guadagno vocale`](#admin-livelli-guadagno-vocale) | XP in vocale: persone minime nel canale e controllo anti-farm. |
| [`/admin-livelli-rep azzera`](#admin-livelli-rep-azzera) | Azzera la reputazione di tutto il server (serve la parola di conferma). |
| [`/admin-livelli-rep cancella`](#admin-livelli-rep-cancella) | Porta a zero la reputazione di un membro. |
| [`/admin-livelli-rep imposta`](#admin-livelli-rep-imposta) | Fissa i punti reputazione di un membro. |
| [`/admin-livelli-rep impostazioni`](#admin-livelli-rep-impostazioni) | Accendi la reputazione e scegli nome, pausa, limiti, ruoli e «grazie». |
| [`/admin-livelli-rep premio`](#admin-livelli-rep-premio) | Ruoli dati a una soglia di reputazione (senza soglia: l'elenco). |
| [`/admin-economia annunci clan-off`](#admin-economia-annunci-clan-off) | Disattiva l'annuncio automatico della top 3 gilde. |
| [`/admin-economia annunci clan-set`](#admin-economia-annunci-clan-set) | Imposta il canale dove annunciare la top 3 gilde del mese. |
| [`/admin-economia annunci vincitori-off`](#admin-economia-annunci-vincitori-off) | Disattiva l'annuncio dei vincitori del mese. |
| [`/admin-economia annunci vincitori-set`](#admin-economia-annunci-vincitori-set) | Imposta il canale dove annunciare i vincitori del mese. |
| [`/admin-economia assegna-lobby`](#admin-economia-assegna-lobby) | Premio partecipazione: assegna coin a chi è in vocale ORA, dalla cassa del server. |
| [`/admin-economia assegna-winner`](#admin-economia-assegna-winner) | Premio vincitore: assegna coin a un membro, dalla cassa del server. |
| [`/admin-economia azzera`](#admin-economia-azzera) | Azzera i saldi di tutto il server (scrivi il nome del server). |
| [`/admin-economia azzera-inventari`](#admin-economia-azzera-inventari) | Svuota gli inventari di tutto il server (scrivi il nome del server). |
| [`/admin-economia cassa-premium`](#admin-economia-cassa-premium) | Sblocca un mese di bot premium spendendo dalla cassa. |
| [`/admin-economia drop`](#admin-economia-drop) | Drop casuali: probabilità, importi, pausa e canale. |
| [`/admin-economia forziere`](#admin-economia-forziere) | Fai comparire dei forzieri di monete in un canale. |
| [`/admin-economia limiti`](#admin-economia-limiti) | Saldo di partenza, tetto al saldo, puntate dei giochi e saldo di chi esce. |
| [`/admin-economia monete`](#admin-economia-monete) | Modifica il saldo di un membro. |
| [`/admin-economia premi`](#admin-economia-premi) | Premio giornaliero, serie di giorni, settimanale, mensile e lavoro. |
| [`/admin-economia regalabile`](#admin-economia-regalabile) | Decidi se un oggetto del negozio si può regalare. |
| [`/admin-economia ruolo`](#admin-economia-ruolo) | Aggiungi o togli monete a tutti i membri di un ruolo. |
| [`/admin-economia shop-add`](#admin-economia-shop-add) | Aggiunge un oggetto allo shop. |
| [`/admin-economia shop-edit`](#admin-economia-shop-edit) | Cambia un oggetto dello shop (prezzo, scorte, ruolo richiesto...). |
| [`/admin-economia shop-remove`](#admin-economia-shop-remove) | Rimuove un oggetto dallo shop. |
| [`/admin-economia statistiche`](#admin-economia-statistiche) | Monete in giro nel server e come sono distribuite. |
| [`/admin-economia stato`](#admin-economia-stato) | Tutte le regole dell'economia in un colpo. |
| [`/admin-economia-negozio evento avvia`](#admin-economia-negozio-evento-avvia) | Avvia l'evento: chi scrive nel canale riceve monete. |
| [`/admin-economia-negozio evento bonus`](#admin-economia-negozio-evento-bonus) | Lascia in chat un bonus a tempo: il primo che lo prende guadagna di più per un po'. |
| [`/admin-economia-negozio evento casuali`](#admin-economia-negozio-evento-casuali) | Accendi o spegni gli eventi casuali del server in un canale. |
| [`/admin-economia-negozio evento chiudi`](#admin-economia-negozio-evento-chiudi) | Chiudi l'evento di monete in corso. |
| [`/admin-economia-negozio evento codice`](#admin-economia-negozio-evento-codice) | Lancia un codice in chat: chi lo scrive per primo vince le monete. |
| [`/admin-economia-negozio evento riffa`](#admin-economia-negozio-evento-riffa) | Una riffa pagata dalla cassa del server: chi clicca può vincere il premio. |
| [`/admin-economia-negozio evento server`](#admin-economia-negozio-evento-server) | Bonus a tempo per tutto il server, subito (lavoro e premio). |
| [`/admin-economia-negozio fondo dai`](#admin-economia-negozio-fondo-dai) | Dai a un membro un oggetto donato al fondo premi. |
| [`/admin-economia-negozio guadagno crea`](#admin-economia-negozio-guadagno-crea) | Crea un comando di guadagno: chi lo usa riceve monete, con una pausa. |
| [`/admin-economia-negozio guadagno elimina`](#admin-economia-negozio-guadagno-elimina) | Elimina un comando di guadagno del server. |
| [`/admin-economia-negozio offerta chiudi`](#admin-economia-negozio-offerta-chiudi) | Chiude subito l'offerta lampo di un oggetto. |
| [`/admin-economia-negozio offerta lampo`](#admin-economia-negozio-offerta-lampo) | Lancia un'offerta lampo a tempo con il bottone per comprare. |
| [`/admin-economia-negozio oggetto-azione`](#admin-economia-negozio-oggetto-azione) | Cosa fa un oggetto del negozio quando lo si usa: monete, un ruolo o una creatura. |
| [`/admin-economia-negozio ricetta crea`](#admin-economia-negozio-ricetta-crea) | Crea una ricetta: certi oggetti diventano un altro oggetto. |
| [`/admin-economia-negozio ricetta elimina`](#admin-economia-negozio-ricetta-elimina) | Elimina una ricetta. |
| [`/admin-economia-negozio rotazione oggetto`](#admin-economia-negozio-rotazione-oggetto) | Mette un oggetto tra quelli che ruotano (o lo toglie). |
| [`/admin-economia-negozio rotazione quanti`](#admin-economia-negozio-rotazione-quanti) | Quanti oggetti a rotazione sono in vetrina ogni giorno (0 = spenta). |
| [`/admin-economia-negozio stipendi auto`](#admin-economia-negozio-stipendi-auto) | Paga gli stipendi da solo a un'ora (UTC) e scegli le monete per messaggio. |
| [`/admin-economia-negozio stipendi elenco`](#admin-economia-negozio-stipendi-elenco) | Gli stipendi e le tasse per ruolo, e le regole dei messaggi. |
| [`/admin-economia-negozio stipendi imposta`](#admin-economia-negozio-stipendi-imposta) | Stipendio (positivo) o tassa (negativo) per un ruolo. |
| [`/admin-economia-negozio stipendi lotteria`](#admin-economia-negozio-stipendi-lotteria) | Prezzo della lotteria e quota di perdite rimborsata. |
| [`/admin-economia-negozio stipendi toglie`](#admin-economia-negozio-stipendi-toglie) | Toglie lo stipendio o la tassa di un ruolo. |
| [`/admin-economia-negozio voto`](#admin-economia-negozio-voto) | Il premio che il server dà a chi vota il bot (senza valori: lo stato). |

## level

### /level calcola

Quanti messaggi o minuti in vocale mancano per arrivare a un livello.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level calcola livello:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `livello` | sì | Il livello che vuoi raggiungere (numero intero) | da 1 a 1000 |
| `member` | no | Di chi fare il calcolo (facoltativo) (membro) |  |

**Quando dice di no, o avvisa:**

- Il livello massimo di questo server è ….

### /level collezione compra

Compra un badge o uno sfondo con le tue coin.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level collezione compra oggetto_scelto:⭐ Stella (150 coin)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `oggetto_scelto` | sì | Cosa comprare (testo) | scegli tra: ⭐ Stella (150 coin), 🔥 Fiamma (200 coin), 🐱 Gatto (250 coin), 🌙 Luna (300 coin), 💜 Cuore viola (600 coin), ⚔️ Spade incrociate (800 coin), 👑 Corona (5000 coin), 🐉 Drago (8000 coin), 🎨 Tramonto (200 coin), 🎨 Oceano (200 coin), 🎨 Foresta (300 coin), 🎨 Notte profonda (700 coin), 🎨 Aurora (900 coin), 🎨 Oro (4000 coin) |

### /level collezione equipaggia

Metti un badge o uno sfondo sul tuo profilo (senza oggetto lo togli).

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level collezione equipaggia tipo:Badge`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tipo` | sì | Badge o sfondo (testo) | scegli tra: Badge, Sfondo |
| `oggetto_scelto` | no | Cosa mettere (vuoto = toglilo) (testo) | scegli tra: ⭐ Stella (150 coin), 🔥 Fiamma (200 coin), 🐱 Gatto (250 coin), 🌙 Luna (300 coin), 💜 Cuore viola (600 coin), ⚔️ Spade incrociate (800 coin), 👑 Corona (5000 coin), 🐉 Drago (8000 coin), 🎨 Tramonto (200 coin), 🎨 Oceano (200 coin), 🎨 Foresta (300 coin), 🎨 Notte profonda (700 coin), 🎨 Aurora (900 coin), 🎨 Oro (4000 coin), ✨ Scintilla (premio), ☄️ Cometa (premio), 🎨 Alba (premio), 🦅 Aquila (premio), 🎨 Cosmo (premio), 🏵️ Sigillo del pass (premio), 🎨 Zenit (premio), 🏆 Trofeo del pass (premio) |

### /level collezione negozio

Mostra badge e sfondi in vendita e quelli che hai.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level collezione negozio`

### /level leaderboard

Mostra la classifica del server.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level leaderboard metric:XP period:Questa settimana`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `metric` | sì | XP, XP da messaggi o vocale, coin, minuti in vocale o reazioni (questi: di sempre) (testo) | scegli tra: XP, Coin, XP da messaggi, XP da vocale, Minuti in vocale, Reazioni messe, Reazioni ricevute |
| `period` | sì | Questa settimana, questo mese o di sempre (testo) | scegli tra: Questa settimana, Questo mese, Di sempre |
| `posizioni` | no | Quante posizioni mostrare, da 10 a 100 (a pagine) (numero intero) | da 10 a 100 |
| `solo_presenti` | no | Sì = niente chi ha lasciato il server (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nessun dato ancora disponibile per questa classifica.

### /level livelli-recenti

Gli ultimi 25 level-up del server.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level livelli-recenti`

**Quando dice di no, o avvisa:**

- Nessun level-up registrato finora su questo server.

### /level movimenti

Gli ultimi movimenti delle tue monete (si tengono 30 giorni).

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level movimenti`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pagina` | no | Quale pagina (15 movimenti per pagina) (numero intero) | da 1 a 100 |

**Quando dice di no, o avvisa:**

- Nessun movimento negli ultimi 30 giorni.

### /level premi

Mostra i ruoli-premio dei livelli e i moltiplicatori di XP attivi.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level premi`

**Quando dice di no, o avvisa:**

- Questo server non ha ruoli-premio né moltiplicatori di XP.

### /level profilo

Mostra il profilo di un membro; con «presentazione» cambi il tuo.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level profilo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | no | Il membro di cui vedere il profilo (facoltativo) (membro) |  |
| `presentazione` | no | La tua presentazione, al massimo 140 caratteri (testo) | da 1 a 140 caratteri |
| `cancella_presentazione` | no | Togli la tua presentazione (sì o no) |  |

**Quando dice di no, o avvisa:**

- La presentazione si cambia solo sul proprio profilo.
- Questa presentazione contiene parole che il server non permette.

### /level progressi

Missioni, serie, traguardi e pass di 90 giorni, in un menu.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level progressi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `carta` | no | Sì = il tuo profilo globale come immagine, uguale in tutti i server (sì o no) |  |

### /level rank

Mostra la rank card: livello, XP, posizione e coin.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level rank`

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

### /level rep classifica

Classifica della reputazione del server.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level rep classifica`

**Quando dice di no, o avvisa:**

- Non c'è ancora niente da mostrare.

### /level rep dai

Dai punti reputazione a un membro.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/level rep dai membro:@utente`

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

### /level rep mostra

Reputazione e posizione di un membro (senza nome: la tua).

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level rep mostra`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | no | Di chi (membro) |  |

### /level rep registro

Chi ha dato o tolto reputazione (la tua; lo staff può vedere quella di altri).

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level rep registro`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | no | Di chi (solo lo staff) (membro) |  |

**Quando dice di no, o avvisa:**

- Il registro degli altri lo vede solo lo staff.
- Non c'è ancora niente da mostrare.

### /level rep togli

Togli punti reputazione a un membro (solo chi ha il ruolo scelto dal server).

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/level rep togli membro:@utente`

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

### /level righe

Scegli quali righe mostrare nel tuo riepilogo e in che ordine.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level righe`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `scelta` | no | Righe, con la virgola: monete,banca,animali,partner,prestigio,amici (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Scrivi righe note separate da virgola, senza ripeterle: ….

### /level sociale amici

I tuoi amici, e togline uno.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level sociale amici`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `togli` | no | Un amico da togliere (membro) |  |

### /level sociale amico

Chiedi a un membro di diventare tuo amico (tra amici i pagamenti non hanno tassa).

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level sociale amico membro:@utente`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | A chi lo chiedi (membro) |  |

**Quando dice di no, o avvisa:**

- Non puoi sfidare te stesso né un bot.
- Questa persona non accetta niente da te.

### /level sociale azzera-dati

Cancella i tuoi dati di gioco in questo server (monete, animali, pesci...).

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level sociale azzera-dati conferma:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `conferma` | sì | Scrivi AZZERA per confermare (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Per confermare scrivi ….

### /level sociale blocca

Blocca un utente: niente richieste, regali, pagamenti o sfide da lui.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level sociale blocca membro:@utente`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Chi blocchi (membro) |  |

**Quando dice di no, o avvisa:**

- Non puoi sfidare te stesso né un bot.

### /level sociale divorzia

Chiudi il tuo matrimonio.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level sociale divorzia`

### /level sociale mantieni

Mantieni vivo il tuo matrimonio (vale 14 giorni).

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level sociale mantieni`

### /level sociale sblocca

Togli un utente dai bloccati (senza nome: l'elenco dei bloccati).

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level sociale sblocca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | no | Chi sblocchi (membro) |  |

### /level sociale sposa

Proponi il matrimonio (200 monete a testa alla cassa); va mantenuto.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/level sociale sposa membro:@utente`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | A chi lo proponi (membro) |  |

**Quando dice di no, o avvisa:**

- Non puoi sfidare te stesso né un bot.
- Questa persona non accetta niente da te.

## monete

### /monete attese

Quando potrai di nuovo usare daily e work.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete attese`

### /monete balance

Mostra i tuoi coin.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete balance`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | no | Il membro di cui vedere il saldo (facoltativo) (membro) |  |
| `immagine` | no | Sì: il saldo come immagine (il portafoglio) (sì o no) |  |

### /monete cassa

Mostra il saldo della cassa del server.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete cassa`

### /monete conto banca

La tua banca: vedi, deposita o preleva (i furti toccano solo i contanti).

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete conto banca azione:Vedi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: Vedi, Deposita, Preleva |
| `importo` | no | Quante monete (non serve per «Vedi») (numero intero) | da 1 a 1000000000 |

**Quando dice di no, o avvisa:**

- Scrivi quante monete.
- Non hai abbastanza (o il tetto del saldo lo impedisce).

### /monete conto deposito

Blocca monete della banca per 7 giorni e ricevi il 10% in più (ECO-005).

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete conto deposito`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `importo` | no | Quante monete della banca bloccare (senza numero: ritira o vedi il deposito) (numero intero) | da 1 a 1000000000 |

### /monete conto dimettiti

Lascia il lavoro e ricomincia da stagista.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete conto dimettiti`

### /monete conto guadagni

Come si guadagnano monete in questo server.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete conto guadagni`

### /monete conto lavoro

Il tuo lavoro attuale e quanto manca alla promozione.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete conto lavoro`

### /monete conto lotteria

Compra biglietti della lotteria di oggi o guarda le ultime estrazioni.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete conto lotteria`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `quanti` | no | Quanti biglietti comprare (1-10); senza numero vedi lo stato (numero intero) | da 1 a 10 |

**Quando dice di no, o avvisa:**

- La lotteria non è attiva in questo server.
- Non puoi: servono le monete e al massimo … biglietti al giorno (… … l'uno).

### /monete conto potenzia

Potenzia il lavoro o il premio periodico: più livelli, più monete.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete conto potenzia`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tipo` | no | Cosa potenziare (senza scelta vedi i livelli) (testo) | scegli tra: Lavoro, Premio periodico |

### /monete conto prestigio

Ricomincia da capo per un bonus permanente (+5% a lavoro e premio per livello).

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete conto prestigio`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `conferma` | no | Scrivi AZZERA per confermare; senza conferma vedi cosa serve (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Prestigio … (+…%). Per salire servono … … tra contanti e banca: azzera monete, banca, potenziamenti e turni di lavoro. Conferma con `conferma:…`.

### /monete conto rimborso

Riscuoti una parte delle tue perdite nei giochi, se il server la rimborsa.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete conto rimborso`

**Quando dice di no, o avvisa:**

- Il rimborso delle perdite non è attivo in questo server.
- Non c'è niente da rimborsare: conta la perdita netta dall'ultimo rimborso.

### /monete conto voto

Riscatta il premio per aver votato il bot, o scegli il riscatto automatico.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete conto voto`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `automatico` | no | Sì = il premio arriva da solo in questo server a ogni voto; No = lo spegni (sì o no) |  |

**Quando dice di no, o avvisa:**

- Il voto al bot non è attivo.
- Questo server non dà un premio per il voto. Voti in attesa di un server che lo dia: ….
- Non c'è nessun voto da riscattare. Vota il bot su … e riprova (hai 7 giorni per riscattare).

### /monete daily

Riscuoti la ricompensa giornaliera.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete daily`

**Quando dice di no, o avvisa:**

- Hai già riscosso la ricompensa di oggi. Riprova tra ….

### /monete inventario

Gli oggetti che hai comprato.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete inventario`

**Quando dice di no, o avvisa:**

- Il tuo inventario è vuoto. Compra qualcosa con `/monete shop buy`.

### /monete lascia

Lascia delle monete in questo canale: le prende chi arriva prima.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete lascia importo:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `importo` | sì | Quante monete lasciare (numero intero) | da 1 a 1000000 |

**Quando dice di no, o avvisa:**

- Non posso scrivere in questo canale.
- Non hai abbastanza … per questo trasferimento.

### /monete mensile

Riscuoti il premio del mese.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete mensile`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Questo premio non è attivo in questo server.
- Hai già riscosso questo premio. Riprova tra ….

### /monete mercato accetta

Accetta l'offerta di un membro sul tuo annuncio (senza membro: vedi le offerte).

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete mercato accetta annuncio:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `annuncio` | sì | Numero del tuo annuncio (numero intero) | da 1 a 9000000000000000 |
| `offerente` | no | Chi ha fatto l'offerta (membro) |  |

**Quando dice di no, o avvisa:**

- Nessuna offerta.

### /monete mercato compra

Compra un annuncio al prezzo indicato.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete mercato compra annuncio:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `annuncio` | sì | Numero dell'annuncio (numero intero) | da 1 a 9000000000000000 |

### /monete mercato dona

Dona monete o un oggetto al fondo premi del server.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete mercato dona`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `monete` | no | Monete da donare alla cassa (numero intero) | da 1 a 10000000 |
| `oggetto` | no | ID di un oggetto da donare al fondo (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Scegli una cosa sola: monete oppure oggetto.

### /monete mercato elenco

Gli annunci del mercato (anche solo di un membro).

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete mercato elenco`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pagina` | no | Pagina (numero intero) | da 1 a 100 |
| `venditore` | no | Solo gli annunci di questo membro (membro) |  |

**Quando dice di no, o avvisa:**

- Non c'è niente qui.

### /monete mercato fondo

Gli oggetti donati al fondo premi del server.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete mercato fondo`

### /monete mercato offri

Fai un'offerta più bassa: le monete restano in custodia finché non risponde.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete mercato offri annuncio:10 importo:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `annuncio` | sì | Numero dell'annuncio (numero intero) | da 1 a 9000000000000000 |
| `importo` | sì | Monete offerte (meno del prezzo) (numero intero) | da 1 a 100000000 |

### /monete mercato ritira

Ritira un tuo annuncio (o una tua offerta): oggetto e monete tornano a chi spettano.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete mercato ritira annuncio:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `annuncio` | sì | Numero dell'annuncio (numero intero) | da 1 a 9000000000000000 |
| `offerta` | no | Sì = ritiri la tua offerta, no = il tuo annuncio (sì o no) |  |

### /monete mercato vendi

Metti un tuo oggetto in vendita agli altri membri.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete mercato vendi oggetto:10 prezzo:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `oggetto` | sì | ID dell'oggetto (vedi /monete inventario) (numero intero) | da 1 a 2147483647 |
| `prezzo` | sì | Prezzo in monete (numero intero) | da 1 a 100000000 |
| `quantita` | no | Quanti pezzi (numero intero) | da 1 a 100 |
| `giorni` | no | Durata (1-7) (numero intero) | da 1 a 7 |

### /monete oggetto

La scheda di un oggetto del negozio.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete oggetto item_id:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `item_id` | sì | ID dell'oggetto (vedi /monete shop list) (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Questo oggetto non esiste.

### /monete pay

Trasferisci coin a un altro utente.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete pay member:@utente amount:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Chi riceve i coin (membro) |  |
| `amount` | sì | Quanti coin trasferire (numero intero) | almeno 1 |

**Quando dice di no, o avvisa:**

- Non puoi pagare te stesso.
- Non puoi pagare un bot.
- Questa persona non accetta niente da te.
- In questo server si possono trasferire al massimo **…** … alla volta.
- In questo server si trasferiscono almeno **…** … alla volta.
- Non hai abbastanza … per questo trasferimento.
- Il saldo di chi riceve supererebbe il tetto del server: trasferisci meno ….

### /monete regala

Regala un oggetto del tuo inventario a un altro membro.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete regala membro:@utente item_id:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Chi lo riceve (membro) |  |
| `item_id` | sì | ID dell'oggetto (vedi /monete inventario) (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Non puoi pagare te stesso.
- Non puoi pagare un bot.
- Questa persona non accetta niente da te.
- Questo oggetto non si può regalare.
- Non hai questo oggetto.

### /monete rischio avventura

Un'uscita a rischio più prudente: paga meno, riesce più spesso.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete rischio avventura`

### /monete rischio bersaglio

Un bersaglio compare dopo qualche secondo: clicca in tempo.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete rischio bersaglio`

**Quando dice di no, o avvisa:**

- Non ancora: riprova tra ….

### /monete rischio cerca

Cerca monete in un luogo a scelta.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete rischio cerca luogo:Strada`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `luogo` | sì | Dove cercare (testo) | scegli tra: Strada, Cestino, Divano |

### /monete rischio coccole

Coccola il bot: ti lascia qualche moneta.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete rischio coccole`

**Quando dice di no, o avvisa:**

- Non ancora: riprova tra ….

### /monete rischio colpo

Un colpo rischioso: paga alta se va bene, multa se va male.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete rischio colpo`

### /monete rischio elemosina

Chiedi l'elemosina: una piccola cifra, a volte niente.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete rischio elemosina`

### /monete rischio furto

Prova a rubare dei contanti a un membro (solo se il server lo permette).

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete rischio furto membro:@utente`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | A chi (membro) |  |

**Quando dice di no, o avvisa:**

- Il furto non è attivo in questo server.
- Non puoi derubare te stesso né un bot.

### /monete rischio gratta

Gratta e vinci: un biglietto da 20 monete, scegli una casella.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete rischio gratta`

### /monete rischio guadagna

Usa un comando di guadagno creato dal server (senza nome: l'elenco).

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete rischio guadagna`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | no | Nome del comando (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Questo server non ha comandi di guadagno.
- Non esiste un comando con questo nome.
- Devi aspettare ancora circa … minuti.

### /monete rischio meme

Pubblica un meme: il tipo che scegli cambia rischio e premio.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete rischio meme tipo:Classico`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tipo` | sì | Che meme pubblichi (testo) | scegli tra: Classico, Azzardato, Di nicchia |

**Quando dice di no, o avvisa:**

- Non ancora: riprova tra ….

### /monete rischio scava

Scava in cerca di monete (a volte un tesoro).

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete rischio scava`

**Quando dice di no, o avvisa:**

- Non ancora: riprova tra ….

### /monete rischio scrigno

Apri uno scrigno a sorpresa per 100 monete.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete rischio scrigno`

**Quando dice di no, o avvisa:**

- Servono … monete e un po' di pazienza tra uno scrigno e l'altro.

### /monete riscuoti

Riscuoti lo stipendio dei tuoi ruoli (e paga le tasse).

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete riscuoti`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessuno dei tuoi ruoli ha uno stipendio.
- Hai già riscosso: riprova tra ….

### /monete settimanale

Riscuoti il premio della settimana.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete settimanale`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Questo premio non è attivo in questo server.
- Hai già riscosso questo premio. Riprova tra ….

### /monete shop buy

Acquista un oggetto dello shop.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete shop buy item_id:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `item_id` | sì | ID dell'oggetto (vedi /monete shop list) (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Nessun oggetto trovato con questo ID.
- Per comprarlo serve il ruolo <@&…>.
- Questo oggetto oggi non è in vetrina: ruota ogni giorno. Riprova domani o aspetta un'offerta.
- Il prezzo è cambiato mentre confermavi (era **…** …): nessun acquisto. Rilancia il comando per vedere il prezzo nuovo.
- Hai già acquistato questo oggetto.
- Questo oggetto è esaurito.
- Non hai abbastanza … — servono **…**.
- Questo oggetto non è più acquistabile: il suo ruolo non esiste più.
- Questo oggetto non è più acquistabile: …
- Non sono riuscito a darti il ruolo: l'acquisto è annullato e i **…** … ti sono stati restituiti.

### /monete shop crea

Crea un oggetto da altri oggetti con una ricetta.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete shop crea ricetta:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ricetta` | sì | Nome della ricetta (vedi /monete shop ricette) (testo) | da 1 a 40 caratteri |

### /monete shop list

Mostra gli oggetti disponibili nello shop.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete shop list`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `categoria` | no | Mostra solo questa categoria (facoltativo) (testo) | da 1 a 30 caratteri |

**Quando dice di no, o avvisa:**

- Lo shop di questo server è vuoto.
- Nessun oggetto in questa categoria.

### /monete shop ricette

Le ricette del server: cosa si crea con cosa.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete shop ricette`

**Quando dice di no, o avvisa:**

- Questo server non ha ricette.

### /monete usa

Usa un oggetto del tuo inventario.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete usa item_id:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `item_id` | sì | ID dell'oggetto (vedi /monete inventario) (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Non hai questo oggetto.
- Non sono riuscito a cambiare il ruolo: l'oggetto ti è stato restituito.
- Hai già … creature: non puoi evocarne un'altra. L'oggetto resta nel tuo inventario.

### /monete vendi

Rivendi un oggetto per metà del suo prezzo.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete vendi item_id:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `item_id` | sì | ID dell'oggetto (vedi /monete inventario) (numero intero) | da 1 a 2147483647 |

### /monete work

Lavora per guadagnare qualche coin.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete work`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `automatico` | no | Premium: sì = lavori da solo ogni 4 ore, no = smetti (senza: lavori ora) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Sei stanco, riposati un po'. Riprova tra ….

## monete-clan

### /monete-clan boost gilda

Acquista un boost ×2 per 24h per TUTTI i membri, dalla tesoreria.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/monete-clan boost gilda tipo:Exp: ×2 ai punti esperienza (60000 coin)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tipo` | sì | Cosa raddoppia: exp, coin o entrambi (super) (testo) | scegli tra: Exp: ×2 ai punti esperienza (60000 coin), Coin: ×2 alle coin (60000 coin), Super: exp e coin insieme (100000 coin) |

**Quando dice di no, o avvisa:**

- Non fai parte di nessuna gilda in questo server.
- Solo il Capo Clan, il Co-Owner o un Admin Clan possono acquistare il boost di gilda.
- Questa gilda non esiste più.
- La tesoreria della gilda non basta — servono **…** coin (ne avete **…**).

### /monete-clan boost individuale

Acquista un boost personale ×2 per 24h sul tuo tick vocale di gilda.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete-clan boost individuale tipo:Exp: ×2 ai punti esperienza (6000 coin)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tipo` | sì | Cosa raddoppia: exp, coin o entrambi (super) (testo) | scegli tra: Exp: ×2 ai punti esperienza (6000 coin), Coin: ×2 alle coin (6000 coin), Super: exp e coin insieme (10000 coin) |

**Quando dice di no, o avvisa:**

- Non fai parte di nessuna gilda in questo server.
- Non fai più parte di questa gilda.
- Non hai abbastanza coin personali — servono **…**.

### /monete-clan classifica

Classifica delle gilde per XP (mensile o totale).

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete-clan classifica`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `period` | no | Questo mese o di sempre (testo) | scegli tra: Questo mese, Di sempre |

**Quando dice di no, o avvisa:**

- Nessuna gilda ha guadagnato XP questo mese in questo server.
- Nessuna gilda in questo server ancora.

### /monete-clan compra-canale

Sblocca un nuovo canale extra per la tua gilda.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/monete-clan compra-canale tipo:testuale`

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

### /monete-clan crea

Crea una nuova gilda/clan.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete-clan crea tag:testo name:testo`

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

### /monete-clan espelli

Espelli un membro dalla tua gilda.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/monete-clan espelli membro:@utente`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Il membro da espellere dalla tua gilda (membro) |  |

**Quando dice di no, o avvisa:**

- Non fai parte di nessuna gilda in questo server.
- Solo il Capo Clan, il Co-Owner o un Admin Clan possono espellere membri.
- … non fa parte della tua gilda.
- Il Capo Clan non può essere espulso — usa `/monete-clan sciogli` per sciogliere la gilda.
- Un Admin Clan non può espellere un altro Admin Clan né il Co-Owner — serve il Capo Clan.

### /monete-clan info

Mostra le informazioni di una gilda.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete-clan info`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tag` | no | Tag della gilda (facoltativo: la tua, se non specificato) (testo) | da 1 a 5 caratteri |

**Quando dice di no, o avvisa:**

- Nessuna gilda trovata.
- Non fai parte di nessuna gilda in questo server.
- Super (exp e coin) ×… fino a <t:…:R>

### /monete-clan invita

Invita un membro nella tua gilda.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/monete-clan invita membro:@utente`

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

Lascia la gilda di cui fai parte.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete-clan lascia`

**Quando dice di no, o avvisa:**

- Non fai parte di nessuna gilda in questo server.
- Il Capo Clan non può lasciare la gilda — usa `/monete-clan sciogli` per scioglierla.

### /monete-clan membri

Mostra i membri di una gilda.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete-clan membri`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tag` | no | Tag della gilda (facoltativo: la tua, se non specificato) (testo) | da 1 a 5 caratteri |

**Quando dice di no, o avvisa:**

- Nessuna gilda trovata.
- Non fai parte di nessuna gilda in questo server.

### /monete-clan promuovi

Cambia il ruolo di un membro della tua gilda.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/monete-clan promuovi membro:@utente ruolo:co_owner`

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

Sciogli la tua gilda.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/monete-clan sciogli`

**Quando dice di no, o avvisa:**

- Non fai parte di nessuna gilda in questo server.
- Solo il Capo Clan può sciogliere la gilda.

### /monete-clan tesoreria dona

Dona coin personali alla tesoreria della tua gilda.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete-clan tesoreria dona importo:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `importo` | sì | Quante coin donare (dal tuo saldo personale) (numero intero) | da 1 a 1000000000 |

**Quando dice di no, o avvisa:**

- Non fai parte di nessuna gilda in questo server.
- Non hai abbastanza coin personali — servono **…**.

### /monete-clan tesoreria trasferisci

Trasferisci coin dalla tesoreria a un'altra TUA gilda (anche su un altro server).

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nel server
- **Si scrive:** `/monete-clan tesoreria trasferisci tag_destinazione:testo importo:10`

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

## admin-livelli

### /admin-livelli annuncio

Dove e quando annunciare i level-up.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli annuncio`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `modo` | no | Dove annunciare: spento, canale in cui scrive, messaggio privato o canale scelto (testo) | scegli tra: Spento, Nel canale in cui scrive, Messaggio privato, In un canale scelto |
| `canale` | no | Il canale (solo con 'canale scelto') (canale) | tipo: testo, annunci |
| `livello_minimo` | no | Non annunciare sotto questo livello (numero intero) | da 0 a 1000 |
| `ogni` | no | Annuncia solo ogni N livelli (5 = ai livelli 5, 10, 15...) (numero intero) | da 1 a 100 |
| `solo_premi` | no | Annuncia solo i livelli che danno un ruolo-premio (sì o no) |  |
| `testo` | no | Il tuo testo: {utente} {livello} {xp} {server} {ruolo_premio} {premio:testo se c'è un ruolo} (testo) | da 1 a 1800 caratteri |
| `testo_base` | no | Sì = torna al testo di iYokai (sì o no) |  |
| `embed` | no | Nome di un embed salvato per l'annuncio (con gli stessi segnaposto); «-» lo toglie (testo) | da 1 a 32 caratteri |
| `immagine` | no | Sì = allega una piccola card con avatar e livello (sì o no) |  |
| `prova` | no | Sì = manda subito un annuncio di prova (una prova ogni 5 minuti) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non c'è un embed salvato con questo nome (si crea con `/admin-messaggi embed`).
- Scegli almeno un valore da cambiare.
- Aspetta ancora … secondi prima di una nuova prova.
- L'annuncio è spento o senza canale: scegli prima dove annunciare.
- Non posso scrivere in …: mi servono «Vedere il canale» e «Inviare messaggi».

### /admin-livelli azzera auto

Azzera chi esce o viene bannato; blocca XP e azzeramenti al proprietario.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli azzera auto`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azzera_su` | no | Quando azzerare gli XP di una persona (testo) | scegli tra: Nessuno, Chi esce o viene espulso, Chi viene bannato, Uscita e ban |
| `copia` | no | Tieni 30 giorni una copia degli XP azzerati (di base no) (sì o no) |  |
| `blocca_xp` | no | Gli XP a mano (/admin-livelli membro) solo al proprietario del server (sì o no) |  |
| `blocca_azzeramento` | no | Azzerare e ripristinare solo il proprietario del server (sì o no) |  |

**Quando dice di no, o avvisa:**

- Scegli almeno un valore da cambiare.
- Questo lo può fare solo il proprietario del server.

### /admin-livelli azzera importa

Carica gli XP da un file JSON o CSV esportato da un altro bot.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli azzera importa file:(file)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `file` | sì | File .json o .csv con id e xp di ogni persona (al massimo 50000 righe, 2 MB) (file) |  |

**Quando dice di no, o avvisa:**

- Serve il permesso «Gestisci server».
- Import non fatto: …
- File troppo grande.
- File non scaricabile.

### /admin-livelli azzera ripristina

Rimette gli XP di una copia di sicurezza (valida 30 giorni).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli azzera ripristina copia:testo`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `copia` | sì | La copia da rimettere (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Non trovo questa copia: è scaduta oppure non è di questo server.
- Questo lo può fare solo il proprietario del server.

### /admin-livelli azzera server

Azzera gli XP di tutto il server (prima fa una copia di sicurezza).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli azzera server`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Questo lo può fare solo il proprietario del server.

### /admin-livelli card

Mostra o nascondi in questo server gli sfondi con immagine di card e profili.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli card`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `sfondi` | no | Sì = ognuno vede la sua immagine; No = solo colori e temi (sì o no) |  |
| `sfondo` | no | Sfondo di tutte le card del server per chi non ne ha uno suo (PNG, JPEG, WEBP; max 8 MB) (file) |  |
| `senza_sfondo` | no | Sì = togli lo sfondo del server (sì o no) |  |
| `colore` | no | Colore di tutte le card per chi non ne ha scelto uno: #RRGGBB oppure auto (dall'icona) (testo) | da 1 a 7 caratteri |
| `senza_colore` | no | Sì = togli il colore del server (sì o no) |  |
| `sfondo_pronto` | no | Sfondo già pronto (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Ti serve il permesso «Gestisci server».
- Scegli: o carichi un'immagine, o la togli.
- Scegli almeno un valore da cambiare.

### /admin-livelli classifica-ruoli

Un ruolo al primo della classifica XP, ai primi 3 o ai primi 10 (aggiornato ogni ora).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli classifica-ruoli fascia:Primo della classifica`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `fascia` | sì | A chi va il ruolo (numero intero) | scegli tra: Primo della classifica, Primi 3, Primi 10 |
| `ruolo` | no | Il ruolo (vuoto = togli quello di questa fascia) (ruolo) |  |

**Quando dice di no, o avvisa:**

- Non puoi scegliere un ruolo alto quanto il tuo o più.
- Il bot non può dare questo ruolo: …

### /admin-livelli diagnosi

Spiega perché un membro non prende XP in un canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli diagnosi membro:@utente`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Il membro (membro) |  |
| `canale` | no | Il canale (di base quello in cui scrivi) (canale) | tipo: palco, vocale, testo, annunci, categoria, forum, thread |

### /admin-livelli escludi

Un canale, una categoria o un ruolo non dà XP (rifallo per toglierlo).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli escludi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Il canale senza XP (anche vocale o forum). Una categoria vale per tutti i suoi canali (canale) | tipo: palco, vocale, testo, annunci, categoria, forum, thread |
| `ruolo` | no | Il ruolo i cui membri non prendono XP (ruolo) |  |

**Quando dice di no, o avvisa:**

- Scegli un canale oppure un ruolo, non entrambi.
- Hai già … esclusioni di questo tipo.

### /admin-livelli membro

Modifica XP e livello di un membro.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli membro azione:Aggiungi XP membro:@utente`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: Aggiungi XP, Togli XP, Imposta il livello, Imposta gli XP dentro il livello, Azzera XP e livello |
| `membro` | sì | Il membro (membro) |  |
| `valore` | no | XP o livello (non serve per azzerare) (numero intero) | da 0 a 10000000 |

**Quando dice di no, o avvisa:**

- Questo lo può fare solo il proprietario del server.
- I bot non hanno XP.
- Indica quanti XP (almeno 1).
- Il livello massimo impostabile è ….

### /admin-livelli moltiplicatore

XP moltiplicati in un canale o per un ruolo (fattore 1 = toglie la regola).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli moltiplicatore fattore:1.5`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `fattore` | sì | Da 0.1 a 10 (2 = XP doppi); 1 toglie la regola (numero) | da 0.1 a 10.0 |
| `canale` | no | Il canale (anche vocale) (canale) | tipo: palco, vocale, testo, annunci, categoria, forum, thread |
| `ruolo` | no | Il ruolo (ruolo) |  |

**Quando dice di no, o avvisa:**

- Scegli un canale oppure un ruolo, non entrambi.
- Hai già … moltiplicatori di questo tipo.

### /admin-livelli mostra

Mostra le impostazioni dei livelli di questo server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli mostra`

### /admin-livelli negozio

Chiedi conferma prima di ogni acquisto nel negozio (si può spegnere).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli negozio conferma:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `conferma` | sì | Sì = chiede «Confermi?» prima di comprare; No = compra subito (sì o no) |  |

**Quando dice di no, o avvisa:**

- Scegli almeno un valore da cambiare.

### /admin-livelli premi aggiungi

Assegna un ruolo a chi raggiunge un livello.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli premi aggiungi level:10 role:@ruolo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `level` | sì | Livello richiesto (numero intero) | da 1 a 1000 |
| `role` | sì | Ruolo da assegnare al raggiungimento (fino a 3 per livello) (ruolo) |  |
| `avvisa_dm` | no | Manda un messaggio privato a chi riceve il ruolo (sì o no) |  |
| `livello_vocale` | no | Serve anche questo livello vocale (0 = basta il livello) (numero intero) | da 0 a 1000 |

**Quando dice di no, o avvisa:**

- Questo livello ha già … ruoli. Togline uno con `/admin-livelli premi togli`.
- Più ruoli per lo stesso livello sono una funzione del livello …. Il primo ruolo di ogni livello resta libero.

### /admin-livelli premi elenco

Mostra i ruoli-premio configurati su questo server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli premi elenco`

**Quando dice di no, o avvisa:**

- Nessun ruolo-premio configurato su questo server.

### /admin-livelli premi modo

Ruoli-premio: tienili tutti o tieni solo quello più alto.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli premi modo modo:Accumula (tieni tutti i ruoli)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `modo` | sì | 'accumula' li tiene tutti, 'sostituisci' toglie i precedenti (testo) | scegli tra: Accumula (tieni tutti i ruoli), Sostituisci (togli i precedenti) |

**Quando dice di no, o avvisa:**

- Scegli almeno un valore da cambiare.

### /admin-livelli premi togli

Rimuove un ruolo-premio configurato.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli premi togli reward_id:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `reward_id` | sì | ID della ricompensa (vedi /admin-livelli premi elenco) (numero intero) |  |

### /admin-livelli progressi

Accende o spegne missioni, serie, traguardi e pass, e fissa l'obiettivo del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli progressi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | no | Sì per accenderli (i premi sono monete e oggetti), no per spegnerli (sì o no) |  |
| `obiettivo_server` | no | Messaggi della settimana per la missione di tutto il server (50-100000) (numero intero) | da 50 a 100000 |

### /admin-livelli xp

Quanti XP e coin si guadagnano, e come si sommano i moltiplicatori.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli xp`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | no | XP per ogni messaggio che conta (1-100); è il minimo se c'è anche un massimo (numero intero) | da 1 a 100 |
| `attesa` | no | Secondi tra due messaggi che danno XP (10-3600) (numero intero) | da 10 a 3600 |
| `voce_xp` | no | XP per ogni minuto in vocale (0-50; 0 = niente XP in vocale) (numero intero) | da 0 a 50 |
| `voce_coin` | no | Coin per ogni minuto in vocale (0-50) (numero intero) | da 0 a 50 |
| `moltiplicatori` | no | Più moltiplicatori insieme: si sommano oppure vale solo il più alto (testo) | scegli tra: Si sommano, Vale solo il più alto |
| `daily` | no | Coin di /monete daily (0-10000) (numero intero) | da 0 a 10000 |
| `lavoro_min` | no | Coin minimi di /monete work (0-10000) (numero intero) | da 0 a 10000 |
| `lavoro_max` | no | Coin massimi di /monete work (0-10000) (numero intero) | da 0 a 10000 |
| `livello_massimo` | no | Livello massimo raggiungibile (0 = nessun tetto) (numero intero) | da 0 a 1000 |
| `nome_moneta` | no | Come chiamate la moneta nei messaggi (di base «coin») (testo) | da 1 a 20 caratteri |
| `tassa_pay` | no | Percentuale di /monete pay che va alla cassa del server (0-50) (numero intero) | da 0 a 50 |
| `massimo_pay` | no | Massimo per ogni /monete pay (0 = nessun tetto) (numero intero) | da 0 a 1000000 |
| `minimo_pay` | no | Minimo per ogni /monete pay (0 = nessuno) (numero intero) | da 0 a 1000000 |
| `immagine_moneta` | no | Immagine della moneta, mostrata accanto al saldo (di base: la moneta di iYokai) (file) |  |
| `senza_immagine` | no | Sì = togli l'immagine e torna alla moneta di iYokai (sì o no) |  |
| `testo_max` | no | XP massimo per messaggio: l'XP è a sorte tra testo e questo (0 = fisso) (numero intero) | da 0 a 100 |
| `velocita` | no | Velocità dei livelli in % su ogni guadagno (25-500; 100 = normale) (numero intero) | da 25 a 500 |

**Quando dice di no, o avvisa:**

- Scegli: o carichi un'immagine, o la togli.
- Scegli almeno un valore da cambiare.
- L'immagine è troppo grande: al massimo 8 MB.
- La moneta deve essere un'immagine (PNG, JPEG, WEBP).
- Non riesco ad aprire questa immagine: prova con un PNG o un JPEG più piccolo.
- Non sono riuscito a scaricare l'immagine: riprova.

## admin-livelli-guadagno

### /admin-livelli-guadagno canali

Dà XP in tutti i canali tranne gli esclusi, oppure solo in quelli dell'elenco.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli-guadagno canali modo:Tutti tranne quelli esclusi (di base)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `modo` | sì | L'elenco è di canali esclusi (di base) oppure di soli canali che danno XP (testo) | scegli tra: Tutti tranne quelli esclusi (di base), Solo i canali dell'elenco |

### /admin-livelli-guadagno comandi

Accende o spegne l'XP per l'uso dei comandi slash (di base spento).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli-guadagno comandi attivo:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | sì | Sì = un comando riuscito dà XP (con la stessa pausa dei messaggi) (sì o no) |  |

### /admin-livelli-guadagno contesti

Se thread, post dei forum e chat dei canali vocali danno XP.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli-guadagno contesti`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `thread` | no | Sì = i messaggi nei thread danno XP (valgono le regole del canale padre) (sì o no) |  |
| `forum` | no | Sì = i messaggi nei post dei forum danno XP (sì o no) |  |
| `chat_vocale` | no | Sì = i messaggi scritti nella chat dei canali vocali danno XP (sì o no) |  |

### /admin-livelli-guadagno formula

Sceglie la curva dei livelli e ricalcola i livelli di tutti.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli-guadagno formula formula:Classica (di base)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `formula` | sì | Classica, lineare, esponenziale o costante (testo) | scegli tra: Classica (di base), Lineare, Esponenziale, Costante |

**Quando dice di no, o avvisa:**

- Questo lo può fare solo il proprietario del server.

### /admin-livelli-guadagno messaggi

XP per messaggio: fisso o a parola, più il bonus per messaggi lunghi o con immagini.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli-guadagno messaggi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `modo` | no | Fisso per messaggio oppure a parola (testo) | scegli tra: Fisso per messaggio (di base), A parola |
| `xp_parola` | no | XP per ogni parola da 3 lettere in su (1-10) (numero intero) | da 1 a 10 |
| `parole_max` | no | Parole contate al massimo per messaggio (1-100) (numero intero) | da 1 a 100 |
| `bonus` | no | XP in più per un messaggio lungo o con immagine (0-50, 0 = spento) (numero intero) | da 0 a 50 |
| `caratteri` | no | Da quanti caratteri un messaggio è «lungo» (20-2000) (numero intero) | da 20 a 2000 |

### /admin-livelli-guadagno prefissi

Prefissi di altri bot: i messaggi che iniziano così non danno XP.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli-guadagno prefissi azione:Aggiungi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare con l'elenco (al massimo 10 prefissi) (testo) | scegli tra: Aggiungi, Togli, Elenco, Togli tutti |
| `prefisso` | no | Il prefisso, per esempio ! oppure ? (testo) | da 1 a 8 caratteri |

### /admin-livelli-guadagno reazioni

XP per le reazioni messe e ricevute (di base spento).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli-guadagno reazioni`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `messa` | no | XP a chi mette una reazione (0-20, 0 = spento) (numero intero) | da 0 a 20 |
| `ricevuta` | no | XP a chi riceve una reazione sul suo messaggio (0-20, 0 = spento) (numero intero) | da 0 a 20 |
| `attesa` | no | Secondi tra due reazioni che danno XP, per persona (60-3600) (numero intero) | da 60 a 3600 |

### /admin-livelli-guadagno vocale

XP in vocale: persone minime nel canale e controllo anti-farm.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli-guadagno vocale`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `persone` | no | Persone nel canale (te compreso) perché si prenda XP: da 1 a 10 (numero intero) | da 1 a 10 |
| `anti_farm` | no | Sì = niente XP a chi è assordato e conta solo chi non è muto (di base sì) (sì o no) |  |
| `max_minuti` | no | Minuti al giorno in vocale che danno XP e monete (30-1440; di base 360) (numero intero) | da 30 a 1440 |

## admin-livelli-rep

### /admin-livelli-rep azzera

Azzera la reputazione di tutto il server (serve la parola di conferma).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli-rep azzera conferma:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `conferma` | sì | Scrivi AZZERA per confermare (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Per azzerare la reputazione di tutto il server scrivi … nella conferma.

### /admin-livelli-rep cancella

Porta a zero la reputazione di un membro.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli-rep cancella membro:@utente`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Di chi (membro) |  |

### /admin-livelli-rep imposta

Fissa i punti reputazione di un membro.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli-rep imposta membro:@utente punti:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Di chi (membro) |  |
| `punti` | sì | Punti (anche negativi) (numero intero) | da -1000000 a 1000000 |

**Quando dice di no, o avvisa:**

- Non puoi dare né togliere reputazione a te stesso o a un bot.

### /admin-livelli-rep impostazioni

Accendi la reputazione e scegli nome, pausa, limiti, ruoli e «grazie».

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli-rep impostazioni`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attiva` | no | Accendi o spegni la reputazione (sì o no) |  |
| `nome` | no | Nome dei punti (max 20 caratteri) (testo) | da 1 a 20 caratteri |
| `pausa_ore` | no | Ore di pausa tra un comando e l'altro (1-168) (numero intero) | da 1 a 168 |
| `massimo` | no | Punti al massimo per comando (1-10) (numero intero) | da 1 a 10 |
| `tetto` | no | Punti al massimo per persona ogni 24 ore (1-100) (numero intero) | da 1 a 100 |
| `ruolo_togliere` | no | Chi ha questo ruolo può togliere punti (ruolo) |  |
| `dare_richiesto` | no | Per dare serve questo ruolo (ruolo) |  |
| `dare_escluso` | no | Chi ha questo ruolo non può dare (ruolo) |  |
| `ricevere_richiesto` | no | Per ricevere serve questo ruolo (ruolo) |  |
| `ricevere_escluso` | no | Chi ha questo ruolo non può ricevere (ruolo) |  |
| `togli_ruoli` | no | Sì = togli tutte le scelte sui ruoli (sì o no) |  |
| `grazie` | no | Accendi «grazie @utente» (sì o no) |  |
| `grazie_canale` | no | Aggiungi o togli un canale dove vale «grazie» (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Questo ruolo non si può usare qui.

### /admin-livelli-rep premio

Ruoli dati a una soglia di reputazione (senza soglia: l'elenco).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli-rep premio`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `soglia` | no | Punti da raggiungere (numero intero) | da 1 a 1000000 |
| `ruolo` | no | Il ruolo da dare (ruolo) |  |
| `togli` | no | Sì = togli il premio di questa soglia (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nessun ruolo premio per la reputazione.
- Scegli anche il ruolo da dare.

## admin-economia

### /admin-economia annunci clan-off

Disattiva l'annuncio automatico della top 3 gilde.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia annunci clan-off`

### /admin-economia annunci clan-set

Imposta il canale dove annunciare la top 3 gilde del mese.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia annunci clan-set channel:#canale`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | Canale dell'annuncio (la 'bacheca clan') (canale) | tipo: testo, annunci |

### /admin-economia annunci vincitori-off

Disattiva l'annuncio dei vincitori del mese.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia annunci vincitori-off`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `settimanale` | no | Sì = spegne la top 10 della settimana invece dei vincitori del mese (sì o no) |  |
| `registro` | no | Sì = spegne il registro dei movimenti di monete (ECO-006) (sì o no) |  |

### /admin-economia annunci vincitori-set

Imposta il canale dove annunciare i vincitori del mese.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia annunci vincitori-set channel:#canale`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | Canale dell'annuncio (canale) | tipo: testo, annunci |
| `settimanale` | no | Sì = annuncia la top 10 di ogni settimana (il lunedì) invece dei vincitori del mese (sì o no) |  |
| `registro` | no | Sì = il canale riceve ogni minuto il riepilogo dei movimenti di monete (ECO-006) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non posso scrivere in …: mi servono «Vedere il canale» e «Inviare messaggi».

### /admin-economia assegna-lobby

Premio partecipazione: assegna coin a chi è in vocale ORA, dalla cassa del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia assegna-lobby importo:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `importo` | sì | Quante coin assegnare a CIASCUNO dei presenti in vocale (numero intero) | da 1 a 1000000 |

**Quando dice di no, o avvisa:**

- Nessuno è in vocale in questo momento — nessuna coin assegnata.
- La cassa non basta — servono **…** coin per **…** persone in vocale (ne avete **…**).

### /admin-economia assegna-winner

Premio vincitore: assegna coin a un membro, dalla cassa del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia assegna-winner membro:@utente importo:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Il membro da premiare (membro) |  |
| `importo` | sì | Quante coin assegnare (numero intero) | da 1 a 1000000 |

**Quando dice di no, o avvisa:**

- Questo utente non può ricevere premi.
- La cassa non basta — servono **…** coin (ne avete **…**).

### /admin-economia azzera

Azzera i saldi di tutto il server (scrivi il nome del server).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia azzera conferma:testo`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `conferma` | sì | Scrivi qui il nome esatto del server per confermare (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Ti serve il permesso «Gestisci server».
- Il nome scritto non è quello del server: non ho azzerato niente.

### /admin-economia azzera-inventari

Svuota gli inventari di tutto il server (scrivi il nome del server).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia azzera-inventari conferma:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `conferma` | sì | Scrivi qui il nome esatto del server (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Ti serve il permesso «Gestisci server».
- Il nome scritto non è quello del server: non ho azzerato niente.

### /admin-economia cassa-premium

Sblocca un mese di bot premium spendendo dalla cassa.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia cassa-premium tier:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tier` | sì | Quale mese sbloccare: 1° (dopo 6 mesi), 2° (dopo 1 anno) o 3° (dopo 2 anni) (numero intero) | da 1 a 3 |

### /admin-economia drop

Drop casuali: probabilità, importi, pausa e canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia drop`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `per_mille` | no | Probabilità per messaggio in millesimi (5 = 0,5%; 0 = spenti) (numero intero) | da 0 a 100 |
| `minimo` | no | Monete minime (numero intero) | da 1 a 100000 |
| `massimo` | no | Monete massime (numero intero) | da 1 a 100000 |
| `pausa` | no | Secondi minimi tra due drop (numero intero) | da 0 a 3600 |
| `canale` | no | Solo in questo canale (canale) | tipo: testo, annunci |
| `ovunque` | no | Sì = in tutti i canali (sì o no) |  |

**Quando dice di no, o avvisa:**

- Scegli almeno un valore da cambiare.

### /admin-economia forziere

Fai comparire dei forzieri di monete in un canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia forziere quanti:10 canale:#canale`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `quanti` | sì | Quanti forzieri (1-5) (numero intero) | da 1 a 5 |
| `canale` | sì | Dove farli comparire (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Non posso scrivere in questo canale.

### /admin-economia limiti

Saldo di partenza, tetto al saldo, puntate dei giochi e saldo di chi esce.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia limiti`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `saldo_iniziale` | no | Monete date a chi entra nel server, una volta sola (0 = niente) (numero intero) | da 0 a 1000000 |
| `tetto_saldo` | no | Saldo massimo di ogni membro (0 = nessun tetto) (numero intero) | da 0 a 1000000000 |
| `puntata_min` | no | Puntata minima dei giochi (numero intero) | da 1 a 1000000 |
| `puntata_max` | no | Puntata massima dei giochi (numero intero) | da 1 a 1000000 |
| `attesa_gioco` | no | Secondi tra una partita e l'altra (0-3600) (numero intero) | da 0 a 3600 |
| `saldo_uscita` | no | Cosa fare del saldo di chi esce dal server (testo) | scegli tra: Tieni il saldo, Cancella il saldo |
| `furto` | no | Sì = si possono rubare i contanti agli altri (spento di base) (sì o no) |  |
| `furto_quota` | no | Quota dei contanti della vittima che si può rubare, in % (1-50) (numero intero) | da 1 a 50 |
| `furto_successo` | no | Probabilità che un furto riesca, in % (1-90) (numero intero) | da 1 a 90 |
| `colpo_successo` | no | Probabilità che un colpo riesca, in % (1-90) (numero intero) | da 1 a 90 |
| `controllo` | no | Probabilità (in millesimi, 0-500) del controllo anti-automazione nei comandi di guadagno (0 =… (numero intero) | da 0 a 500 |
| `negozio_web` | no | Sì = il negozio si vede anche sul sito, in sola lettura (spento di base) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Scegli almeno un valore da cambiare.

### /admin-economia monete

Modifica il saldo di un membro.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia monete azione:Aggiungi coin membro:@utente`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: Aggiungi coin, Togli coin, Imposta il saldo, Azzera il saldo |
| `membro` | sì | Il membro (membro) |  |
| `importo` | no | Quante coin (non serve per azzerare) (numero intero) | da 0 a 1000000000 |

**Quando dice di no, o avvisa:**

- I bot non hanno coin.
- Indica l'importo.

### /admin-economia premi

Premio giornaliero, serie di giorni, settimanale, mensile e lavoro.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia premi`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `daily` | no | Monete del premio periodico (0-10000) (numero intero) | da 0 a 10000 |
| `daily_ore` | no | Ogni quante ore si riscuote (1-720; di base 24) (numero intero) | da 1 a 720 |
| `bonus_serie` | no | Monete in più per ogni giorno di fila (0-1000; 0 = spento) (numero intero) | da 0 a 1000 |
| `serie_max` | no | Giorni di fila che contano per il bonus (1-365) (numero intero) | da 1 a 365 |
| `settimanale` | no | Monete del premio settimanale (0 = spento) (numero intero) | da 0 a 100000 |
| `mensile` | no | Monete del premio mensile (0 = spento) (numero intero) | da 0 a 1000000 |
| `lavoro_min` | no | Paga minima del lavoro (0-10000) (numero intero) | da 0 a 10000 |
| `lavoro_max` | no | Paga massima del lavoro (0-10000) (numero intero) | da 0 a 10000 |
| `lavoro_attesa` | no | Minuti tra due lavori (1-1440; di base 60) (numero intero) | da 1 a 1440 |

**Quando dice di no, o avvisa:**

- Scegli almeno un valore da cambiare.

### /admin-economia regalabile

Decidi se un oggetto del negozio si può regalare.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia regalabile item_id:10 regalabile:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `item_id` | sì | ID dell'oggetto (numero intero) | da 1 a 2147483647 |
| `regalabile` | sì | Sì = si può regalare (sì o no) |  |

### /admin-economia ruolo

Aggiungi o togli monete a tutti i membri di un ruolo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia ruolo ruolo:@ruolo azione:Aggiungi importo:10`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | sì | Il ruolo (ruolo) |  |
| `azione` | sì | Aggiungi o togli (testo) | scegli tra: Aggiungi, Togli |
| `importo` | sì | Monete a testa (1-1000000) (numero intero) | da 1 a 1000000 |

**Quando dice di no, o avvisa:**

- Il ruolo ha troppi membri (massimo …).
- Nessun membro (non bot) ha questo ruolo.

### /admin-economia shop-add

Aggiunge un oggetto allo shop.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia shop-add name:testo price:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `name` | sì | Nome dell'oggetto (testo) | da 1 a 80 caratteri |
| `price` | sì | Prezzo in coin (numero intero) | da 1 a 1000000 |
| `role` | no | Ruolo da assegnare all'acquisto (facoltativo) (ruolo) |  |
| `description` | no | Descrizione (facoltativa) (testo) | da 1 a 200 caratteri |
| `scorte` | no | Quanti pezzi in vendita (vuoto = illimitati) (numero intero) | da 1 a 1000000 |
| `ruolo_richiesto` | no | Chi non ha questo ruolo non può comprare (facoltativo) (ruolo) |  |
| `posizione` | no | Ordine nella lista: i numeri bassi vengono prima (facoltativo) (numero intero) | da 0 a 9999 |
| `categoria` | no | Categoria dell'oggetto (facoltativa) (testo) | da 1 a 30 caratteri |
| `risposta` | no | Testo detto a chi compra; {utente} e {oggetto} si sostituiscono (facoltativo) (testo) | da 1 a 500 caratteri |
| `durata_ruolo_ore` | no | Il ruolo comprato si toglie dopo queste ore (facoltativo) (numero intero) | da 1 a 8760 |
| `righe` | no | File .txt con una riga per acquisto, per codici o chiavi (facoltativo) (file) |  |

**Quando dice di no, o avvisa:**

- Il nome dell'oggetto non può essere vuoto.
- La durata serve solo se l'oggetto dà un ruolo.

### /admin-economia shop-edit

Cambia un oggetto dello shop (prezzo, scorte, ruolo richiesto...).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia shop-edit item_id:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `item_id` | sì | ID dell'oggetto (vedi /monete shop list) (numero intero) | da 1 a 2147483647 |
| `name` | no | Nuovo nome (testo) | da 1 a 80 caratteri |
| `price` | no | Nuovo prezzo (numero intero) | da 1 a 1000000 |
| `scorte` | no | Nuove scorte (0 = esaurito) (numero intero) | da 0 a 1000000 |
| `scorte_illimitate` | no | Togli il limite alle scorte (sì o no) |  |
| `description` | no | Nuova descrizione (testo) | da 1 a 200 caratteri |
| `ruolo_richiesto` | no | Nuovo ruolo richiesto (ruolo) |  |
| `senza_ruolo_richiesto` | no | Togli il ruolo richiesto (sì o no) |  |
| `posizione` | no | Nuova posizione nella lista (numero intero) | da 0 a 9999 |
| `categoria` | no | Nuova categoria (testo) | da 1 a 30 caratteri |
| `senza_categoria` | no | Togli la categoria (sì o no) |  |
| `risposta` | no | Nuovo testo detto a chi compra (testo) | da 1 a 500 caratteri |
| `senza_risposta` | no | Togli il testo di risposta (sì o no) |  |
| `durata_ruolo_ore` | no | Il ruolo comprato dura queste ore (numero intero) | da 1 a 8760 |
| `senza_scadenza` | no | Il ruolo comprato non scade più (sì o no) |  |
| `righe` | no | File .txt con altre righe da consegnare (oggetto a elenco) (file) |  |

**Quando dice di no, o avvisa:**

- Il nome dell'oggetto non può essere vuoto.
- Scegli almeno un valore da cambiare.
- Nessun oggetto trovato con questo ID.
- La durata serve solo se l'oggetto dà un ruolo.

### /admin-economia shop-remove

Rimuove un oggetto dallo shop.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia shop-remove item_id:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `item_id` | sì | ID dell'oggetto (vedi /monete shop list) (numero intero) | da 1 a 2147483647 |

### /admin-economia statistiche

Monete in giro nel server e come sono distribuite.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia statistiche`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

### /admin-economia stato

Tutte le regole dell'economia in un colpo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia stato`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

## admin-economia-negozio

### /admin-economia-negozio evento avvia

Avvia l'evento: chi scrive nel canale riceve monete.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio evento avvia canale:#canale monete:10 tetto:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Dove si scrive (canale) | tipo: testo, annunci |
| `monete` | sì | Monete per ogni messaggio (1-1000) (numero intero) | da 1 a 1000 |
| `tetto` | sì | Monete totali da distribuire (massimo 1000000) (numero intero) | da 1 a 1000000 |

**Quando dice di no, o avvisa:**

- Il tetto deve essere almeno quanto le monete per messaggio.
- C'è già un evento attivo: chiudilo con `/admin-economia-negozio evento chiudi`.

### /admin-economia-negozio evento bonus

Lascia in chat un bonus a tempo: il primo che lo prende guadagna di più per un po'.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio evento bonus percento:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `percento` | sì | Bonus a lavoro e premio (1-100) (numero intero) | da 1 a 100 |
| `durata` | no | Minuti di bonus (1-1440) (numero intero) | da 1 a 1440 |
| `scade` | no | Minuti per prenderlo (1-60) (numero intero) | da 1 a 60 |
| `canale` | no | Dove (vuoto = qui) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Non posso scrivere in quel canale.

### /admin-economia-negozio evento casuali

Accendi o spegni gli eventi casuali del server in un canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio evento casuali canale:#canale`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Dove annunciarli (canale) | tipo: testo, annunci |
| `attivi` | no | Sì = accesi (sì o no) |  |

### /admin-economia-negozio evento chiudi

Chiudi l'evento di monete in corso.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio evento chiudi`

**Quando dice di no, o avvisa:**

- Non c'è nessun evento attivo.

### /admin-economia-negozio evento codice

Lancia un codice in chat: chi lo scrive per primo vince le monete.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio evento codice codice:testo monete:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | sì | Il codice da scrivere (lettere e numeri) (testo) | da 3 a 20 caratteri |
| `monete` | sì | Monete in palio (numero intero) | da 1 a 100000 |
| `minuti` | no | Quanto dura (numero intero) | da 1 a 60 |
| `canale` | no | Dove lanciarlo (vuoto = qui) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Non posso scrivere in quel canale.

### /admin-economia-negozio evento riffa

Una riffa pagata dalla cassa del server: chi clicca può vincere il premio.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio evento riffa premio:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `premio` | sì | Monete di premio (dalla cassa del server) (numero intero) | da 1 a 100000 |
| `minuti` | no | Quanto dura (1-60 minuti) (numero intero) | da 1 a 60 |

**Quando dice di no, o avvisa:**

- C'è già una riffa in corso in questo server.
- La cassa del server non ha … monete.

### /admin-economia-negozio evento server

Bonus a tempo per tutto il server, subito (lavoro e premio).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio evento server percento:10 minuti:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `percento` | sì | Bonus (1-100) (numero intero) | da 1 a 100 |
| `minuti` | sì | Durata in minuti (1-1440) (numero intero) | da 1 a 1440 |

### /admin-economia-negozio fondo dai

Dai a un membro un oggetto donato al fondo premi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio fondo dai membro:@utente oggetto:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Chi lo riceve (membro) |  |
| `oggetto` | sì | ID dell'oggetto (vedi /monete mercato fondo) (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Dati non validi: il nome usa solo lettere minuscole, numeri e trattini, e il minimo non supera il massimo.

### /admin-economia-negozio guadagno crea

Crea un comando di guadagno: chi lo usa riceve monete, con una pausa.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio guadagno crea nome:testo minimo:10 massimo:10 pausa_minuti:10 testo:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome (lettere minuscole, numeri e trattini) (testo) | da 1 a 20 caratteri |
| `minimo` | sì | Monete minime (numero intero) | da 0 a 10000 |
| `massimo` | sì | Monete massime (fino a 10000) (numero intero) | da 1 a 10000 |
| `pausa_minuti` | sì | Minuti di pausa per persona (1-10080) (numero intero) | da 1 a 10080 |
| `testo` | sì | Frase mostrata; {monete} diventa l'importo (testo) | da 1 a 200 caratteri |

**Quando dice di no, o avvisa:**

- Dati non validi: il nome usa solo lettere minuscole, numeri e trattini, e il minimo non supera il massimo.

### /admin-economia-negozio guadagno elimina

Elimina un comando di guadagno del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio guadagno elimina nome:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome del comando (testo) | da 1 a 20 caratteri |

### /admin-economia-negozio offerta chiudi

Chiude subito l'offerta lampo di un oggetto.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio offerta chiudi oggetto:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `oggetto` | sì | ID dell'oggetto (numero intero) | da 1 a 2147483647 |

### /admin-economia-negozio offerta lampo

Lancia un'offerta lampo a tempo con il bottone per comprare.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio offerta lampo oggetto:10 sconto:10 minuti:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `oggetto` | sì | ID dell'oggetto (numero intero) | da 1 a 2147483647 |
| `sconto` | sì | Sconto in percentuale (1-90) (numero intero) | da 1 a 90 |
| `minuti` | sì | Durata in minuti (numero intero) | da 1 a 10080 |
| `usi` | no | Quante volte si può comprare (vuoto = senza limite) (numero intero) | da 1 a 100000 |
| `canale` | no | Dove annunciarla (vuoto = qui) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Non trovo quell'oggetto nel negozio.
- Non posso scrivere in quel canale.

### /admin-economia-negozio oggetto-azione

Cosa fa un oggetto del negozio quando lo si usa: monete, un ruolo o una creatura.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio oggetto-azione item_id:10 azione:Niente`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `item_id` | sì | ID dell'oggetto (numero intero) | da 1 a 2147483647 |
| `azione` | sì | Cosa succede (testo) | scegli tra: Niente, Dà monete, Dà un ruolo, Toglie un ruolo, Evoca una creatura |
| `monete` | no | Monete (solo per «Dà monete») (numero intero) | da 1 a 100000 |
| `ruolo` | no | Il ruolo (per «Dà un ruolo» o «Toglie un ruolo») (ruolo) |  |
| `specie` | no | Specie 1-8 (per «Evoca una creatura») (numero intero) | da 1 a 8 |

### /admin-economia-negozio ricetta crea

Crea una ricetta: certi oggetti diventano un altro oggetto.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio ricetta crea nome:testo risultato:10 ingredienti:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della ricetta (testo) | da 1 a 40 caratteri |
| `risultato` | sì | ID dell'oggetto che si ottiene (numero intero) | da 1 a 2147483647 |
| `ingredienti` | sì | Ingredienti come ID:quantità, separati da virgola (massimo 5) (testo) | da 3 a 120 caratteri |
| `quantita` | no | Quanti pezzi si ottengono (1-100) (numero intero) | da 1 a 100 |
| `costo` | no | Monete da pagare per crearlo (0 = niente) (numero intero) | da 0 a 1000000 |

**Quando dice di no, o avvisa:**

- Gli ingredienti vanno scritti come ID:quantità separati da virgola (da 1 a …), per esempio 3:2, 5:1.

### /admin-economia-negozio ricetta elimina

Elimina una ricetta.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio ricetta elimina nome:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome della ricetta (testo) | da 1 a 40 caratteri |

### /admin-economia-negozio rotazione oggetto

Mette un oggetto tra quelli che ruotano (o lo toglie).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio rotazione oggetto oggetto:10 ruota:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `oggetto` | sì | ID dell'oggetto (numero intero) | da 1 a 2147483647 |
| `ruota` | sì | Sì = ruota, no = sempre in vetrina (sì o no) |  |

### /admin-economia-negozio rotazione quanti

Quanti oggetti a rotazione sono in vetrina ogni giorno (0 = spenta).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio rotazione quanti quanti:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `quanti` | sì | Oggetti in vetrina al giorno (0-25) (numero intero) | da 0 a 25 |

### /admin-economia-negozio stipendi auto

Paga gli stipendi da solo a un'ora (UTC) e scegli le monete per messaggio.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio stipendi auto`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | no | Sì = paga gli stipendi da solo ogni giorno (sì o no) |  |
| `ora` | no | Ora UTC del pagamento (0-23) (numero intero) | da 0 a 23 |
| `monete_messaggio` | no | Monete per messaggio nei canali scelti (0 = spento) (numero intero) | da 0 a 100 |
| `pausa` | no | Secondi tra due messaggi che pagano (numero intero) | da 10 a 3600 |
| `tetto_giorno` | no | Monete al giorno per persona (numero intero) | da 1 a 10000 |
| `aggiungi_canale` | no | Un canale dove i messaggi pagano (canale) | tipo: testo, annunci |
| `togli_canale` | no | Un canale da togliere (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Scegli almeno un valore da cambiare.
- Troppe voci: togline una prima (massimo 10 ruoli, 25 canali).

### /admin-economia-negozio stipendi elenco

Gli stipendi e le tasse per ruolo, e le regole dei messaggi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio stipendi elenco`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

### /admin-economia-negozio stipendi imposta

Stipendio (positivo) o tassa (negativo) per un ruolo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio stipendi imposta ruolo:@ruolo importo:10`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | sì | Il ruolo (ruolo) |  |
| `importo` | sì | Monete a ogni riscossione (da -100000 a 100000, non zero) (numero intero) | da -100000 a 100000 |
| `in_banca` | no | Sì = lo stipendio va in banca (sì o no) |  |

**Quando dice di no, o avvisa:**

- Valore o ruolo non valido.
- Troppe voci: togline una prima (massimo 10 ruoli, 25 canali).

### /admin-economia-negozio stipendi lotteria

Prezzo della lotteria e quota di perdite rimborsata.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio stipendi lotteria`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `prezzo` | no | Prezzo di un biglietto (0 = lotteria spenta) (numero intero) | da 0 a 10000 |
| `rimborso` | no | Quota delle perdite nette che torna indietro, in % (0-20) (numero intero) | da 0 a 20 |

**Quando dice di no, o avvisa:**

- Scegli almeno un valore da cambiare.

### /admin-economia-negozio stipendi toglie

Toglie lo stipendio o la tassa di un ruolo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio stipendi toglie ruolo:@ruolo`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | sì | Il ruolo (ruolo) |  |

### /admin-economia-negozio voto

Il premio che il server dà a chi vota il bot (senza valori: lo stato).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia-negozio voto`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | no | Accendi o spegni il premio (sì o no) |  |
| `monete` | no | Monete per voto (0-100000) (numero intero) | da 0 a 100000 |
| `xp` | no | XP per voto (0-100000) (numero intero) | da 0 a 100000 |
| `bonus_xp` | no | Bonus XP in % dopo il voto (0-100, 0 = nessuno) (numero intero) | da 0 a 100 |
| `bonus_ore` | no | Ore di durata del bonus XP (1-48) (numero intero) | da 1 a 48 |
| `premium_giorni` | no | Giorni di premium per voto (0-30, 0 = nessuno) (numero intero) | da 0 a 30 |

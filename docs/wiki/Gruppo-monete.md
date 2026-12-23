<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-coins.md)

# /monete

Guadagnare, spendere, scambiare. Le monete sono **finte**: non si comprano e non si vendono con soldi veri. Ogni settimana una piccola parte va nella cassa del server, così i saldi non crescono all'infinito.

49 comandi · Categoria: [Livelli, monete e clan](Comandi-Livelli-ed-economia.md) · Guida: [Livelli, monete e clan](Livelli-ed-economia.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Il saldo](#il-saldo)**

- [`/monete balance`](#monete-balance): Mostra i tuoi coin.
- [`/monete pay`](#monete-pay): Trasferisci coin a un altro utente.
- [`/monete lascia`](#monete-lascia): Lascia delle monete in questo canale: le prende chi arriva prima.
- [`/monete cassa`](#monete-cassa): Mostra il saldo della cassa del server.
- [`/monete attese`](#monete-attese): Quando potrai di nuovo usare daily e work.

**[Guadagnare ogni giorno](#guadagnare-ogni-giorno)**

- [`/monete daily`](#monete-daily): Riscuoti la ricompensa giornaliera.
- [`/monete settimanale`](#monete-settimanale): Riscuoti il premio della settimana.
- [`/monete mensile`](#monete-mensile): Riscuoti il premio del mese.
- [`/monete work`](#monete-work): Lavora per guadagnare qualche coin.
- [`/monete riscuoti`](#monete-riscuoti): Riscuoti lo stipendio dei tuoi ruoli (e paga le tasse).
- [`/monete conto guadagni`](#monete-conto-guadagni): Come si guadagnano monete in questo server.

**[Lavoro, banca e investimenti](#lavoro-banca-e-investimenti)**

- [`/monete conto lavoro`](#monete-conto-lavoro): Il tuo lavoro attuale e quanto manca alla promozione.
- [`/monete conto dimettiti`](#monete-conto-dimettiti): Lascia il lavoro e ricomincia da stagista.
- [`/monete conto potenzia`](#monete-conto-potenzia): Potenzia il lavoro o il premio periodico: più livelli, più monete.
- [`/monete conto banca`](#monete-conto-banca): La tua banca: vedi, deposita o preleva (i furti toccano solo i contanti).
- [`/monete conto deposito`](#monete-conto-deposito): Blocca monete della banca per 7 giorni e ricevi il 10% in più.
- [`/monete conto prestigio`](#monete-conto-prestigio): Ricomincia da capo per un bonus permanente (+5% a lavoro e premio per livello).
- [`/monete conto lotteria`](#monete-conto-lotteria): Compra biglietti della lotteria di oggi o guarda le ultime estrazioni.
- [`/monete conto rimborso`](#monete-conto-rimborso): Riscuoti una parte delle tue perdite nei giochi, se il server la rimborsa.
- [`/monete conto voto`](#monete-conto-voto): Riscatta il premio per aver votato il bot, o scegli il riscatto automatico.

**[Rischiare](#rischiare)**

- [`/monete rischio cerca`](#monete-rischio-cerca): Cerca monete in un luogo a scelta.
- [`/monete rischio elemosina`](#monete-rischio-elemosina): Chiedi l'elemosina: una piccola cifra, a volte niente.
- [`/monete rischio scava`](#monete-rischio-scava): Scava in cerca di monete (a volte un tesoro).
- [`/monete rischio avventura`](#monete-rischio-avventura): Un'uscita a rischio più prudente: paga meno, riesce più spesso.
- [`/monete rischio colpo`](#monete-rischio-colpo): Un colpo rischioso: paga alta se va bene, multa se va male.
- [`/monete rischio furto`](#monete-rischio-furto): Prova a rubare dei contanti a un membro (solo se il server lo permette).
- [`/monete rischio meme`](#monete-rischio-meme): Pubblica un meme: il tipo che scegli cambia rischio e premio.
- [`/monete rischio bersaglio`](#monete-rischio-bersaglio): Un bersaglio compare dopo qualche secondo: clicca in tempo.
- [`/monete rischio gratta`](#monete-rischio-gratta): Gratta e vinci: un biglietto da 20 monete, scegli una casella.
- [`/monete rischio scrigno`](#monete-rischio-scrigno): Apri uno scrigno a sorpresa per 100 monete.
- [`/monete rischio coccole`](#monete-rischio-coccole): Coccola il bot: ti lascia qualche moneta.
- [`/monete rischio guadagna`](#monete-rischio-guadagna): Usa un comando di guadagno creato dal server (senza nome: l'elenco).

**[Negozio e oggetti](#negozio-e-oggetti)**

- [`/monete shop list`](#monete-shop-list): Mostra gli oggetti disponibili nello shop.
- [`/monete shop buy`](#monete-shop-buy): Acquista un oggetto dello shop.
- [`/monete shop ricette`](#monete-shop-ricette): Le ricette del server: cosa si crea con cosa.
- [`/monete shop crea`](#monete-shop-crea): Crea un oggetto da altri oggetti con una ricetta.
- [`/monete oggetto`](#monete-oggetto): La scheda di un oggetto del negozio.
- [`/monete inventario`](#monete-inventario): Gli oggetti che hai comprato.
- [`/monete usa`](#monete-usa): Usa un oggetto del tuo inventario.
- [`/monete regala`](#monete-regala): Regala un oggetto del tuo inventario a un altro membro.
- [`/monete vendi`](#monete-vendi): Rivendi un oggetto per metà del suo prezzo.

**[Mercato tra membri](#mercato-tra-membri)**

- [`/monete mercato elenco`](#monete-mercato-elenco): Gli annunci del mercato (anche solo di un membro).
- [`/monete mercato vendi`](#monete-mercato-vendi): Metti un tuo oggetto in vendita agli altri membri.
- [`/monete mercato compra`](#monete-mercato-compra): Compra un annuncio al prezzo indicato.
- [`/monete mercato offri`](#monete-mercato-offri): Fai un'offerta più bassa: le monete restano in custodia finché non risponde.
- [`/monete mercato accetta`](#monete-mercato-accetta): Accetta l'offerta di un membro sul tuo annuncio (senza membro: vedi le offerte).
- [`/monete mercato ritira`](#monete-mercato-ritira): Ritira un tuo annuncio (o una tua offerta): oggetto e monete tornano a chi spettano.
- [`/monete mercato dona`](#monete-mercato-dona): Dona monete o un oggetto al fondo premi del server.
- [`/monete mercato fondo`](#monete-mercato-fondo): Gli oggetti donati al fondo premi del server.

## Il saldo

### /monete balance

**Mostra i tuoi coin.**

Quanto hai, o quanto ha un altro. Con `immagine:True` come portafoglio illustrato.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete balance`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | no | Il membro di cui vedere il saldo (facoltativo) (membro) |  |
| `immagine` | no | Sì: il saldo come immagine (il portafoglio) (sì o no) |  |

### /monete pay

**Trasferisci coin a un altro utente.**

Manda monete a qualcuno. Può esserci una tassa per la cassa del server; tra amici no.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete pay member:@Sara amount:100`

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

### /monete lascia

**Lascia delle monete in questo canale: le prende chi arriva prima.**

Lascia monete nel canale: le prende chi clicca per primo. Dopo 5 minuti tornano a te.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete lascia importo:50`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `importo` | sì | Quante monete lasciare (numero intero) | da 1 a 1000000 |

**Quando dice di no, o avvisa:**

- Non posso scrivere in questo canale.
- Non hai abbastanza … per questo trasferimento.

### /monete cassa

**Mostra il saldo della cassa del server.**

Quanto c'è nella cassa comune del server.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete cassa`

### /monete attese

**Quando potrai di nuovo usare daily e work.**

Tra quanto potrai rifare premio, lavoro e gli altri guadagni.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete attese`

## Guadagnare ogni giorno

### /monete daily

**Riscuoti la ricompensa giornaliera.**

Il premio del giorno. Tornare ogni giorno di fila può dare di più.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete daily`

**Quando dice di no, o avvisa:**

- Hai già riscosso la ricompensa di oggi. Riprova tra ….

### /monete settimanale

**Riscuoti il premio della settimana.**

Il premio della settimana, se il server l'ha impostato.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete settimanale`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Questo premio non è attivo in questo server.
- Hai già riscosso questo premio. Riprova tra ….

### /monete mensile

**Riscuoti il premio del mese.**

Il premio del mese, se il server l'ha impostato.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete mensile`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Questo premio non è attivo in questo server.
- Hai già riscosso questo premio. Riprova tra ….

### /monete work

**Lavora per guadagnare qualche coin.**

Un turno di lavoro: una paga a caso tra minimo e massimo. Con Premium, `automatico:True` lavora da solo ogni 4 ore.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete work`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `automatico` | no | Premium: sì = lavori da solo ogni 4 ore, no = smetti (senza: lavori ora) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Sei stanco, riposati un po'. Riprova tra ….

### /monete riscuoti

**Riscuoti lo stipendio dei tuoi ruoli (e paga le tasse).**

Lo stipendio dei tuoi ruoli, meno le tasse, se il server li usa.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete riscuoti`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessuno dei tuoi ruoli ha uno stipendio.
- Hai già riscosso: riprova tra ….

### /monete conto guadagni

**Come si guadagnano monete in questo server.**

L'elenco di **tutti** i modi per guadagnare in questo server, con cifre e pause vere. Parti da qui.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete conto guadagni`

## Lavoro, banca e investimenti

### /monete conto lavoro

**Il tuo lavoro attuale e quanto manca alla promozione.**

Il tuo mestiere e quanti turni mancano alla promozione.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete conto lavoro`

### /monete conto dimettiti

**Lascia il lavoro e ricomincia da stagista.**

Lasci il lavoro e riparti da stagista. I turni fatti si perdono.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete conto dimettiti`

### /monete conto potenzia

**Potenzia il lavoro o il premio periodico: più livelli, più monete.**

Migliora lavoro o premio: ogni livello costa di più e rende di più. Senza scelta mostra a che punto sei.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete conto potenzia tipo:Lavoro`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tipo` | no | Cosa potenziare (senza scelta vedi i livelli) (testo) | scegli tra: Lavoro, Premio periodico |

### /monete conto banca

**La tua banca: vedi, deposita o preleva (i furti toccano solo i contanti).**

Metti al sicuro le monete: i furti toccano solo i contanti.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete conto banca azione:Deposita importo:500`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: Vedi, Deposita, Preleva |
| `importo` | no | Quante monete (non serve per «Vedi») (numero intero) | da 1 a 1000000000 |

**Quando dice di no, o avvisa:**

- Scrivi quante monete.
- Non hai abbastanza (o il tetto del saldo lo impedisce).

### /monete conto deposito

**Blocca monete della banca per 7 giorni e ricevi il 10% in più.**

Blocca monete della banca per 7 giorni e ne riprendi il 10% in più. Senza numero ritiri, o vedi quanto manca.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete conto deposito importo:1000`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `importo` | no | Quante monete della banca bloccare (senza numero: ritira o vedi il deposito) (numero intero) | da 1 a 1000000000 |

### /monete conto prestigio

**Ricomincia da capo per un bonus permanente (+5% a lavoro e premio per livello).**

Ricominci da capo in cambio di un bonus **per sempre**: +5% per ogni livello di prestigio. Senza conferma mostra solo cosa serve.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete conto prestigio`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `conferma` | no | Scrivi AZZERA per confermare; senza conferma vedi cosa serve (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Prestigio … (+…%). Per salire servono … … tra contanti e banca: azzera monete, banca, potenziamenti e turni di lavoro. Conferma con `conferma:…`.

### /monete conto lotteria

**Compra biglietti della lotteria di oggi o guarda le ultime estrazioni.**

Compra fino a 10 biglietti. Si estrae a mezzanotte UTC e chi vince prende il 90% di quanto speso da tutti.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete conto lotteria quanti:3`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `quanti` | no | Quanti biglietti comprare (1-10); senza numero vedi lo stato (numero intero) | da 1 a 10 |

**Quando dice di no, o avvisa:**

- La lotteria non è attiva in questo server.
- Non puoi: servono le monete e al massimo … biglietti al giorno (… … l'uno).

### /monete conto rimborso

**Riscuoti una parte delle tue perdite nei giochi, se il server la rimborsa.**

Se il server lo permette, ti ridà una parte di ciò che hai perso nei giochi.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete conto rimborso`

**Quando dice di no, o avvisa:**

- Il rimborso delle perdite non è attivo in questo server.
- Non c'è niente da rimborsare: conta la perdita netta dall'ultimo rimborso.

### /monete conto voto

**Riscatta il premio per aver votato il bot, o scegli il riscatto automatico.**

Il premio per aver votato il bot. Con `automatico:True` arriva da solo.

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

## Rischiare

### /monete rischio cerca

**Cerca monete in un luogo a scelta.**

Cerchi in un posto a scelta: di solito trovi qualcosa.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete rischio cerca luogo:Divano`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `luogo` | sì | Dove cercare (testo) | scegli tra: Strada, Cestino, Divano |

### /monete rischio elemosina

**Chiedi l'elemosina: una piccola cifra, a volte niente.**

Poche monete, a volte niente.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete rischio elemosina`

### /monete rischio scava

**Scava in cerca di monete (a volte un tesoro).**

Scavi, e ogni tanto salta fuori un tesoro.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete rischio scava`

**Quando dice di no, o avvisa:**

- Non ancora: riprova tra ….

### /monete rischio avventura

**Un'uscita a rischio più prudente: paga meno, riesce più spesso.**

Un'uscita prudente: paga meno del colpo ma riesce più spesso.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete rischio avventura`

### /monete rischio colpo

**Un colpo rischioso: paga alta se va bene, multa se va male.**

Paga alta se va bene, multa se va male.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete rischio colpo`

### /monete rischio furto

**Prova a rubare dei contanti a un membro (solo se il server lo permette).**

Provi a rubare i **contanti** di un altro. Solo se il server lo permette.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete rischio furto membro:@Luca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | A chi (membro) |  |

**Quando dice di no, o avvisa:**

- Il furto non è attivo in questo server.
- Non puoi derubare te stesso né un bot.

### /monete rischio meme

**Pubblica un meme: il tipo che scegli cambia rischio e premio.**

Pubblichi un meme: più è azzardato, più si può vincere o perdere.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete rischio meme tipo:Classico`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tipo` | sì | Che meme pubblichi (testo) | scegli tra: Classico, Azzardato, Di nicchia |

**Quando dice di no, o avvisa:**

- Non ancora: riprova tra ….

### /monete rischio bersaglio

**Un bersaglio compare dopo qualche secondo: clicca in tempo.**

Compare un bersaglio dopo qualche secondo: clicca in tempo.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete rischio bersaglio`

**Quando dice di no, o avvisa:**

- Non ancora: riprova tra ….

### /monete rischio gratta

**Gratta e vinci: un biglietto da 20 monete, scegli una casella.**

Un gratta e vinci da 20 monete: scegli una casella.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete rischio gratta`

### /monete rischio scrigno

**Apri uno scrigno a sorpresa per 100 monete.**

Uno scrigno a sorpresa da 100 monete.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete rischio scrigno`

**Quando dice di no, o avvisa:**

- Servono … monete e un po' di pazienza tra uno scrigno e l'altro.

### /monete rischio coccole

**Coccola il bot: ti lascia qualche moneta.**

Coccoli il bot e lui ti lascia qualcosa.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete rischio coccole`

**Quando dice di no, o avvisa:**

- Non ancora: riprova tra ….

### /monete rischio guadagna

**Usa un comando di guadagno creato dal server (senza nome: l'elenco).**

I modi di guadagnare inventati da questo server. Senza nome li elenca.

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

## Negozio e oggetti

### /monete shop list

**Mostra gli oggetti disponibili nello shop.**

Cosa si vende, con prezzo, scorte e numero (ID) di ogni oggetto.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete shop list`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `categoria` | no | Mostra solo questa categoria (facoltativo) (testo) | da 1 a 30 caratteri |

**Quando dice di no, o avvisa:**

- Lo shop di questo server è vuoto.
- Nessun oggetto in questa categoria.

### /monete shop buy

**Acquista un oggetto dello shop.**

Compra un oggetto con il suo numero. Se dà un ruolo a tempo, dice fino a quando.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete shop buy item_id:4`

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

### /monete shop ricette

**Le ricette del server: cosa si crea con cosa.**

Cosa si può creare unendo oggetti.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete shop ricette`

**Quando dice di no, o avvisa:**

- Questo server non ha ricette.

### /monete shop crea

**Crea un oggetto da altri oggetti con una ricetta.**

Usa una ricetta: consuma gli ingredienti e dà il risultato.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete shop crea ricetta:spada`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ricetta` | sì | Nome della ricetta (vedi /monete shop ricette) (testo) | da 1 a 40 caratteri |

### /monete oggetto

**La scheda di un oggetto del negozio.**

La scheda completa di un oggetto.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete oggetto item_id:4`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `item_id` | sì | ID dell'oggetto (vedi /monete shop list) (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Questo oggetto non esiste.

### /monete inventario

**Gli oggetti che hai comprato.**

Quello che possiedi.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete inventario`

**Quando dice di no, o avvisa:**

- Il tuo inventario è vuoto. Compra qualcosa con `/monete shop buy`.

### /monete usa

**Usa un oggetto del tuo inventario.**

Usa un oggetto: può dare monete, un ruolo o una creatura.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete usa item_id:4`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `item_id` | sì | ID dell'oggetto (vedi /monete inventario) (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Non hai questo oggetto.
- Non sono riuscito a cambiare il ruolo: l'oggetto ti è stato restituito.
- Hai già … creature: non puoi evocarne un'altra. L'oggetto resta nel tuo inventario.

### /monete regala

**Regala un oggetto del tuo inventario a un altro membro.**

Lo dai a un altro, se lo staff lo permette per quell'oggetto.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete regala membro:@Sara item_id:4`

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

### /monete vendi

**Rivendi un oggetto per metà del suo prezzo.**

Lo rivendi al server per metà del prezzo.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete vendi item_id:4`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `item_id` | sì | ID dell'oggetto (vedi /monete inventario) (numero intero) | da 1 a 2147483647 |

## Mercato tra membri

Le monete e gli oggetti restano in custodia del bot finché l'affare non è chiuso: nessuno può imbrogliare.

### /monete mercato elenco

**Gli annunci del mercato (anche solo di un membro).**

Gli annunci, anche di una persona sola.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete mercato elenco`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pagina` | no | Pagina (numero intero) | da 1 a 100 |
| `venditore` | no | Solo gli annunci di questo membro (membro) |  |

**Quando dice di no, o avvisa:**

- Non c'è niente qui.

### /monete mercato vendi

**Metti un tuo oggetto in vendita agli altri membri.**

Mette in vendita un tuo oggetto, al prezzo che vuoi, fino a 7 giorni.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete mercato vendi oggetto:4 prezzo:300 giorni:3`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `oggetto` | sì | ID dell'oggetto (vedi /monete inventario) (numero intero) | da 1 a 2147483647 |
| `prezzo` | sì | Prezzo in monete (numero intero) | da 1 a 100000000 |
| `quantita` | no | Quanti pezzi (numero intero) | da 1 a 100 |
| `giorni` | no | Durata (1-7) (numero intero) | da 1 a 7 |

### /monete mercato compra

**Compra un annuncio al prezzo indicato.**

Compra al prezzo scritto.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete mercato compra annuncio:12`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `annuncio` | sì | Numero dell'annuncio (numero intero) | da 1 a 9000000000000000 |

### /monete mercato offri

**Fai un'offerta più bassa: le monete restano in custodia finché non risponde.**

Propone meno del prezzo; le tue monete si bloccano finché il venditore non risponde.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete mercato offri annuncio:12 importo:250`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `annuncio` | sì | Numero dell'annuncio (numero intero) | da 1 a 9000000000000000 |
| `importo` | sì | Monete offerte (meno del prezzo) (numero intero) | da 1 a 100000000 |

### /monete mercato accetta

**Accetta l'offerta di un membro sul tuo annuncio (senza membro: vedi le offerte).**

Accetti l'offerta su un tuo annuncio. Senza nome vedi quelle ricevute.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete mercato accetta annuncio:12 offerente:@Sara`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `annuncio` | sì | Numero del tuo annuncio (numero intero) | da 1 a 9000000000000000 |
| `offerente` | no | Chi ha fatto l'offerta (membro) |  |

**Quando dice di no, o avvisa:**

- Nessuna offerta.

### /monete mercato ritira

**Ritira un tuo annuncio (o una tua offerta): oggetto e monete tornano a chi spettano.**

Ritiri l'annuncio, o la tua offerta: tutto torna al suo posto.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete mercato ritira annuncio:12`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `annuncio` | sì | Numero dell'annuncio (numero intero) | da 1 a 9000000000000000 |
| `offerta` | no | Sì = ritiri la tua offerta, no = il tuo annuncio (sì o no) |  |

### /monete mercato dona

**Dona monete o un oggetto al fondo premi del server.**

Regali monete alla cassa o un oggetto al fondo premi, da usare negli eventi.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/monete mercato dona monete:200`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `monete` | no | Monete da donare alla cassa (numero intero) | da 1 a 10000000 |
| `oggetto` | no | ID di un oggetto da donare al fondo (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Scegli una cosa sola: monete oppure oggetto.

### /monete mercato fondo

**Gli oggetti donati al fondo premi del server.**

Gli oggetti donati, pronti come premi.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/monete mercato fondo`

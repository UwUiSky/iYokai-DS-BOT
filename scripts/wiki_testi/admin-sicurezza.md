La sicurezza in generale: quanto è protetto il server, la scala delle punizioni, il panico, la trappola per gli spammer e le reti di ban tra server. Le due difese principali hanno un gruppo loro: [anti-raid](Gruppo-admin-sicurezza-antiraid.md) e [anti-nuke](Gruppo-admin-sicurezza-antinuke.md).

## Controllo generale

### score
Un voto da 0 a 100 con i consigli su cosa sistemare, dal più importante. Il punto di partenza.

### heatmap
Quali ruoli hanno permessi pericolosi e quante persone li hanno. Spesso si scopre un ruolo dimenticato con «Amministratore».

### alt elenco
Gli account doppi trovati dalla verifica con pagina web. È solo un elenco: il bot non punisce nessuno per questo.

## Scala delle punizioni (escalation)

Alla prima infrazione un avviso, poi un timeout, poi il ban: i gradini li decidi tu. Vale per l'AutoMod e, se vuoi, per gli avvisi dati a mano.

### escalation enable
Accende la scala. `warn_manuali` conta anche `/mod-sanzioni warn`; `moltiplicatore` allunga il timeout a ogni ricaduta oltre l'ultimo gradino; `azzera_dopo_scatto` riparte da zero dopo ogni sanzione.
> /admin-sicurezza escalation enable warn_manuali:True moltiplicatore:2

### escalation set-step
Definisce un gradino: «alla terza infrazione, timeout di un'ora». Con `finestra_giorni` conta solo quelle recenti.
> /admin-sicurezza escalation set-step level:3 action:Timeout duration_minutes:60

### escalation remove-step
Toglie un gradino tuo.
> /admin-sicurezza escalation remove-step level:3

### escalation status
Tutti i gradini, il moltiplicatore e dopo quanti giorni si azzera.

### escalation set-reset-days
Dopo quanti giorni senza infrazioni il conteggio riparte.
> /admin-sicurezza escalation set-reset-days days:30

### escalation reset
Azzera il conteggio di una persona. I casi restano.
> /admin-sicurezza escalation reset member:@Luca

### escalation disable
Spegne la scala: le infrazioni non fanno più salire la punizione.

## Panico

Il pulsante rosso: chiude tutto il server quando qualcosa va storto.

### panico attiva
Blocca i canali e avvisa i ruoli scelti. Se hai impostato i comandi riservati, solo il proprietario e i fidati possono moderare.
> /admin-sicurezza panico attiva motivo:account di un admin rubato

### panico togli
Riapre com'era. Con i comandi riservati lo fa solo il proprietario o un fidato dell'anti-nuke.

### panico stato
Se è acceso, da chi e da quando, con le scelte attuali.

### panico configura
Da preparare **prima**: chi avvisare, quali categorie lasciare aperte (per esempio quella dello staff), dopo quanto si spegne, e se deve partire da solo dopo un attacco.
> /admin-sicurezza panico configura aggiungi_ruolo:@Admin automatico:True sblocco_minuti:120

## Trappola per spammer

### spamtrap
Crea un canale che nessuna persona ha motivo di usare: chi ci scrive è quasi sempre un bot. Scegli tu la punizione, dal cancellare il messaggio al ban, oppure lascia decidere lo staff con i bottoni. Ricordati di esentare i ruoli dello staff.
> /admin-sicurezza spamtrap staff_role_add:@Staff punizione:Decide lo staff (bottoni nei log)

## Ban globali della trappola

Una rete a cui si aderisce: chi cade nella trappola di un server viene bannato anche negli altri.

### globalban enable
Entra nella rete. Scegli se **mandare** i tuoi ban, se **ricevere** quelli degli altri, o entrambi.
> /admin-sicurezza globalban enable invia:True ricevi:True

### globalban status
Se sei dentro, cosa mandi e cosa ricevi, e gli ultimi ban arrivati.

### globalban controlla
In quanti server della rete una persona è stata presa. Dice solo il numero, mai quali.
> /admin-sicurezza globalban controlla utente:@Luca

### globalban disable
Esce dalla rete.

## Rete di protezione

Diversa dalla precedente: riguarda i ban **gravi decisi da persone** e gli account rubati.

### rete impostazioni
Se ricevere gli avvisi degli altri server, in quale canale, se mostrare il nome del tuo, e quante ore di timeout dare a un account rubato.
> /admin-sicurezza rete impostazioni ricezione:True canale:#sicurezza

### rete ban
Entra o esci dalla rete dei ban. Con **Solo proposta** decidi tu con un tasto; con **automatico** il ban si applica da solo. `annulla` toglie quello arrivato dalla rete.
> /admin-sicurezza rete ban aderisce:True modo:Solo proposta con tasto

### rete timeout-togli
Quando una persona ha recuperato il suo account, le toglie il timeout messo dalla rete.
> /admin-sicurezza rete timeout-togli utente:@Luca

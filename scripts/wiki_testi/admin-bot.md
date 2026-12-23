Le impostazioni generali: quali moduli sono accesi, in che lingua parla il bot, dove risponde, i nomi brevi dei comandi, il premium. È il primo gruppo da aprire dopo aver invitato il bot.

## Primo avvio e moduli

Un **modulo** è una funzione del bot (musica, ticket, livelli…). Quelli spenti non fanno niente.

### setup guidato
La strada consigliata per iniziare. Un passo alla volta scegli lingua, ruoli dello staff e moduli; alla fine vedi il riepilogo e **solo lì** si salva. Si può rifare quando vuoi: parte dalle scelte già fatte.

### setup wizard
Come il guidato, ma passa in rassegna **tutte** le categorie di moduli una per una. Più lungo, più completo.

### setup attiva
Accende o spegne i moduli di una categoria da un menu. Quelli già accesi sono preselezionati: togli la spunta per spegnerli e premi **Salva configurazione**. Senza categoria mostra solo l'elenco.
> /admin-bot setup attiva categoria:Musica

### setup identita-bot
Dà un nome e un logo, solo in questo server, agli altri bot di iYokai (Mod, Creator, NSFW, App). I bot musicali restano «iYokai Music». Con `originale:True` torna tutto normale.
> /admin-bot setup identita-bot bot:iYokai Mod nome:Guardiano

## Lingua

### lingua set
La lingua dei messaggi pubblici del bot in questo server. Le risposte private seguono la lingua di Discord di chi usa il comando.
> /admin-bot lingua set language:Italiano

### lingua show
Dice quale lingua è impostata adesso.

## Nomi brevi (alias)

Un alias fa partire un comando scrivendo nel canale: `!p titolo` invece di `/music play`.

### alias aggiungi
Crea la sigla, o cambia quella che c'è già.
> /admin-bot alias aggiungi alias:suona comando:music play

### alias togli
Toglie una sigla tua. Una sigla di base non si cancella: si spegne solo in questo server, e rifacendo il comando torna accesa.
> /admin-bot alias togli alias:suona

### alias elenco
Tutte le sigle del server, quelle di base e le tue.

### alias prefisso
Aggiunge un secondo simbolo oltre a `!`, che vale sempre. Senza opzioni dice quali sono attivi.
> /admin-bot alias prefisso simbolo:?

## Dove e per chi risponde (politica)

Le regole non valgono per il proprietario e per chi ha «Gestire il server», così non ci si può chiudere fuori.

### politica comando
Spegne **un solo** comando lasciando acceso il resto del modulo. Con `acceso:True` lo riaccende.
> /admin-bot politica comando comando:immagini meme acceso:False

### politica canali
Due regole possibili: i comandi funzionano **solo** in quel canale, oppure **mai** lì. Vale anche per una categoria intera.
> /admin-bot politica canali regola:solo in questo canale:#comandi-bot

### politica ruolo-richiesto
Per usare un comando, o un gruppo intero, bisogna avere un ruolo. Se ne metti più di uno ne basta uno.
> /admin-bot politica ruolo-richiesto comando:fun ruolo:@Livello 5

### politica ignora
Il bot non risponde più ai comandi di una persona o di chi ha un ruolo.
> /admin-bot politica ignora utente:@Luca

### politica elenco
Tutte le regole attive. Con `azzera` ne svuota un tipo in un colpo.

### politica diagnosi
«Perché questo comando non va?» Controlla modulo, livello, premium e regole, e dice la causa con il comando per risolverla. Da usare prima di chiedere aiuto.
> /admin-bot politica diagnosi comando:music play

## Premium

Come funziona in generale: [Premium](Premium.md).

### premium stato
Dice se il server è premium, per quale motivo e fino a quando.

### premium assegna
Mette su questo server uno dei posti premium del tuo abbonamento.

### premium togli-posto
Libera il posto, per spostarlo su un altro server.

### premium riscatta
Usa un codice ricevuto.
> /admin-bot premium riscatta codice:YOKAI-ABCD-EFGH-JKMN

### premium sblocca
Compra **un solo modulo** premium per 30 giorni con le monete della cassa del server. Mostra il prezzo e chiede conferma.
> /admin-bot premium sblocca modulo:music

### premium aspetto
Cambia avatar, banner e descrizione del bot solo in questo server.
> /admin-bot premium aspetto descrizione:Il guardiano di questo server

### premium marchio
Fa rispondere un bot **tuo**, con il tuo nome e il tuo avatar, al posto di iYokai. Si collega con il token del tuo bot, che si scrive in una finestra privata. Da qui si vede anche lo stato, gli ultimi errori e si accende o spegne.
> /admin-bot premium marchio azione:stato

### premium chiave
Usa una tua chiave dei servizi AI, per il server o solo per te: dà il livello VIP dell'AI. La chiave è conservata cifrata e non viene più mostrata.
> /admin-bot premium chiave azione:Metti una chiave ambito:Questo server

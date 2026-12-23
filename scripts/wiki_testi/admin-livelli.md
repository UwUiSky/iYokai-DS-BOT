Quanto si guadagna, cosa si vince, dove si annuncia. I dettagli fini su **come** si guadagna sono in [`/admin-livelli-guadagno`](Gruppo-admin-livelli-guadagno.md).

## Regole di base

### mostra
Tutte le regole attuali in una schermata.

### xp
XP per messaggio e per minuto in vocale, monete, attesa tra due messaggi che contano, livello massimo, tasse sui pagamenti, nome e immagine della moneta. Cambia solo ciò che scrivi.
> /admin-livelli xp testo:15 testo_max:25 attesa:60
> /admin-livelli xp nome_moneta:lanterne

### moltiplicatore
In un canale, o per un ruolo, si guadagna di più (o di meno). `1` toglie la regola.
> /admin-livelli moltiplicatore fattore:2 ruolo:@Booster

### escludi
Un canale, una categoria o un ruolo non dà XP. Ripeterlo lo rimette.
> /admin-livelli escludi canale:#spam

### progressi
Accende missioni, giorni di fila, traguardi e pass, e fissa la missione di tutto il server.
> /admin-livelli progressi attivo:True obiettivo_server:5000

## Annunci e aspetto

### annuncio
Dove dire che qualcuno è salito: nel canale, in privato, in un canale scelto o da nessuna parte. Puoi scrivere il testo e annunciare solo ogni tot livelli. Con `prova` lo vedi prima.
> /admin-livelli annuncio modo:In un canale scelto canale:#livelli ogni:5

### card
Sfondo e colore delle schede per chi non ne ha scelti, e se permettere immagini personali.
> /admin-livelli card colore:#C24A3A

## Premi

### premi aggiungi
Un ruolo a chi raggiunge un livello, fino a 3 per livello. Si può chiedere anche un livello in vocale.
> /admin-livelli premi aggiungi level:10 role:@Attivo avvisa_dm:True

### premi elenco
Tutti i premi, con il loro numero.

### premi modo
**Accumula**: si tengono tutti i ruoli. **Sostituisci**: resta solo il più alto.
> /admin-livelli premi modo modo:Sostituisci (togli i precedenti)

### premi togli
Toglie un premio, con il numero.
> /admin-livelli premi togli reward_id:3

### classifica-ruoli
Un ruolo a chi è in cima: primo, primi 3 o primi 10. Si aggiorna ogni ora; chi scende lo perde.
> /admin-livelli classifica-ruoli fascia:Primi 3 ruolo:@Podio

### negozio
Se chiedere «confermi?» prima di ogni acquisto.
> /admin-livelli negozio conferma:True

## Correggere

### membro
Aggiunge, toglie o imposta XP e livello di una persona. I ruoli premio si aggiornano.
> /admin-livelli membro azione:Imposta il livello membro:@Luca valore:12

### diagnosi
«Perché non prende XP?» Dice se il canale è escluso, se è in attesa, se il modulo è spento.
> /admin-livelli diagnosi membro:@Luca canale:#generale

## Azzerare e importare

### azzera server
Azzera gli XP di tutti. Prima fa una copia e chiede di scrivere il nome del server.

### azzera ripristina
Rimette una copia fatta negli ultimi 30 giorni. Chi nel frattempo ne ha guadagnati di più li tiene.
> /admin-livelli azzera ripristina copia:1

### azzera auto
Azzera chi esce o viene bannato, e può riservare al proprietario le modifiche a mano: contro gli abusi dello staff.
> /admin-livelli azzera auto azzera_su:Chi viene bannato blocca_azzeramento:True

### azzera importa
Porta gli XP da un altro bot, con un file JSON o CSV. Non toglie mai XP a nessuno.
> /admin-livelli azzera importa file:(file)

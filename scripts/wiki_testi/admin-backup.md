Salvare il server e rimetterlo a posto. Una copia contiene ruoli, canali e permessi; se vuoi anche ban, soprannomi e gli ultimi messaggi. Caricare una copia **aggiunge** ciò che manca: quello che c'è già, con lo stesso nome, si riusa.

## Salvare e ricaricare

### salva
Fa una copia adesso. Un'idea: farla prima di ogni grande cambiamento.
> /admin-backup salva nome:prima-del-restyling
> /admin-backup salva nome:completa ban:True membri:True messaggi:50

### lista
Le copie che hai; con un numero, cosa contiene.
> /admin-backup lista copia:4

### carica
Ricarica una copia, scegliendo le parti. Dopo un attacco usa `ultima_automatica:True` (solo il proprietario).
> /admin-backup carica copia:4

### stato
A che punto è il caricamento.

### annulla
Lo ferma. Ciò che è già fatto resta.

### elimina
Cancella una copia. Per 7 giorni si può ancora riprendere, con `recupera:True`.
> /admin-backup elimina copia:4

### registro
Chi ha usato le copie.

## Un canale, un ruolo, una chat

### copia canale
Il doppione di un canale con i suoi permessi, o di una categoria intera.
> /admin-backup copia canale canale:#generale nome:generale-2

### copia ruolo
Il doppione di un ruolo.
> /admin-backup copia ruolo ruolo:@Moderatore nome:Moderatore in prova permessi_canali:True

### chat salva
Gli ultimi messaggi di un canale, fino a 1000.
> /admin-backup chat salva canale:#generale quanti:500

### chat carica
Li riscrive, anche in un altro canale. I file allegati valgono circa un giorno; poi resta solo il link.
> /admin-backup chat carica copia:5 canale:#archivio

## File e modelli

### esporta
Un file con la struttura, i canali, i ruoli, i ban o le reazioni a un messaggio.
> /admin-backup esporta cosa:Struttura del server

### importa
Legge quel file e fa scegliere cosa applicare.
> /admin-backup importa file:(file)

### modello
Un modello è una copia **senza** persone, ban e messaggi, da riusare o condividere. Ce ne sono di già pronti.
> /admin-backup modello azione:Elenco dei modelli
> /admin-backup modello azione:Pubblica una copia come modello copia:4

### raccolta
La raccolta pubblica: cerca, vota, usa, proponi il tuo. Le proposte vengono controllate prima.
> /admin-backup raccolta azione:Elenco dei modelli approvati cerca:gaming

## Un secondo server di riserva

Se il server viene distrutto o chiuso, ne hai già uno pronto. Si aggiorna da solo ogni 6 ore.

### main
Passo 1, nel server principale: dice al bot «questo è l'originale».

### crea
Passo 2, sempre nel principale: ti dà un codice e i link per preparare il server nuovo. Un bot non può crearlo da solo: lo fai tu.
> /admin-backup crea modello:True

### collega
Passo 3, nel server **nuovo**: scrivi il codice.
> /admin-backup collega codice:AB12CD34

### ripristino modo
Come riportare le persone: con un permesso dato prima (rientrano da sole), o con un semplice invito.
> /admin-backup ripristino modo modalita:OAuth solo al bisogno (default, server esistenti)

### ripristino utenti
Riporta le persone nel server nuovo. Chi era uscito da solo non viene disturbato.
> /admin-backup ripristino utenti server_di_origine:123456789012345678

### promuovi
Il principale è perso: quello di riserva prende il suo posto.

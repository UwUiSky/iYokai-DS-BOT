Tutto ciò che il bot scrive al posto tuo: messaggi, riquadri colorati (embed), messaggi programmati e messaggi che restano sempre in fondo al canale.

## Scrivere subito

### scrivi
Apre una finestra: scrivi il testo e il bot lo manda nel canale. Con `rispondi_a` risponde a un messaggio preciso.
> /admin-messaggi scrivi canale:#annunci

## Embed

Un embed è un riquadro con titolo, colore, immagini e campi. Si crea una volta, si salva con un nome e si riusa: anche nel benvenuto e negli avvisi.

### embed crea
Lo crea e mostra l'anteprima. Ancora non pubblica niente.
> /admin-messaggi embed crea nome:regole titolo:Regole del server descrizione:Rispetto prima di tutto. colore:#C24A3A

### embed modifica
Cambia una parte o aggiunge un campo. Se l'avevi già pubblicato, **si aggiorna anche il messaggio nel canale**. Un trattino `-` toglie quella parte.
> /admin-messaggi embed modifica nome:regole campo_nome:Spam campo_valore:Vietato ovunque

### embed bottoni
Aggiunge bottoni: aprono un link, o mostrano un tag solo a chi li preme.
> /admin-messaggi embed bottoni azione:aggiungi nome:regole tipo:link etichetta:Il nostro sito valore:https://esempio.it

### embed pubblica
Lo manda nel canale, anche insieme ad altri (fino a 10 in tutto).
> /admin-messaggi embed pubblica nome:regole canale:#regole

### embed elenco
Quelli salvati.

### embed colore
Il colore usato quando non ne scrivi uno.
> /admin-messaggi embed colore colore:#C24A3A

### embed json
Porta dentro o fuori un embed come file: utile per copiarlo da un altro bot o da un sito che li disegna.
> /admin-messaggi embed json azione:esporta nome:regole

### embed elimina
Cancella quello salvato; il messaggio già pubblicato resta.
> /admin-messaggi embed elimina nome:regole

## Messaggi programmati

### programmati crea
Un messaggio tra un po', una volta o a ripetizione. `salta_se_ultimo` evita che il bot parli da solo in un canale fermo.
> /admin-messaggi programmati crea channel:#annunci duration:2h message:Si comincia!
> /admin-messaggi programmati crea channel:#generale duration:1d message:Buongiorno! ora:09:00 salta_se_ultimo:True

### programmati elenco
Quelli in attesa, con il numero.

### programmati salta
Salta solo la prossima volta di un messaggio che si ripete.
> /admin-messaggi programmati salta id:4

### programmati annulla
Lo ferma per sempre.
> /admin-messaggi programmati annulla schedule_id:4

## Messaggi fissi

Un messaggio che torna **sempre in fondo** al canale: comodo per regole e istruzioni che non devono perdersi. Ce n'è uno per canale.

### fissi imposta
Il testo tuo, o uno già pronto.
> /admin-messaggi fissi imposta channel:#presentazioni message:Presentati con nome, età e giochi preferiti

### fissi elenco
Quelli attivi.

### fissi togli
Toglie quello di un canale.
> /admin-messaggi fissi togli channel:#presentazioni

## Automatismi

### auto
Quattro aiuti da accendere quando vuoi: mostrare il contenuto dei link a messaggi del server, correggere i link di siti che Discord non mostra bene, pubblicare da solo i canali annunci, permettere di accorciare i link.
> /admin-messaggi auto citazioni:True

### promemoria
I promemoria che i membri hanno impostato qui, per togliere quelli fuori posto.

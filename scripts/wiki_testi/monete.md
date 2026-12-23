Guadagnare, spendere, scambiare. Le monete sono **finte**: non si comprano e non si vendono con soldi veri. Ogni settimana una piccola parte va nella cassa del server, così i saldi non crescono all'infinito.

## Il saldo

### balance
Quanto hai, o quanto ha un altro. Con `immagine:True` come portafoglio illustrato.

### pay
Manda monete a qualcuno. Può esserci una tassa per la cassa del server; tra amici no.
> /monete pay member:@Sara amount:100

### lascia
Lascia monete nel canale: le prende chi clicca per primo. Dopo 5 minuti tornano a te.
> /monete lascia importo:50

### cassa
Quanto c'è nella cassa comune del server.

### attese
Tra quanto potrai rifare premio, lavoro e gli altri guadagni.

## Guadagnare ogni giorno

### daily
Il premio del giorno. Tornare ogni giorno di fila può dare di più.

### settimanale
Il premio della settimana, se il server l'ha impostato.

### mensile
Il premio del mese, se il server l'ha impostato.

### work
Un turno di lavoro: una paga a caso tra minimo e massimo. Con Premium, `automatico:True` lavora da solo ogni 4 ore.

### riscuoti
Lo stipendio dei tuoi ruoli, meno le tasse, se il server li usa.

### conto guadagni
L'elenco di **tutti** i modi per guadagnare in questo server, con cifre e pause vere. Parti da qui.

## Lavoro, banca e investimenti

### conto lavoro
Il tuo mestiere e quanti turni mancano alla promozione.

### conto dimettiti
Lasci il lavoro e riparti da stagista. I turni fatti si perdono.

### conto potenzia
Migliora lavoro o premio: ogni livello costa di più e rende di più. Senza scelta mostra a che punto sei.
> /monete conto potenzia tipo:Lavoro

### conto banca
Metti al sicuro le monete: i furti toccano solo i contanti.
> /monete conto banca azione:Deposita importo:500

### conto deposito
Blocca monete della banca per 7 giorni e ne riprendi il 10% in più. Senza numero ritiri, o vedi quanto manca.
> /monete conto deposito importo:1000

### conto prestigio
Ricominci da capo in cambio di un bonus **per sempre**: +5% per ogni livello di prestigio. Senza conferma mostra solo cosa serve.

### conto lotteria
Compra fino a 10 biglietti. Si estrae a mezzanotte UTC e chi vince prende il 90% di quanto speso da tutti.
> /monete conto lotteria quanti:3

### conto rimborso
Se il server lo permette, ti ridà una parte di ciò che hai perso nei giochi.

### conto voto
Il premio per aver votato il bot. Con `automatico:True` arriva da solo.

## Rischiare

### rischio cerca
Cerchi in un posto a scelta: di solito trovi qualcosa.
> /monete rischio cerca luogo:Divano

### rischio elemosina
Poche monete, a volte niente.

### rischio scava
Scavi, e ogni tanto salta fuori un tesoro.

### rischio avventura
Un'uscita prudente: paga meno del colpo ma riesce più spesso.

### rischio colpo
Paga alta se va bene, multa se va male.

### rischio furto
Provi a rubare i **contanti** di un altro. Solo se il server lo permette.
> /monete rischio furto membro:@Luca

### rischio meme
Pubblichi un meme: più è azzardato, più si può vincere o perdere.
> /monete rischio meme tipo:Classico

### rischio bersaglio
Compare un bersaglio dopo qualche secondo: clicca in tempo.

### rischio gratta
Un gratta e vinci da 20 monete: scegli una casella.

### rischio scrigno
Uno scrigno a sorpresa da 100 monete.

### rischio coccole
Coccoli il bot e lui ti lascia qualcosa.

### rischio guadagna
I modi di guadagnare inventati da questo server. Senza nome li elenca.

## Negozio e oggetti

### shop list
Cosa si vende, con prezzo, scorte e numero (ID) di ogni oggetto.

### shop buy
Compra un oggetto con il suo numero. Se dà un ruolo a tempo, dice fino a quando.
> /monete shop buy item_id:4

### shop ricette
Cosa si può creare unendo oggetti.

### shop crea
Usa una ricetta: consuma gli ingredienti e dà il risultato.
> /monete shop crea ricetta:spada

### oggetto
La scheda completa di un oggetto.
> /monete oggetto item_id:4

### inventario
Quello che possiedi.

### usa
Usa un oggetto: può dare monete, un ruolo o una creatura.
> /monete usa item_id:4

### regala
Lo dai a un altro, se lo staff lo permette per quell'oggetto.
> /monete regala membro:@Sara item_id:4

### vendi
Lo rivendi al server per metà del prezzo.
> /monete vendi item_id:4

## Mercato tra membri

Le monete e gli oggetti restano in custodia del bot finché l'affare non è chiuso: nessuno può imbrogliare.

### mercato elenco
Gli annunci, anche di una persona sola.

### mercato vendi
Mette in vendita un tuo oggetto, al prezzo che vuoi, fino a 7 giorni.
> /monete mercato vendi oggetto:4 prezzo:300 giorni:3

### mercato compra
Compra al prezzo scritto.
> /monete mercato compra annuncio:12

### mercato offri
Propone meno del prezzo; le tue monete si bloccano finché il venditore non risponde.
> /monete mercato offri annuncio:12 importo:250

### mercato accetta
Accetti l'offerta su un tuo annuncio. Senza nome vedi quelle ricevute.
> /monete mercato accetta annuncio:12 offerente:@Sara

### mercato ritira
Ritiri l'annuncio, o la tua offerta: tutto torna al suo posto.
> /monete mercato ritira annuncio:12

### mercato dona
Regali monete alla cassa o un oggetto al fondo premi, da usare negli eventi.
> /monete mercato dona monete:200

### mercato fondo
Gli oggetti donati, pronti come premi.

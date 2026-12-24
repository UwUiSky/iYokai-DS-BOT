# C o Rust per l'AC: la prova (D236)

Domanda dell'owner: quale dei due è più sicuro e quale pesa meno sul PC di chi gioca. Provato il 24/12/2026.

## Cosa è stato provato
Tre pezzi del servizio che leggono dati falsificabili sono stati riscritti in Rust: banchi di RAM, processore e BIOS da SMBIOS; EDID,
schermi e dischi; messaggio firmato del torneo. Stessi ingressi e stesse uscite del C. La logica è tutta in Rust sicuro (`unsafe`
vietato); `unsafe` sta solo nel ponte verso il C.

## Sicurezza
- **Il C di oggi regge:** 16,7 milioni di ingressi casuali o rotti apposta sotto ASan e UBSan, 0 errori di memoria.
- **Le due versioni dicono la stessa cosa:** 0 differenze su quegli ingressi e su 174.759 EDID veri.
- **Se qualcuno dimentica un controllo** (tolto apposta, uno alla volta):

| Controllo tolto | C, come lo riceve il giocatore | Rust |
|---|---|---|
| lunghezza della struttura SMBIOS | legge fuori e va avanti zitto | si ferma |
| tetto dei blocchi EDID | scrive fuori, fermato dalla protezione dello stack | si ferma |
| tetto del testo copiato | scrive fuori e va avanti zitto | si ferma |
| fine dei testi | legge fuori e va avanti zitto | si ferma |
| lunghezza dei numeri del torneo | legge fuori e va avanti zitto | nessuna lettura fuori, ma accetta un numero corto |
| lunghezza della struttura BIOS | nessun danno: c'è un secondo controllo | si ferma |

Quindi 4 errori su 5 nel C passano in silenzio. Rust ferma gli errori di memoria, **non** quelli di ragionamento (riga del torneo).
«Si ferma» vuol dire che il servizio si chiude: per il server è un segnale mancante, non un permesso regalato.

## Peso
| | C | Rust |
|---|---|---|
| RAM (una lettura) | 640-890 ns | 360-575 ns |
| Monitor | 200-320 ns | 75-110 ns |
| Messaggio del torneo | 310-520 ns | 590-610 ns |
| BIOS | 120 ns | 170-180 ns |
| Programma di prova per Windows | 54 KB | 28 KB senza libreria standard, 852 KB con |

Un nanosecondo è un miliardesimo di secondo: in gioco non si sente nessuno dei due. Il servizio vero intero è 754 KB. Il costo vero sono le
chiamate a Windows, uguali nei due linguaggi. **Rust va usato senza libreria standard (`no_std`)**, se no il file più che raddoppia.

## Limiti della prova
Fatta su Linux con gcc e clang, il servizio vero usa il compilatore di Microsoft. Velocità misurata su una macchina virtuale: conta l'ordine
di grandezza. RAM e processore del servizio intero su Windows restano da misurare dal vivo.

## Scelta
- **Driver:** resta in C.
- **Servizio:** misto. In Rust `no_std` i pezzi `*_analisi` (circa 2.400 righe), collegati dentro lo stesso eseguibile; il resto resta in C.
- **Come:** un pezzo alla volta, dopo le prove dal vivo del C, e solo se il confronto dà 0 differenze.
- **Da rifare insieme:** `strumenti/costruisci.py` rimescola sorgenti C, il workflow di Windows deve avere Rust con la versione bloccata.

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

## Il servizio intero (#188, 26/12/2026)
Il servizio in Rust (`rust/servizio`) è scritto tutto. Un test (`tests/test_ac_servizio_rust.py`) fa giocare ai due servizi la stessa partita,
in due Windows finti uguali (Wine) con un driver finto: 36 richieste, dalla sessione alla pulizia, su due PC diversi. **Risposte, domande a
Windows e file rimasti sono uguali**, e il server accetta i rapporti del Rust senza scartare niente.

| | C | Rust |
|---|---|---|
| Eseguibile (stesso compilatore, mingw) | 651 KB | 365 KB |
| Memoria sua, fermo / dopo 20 rapporti | 10,8 / 14,6 MB | 10,7 / 14,3 MB |
| 20 rapporti | 1,22 s | 1,12 s |

La memoria è quasi tutta di Wine: su Windows vero va rimisurata.

**Riscrivendo sono usciti errori veri del C**, corretti anche lì:
1. registro d'avvio (TCG) rotto apposta: leggeva oltre la fine del buffer;
2. EK, AIK, quote e certificati del TPM tagliati a 64 byte: la prova del TPM non poteva mai riuscire;
3. oggetti degli overlay: i processi che li tengono non si trovavano mai (tabella letta prima di aprirli);
4. se Windows nasconde gli indirizzi (11 24H2, senza il privilegio di debug) ogni programma aperto sarebbe sembrato un estraneo;
5. PCIe: «ROM già accesa» e «SR-IOV incoerente» mancavano dall'elenco di ogni scheda;
6. SMM: tempo secondario e base ACPI scritti nel posto sbagliato, il server li buttava;
7. nomi con accenti o altri alfabeti scritti male (oggetti, processi, percorsi della pulizia).

Il Rust ha avuto i suoi: un oggetto di Windows chiuso anche quando non era mai nato (il servizio si fermava) e l'avviso contro il reverse tolto
dal linker. Ognuno ha il suo test.

**Non provato qui:** driver vero, TPM vero, WMI, pipe degli overlay, protezione del processo. Sono nella voce `AC-RUST` di
`docs/sviluppo/VERIFICA_LIVE.md`.

## Scelta
Decisione D237: passa a Rust tutto il possibile del lato Windows; il driver resta in C finché Microsoft non dichiara pronti i suoi strumenti.
Ordine e stato nelle issue #188 (servizio) e #189 (Desktop).

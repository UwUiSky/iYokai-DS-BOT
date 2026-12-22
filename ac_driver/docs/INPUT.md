# iYokai AC — dispositivi che fingono mouse, tastiera o controller

Scheda AC6 (issue #179). Decisioni: D164 (solo avvisi, mai ban automatici), D190 §8, D197.

## 1. Il problema
KMBox (B+, Net), Makcu, Titan Two, Cronus Zen, adattatori XIM, schede Arduino Leonardo/Pro Micro, Teensy, chip CH9329/CH340
e «mouse» comandati da un secondo PC si presentano a Windows come un mouse, una tastiera o un controller veri. Il gioco
non vede differenze: i movimenti arrivano dall'hardware. Si guarda quindi **la forma del dispositivo** e **i tempi e i
movimenti dei suoi rapporti**, mai il contenuto (niente tasti, niente testo).

## 2. Cosa legge il servizio (`servizio/input.c`, `input_analisi.c`)
- Elenco dei dispositivi USB presenti (SetupAPI) e, per ognuno, dall'hub: descrittore del dispositivo, descrittore di
  configurazione (interfacce con impostazione 0, endpoint interrupt IN), stringhe di produttore, prodotto e seriale.
  Solo richieste `GET_DESCRIPTOR` standard: nessuna scrittura, nessun reset della porta.
- Capacità HID di ogni interfaccia (`HidP_GetCaps`, file aperto senza diritti di lettura): pagina e uso della
  collezione, lunghezza del rapporto, numero di pulsanti e valori.
- Ogni giro (un minuto, solo a torneo aperto) si rifà l'elenco e si tiene l'unione: si vede anche ciò che si collega
  a metà partita. Tetto: 32 dispositivi.
- Il seriale esce **solo** come SHA-256 di `VVVV:PPPP:` + seriale, con il suo formato (cifre, esadecimale, alfanumerico).

### Segnali per dispositivo
| Segnale | Quando |
|---|---|
| `input_id_noto` | VID:PID nella lista `inp` dell'elenco firmato |
| `input_chip_programmabile` | mouse o tastiera con il VID di un chip programmabile (lista `inc`) |
| `input_composto_seriale` / `_rete` / `_archivio` | mouse o tastiera con porta seriale CDC, rete (ECM/NCM/MBIM/RNDIS) o archivio nello stesso dispositivo |
| `input_stringhe_vuote` | mouse o tastiera senza produttore e senza nome |
| `input_mouse_doppio` | due collezioni mouse nello stesso dispositivo (mouse vero passato + mouse comandato) |

Nel rapporto ogni dispositivo ha `impronta` (FNV-1a della forma: classi, interfacce, endpoint, collezioni HID; il
`bcdDevice` non entra) e `impronta_stringhe`. Il **server** le confronta con la maggioranza delle persone che hanno lo
stesso VID:PID (una KMBox che copia gli ID di un mouse noto ma ha report o endpoint diversi) e confronta i seriali tra
persone diverse (cloni): vedi `core/anticheat/ac_confronti_logic.py`.

### Elenco firmato
Due righe nuove, stesse regole delle altre (firma prima di leggere, un errore scarta tutto):
```
inp 1A2B 3C4D etichetta    (VID:PID USB di un dispositivo noto per barare)
inc 2341 etichetta         (VID di un chip programmabile che può fingere un mouse)
```
I nomi e gli ID stanno solo nell'elenco (dati), mai nel codice.

## 3. Tempi e movimento (dal Desktop, D197)
La sessione 0 non riceve l'input e non c'è più un aiutante. In modalità torneo li misura il Desktop
(`desktop/iyokai_desktop/ac_input.py`) nella sessione dell'utente: Raw Input con `RIDEV_INPUTSINK` **solo** su mouse
(1/2), joystick (1/4) e gamepad (1/5) per 10 secondi. La tastiera non si registra. Dei mouse si usa lo spostamento
relativo, mai i pulsanti; dei controller solo l'istante del rapporto. Il Desktop manda una struttura fissa
(`IYAC_AIN_RISULTATO`) con `INPUT <dati>`; il servizio la controlla con `IyacAinConvalida` (forma sbagliata:
`input_dati_desktop_non_validi`). Viene da un programma dell'utente: è un segnale **debole** (D164).

Per dispositivo: rapporti, intervalli (media, coefficiente di variazione, minimo; le pause oltre 100 ms non contano),
tratti (rapporti di movimento con pause sotto 30 ms; si giudicano da 20 rapporti e 50 conteggi), tratti troppo dritti
(corda/percorso ≥ 0,998), tratti con accelerazione costante, scatti isolati, inversioni veloci in meno di 1,5 ms, file di
12 rapporti identici. L'input mandato da un programma (`SendInput`) arriva senza dispositivo e si conta a parte.

| Segnale | Peso | Note |
|---|---|---|
| `input_frequenza_oltre_endpoint` | 25 | rapporti più fitti di quanto l'endpoint permetta (su almeno 500 intervalli) |
| `input_movimento_iniettato` | 20 | almeno 50 movimenti senza dispositivo |
| `input_piu_mouse_attivi`, `input_mouse_e_controller_attivi` | 10 | nello stesso giro |
| `input_movimento_troppo_lineare`, `input_accelerazione_costante`, `input_correzioni_impossibili`, `input_rapporti_identici_di_fila`, `input_tempi_fissi` | 5-10 | **deboli**: valgono al più 20 in tutto e solo insieme a un segnale di un'altra categoria |

## 4. Limiti onesti
- Le soglie del movimento sono **provvisorie**: vanno fissate con mouse veri (125-8000 Hz) e con KMBox/Arduino in
  laboratorio. L'ora del rapporto è quella di arrivo del messaggio, non quella del dispositivo.
- Un dispositivo che copia tutto (ID, stringhe, descrittore, seriale proprio) e muove come una mano si vede solo con
  i confronti tra PC e con segnali non legati all'input.
- Un mouse comandato da un secondo PC tramite un adattatore che passa solo l'USB del mouse vero (senza interfacce in
  più) non lascia tracce di forma: restano il movimento e la frequenza.
- I tablet grafici e i touchpad possono dare `input_piu_mouse_attivi`: per questo pesa poco.

# iYokai AC — laboratorio sulla scheda DMA in prestito

Decisione: D191. Issue: #179. Serve a calibrare DMA_COERENZA.md su una scheda vera.

## 1. Cosa abbiamo
- Una scheda **Artix-7 35T** con un firmware commerciale (pagato più di 800 euro, non 1 a 1), prestata all'owner
  per la ricerca. Secondo chi l'ha prestata funziona ancora oggi su quasi tutti i giochi. Lo verifichiamo noi.
- Accesso tramite Claude Code sul PC dell'owner (Remote Control), quando l'owner lo apre.

## 2. Regole
1. **La scheda non è nostra.** Mai scrivere nella flash e mai riprogrammare l'FPGA. Prima di tutto una **copia**
   della flash in sola lettura, se il cavo JTAG lo permette. Se c'è un dubbio, ci si ferma e si chiede.
2. **PC di laboratorio dedicato:** niente account personali e niente giochi con anticheat. Il nostro driver di
   prova gira con la firma di test accesa, e un anticheat vero potrebbe bannare l'account per questo.
3. Il risultato sono **controlli e profili** per il nostro AC. Il firmware non si copia nel repository, non si
   pubblica, non si modifica, e non si scrive come aggirare altri anticheat.
4. Nel repository vanno solo i **dati di rilevamento** (impronte, valori incoerenti, tempi), mai il bitstream.

## 3. Fasi

### Fase A — dal lato del PC (scatola nera, la più utile)
È esattamente quello che vedrà il nostro AC nei tornei.
1. Elenco dei dispositivi: cosa dice di essere la scheda (ID, classe, driver, problemi).
2. Copia dei 4 KB di configurazione di ogni funzione; catena delle capacità; collegamento visto dalla scheda e
   dalla porta del chipset.
3. Confronto con il **dispositivo vero** che imita: serve lo stesso modello originale, da comprare (pochi euro
   se è una scheda di rete o USB).
4. Domande vere e false, a caso e ripetute (DMA_COERENZA.md 7.3), con il driver e senza.
5. Stato IOMMU del dispositivo, errori, registri AER della porta, registro WHEA.
6. Tempi di risposta alle letture di configurazione, a confronto con il dispositivo vero.

Strumenti: il nostro driver (firma di test), chipsec (Intel, open source) per le copie della configurazione,
Gestione dispositivi, PowerShell.

### Fase B — la scheda in sé (se possibile)
1. Modello della scheda, chip della flash, presenza di JTAG.
2. Copia della flash in sola lettura (openFPGALoader o Vivado Lab).
3. Se il bitstream **non è cifrato**: analisi con gli strumenti pubblici della serie 7 (Project X-Ray) per
   trovare la configurazione del blocco PCIe e i valori copiati dal donatore. Se è cifrato (AES della serie 7) ci
   si ferma qui: la fase A basta per il rilevamento.

### Fase C — prova dei controlli
Il nostro AC gira sul PC di laboratorio con la scheda montata e deve dare l'avviso. Poi gira con il dispositivo
vero montato e **non** deve dare l'avviso. I due risultati vanno in VERIFICA_LIVE.md.

## 3bis. Principio e modo di lavorare (D192)
- **Si cerca la scheda, non il firmware.** I firmware privati sono diversi per ogni lotto: un elenco di firmware
  noti prende solo quelli. I controlli devono prendere **qualunque** FPGA che finge un dispositivo, partendo da ciò
  che tutte hanno in comune: blocco PCIe Xilinx serie 7, Gen2, x1, logica dell'FPGA più lenta e diversa da un chip
  vero, funzione che non fa davvero il lavoro, DMA fuori dall'IOMMU. Gli elenchi di ID e impronte restano solo
  come aiuto in più.
- **Ricerca alla cieca.** Prima di vedere la foto e sapere cosa imita, il nostro scanner valuta **tutti** i
  dispositivi del PC e deve trovare da solo quello falso. Solo dopo si confronta con la risposta vera. È la prova
  che il metodo funziona anche sugli altri firmware.
- **Senza gioco aperto**, nessun altro anticheat in esecuzione.
- **Due momenti, scheda ferma e scheda attiva.** Si misura a scheda collegata ma ferma, e poi mentre il secondo
  PC lancia il suo controllo (letture di memoria tramite la scheda). L'owner dice l'ora di inizio e di fine di
  ogni controllo, così le misure si possono collegare. Da provare in questa fase:
  - letture di memoria in ingresso **per porta del chipset**, con i contatori di prestazioni del processore (Intel
    uncore IIO, AMD Data Fabric) dove ci sono. Un dispositivo che dovrebbe essere fermo e legge memoria di
    continuo si vede **qualunque sia il firmware**;
  - tempi delle domande e domande a caso, a scheda ferma e attiva;
  - errori IOMMU e AER nei due momenti.
- Si lavora **solo** sulla scheda e sulla cartella di lavoro del PC di laboratorio.

## 4. Cosa serve dall'owner
- Un PC Windows 11 da laboratorio con uno slot PCIe libero, la scheda montata e, se c'è, il cavo JTAG/USB della scheda.
- Il nome o la foto della scheda e, se lo sa, quale dispositivo imita il firmware (**dopo** la ricerca alla cieca).
- Il secondo PC con il controllo della scheda, e l'ora di inizio e fine di ogni controllo.
- Remote Control acceso su una cartella di lavoro di quel PC (app desktop di Claude: Impostazioni → Claude Code →
  Remote Control).

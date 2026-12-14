# iYokai AC — schede DMA che fingono un dispositivo vero

Decisione: D189. Issue: #179. Completa MINACCE.md §4-5 e `driver/pci.c`.

## 1. L'idea
Una scheda DMA (FPGA) con firmware custom si presenta come un dispositivo vero: scheda di rete, audio, NVMe,
controller USB e così via. Copia gli ID e spesso i primi 256 byte dello spazio di configurazione. Quasi sempre
però **non fa davvero il lavoro** di quel dispositivo: mancano registri, capacità, funzioni che il driver vero si
aspetta. Non basta quindi guardare gli ID: si controlla che **tutto il dispositivo** sia coerente con quello che
dice di essere. Così si prendono anche i firmware custom privati, non solo quelli pubblici.

Oggi `pci.c` legge ID, stato del driver e i primi 256 byte. Quello che segue si aggiunge.

## 2. Controlli (dal più sicuro al più delicato)

### 2.1 Il collegamento visto dall'altra parte (forte)
- Ogni dispositivo PCIe è collegato a una porta (root port o switch). La porta ha i **suoi** registri di stato del
  collegamento: velocità e larghezza negoziate, stato del link. **La scheda non può falsarli**: stanno nel chipset.
- Si confronta ciò che dice il dispositivo (Link Capabilities/Status) con ciò che vede la porta sopra, e tutti e
  due con il profilo del dispositivo vero. Un «NVMe Gen4 x4» collegato in Gen2 x1, la velocità tipica delle FPGA
  economiche, è incoerente.
- Si controllano anche lo slot (Slot Capabilities della porta) e la posizione nell'albero: un dispositivo
  integrato che compare dietro uno slot aperto è incoerente.

### 2.2 Lo spazio di configurazione completo (forte)
- Si leggono **tutti i 4 KB** (spazio esteso) tramite il bus driver, come oggi per i primi 256 byte.
- Catena delle capacità: Power Management, MSI/MSI-X, PCI Express, e le estese (AER, numero di serie del
  dispositivo DSN, LTR, L1 PM Substates, Resizable BAR, SR-IOV, capacità del produttore).
- Il profilo di riferimento per ogni `VID:DID:SubSys:Rev` dice quali capacità ci sono, in che ordine e con quali
  valori fissi. Capacità mancanti, in ordine diverso, valori impossibili (DSN tutto zero, AER senza errori mai
  registrabili, MSI-X con tabella fuori dal BAR) sono incoerenze.

### 2.3 La funzione esiste davvero (forte, solo spazio utente)
Un dispositivo vero con il suo driver crea la sua **funzione** in Windows. Si controlla che ci sia:
- scheda di rete → adattatore di rete con MAC, stato del collegamento e statistiche che si muovono;
- NVMe/AHCI → disco con modello, seriale e firmware (`IOCTL_STORAGE_QUERY_PROPERTY`);
- audio HD → dispositivo audio con endpoint;
- controller USB → hub radice con le sue porte;
- scheda video → adattatore video;
- monitor → l'EDID del monitor arriva dalla scheda video, non dal bus PCI. Un «monitor» sul bus PCI è già un
  controsenso.
Dispositivo con ID di una classe per cui Windows ha sempre il driver, ma **senza driver** o con il driver in errore
(codice 10, 43): segnale. Driver caricato ma **funzione assente**: segnale forte.

### 2.4 Gli errori dell'IOMMU (forte)
- Con Kernel DMA Protection accesa, un dispositivo che legge memoria che non gli è stata data provoca un errore di
  rimappaggio. Si contano gli errori **per dispositivo** (bus/dispositivo/funzione) durante la sessione.
- Una scheda DMA che legge la memoria del gioco li fa di continuo, se l'IOMMU è acceso. Per questo nei tornei
  conta anche il requisito «Kernel DMA Protection accesa».

### 2.5 I registri di identità nel BAR (delicato, solo dispositivi senza driver)
- Ogni classe ha registri fissi in testa al BAR: NVMe `CAP`/`VS`, xHCI `CAPLENGTH`/`HCIVERSION`, AHCI `CAP`/`VS`,
  audio HD `GCAP`/`VMIN`/`VMAJ`, schede Intel `STATUS`. Un dispositivo vero risponde con valori validi; una FPGA che
  non li implementa risponde zeri, tutti uno o l'eco dell'indirizzo.
- Regole di sicurezza:
  - **solo lettura**, poche parole a 32 bit, **solo** su dispositivi **senza driver** e in stato D0;
  - mai su dispositivi con un driver: lì ci pensa 2.3;
  - mai dimensionare i BAR scrivendo tutti uno, mai scrivere nello spazio di configurazione, mai accendere la ROM.
- Da provare con Driver Verifier e su dispositivi veri in risparmio energetico prima di accenderlo.

### 2.6 Tempi di risposta (debole)
- Le FPGA rispondono alle letture di configurazione con tempi diversi da un chip vero. Si misura la media su molte
  letture. È solo un segnale di contorno: dipende dal chipset e dal carico.

## 3. Il profilo di riferimento
- Per ogni `VID:DID:SubSys:Rev`: capacità, collegamento atteso, BAR (dalle risorse assegnate da Windows), funzione
  attesa, registri di identità.
- Si costruisce dai **PC dei giocatori** (la maggioranza dei dispositivi uguali è vera) e dai **dispositivi
  comprati per il laboratorio**. Il server tiene i profili, il driver manda solo i dati grezzi.

## 4. I firmware «1 a 1»
- Un firmware che copia tutto (spazio completo, registri, funzione che lavora davvero) non si distingue dal
  dispositivo vero guardando il dispositivo. Come dice l'owner, è un caso a parte.
- Restano però due prese anche per questi:
  1. **Valori unici copiati.** Per copiare 1 a 1 si parte da un dispositivo vero e se ne copiano anche il numero di
     serie (DSN) e il MAC. Lo stesso DSN o MAC visto su **PC diversi** di giocatori diversi è un clone. Il
     confronto lo fa il server.
  2. **Collegamento e IOMMU** (2.1, 2.4): la porta sopra e gli errori di rimappaggio non dipendono dal firmware.

## 5. Cosa si fa con i segnali
Punteggio per dispositivo, mostrato ai moderatori con i dati che lo spiegano. Nessuna decisione automatica (D164).
I profili nuovi o rari (hardware appena uscito) valgono come «da verificare», non come incoerenza.

## 6. Prove necessarie
1. Profili di 20-30 dispositivi veri comuni (schede di rete Intel/Realtek, audio, NVMe, USB) su almeno 3 schede madri.
2. Schede FPGA da laboratorio con firmware pubblici e uno custom nostro che imita un dispositivo vero al 90%:
   devono essere prese tutte.
3. Driver Verifier sulle letture dello spazio esteso e dei registri del BAR.

## 7. Dopo le note dell'owner (07/12/2026, D190)

### 7.1 Le schede vere sono quasi tutte Artix-7 su PCIe x1
- Le schede più usate sono FPGA Xilinx **Artix-7 35T/75T/100T** su slot **x1**. Il blocco PCIe integrato
  della serie 7 arriva al massimo a **Gen2**, e con un collegamento x1.
- Conseguenza 1: chi copia un dispositivo deve scegliere un donatore che **davvero** va a Gen2 x1 o meno
  (schede di rete Realtek/Intel I210-I211, controller USB ASMedia, Wi-Fi, schede audio). Questi modelli hanno
  la **priorità** nei profili di riferimento e nei controlli attivi.
- Conseguenza 2: il blocco PCIe Xilinx ha **valori di fabbrica** propri (disposizione delle capacità, latenze di
  uscita da L0s/L1, dimensione massima del payload, intervalli del completion timeout, capacità che non supporta).
  Si fa un profilo «blocco Xilinx serie 7» dal manuale **PG054** e da schede di laboratorio. Un dispositivo che
  dichiara un'altra marca ma porta le impronte del blocco Xilinx è incoerente.

### 7.2 Leggere tutto
- Lo spazio di configurazione PCIe è al massimo 4 KB **per funzione**. «Tutto» quindi vuol dire:
  - i 4 KB di **ogni funzione** (0-7) e di ogni funzione virtuale, se ci sono;
  - **tutti i BAR** per intero (solo dispositivi senza driver);
  - la ROM e il VPD (solo dispositivi senza driver).
- Molti firmware gratuiti sbagliano già nei primi 4 KB. Quelli migliori li copiano bene ma non hanno il resto
  dietro (BAR vuoti, ROM assente, funzioni in più che rispondono male).

### 7.3 Domande vere e false, a caso e ripetute
- **Dispositivi con driver:** si passa dal driver, con richieste vere che hanno un **effetto misurabile**:
  - NVMe: Identify, pagine di log; si legge un file a caso e il contatore «dati letti» del disco deve salire
    di quanto previsto; temperatura e ore di accensione che si muovono;
  - rete: si manda traffico a caso e i contatori della scheda devono salire di quel tanto;
  - audio: si apre un flusso muto e l'orologio del dispositivo deve avanzare con la sua deriva di quarzo, non
    con l'orologio di sistema;
  - USB: le porte dell'hub radice e i dispositivi collegati.
  
  Richieste **false** (comando inesistente, campo non valido, pagina di log che non esiste): un dispositivo vero
  risponde con l'errore previsto dalla norma, un falso risponde a caso o «tutto bene».
- **Dispositivi senza driver:** domande dirette su configurazione e BAR, comprese le **scritture di prova**:
  - scrivere su un campo di sola lettura (deve restare uguale);
  - scrivere su un campo scrivibile e senza effetti, poi rileggere e **rimettere il valore di prima**.
  
  Mai su dispositivi con driver, mai su registri che accendono, spengono o resettano il dispositivo.
- **Domande a caso nel tempo:** registro, dimensione, file, pacchetto e momento sono scelti a caso, più volte
  per sessione. Si confronta ogni risposta con la norma e con le **risposte di prima** dello stesso dispositivo:
  un falso che la prima volta risponde giusto e poi risponde «simile ma diverso» si tradisce.

### 7.4 Errori dell'IOMMU che spariscono
- **Limite importante:** Kernel DMA Protection protegge di serie le **porte esterne** (Thunderbolt, USB4) e i
  dispositivi il cui driver accetta il rimappaggio. Una scheda in uno **slot interno** senza driver spesso **non
  passa dall'IOMMU**: legge senza fare errori. Spiega le configurazioni senza errori viste dall'owner.
- Quindi:
  - si legge **per ogni dispositivo** se è sotto rimappaggio. Un dispositivo che non lo è e può fare DMA è già
    un segnale, a prescindere dagli errori;
  - capacità **ATS** dichiarata da un dispositivo che non la dovrebbe avere: con ATS un dispositivo può mandare
    indirizzi già tradotti e saltare il controllo;
  - **ID del richiedente falsato:** la scheda si spaccia per un altro dispositivo che ha già i permessi. Si
    vedono errori attribuiti a un dispositivo che non fa DMA in quel momento;
  - si leggono a **intervalli casuali**, solo in lettura, i registri di errore del VT-d/AMD-Vi e lo stato AER
    della **porta del chipset**. Restano segnati finché Windows non li gestisce, e Windows li scrive nel registro
    WHEA. Un errore che sparisce dai registri **senza** voce WHEA vuol dire che qualcuno l'ha cancellato: segnale
    forte.

### 7.5 Cloni 1 a 1 con donatore lontano
Il controllo dei doppioni (§4) vale solo se donatore e clone, o due cloni, passano dalla nostra rete. Per il
caso «donatore cinese, clone usato in Italia»:
- i cloni si vendono a **lotti** con gli stessi valori del donatore: più compratori nella nostra rete con lo
  stesso seriale bastano;
- **coerenza dell'identità con il produttore**: il MAC deve avere il prefisso (OUI) della marca, il DSN il formato
  EUI-64 del produttore, il seriale NVMe il formato della marca;
- il clone deve **fare davvero il lavoro** (7.3): una «scheda di rete» mai collegata, senza traffico, in un PC
  che usa un'altra scheda, che però risponde a tutto, è sospetta se unita agli altri segnali.

Limite onesto: un clone 1 a 1 che fa davvero il lavoro del donatore e ha valori unici suoi resta il caso più
difficile. Contro di lui valgono solo i segnali che non dipendono dalla scheda (7.4, firmware SMM, overlay).

### 7.6 Cosa fa il codice (AC6)
- **Driver** (`driver/iommu.c`, `IOCTL_IYAC_GET_IOMMU`): trova le unità nelle tabelle ACPI DMAR (Intel) e IVRS (AMD),
  mappa la pagina dei registri in **sola lettura e non in cache**, legge poche parole dentro `__try` e smappa
  subito. Intel: CAP, GSTS (rimappaggio acceso), FSTS, FECTL e la metà alta dei registri d'errore pieni (sorgente,
  motivo, bit F/T; mai l'indirizzo). AMD: testa (0x2010), coda (0x2018) e stato (0x2020) del registro eventi; 0x2000/0x2008 sono il buffer dei comandi e non si leggono. Non scrive mai. Basi sotto 1 MB,
  non allineate o dentro la RAM si rifiutano. Con un hypervisor (VBS) non legge nulla e lo dice.
- **Servizio** (`servizio/dma.c`, `dma_analisi.c`): solo a torneo aperto, a intervalli casuali (20–119 s), confronta
  due letture e il numero di voci WHEA del registro System. Segnali: `iommu_errore_cancellato_senza_whea` (forte),
  `iommu_errore_da_id_inesistente`, `iommu_errori_nella_sessione`, `identita_mac_locale`.
- **Identità** (sezione `identita` del rapporto): DSN dei dispositivi PCIe, MAC fisici, seriali dei dischi, sempre e
  solo come **SHA-256** con il modello come prefisso, più OUI, formato e «DSN fatto dal MAC».
- **Server** (`core/ac_confronti*.py`, tabella `ac_confronti`, migrazione 1080): stesso DSN, MAC, seriale del disco
  o del dispositivo di input su persone diverse (cloni 1 a 1, solo se il modello ha di solito valori unici); OUI
  insolito per il modello; DSN non fatto dal MAC dove il modello lo fa sempre. Le maggioranze imparano solo dai
  rapporti puliti; le soglie sono provvisorie e in un solo punto.
- **Privacy dei cloni:** lo SHA-256 di un MAC o di un seriale si inverte provando tutti i valori (un MAC con OUI noto
  ha solo 24 bit liberi). Per questo il server non salva né confronta mai lo SHA-256 ricevuto: lo trasforma in
  HMAC-SHA256 con una chiave segreta sua (`AC_CONFRONTI_CHIAVE`, solo nel `.env`, almeno 32 caratteri). L'HMAC è
  sempre uguale per lo stesso valore, quindi il confronto tra persone funziona. Senza chiave i confronti dei cloni
  sono spenti (un avviso nel log, nessun valore).

Limiti onesti: il rimappaggio **per dispositivo** non è ancora letto (serve la tabella di contesto, in memoria
fisica: più delicato); con VBS attivo i registri non si leggono; che Windows scriva sempre una voce WHEA per ogni
errore dell'IOMMU va **provato in laboratorio** prima di dare peso pieno al segnale; su AMD per ora si guarda solo se
il registro eventi si muove. I confronti valgono solo dopo molti rapporti nella rete.

## 8. Avvisi e ban (D190)
- Nessun ban automatico. Ogni segnale diventa un **avviso** per amministratori e moderatori del server o del
  torneo, salvato nello **storico** del giocatore.
- Ban **globale** su tutta la rete iYokai, annunciato dal bot, solo quando il caso è **certo**: prova
  confermata da una persona dello staff iYokai, non dal solo punteggio. Il ban segue le regole di D183/D184.

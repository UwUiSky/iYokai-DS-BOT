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

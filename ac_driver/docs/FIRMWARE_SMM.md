# iYokai AC — cheat nel firmware (SMM / BIOS modificato)

Disegno delle difese contro i cheat che girano nel firmware della scheda madre (BIOS/UEFI flashato che usa la
System Management Mode), come quello segnalato all'owner con il nome «K2Mobo» (schede Gigabyte, modello non noto).
Decisione: D187. Issue: #179.

**Stato delle informazioni:** su «K2Mobo» non abbiamo un campione né una fonte pubblica verificata. Tutto ciò che
segue vale per **qualunque** cheat in SMM, non per uno in particolare. Le soglie si fissano solo dopo le prove su
schede vere (sezione 6).

## 1. Perché è difficile

- La SMM gira sotto il kernel e sotto l'hypervisor («ring -2»). La sua memoria (SMRAM) non si legge da Windows.
- Si entra in SMM con un'interruzione (SMI). Durante una SMI **tutti i core si fermano**; Windows non lo sa e non
  lo registra.
- Un BIOS modificato può consegnare a Windows tabelle uguali a quelle originali (vedi MINACCE.md §5).

Non si legge quindi il cheat: si leggono le **tracce** che lascia. Servono tre cose: le SMI che fa, il tempo che
ruba e le protezioni che deve spegnere per esistere.

## 2. Segnali (dal più forte al più debole)

### 2.1 Conteggio delle SMI
- **Intel:** `MSR_SMI_COUNT` (0x34), sola lettura, conta le SMI dall'accensione. Si legge su ogni core all'avvio
  della sessione e ogni 10 s.
- **AMD (Zen):** nessun MSR dedicato. Si usa il contatore di prestazioni «SMI ricevute» (evento `LsSmiRx`, 0x2B
  nella PPR; **da confermare per ogni famiglia**). Si programma solo se il contatore è libero e si rimette com'era.
- Un cheat che legge la memoria del gioco deve entrare in SMM spesso (decine o centinaia di volte al secondo) e
  **con cadenza regolare**. Le SMI normali sono poche e irregolari (USB, temperatura, ACPI).
- Si mandano: SMI al secondo (media e massimo) e regolarità degli intervalli (deviazione e picco di frequenza).

### 2.2 Tempo rubato
- Un filo per core, alla priorità più alta consentita per pochi millisecondi, legge il TSC di continuo. Un «buco»
  che compare **sugli stessi istanti su tutti i core** è una SMI.
- Si confrontano il numero dei buchi e la crescita del contatore SMI (2.1). Si misura anche quanto dura un buco:
  una SMI che lavora (copia memoria, calcola) dura molto più di una normale.
- Contro un TSC riscritto dalla SMM: confronto con una seconda sorgente (timer ACPI PM o HPET) e tra i core.
- Con VBS/Hyper-V acceso ci sono buchi anche per l'hypervisor: per questo si confronta con la stessa
  configurazione (2.6), mai con un numero fisso.

### 2.3 Protezioni del firmware (sola lettura, alla chipsec)
Un BIOS flashato con un cheat in SMM di solito ha le protezioni spente o non bloccate.
- **Intel:** `BIOS_CNTL` (BIOSWE, BLE, SMM_BWP), SPI `HSFS.FLOCKDN` e intervalli protetti PR0-PR4, `SMRAMC.D_LCK`
  e blocco del TSEG, SMRR, `MSR_SMM_FEATURE_CONTROL` (SMM_CODE_CHK_EN e blocco), stato di Boot Guard (MSR 0x13A).
- **AMD:** bit SmmLock di `HWCR` (MSR C001_0015), maschera del TSEG, protezione della ROM SPI. Lo stato di
  Platform Secure Boot non si legge in modo affidabile da Windows: si annota come «sconosciuto».
- Solo letture di registri. **Niente scritture**, niente letture del contenuto della flash in questa fase.

### 2.4 Avvio misurato (TPM)
- Log TCG di Windows e **quote del TPM** firmato (PCR 0-7). Il PCR 0 è l'impronta del codice del firmware.
- Il server tiene le impronte buone per **modello di scheda + versione del BIOS** (raccolte dai PC dei giocatori
  e dai BIOS ufficiali). Un PCR 0 mai visto su un modello noto è un'anomalia.
- Limite onesto: senza Boot Guard (Intel) o PSB (AMD) è il BIOS stesso a misurarsi e può mentire. Per questo
  si manda anche lo stato di Boot Guard/PSB e il server pesa il segnale di conseguenza.

### 2.5 Protezioni di Windows contro la SMM
- `Win32_DeviceGuard`: Secure Launch (System Guard) e protezione/misura della SMM attive.
- Tabella ACPI **WSMT** e i suoi tre bit (buffer fissi, puntatori annidati, risorse di sistema).
- Con **Secure Launch + protezione della SMM** (Intel PPAM / AMD SMM Supervisor) la SMM non può leggere la
  memoria di Windows: è l'**unica difesa vera**, non un indizio. Un torneo di livello alto può chiederla come
  **requisito d'ingresso** su hardware che la supporta (requisito, non punizione).

### 2.6 Eventi di contorno (deboli, solo insieme agli altri)
- ETW `Microsoft-Windows-WHEA-Logger` (errori corretti della CPU, AER PCIe), errori del rimappaggio DMA (IOMMU),
  eventi di alimentazione e residenza negli stati C (APERF/MPERF incoerenti col tempo passato).
- Si mandano i **conteggi** nella sessione, non i dettagli. Da soli danno troppi falsi allarmi.
- SMBIOS tipo 0 (produttore, versione e data del BIOS) confrontato con l'elenco dei BIOS ufficiali del modello.

## 3. Falsi allarmi noti

- Programmi del produttore (RGB, ventole, overclock: per Gigabyte ad esempio RGB Fusion, EasyTune) che usano le
  SMI tramite la porta 0xB2. Si annota quali programmi del produttore girano, solo il nome.
- Emulazione USB legacy, sensori di temperatura, BIOS beta ufficiali.
- Per questo il confronto è sempre con PC uguali (stesso modello, BIOS, CPU, VBS sì/no), mai con una soglia fissa.

## 4. Cosa si fa con i segnali

- Nessuna decisione automatica su una persona (D164). Il server calcola un **punteggio di rischio firmware** e lo
  mostra ai moderatori del torneo con i dati che lo spiegano.
- Il torneo può chiedere come requisito: protezioni bloccate (2.3), Secure Launch + protezione della SMM (2.5).
  Chi non li ha non entra in quel torneo, senza accuse.
- Tutto si raccoglie solo a torneo aperto e col consenso (D172).

## 5. Dove sta il codice

- **Driver:** nuovo `driver/smm.c` con letture di MSR e registri PCI del chipset, campionamento del TSC.
  È poco codice e cambia raramente: il driver resta piccolo (D172).
- **Servizio in spazio utente:** quote del TPM (TBS), log TCG, `Win32_DeviceGuard`, ETW, SMBIOS tipo 0.
  Si rifà a ogni scaricamento (D172).
- **Server:** database delle impronte per modello/BIOS, distribuzioni delle SMI, punteggio.

## 6. Prove necessarie prima di fissare le soglie

1. Almeno due schede Gigabyte dello stesso modello: una col BIOS ufficiale, una con BIOS modificato (meglio se
   il cheat vero). Misure a riposo e in gioco, con VBS acceso e spento.
2. Schede Intel e AMD di altri produttori, per i valori normali di SMI al secondo e di tempo rubato.
3. Driver Verifier sulle nuove letture; prova che le letture di MSR non disponibili degradano a «sconosciuto»
   senza schermata blu.
4. Audit esterno della parte nuova insieme al resto (MINACCE.md §6).

## 7. Cosa dice la pagina pubblicitaria di K2Mobo (letta il 07/12/2026)

Fonte: immagine della pagina mandata dall'owner. Sono affermazioni del venditore, non verificate.

- **Scheda già preparata e venduta pronta**: il BIOS modificato arriva di fabbrica. Il venditore deve usare modelli
  dove può riflashare il BIOS senza che il controllo hardware lo blocchi (Boot Guard non attivo). Quindi: elenco
  dei modelli Gigabyte con Boot Guard spento, e per quei modelli l'impronta del firmware (2.4) confrontata con gli
  altri PC con **la stessa versione dichiarata** del BIOS. La scheda preparata dichiara una versione ufficiale ma
  ha un'impronta diversa dalla maggioranza.
- **«Un collegamento: doppio clic, gioca, chiudi» e «gli aggiornamenti arrivano come un normale programma»**:
  smentisce il «nessuna traccia di file». **C'è un programma in Windows** che parla con la SMM. È il punto debole.
  Da Windows, senza driver, un programma può far entrare la SMM in pochi modi:
  - **variabili UEFI** (`SetFirmwareEnvironmentVariable`): su quasi tutte le schede la scrittura passa dalla SMM.
    Serve il privilegio `SeSystemEnvironmentPrivilege` (amministratore);
  - **metodi ACPI/WMI** del produttore che dentro fanno una SMI (porta 0xB2);
  - **casella in memoria**: il programma scrive un segno nella sua memoria e la SMM, svegliata da un timer, la cerca.
- **«Nessun overlay, nessun secondo schermo»**: se non disegna, è un aiuto alla mira o un radar mostrato dal
  programma stesso. Un aiuto alla mira dalla SMM passa dall'emulazione legacy di tastiera e mouse (porte 0x60/0x64).

### 7.1 Segnali nuovi che ne vengono
1. **Processi con `SeSystemEnvironmentPrivilege` acceso** durante il torneo (lettura del token dal servizio): un
   programma che non è di Windows né del produttore e accende quel privilegio è un segnale forte.
2. **Variabili UEFI**: elenco a inizio sessione e ogni pochi minuti (`NtEnumerateSystemEnvironmentValuesEx`).
   Variabili con GUID di produttori sconosciuti, o che cambiano spesso durante il gioco.
3. **Sorgenti di SMI accese** (Intel: registro `SMI_EN` nello spazio ACPI PM, in sola lettura: timer SMI software,
   SMI periodiche, USB legacy, TCO; AMD: registri SMI della FCH). Un timer SMI acceso che le schede uguali non hanno.
4. **SMI quando parte il programma**: il conteggio (2.1) è continuo, quindi si vede se le SMI salgono a ritmo
   regolare da un certo momento in poi e si collega al processo nato in quel momento.
5. **Emulazione legacy di tastiera e mouse** attiva e mouse PS/2 presente su schede che di solito non lo
   espongono; dal lato del gioco, analisi dei movimenti (fuori dal driver).
6. **Secure Launch con protezione della SMM**: la pagina dice che il cheat resta con Secure Boot, HVCI, IOMMU e
   firma dei driver accesi (vero: nessuno di quelli guarda la SMM), ma **non nomina** la protezione della SMM.
   Per i tornei di livello alto resta il requisito d'ingresso di 2.5.

### 7.2 Cosa fa il codice (AC6)
- **Impronta del firmware** (`servizio/bios.c`, `bios_analisi.c`, sezione `bios_impronta`): dal log TCG letto con TBS
  si prendono gli eventi del **PCR0** (il codice del firmware misurato all'avvio), senza `EV_NO_ACTION`; per ognuno solo
  il tipo e l'impronta (SHA-256 se c'è, altrimenti SHA-1), mai il contenuto. Lo SHA-256 di questa lista va nel rapporto.
  Log rotto: nessuna impronta e il segnale `bios_log_tcg_non_valido`.
- **Scheda madre** da SMBIOS tipo 2 (produttore e prodotto) e **mouse PS/2** presenti (classe Mouse, ID hardware PNP0Fxx).
- **Server** (`core/ac_confronti*.py`): impronta diversa dalla maggioranza dei PC con la **stessa scheda e la stessa
  versione dichiarata del BIOS** (`bios_impronta_diversa_dalla_versione`); mouse PS/2 o emulazione USB legacy
  (`SMI_EN`, letto dalla sezione `smm`) presenti dove la maggioranza delle schede uguali non li ha
  (`mouse_ps2_insolito_per_la_scheda`, `emulazione_usb_legacy_insolita_per_la_scheda`). Le maggioranze imparano solo
  dai rapporti puliti.

Limiti onesti: un BIOS modificato che misura il codice originale (o un PCR0 falsato da un TPM finto) non si vede con
questo confronto; serve la quote firmata del TPM, ancora da fare (2.4). Alcune schede mettono nel PCR0 dati che
cambiano da PC a PC: le soglie vanno provate con i rapporti veri prima di dare peso al segnale. I portatili con
touchpad PS/2 hanno un «mouse PS/2» vero: per questo conta solo il confronto con le schede uguali.

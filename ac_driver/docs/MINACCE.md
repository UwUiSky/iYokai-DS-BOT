# iYokai AC — modello delle minacce

Decisione D165, SPEC D.18. Da rileggere a ogni cambio del driver, del servizio o del contratto IOCTL.

## 1. Cosa proteggiamo

1. **Il PC del giocatore.** Un driver del kernel firmato è un bersaglio: se avesse una falla, un malware lo
   userebbe per entrare nel kernel («bring your own vulnerable driver»). È il rischio **più grave**: un
   anti-cheat che rende insicuri i PC dei giocatori è peggio di nessun anti-cheat.
2. **La verità del rapporto** che arriva ai moderatori: non deve poter essere inventato, rimandato o cambiato
   per strada.
3. **La privacy del giocatore**: si raccoglie solo ciò che serve, solo durante la sessione accesa da lui.

## 2. Attori

| Attore | Cosa può fare | Cosa vuole |
|---|---|---|
| Malware senza privilegi | codice come utente normale | usare il driver per salire a kernel o SYSTEM |
| Malware o utente amministratore | tutto lo spazio utente, caricare driver firmati | usare il driver come primitiva di lettura/scrittura del kernel |
| Baro con cheat in spazio utente | programmi propri, iniezione nel gioco | non farsi vedere; falsare il rapporto |
| Baro con cheat nel kernel | driver propri (rubati, vulnerabili, test signing) | nascondersi al driver, falsare le letture |
| Baro con hardware DMA | scheda PCIe/FPGA che legge la memoria dall'esterno | non essere visto come dispositivo strano |
| Baro con firmware modificato | BIOS/UEFI o firmware della scheda DMA alterati | far sembrare tutto normale |
| Chi intercetta la rete | legge e cambia il traffico | rimandare o cambiare un rapporto |

## 3. Superficie d'attacco e difese

### 3.1 Device e IOCTL (la parte più importante)

| Minaccia | Difesa |
|---|---|
| Utente normale apre il device | SDDL `D:P(A;;GA;;;SY)`: solo SYSTEM; `FILE_DEVICE_SECURE_OPEN` |
| Un secondo processo SYSTEM usa il device | device esclusivo; ogni IOCTL deve venire dal processo che l'ha aperto |
| Handle duplicato verso un altro processo | il controllo è sul processo richiedente, non sull'handle |
| Apertura dal kernel che salta l'SDDL | le aperture non dallo spazio utente sono rifiutate |
| Buffer corti, lunghi, sbagliati | lunghezze esatte, `Size`/`Version`/`Reserved` controllati, `StartIndex` con tetto |
| Puntatori dallo spazio utente (TOCTOU, letture arbitrarie) | solo `METHOD_BUFFERED`, nessun puntatore nelle strutture |
| Fuga di dati del kernel | uscita azzerata e scritta per intero; nessun indirizzo del kernel (niente `ImageBase`) |
| Ingresso sovrascritto dall'uscita | ingresso copiato in locale prima di toccare l'uscita |
| Primitive pericolose | nessun IOCTL di memoria, mappatura, porte, MSR, caricamento di codice, scrittura sul firmware; test che lo controlla nei sorgenti |
| Esaurimento di risorse | tetti fissi (8 MB per tabella, 64 tabelle, 1024 PCI, 2048 moduli), coda sequenziale |
| Corse tra chiusura e IOCTL | `Opener` e `Protected` sotto mutex; riferimento al processo tenuto fino alla chiusura |

**Un amministratore resta potente**: può diventare SYSTEM e aprire il device. Per questo il device non offre
niente che un SYSTEM non abbia già (solo letture di informazioni che Windows dà anche allo spazio utente, più
l'impronta delle tabelle firmware). Obiettivo: il driver **non aggiunge** poteri a chi lo apre.

### 3.2 Callback di Ob

| Minaccia | Difesa |
|---|---|
| Usata per bloccare altri programmi | agisce solo sul processo del servizio, scelto dal driver (chi ha aperto il device), mai da un PID dato dal chiamante |
| Il servizio non si può più chiudere | lo stop passa dallo SCM; la sessione scade da sola (15 minuti di inattività, 8 ore massimo) |
| Corsa dopo la fine del processo | riferimento al processo fino alla chiusura dell'handle; `ObUnRegisterCallbacks` allo scaricamento |

### 3.3 Pipe del servizio

| Minaccia | Difesa |
|---|---|
| Accesso dalla rete | ACE di negazione per NU, `PIPE_REJECT_REMOTE_CLIENTS` |
| Un altro programma occupa il nome prima | `FILE_FLAG_FIRST_PIPE_INSTANCE`: il servizio si ferma |
| Client finto | percorso dell'eseguibile uguale a quello registrato in HKLM, sessione utente |
| Messaggi enormi o lenti | 70 KB, 10 secondi, una richiesta per connessione |
| Elenco falso | firma ECDSA verificata prima di leggere; formato stretto; tutto o niente |

Limite noto: il controllo del client per PID ha una piccola finestra di riuso del PID; un programma già capace
di iniettarsi nel Desktop può parlare con il servizio. Non è grave: la pipe dà solo rapporti firmati (che il
server controlla) e non comandi pericolosi.

### 3.4 Rapporto

| Minaccia | Difesa |
|---|---|
| Rapporto rimandato | nonce di 64 caratteri scelto dal server per il match |
| Rapporto cambiato per strada | firma ECDSA P-256 sulla riga del rapporto; TLS verso il server |
| Rapporto inventato da un programma senza il servizio | la chiave della macchina non è esportabile (TPM se c'è); il server registra la chiave alla prima sessione |
| Amministratore che usa la chiave per firmare un rapporto falso | **non difendibile del tutto**: un amministratore può chiedere a CNG di firmare. Con il TPM la chiave non si copia altrove, ma si può usare sul posto. Mitigazione: incrocio con segnali del server (storico, cambi di chiave, attestazione TPM in una fase futura). |

## 4. Cosa il driver **può** rilevare (onestamente)

- Test signing acceso, debug di avvio, debugger del kernel attivo, HVCI spento, Secure Boot spento o in
  SetupMode, Kernel DMA Protection spenta, firmware che non dichiara un IOMMU (niente DMAR/IVRS).
- Schede PCIe con vendor/device ID noti di schede da DMA (firmware di serie o configurazioni pubbliche),
  produttori di FPGA, dispositivi senza driver, incoerenze tra ID hardware e spazio di configurazione,
  configurazioni strane (bus master senza BAR, sottosistema vuoto, classe non assegnata).
- Driver vulnerabili noti caricati (se l'impronta del file è nell'elenco).
- Tabelle SMBIOS/ACPI diverse da quelle note per quel modello e quella versione del BIOS (quando il server avrà
  il database delle impronte), e differenze tra la vista del kernel e quella dello spazio utente.
- Tentativi di aprire con diritti pericolosi il processo del servizio.

## 5. Cosa il driver **non può** rilevare (onestamente)

- **Schede DMA con firmware falsificato bene**: una FPGA che copia ID, sottosistema, classe, BAR e capacità di
  una scheda vera (es. una scheda di rete) appare come quella scheda. Nessun driver lo vede con certezza.
- **BIOS/UEFI modificato** che consegna a Windows tabelle uguali a quelle originali, o un firmware che
  nasconde un dispositivo: le impronte tornano giuste.
- **Cheat nel kernel caricato prima di noi** (driver vulnerabile, test signing, bootkit, hypervisor): può
  falsare le nostre letture, togliere le nostre callback, filtrare `IRP_MN_READ_CONFIG` (lo mandiamo in cima
  alla pila, quindi un filtro sotto di noi può cambiare i dati), cambiare le risposte di
  `ZwQuerySystemInformation`. Possiamo solo **segnalare le condizioni** che lo rendono facile (test signing,
  HVCI spento, driver vulnerabili noti).
- **Hypervisor maligno** (sotto Windows): vede e cambia tutto ciò che vediamo.
- **Secondo PC** (DMA verso un'altra macchina, cattura video esterna, radar visivi): fuori dal PC del giocatore.
- **Cheat in spazio utente dentro il gioco**: questo driver non guarda la memoria del gioco (per scelta: niente
  letture di memoria di altri processi). È compito di altri strumenti o del server del gioco.
- **Kernel DMA Protection accesa ma IOMMU configurato male dal firmware**: lo stato dice «accesa».
- Il driver lavora **solo durante la sessione**: ciò che succede prima o dopo non lo vede.

In breve: il driver **alza il costo** del cheat hardware e del cheat kernel economico, e dà ai moderatori
indizi verificabili. **Non dà certezze** e non va presentato come prova unica per una squalifica.

## 6. Rischi residui da far verificare all'audit esterno

1. `IRP_MN_READ_CONFIG` mandato a pile di altri driver: comportamento con device in rimozione o in risparmio
   energetico. Da provare con Driver Verifier e con dispositivi collegati/scollegati (Thunderbolt) durante la
   lettura.
2. `ObReferenceObjectByName` e `IoDriverObjectType` presi con `MmGetSystemRoutineAddress` (esportazioni non
   dichiarate negli header) e `SystemDmaGuardPolicyInformation` (classe non documentata): un cambio di Windows
   può farli fallire; il codice deve degradare senza errori (campo «sconosciuto»).
3. Correttezza della callback di Ob con handle duplicati e con processi protetti (PPL) di Windows.
4. Il servizio in C: parser dell'elenco, gestione della pipe, costruttore JSON (overflow, escape).
5. Coerenza delle impronte SMBIOS tra kernel e spazio utente (in teoria uguali: da confermare nella VM,
   altrimenti il segnale `smbios_diverso_tra_kernel_e_utente` darebbe falsi allarmi).

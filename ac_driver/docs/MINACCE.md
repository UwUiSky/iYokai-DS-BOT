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
| Un altro programma occupa il nome prima | `FILE_FLAG_FIRST_PIPE_INSTANCE` sulla prima istanza: se il nome è già preso il servizio si ferma |
| Il nome resta libero tra un client e l'altro (pipe finta che ruba la richiesta del Desktop) | la prossima istanza nasce **prima** di servire quella corrente: c'è sempre un'istanza in attesa, al massimo 2. Gli utenti non hanno `FILE_APPEND_DATA` (= crea istanza) nell'ACL: non possono aggiungere istanze loro |
| Servizio finto che risponde al Desktop | il Desktop apre la pipe con `CreateFileW` e `SECURITY_SQOS_PRESENT \| SECURITY_IDENTIFICATION` (il server non può impersonarlo) e la usa solo se `GetNamedPipeServerProcessId` è il PID del servizio `iYokaiAC` letto dallo SCM |
| Client finto | percorso dell'eseguibile uguale a quello registrato in HKLM, sessione utente |
| Comandi pericolosi dalla pipe (aprire o chiudere il torneo, riavvio, sonde spente, pulizia, fine, gioco 0) | solo con un messaggio **firmato dal server** (ECDSA P-256, D210): azione, torneo, build, impronta della chiave della sessione, scadenza e sfida monouso del servizio (`TORNEO sfida`). «Torneo aperto» si salva insieme al messaggio e si ricontrolla a ogni lettura. Il riavvio vuole anche la sessione console attiva |
| Messaggi enormi o lenti | 70 KB, 10 secondi, una richiesta per connessione |
| Elenco falso o vecchio | firma ECDSA verificata prima di leggere; formato stretto; tutto o niente. Un elenco più vecchio di quello in uso (o dell'ultima data in HKLM) si rifiuta: stato «vecchio», resta quello di prima |
| Pacchetto del torneo che fa partire un eseguibile qualsiasi | l'installazione accetta solo `%ProgramFiles%\iYokai\iYokai.exe` (Desktop e `installa.ps1`) |

Limiti noti: il controllo del client per PID ha una piccola finestra di riuso del PID; un programma già capace di
iniettarsi nel Desktop può parlare con il servizio. Non è grave: i comandi pericolosi vogliono la firma del server,
e i rapporti li giudica il server.

### 3.4 Rapporto

| Minaccia | Difesa |
|---|---|
| Rapporto rimandato | nonce di 64 caratteri scelto dal server, monouso |
| Rapporto cambiato per strada | firma ECDSA P-256 sulla riga del rapporto; TLS verso il server |
| Rapporto inventato da un programma senza il servizio | la chiave del torneo nasce a ogni sessione nel TPM, **mai esportabile**, ed è **certificata dalla AIK** attivata con l'EK (TPM2_Certify con il nonce del rapporto, W1). Il server dice «attestata» solo con la catena intera: certificato EK fino a una radice del costruttore, AIK attivata (MakeCredential/ActivateCredential), quote dei PCR su H(nonce ‖ H(corpo del rapporto)), chiave certificata uguale a quella registrata. Altrimenti `tpm_non_attestato` per lo staff |
| Segreto della build estratto dal programma | dice solo **quale build** è (firma della sessione e delle domande); non prova che il PC è a posto e non rende un rapporto «attestato» |
| Stato del servizio diverso dal torneo vero | il server confronta ogni rapporto con il torneo (aperto, sonde accese, ultimo elenco pubblicato): segnale `stato_torneo_diverso`. W4 è attivo da solo: data e impronta dell'ultimo elenco si ricavano dal file firmato che il bot serve (`AC_ELENCO_FILE`); `AC_ELENCO_ULTIMO` serve solo se il file manca. Un Desktop che non manda l'elenco, o un servizio che lo rifiuta, lascia `elenco` assente o `vecchio` nel rapporto e lo staff riceve il segnale |
| Un PC che firma per un altro (relay) o PC cambiato a metà | segnali per lo staff: stessa EK attivata da due persone in tornei aperti (`ek_condivisa`), EK o identificativi del PC cambiati da quando c'è la build del torneo (`hwid_cambiati_in_torneo`), domanda a sorpresa giusta ma oltre 5 secondi (`risposta_lenta`) |
| Amministratore che usa la chiave per firmare un rapporto falso | **non difendibile del tutto**: un amministratore può chiedere al TPM di firmare (anche la quote) con la chiave che è lì. Il TPM garantisce che la chiave non si copia altrove e che i PCR dicono come è partito il PC (firmware, boot manager, Secure Boot), **non** cosa fa dopo lo spazio utente o un driver caricato più tardi. Mitigazione: incrocio con i segnali del server e lo staff che decide |

Cosa copre il TPM, in breve: che la chiave del torneo vive in **quel** chip (non in un emulatore, se l'EK sale a un
costruttore noto) e che quel chip ha visto un certo avvio. Non copre: un cheat nel kernel dopo l'avvio, una scheda DMA
che imita bene un dispositivo vero, un secondo PC. Un client sul PC del giocatore non può essere perfetto: chi controlla
la macchina può sempre mentire su ciò che il TPM non misura. Per questo tutto quello che arriva dal PC resta un
**segnale per lo staff**, mai un ban automatico (D164, D190, D210). Fa eccezione l'hardware di chi il proprietario ha già bannato (D232).

### 3.4-bis Il PC che si finge un altro (D231, D232)

| Minaccia | Difesa | Cosa resta |
|---|---|---|
| TPM cambiato, Windows formattato, tutti i seriali falsificati | stessi modelli con seriali tutti nuovi; ore, accensioni e scritture del disco NVMe che continuano; ore di vita firmate dal TPM contro quelle del disco; troppi TPM per una persona | chi cambia anche disco e modelli, cioè un PC davvero diverso: lo ferma il ban sull'account |
| Seriali falsi nel BIOS o nel monitor | il processore dichiarato da SMBIOS si confronta con CPUID; EDID con somma di controllo sbagliata o sostituito dal registro | un falso fatto bene su valori che non hanno un secondo riscontro |
| Fuser: il disegno del cheat arriva da un secondo PC dentro il cavo del monitor (D235) | stesso monitor con un'altra identità, nome o risposta DDC diversi dagli altri dello stesso modello, EDID sostituito nel registro (`FUSER_SCHERMO.md`) | un fuser che copia tutto e inoltra il DDC, o usato già dalla prima partita |
| Bannato che torna con un PC nuovo | il ban è sull'account: il PC nuovo entra subito nel ban | |
| Bannato che torna con un account nuovo | pezzi in comune e indirizzo di rete già visto | account, PC e rete tutti nuovi insieme: per il bot è una persona nuova |
| Desktop modificato che salta il controllo del PC | segnale `pc_non_controllato` dopo 10 minuti, e lo stesso controllo a ogni rapporto del match | |
| Qualcuno manda i seriali di un altro per farlo bannare | servono i seriali veri di almeno due pezzi e una sessione firmata dal servizio; il proprietario può sbloccare | un amico con accesso al PC della vittima |

### 3.5 Driver: correzioni della caccia SC4 (dicembre 2026, #150 #179)

| Minaccia | Cosa copre adesso | Cosa resta |
|---|---|---|
| `GET_EVENTS` con la pagina dell'uscita fuori (poca memoria, Driver Verifier): schermata blu 0xA/0xD1 (SC4-1) | sotto lo spinlock si copia solo nella pagina di appoggio non paginata del registro (una lettura alla volta, `FAST_MUTEX`); l'uscita si scrive dopo il rilascio. Test con lo stub che toglie l'accesso al pool paginato a DISPATCH_LEVEL | prova con Driver Verifier «IRQL checking» su Windows (`SC-AC-DRIVER`) |
| Una FPGA mette il suo BAR sopra i registri di un altro dispositivo (TPM, NIC con registri «letti = azzerati») e il driver li legge (SC4-3) | 16 byte letti solo se il BAR sta tutto in un descrittore di memoria della boot config grezza di QUEL dispositivo; si mappa l'indirizzo del descrittore tradotto; mai nella finestra della piattaforma (0xFEC00000-4 GB: IOAPIC, HPET, TPM, LAPIC, flash); mai nella boot config di un altro dispositivo PCI (i bridge si saltano). Se no nessuna lettura e `IYAC_PROBE_BAR_OUT_OF_RESOURCES` («bar_fuori_risorse» per lo staff) | risorse di dispositivi ACPI fuori da quella finestra e risorse ridistribuite dopo l'avvio (allocate diverse dalla boot config): non confrontate. Il bit diventa il segnale `bar_fuori_risorse` (peso 40) |
| Un errore di `IoGetDeviceProperty` (dispositivo in rimozione, risorse) scambiato per «senza driver»: sonda e scrittura di 0x0D su un dispositivo che ce l'ha (SC4-4) | «senza driver» solo con `STATUS_OBJECT_NAME_NOT_FOUND`; ogni altro esito vale «ha un driver» e non si tocca | — |
| DLL del cheat in `X:\Windows\System32` su chiavetta, ISO montato, `\Device\Mup`, `\??\C:` ridefinito o in una sottocartella scrivibile (spool\drivers\color, Tasks, Temp, MachineKeys, Tracing, ...) che non entra nel registro; DLL vista prima in un altro processo che non compare nel gioco (W3) | «cartella di Windows» solo con `\SystemRoot\` o con il volume di sistema ESATTO e la cartella di Windows, risolti all'avvio da `\SystemRoot` seguendo i collegamenti (`IYAC_LOG_SYSTEM_VOLUME`; senza, ogni immagine su un volume si registra); nomi con `~`, `:`, `.`, `..` o `\\` si registrano; una lista unica e commentata di sottocartelle scrivibili (`g_UserWritableDirs` in `registro.c`); una DLL si registra una volta per (percorso, processo, epoca del processo), con un seme casuale nell'impronta | un amministratore può ancora mettere file in System32 (fuori dal modello: è già SYSTEM); cartelle scrivibili nuove di versioni future di Windows vanno aggiunte alla lista; senza `IYAC_LOG_SYSTEM_VOLUME` il server dà il segnale `registro_senza_volume_sistema` (peso 20) |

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
- **Secondo PC** (DMA verso un'altra macchina, cattura video esterna, radar visivi): fuori dal PC del giocatore. Di un fuser sul
  cavo del monitor si vede solo qualche indizio (`FUSER_SCHERMO.md`).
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
6. Sonda dei BAR (SC4-3): su Windows vero, controllare che un dispositivo senza driver abbia la boot config
   (grezza e tradotta) e che la lettura avvenga; con una scheda di prova che sposta il suo BAR dopo l'avvio la
   lettura NON deve avvenire (bit `IYAC_PROBE_BAR_OUT_OF_RESOURCES`).
7. Volume di sistema (W3): forma di `\SystemRoot` sulle versioni supportate (`\Device\BootDevice\Windows`,
   `\Device\HarddiskVolumeN\Windows`, `\ArcName\...`); se un giorno non si risolve, il registro diventa solo più
   lungo (nessuna immagine nascosta).
8. Formati di Windows per W1 (`NCryptCreateClaim` con `AUTHORITY_AND_SUBJECT`: PCP_KEY_ATTESTATION_BLOB e nonce
   `NCRYPTBUFFER_CLAIM_KEYATTESTATION_NONCE`): presi da ncrypt.h e PCPTool, provati solo con dati finti. Da confermare sul
   primo PC vero (VERIFICA_LIVE, `SC-AC-SERVIZIO` punto 12); il server controlla le misure, non la magia.
9. Pipe: l'istanza in attesa è sempre una sola in più (al massimo 2). Da provare con un client lento e con più Desktop
   aperti insieme che nessuno resti senza risposta oltre i 10 secondi.

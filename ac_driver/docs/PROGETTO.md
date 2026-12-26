# iYokai AC — progetto del driver e del servizio

Decisione: **D165** (DECISIONI.md). Voce: **SPEC D.18**. Issue: #108.

iYokai AC è un anti-cheat **dichiarato e a consenso** per i tornei. Il giocatore lo accende dal
modulo AC di iYokai Desktop per un match. Finito il match (o chiuso il Desktop) si spegne tutto.
Il driver **rileva e riferisce**: non blocca il PC, non chiude il gioco, non tocca altri programmi.
Decidono i moderatori del torneo, guardando il rapporto.

## 1. Pezzi

| Pezzo | Dove | Cosa fa |
|---|---|---|
| Driver `iyac.sys` (KMDF, C) | `driver/` | Legge in sola lettura: dispositivi PCI, stato delle protezioni, tabelle firmware, moduli del kernel. Protegge il SOLO processo del servizio. |
| Inventario delle finestre (Python, dentro `iYokai.exe`) | `desktop/iyokai_desktop/ac_overlay.py`, `ac_finestre.py` | D197: niente più aiutante. Il Desktop, nella sessione dell'utente (la sessione 0 non vede il desktop), guarda le finestre sopra il gioco, la cattura di prova e le impostazioni del client e manda la struttura fissa con `OVERLAY`; il servizio ne controlla la forma (`IyacAiutanteConvalida`). Segnale debole (D164). |
| Servizio `iyac_servizio.exe` (C) | `servizio/` | Avvia e ferma il driver, confronta i dati con l'elenco firmato, scrive e firma il rapporto, lo dà al Desktop su una pipe. |
| Contratto | `include/iyac_ioctl.h` | Codici IOCTL e strutture, uguali per driver e servizio. |
| Strumenti | `strumenti/` | Installazione e pulizia (`installa.ps1`, `disinstalla.ps1`), elenco firmato (`elenco.py`), verifica del rapporto (`verifica_rapporto.py`), costruzione per torneo e giocatore (`costruisci.py`), riserva del driver (`riserva_driver.py`), avviso contro il reverse (`avviso.py`, testo in `docs/AVVISO_REVERSE.md`). |
| Servizio in Rust (D237, D238) | `rust/servizio/`, `rust/analisi/` | Lo stesso servizio in Rust, accanto a quello in C fino alla prova dal vivo. `unsafe` solo in `src/win/`, niente libreria standard. Confronto col C: `tests/test_ac_servizio_rust.py`. |
| Build per torneo (D197) | `servizio/iyac_build.h`, `include/iyac_lotto.h` | Nel repository a zero (sviluppo). Il driver viene da una **riserva globale di varianti attestate** (lotti mensili, una a caso a ogni download, ritiro immediato); il servizio si ricostruisce a ogni download con il segreto della build e si ricambia ogni 4 ore (D187). |
| Workflow | `.github/workflows/ac-driver-windows.yml` | Compila su `windows-latest`, analisi statica, test, artefatti **non firmati**. |

### Perché il servizio è in C

- Stesso compilatore e stessa versione dell'SDK del driver: un solo workflow, nessun runtime da installare
  (CRT statica).
- Usa solo API di Windows (SCM, pipe, CNG/NCrypt): in C++ o Rust non ci sarebbe nulla in più da sfruttare.
- Il codice è piccolo (circa 1.500 righe): un revisore esterno lo legge tutto in poche ore.
  Rust darebbe più sicurezza sulla memoria, ma aggiungerebbe una catena di compilazione e binding a NCrypt e
  SCM da rivedere. Le parti che leggono dati non fidati (elenco, richieste della pipe) sono corte, con tetti
  fissi e test di formato in Python sulle stesse regole.

## 2. Ciclo di una sessione

1. Il giocatore preme «Accendi iYokai AC» nel Desktop. Il Desktop avvia il servizio `iYokaiAC`
   (gli utenti interattivi hanno solo i diritti avvia/ferma/interroga).
2. Il servizio avvia il servizio del driver `iYokaiAcDrv` (avvio su richiesta), apre `\\.\iYokaiAc`
   (solo SYSTEM, un handle solo), controlla la versione del contratto, chiede la protezione del proprio processo,
   apre la chiave di firma.
3. Il Desktop scarica l'elenco firmato dal bot (`GET /api/ac/elenco`, che lo legge dal file `AC_ELENCO_FILE` dopo averne controllato
   forma e firma) e lo manda con `ELENCO` prima del primo `RAPPORTO <nonce>` della sessione del servizio (con il nonce dato dal
   server per quel match). Lo rimanda solo se l'impronta data dal bot con il nonce cambia o se il rapporto dice `elenco: assente`
   (servizio ricambiato). Un rifiuto (`vecchio`, firma, forma) non ferma il torneo: lo dice la sezione `elenco` del rapporto.
4. Il servizio raccoglie i dati, scrive il rapporto JSON, lo firma e lo restituisce. Il Desktop lo invia al server.
5. Fine: `FINE` dal Desktop, oppure stop dal Desktop o da Gestione servizi, oppure 15 minuti senza richieste,
   oppure 8 ore di sessione. Il servizio chiude il device, ferma il driver (che si scarica) e si ferma.

Di norma niente parte con Windows e niente resta in memoria dopo la sessione. **Eccezione, solo finché un torneo
con l'AC è aperto (D188, §2.1):** il driver passa ad avvio con Windows e resta caricato anche tra una sessione e
l'altra. Il servizio e il driver sono visibili in Gestione attività e in Gestione servizi con nome e descrizione
chiari.

### 2.1 Avvio con Windows durante il torneo (D188)

- `AVVIO apri` (pipe, solo dal Desktop registrato): il servizio porta il `StartType` di `iYokaiAcDrv` a 0 (avvio)
  e scrive `HKLM\SOFTWARE\iYokai\AC\TorneoAperto = 1`. Prima controlla che `System32\drivers\iyac.sys` esista
  (è da lì che lo carica l'avvio). `AVVIO chiudi` rimette 3 (su richiesta), lascia il conto dei rinvii (resta per torneo: lo toglie la PULIZIA o un riavvio riuscito) e porta `TorneoAperto` a 0.
  Senza il Desktop: `strumenti/avvio_torneo.ps1 -Azione apri|chiudi` fa lo stesso da amministratore.
- Il servizio cambia **solo** il `StartType` del proprio driver (`ChangeServiceConfigW` con tutti gli altri campi
  `SERVICE_NO_CHANGE`/`NULL`). Nessun altro servizio.
- Finché `StartType` è 0, a fine sessione il servizio **non ferma** il driver. Dopo `AVVIO chiudi` alla sessione
  successiva lo ferma come sempre.
- Riavvio: `RIAVVIO ora` (avviso di 10 secondi), `RIAVVIO attesa` (conto alla rovescia di 5 minuti),
  `RIAVVIO rimanda [N]` (annulla il conto e ne fa partire un altro di N secondi, 30-300, predefinito 5 minuti, **una volta
  sola**: il conto dei rinvii è nel registro e lo tiene il servizio, non il Desktop). Il comando vale solo con il torneo aperto.
- **A T-5 (D197) `RIAVVIO forzato`**: dopo l'avviso chiaro del Desktop, un minuto di avviso di Windows e poi
  `bForceAppsClosed = TRUE` (i programmi si chiudono, il lavoro non salvato si perde). Un solo rinvio, che resta forzato.
  Se il driver è già partito con Windows risponde `0x20000003` (riavvio non necessario): mai un riavvio inutile.
- Il rapporto ha la sezione `copertura`: `torneo_aperto`, `tipo_avvio`, `caricato_dopo_secondi`
  (`GET_BOOTINFO`), `partito_con_windows` (tipo 0 **e** caricato nei primi 90 secondi), `riavvio_necessario`,
  `rinvii`. Segnale `copertura_avvio_assente` con torneo aperto e driver non partito con Windows: il server non
  accetta quella sessione. `driver_non_a_richiesta` vale solo fuori dal torneo.
- `DriverEntry` non deve dipendere da nulla che manchi all'avvio: se CNG non è pronto il provider SHA-256 si apre alla
  prima impronta che serve.

## 3. Driver

### 3.1 Device e accesso

- Device di controllo KMDF non PnP: `\Device\iYokaiAc`, link `\DosDevices\Global\iYokaiAc`.
- SDDL `D:P(A;;GA;;;SY)`: **solo SYSTEM**. Nemmeno gli amministratori aprono il device senza diventare SYSTEM.
- `FILE_DEVICE_SECURE_OPEN`, **esclusivo** (un handle alla volta).
- Solo aperture dallo spazio utente. Il driver ricorda il processo che ha aperto il device e **ogni IOCTL
  deve arrivare da quel processo** (un handle duplicato verso un altro processo non funziona).
- Coda sequenziale, tutte le richieste a `PASSIVE_LEVEL`.

### 3.2 IOCTL (tutti `METHOD_BUFFERED`)

| Codice | Ingresso | Uscita | Cosa |
|---|---|---|---|
| `GET_VERSION` | nessuno | `IYAC_VERSION_OUT` | versione del driver e del contratto |
| `GET_SYSTEM_STATE` | nessuno | `IYAC_SYSTEM_STATE_OUT` | integrità del codice, Kernel DMA Protection, Secure Boot, SetupMode, debugger |
| `ENUM_PCI` | `IYAC_PAGE_IN` | `IYAC_PCI_OUT` | 8 dispositivi PCI per pagina |
| `GET_FIRMWARE` | nessuno | `IYAC_FIRMWARE_OUT` | impronte SHA-256 di SMBIOS e delle tabelle ACPI (max 64), flag DMAR/IVRS |
| `ENUM_MODULES` | `IYAC_PAGE_IN` | `IYAC_MODULE_OUT` | 16 moduli del kernel per pagina (percorso e dimensione) |
| `PROTECT_SELF` | nessuno | nessuna | protegge il processo che ha aperto il device |
| `GET_INTEGRITY` | nessuno | `IYAC_INTEGRITY_OUT` | stato della protezione e tentativi contati |
| `GET_EVENTS` | `IYAC_EVENT_IN` (numero d'ordine di partenza) | `IYAC_EVENT_OUT` | 8 eventi del registro dall'avvio per pagina (D188) |
| `GET_BOOTINFO` | nessuno | `IYAC_BOOTINFO_OUT` | quando si è caricato il driver (100 ns dall'accensione del kernel), per dire se è partito con Windows (D188) |
| `PCI_EXT` | `IYAC_PCIEXT_IN` (bus e indirizzo) | `IYAC_PCIEXT_OUT` | 4 KB di configurazione di una funzione, catena delle capacità estese (D189) |
| `PCI_PROBE` | `IYAC_PROBE_IN` (bus, indirizzo, permessi) | `IYAC_PROBE_OUT` | sonda solo su dispositivi senza driver: 16 byte per BAR e scrittura di prova con ripristino (D190) |
| `GET_SMM` | nessuno | `IYAC_SMM_OUT` | conteggio SMI per core, MSR e registri del chipset di protezione, SMI_EN (solo lettura, D187) |
| `SMM_SAMPLE` | `IYAC_SMM_SAMPLE_IN` (durata e soglia) | `IYAC_SMM_SAMPLE_OUT` | buchi nel tempo letti con il TSC su tutti i core nello stesso istante (D187) |
| `GET_IOMMU` | nessuno | `IYAC_IOMMU_OUT` | registri di stato e d'errore delle unità IOMMU di DMAR/IVRS, sola lettura, niente con un hypervisor (D190, AC6) |

Regole di controllo, uguali per tutti:
- chiamante = processo che ha aperto il device, altrimenti `STATUS_ACCESS_DENIED`;
- lunghezza d'ingresso **esatta** (0 dove non c'è ingresso), altrimenti `STATUS_INVALID_PARAMETER`;
- intestazione d'ingresso con `Size` e `Version` esatti, `Reserved` a zero, `StartIndex` ≤ 4096;
- uscita almeno della dimensione della struttura, altrimenti `STATUS_BUFFER_TOO_SMALL`; si scrive
  **esattamente** quella dimensione, prima azzerata;
- l'ingresso si copia in locale **prima** di toccare l'uscita (con `METHOD_BUFFERED` il buffer è lo stesso);
- le strutture grandi si preparano in memoria del driver e si copiano solo a lavoro riuscito;
- codice sconosciuto: `STATUS_INVALID_DEVICE_REQUEST`.

**Non esistono**: IOCTL di lettura/scrittura di memoria fisica o virtuale, mappature verso lo spazio utente,
`MmMapIoSpace`, porte I/O, MSR, caricamento di codice, scrittura sul firmware, puntatori o PID scelti dal
chiamante, indirizzi del kernel nelle risposte. Un test (`tests/test_ac_driver.py`) fallisce se nei sorgenti
compare una di queste funzioni.

### 3.3 Dispositivi PCI e DMA

- Il driver elenca i PDO creati da `pci.sys` (`IoEnumerateDeviceObjectList`, flag `DO_BUS_ENUMERATED_DEVICE`).
- Per ognuno: bus, indirizzo, primo ID hardware, GUID di classe, presenza del driver, codice di problema,
  **256 byte di spazio di configurazione** letti con `IRP_MN_READ_CONFIG` mandato alla pila del device
  (lo legge il bus driver; noi non tocchiamo l'hardware).
- Le analisi le fa il **servizio**: ID nell'elenco delle schede da DMA, produttore di FPGA, dispositivo senza
  driver, ID hardware diverso dallo spazio di configurazione, sottosistema vuoto, bus master acceso senza BAR,
  classe non assegnata. Sono **indizi**: una scheda vera può averne uno.
- Scelta di sicurezza rispetto alla scheda: l'elenco aggiornabile **non entra nel kernel**. Il kernel riferisce i
  fatti, il servizio confronta. Meno codice che legge dati esterni nel kernel = meno superficie d'attacco.

### 3.4 Protezioni del sistema

`SystemCodeIntegrityInformation` (test signing, debug di avvio, HVCI), `SystemDmaGuardPolicyInformation`
(Kernel DMA Protection; classe non documentata, letta in sola lettura: se fallisce il campo è «sconosciuto»),
variabili UEFI `SecureBoot` e `SetupMode` (lettura), `KdRefreshDebuggerNotPresent` e `KD_DEBUGGER_ENABLED`.
Le funzioni non dichiarate negli header si cercano con `MmGetSystemRoutineAddress`.

### 3.5 Firmware

`AuxKlibGetSystemFirmwareTable` per `RSMB` (SMBIOS) e per ogni tabella ACPI (`AuxKlibEnumerateSystemFirmwareTables`),
impronta SHA-256 con CNG in kernel. Tetto: 8 MB per tabella, 64 tabelle. Da DMAR legge solo il byte dei flag
(offset 37), da IVRS solo IVinfo (offset 36), dopo aver controllato la lunghezza. Il server confronta le impronte
con quelle note del modello di scheda madre e versione del BIOS. Il servizio ricalcola SMBIOS anche dallo spazio
utente: se le due impronte differiscono qualcuno sta falsando una delle due viste.

### 3.6 Integrità propria

- `ObRegisterCallbacks` su processi e thread: alle aperture del **solo** processo del servizio fatte da altri
  processi (handle non del kernel) toglie terminare, creare thread, leggere/scrivere memoria, duplicare handle,
  sospendere, cambiare contesto e token. Conta i tentativi e l'ultimo PID: vanno nel rapporto.
- Il processo protetto è quello che ha aperto il device (riferimento tenuto dal driver), mai un PID passato
  dallo spazio utente. Alla chiusura dell'handle la protezione si spegne prima di lasciare il riferimento.
- La sessione si chiude sempre: lo stop del servizio passa dallo SCM, non da un handle al processo.
- Driver vulnerabili: il servizio calcola l'impronta SHA-256 del file di ogni modulo caricato e la confronta con
  la lista `drv` dell'elenco firmato (costruita dalla blocklist di Microsoft e da progetti pubblici come
  LOLDrivers). Nota: la blocklist di Microsoft usa anche impronte Authenticode e firmatari; noi confrontiamo il
  file intero, quindi serve l'impronta del file esatto.

### 3.7 Registro dall'avvio (D188)

- `driver/registro.c`: `PsSetCreateProcessNotifyRoutineEx` (processi creati e chiusi, con padre e percorso),
  `PsSetLoadImageNotifyRoutineEx` (driver sempre; DLL ed EXE di utente solo fuori da `\Windows\System32`, `SysWOW64`,
  `WinSxS`, `SystemApps`, `Microsoft.NET`, e **una volta per percorso**: il resto si conta e basta) e l'elenco dei moduli
  del kernel già presenti quando il driver parte. Le callback **osservano soltanto**: nessun blocco della creazione.
- Buffer di pool non paginato con tetto: i primi `IYAC_EVENT_HEAD` (1024) eventi restano per sempre (sono quelli
  dell'avvio), poi un anello di `IYAC_EVENT_RING` (1024). Ogni evento ha un numero d'ordine; il servizio chiede «da
  quel numero in poi» e vede i salti se l'anello ha sovrascritto qualcosa. In totale circa 620 KB di pool.
- Se una registrazione fallisce (`PsSetCreateProcessNotifyRoutineEx` vuole `/INTEGRITYCHECK`) o manca la memoria, il
  driver parte lo stesso: i flag di `IYAC_EVENT_OUT` e gli `NTSTATUS` lo dicono al servizio.

### 3.8 Coerenza PCI Express e sonde (D189, D190)

- `PCI_EXT` (in `pci.c`): per una funzione (bus e indirizzo) il driver legge i primi 256 byte; se c'è la capacità
  PCI Express legge il resto fino a 4096 byte, a pezzi da 256, con `IRP_MN_READ_CONFIG` (come per `ENUM_PCI`).
  Se un pezzo fallisce restituisce quel che ha (`IYAC_PCIEXT_EXT_PARTIAL`). Nessuna scrittura.
- `PCI_PROBE` (in `sonda.c`, **l'unico file con `IRP_MN_WRITE_CONFIG` e `MmMapIoSpaceEx`**): il servizio la chiede
  solo a torneo aperto e solo per dispositivi senza driver. Il driver rifiuta comunque se: c'è un driver, l'header non
  è di tipo 0, il dispositivo non è in D0 (PMCSR), i flag non sono tra i due ammessi.
  - BAR (`ALLOW_BAR`): solo BAR di memoria già attivi (bit Memory Space del Command), indirizzo da 1 MB in su, mai
    sopra la RAM (`MmGetPhysicalMemoryRanges`; se l'elenco manca si rifiuta); 16 byte in sola lettura dentro `__try`.
    Mai dimensionare i BAR, mai la ROM.
  - Scrittura (`ALLOW_WRITE`): solo se c'è la capacità PCIe; **un solo byte, il Latency Timer (0x0D)**. In PCI Express
    quel campo non esiste e resta 0: una scheda che tiene il valore scritto è emulata. Il valore di prima si rimette
    **sempre** e si rilegge per controllarlo (`IYAC_PROBE_RESTORED`).
  - Una sonda alla volta (`STATUS_DEVICE_BUSY` per le altre).
- Il servizio (`pcie_analisi.c`, pura; `pcie.c`, Windows): catena delle capacità estese (anello, puntatori fuori posto,
  DSN a zero, ATS acceso), collegamento corrente e massimo, confronto con la porta sopra (il bridge il cui bus secondario
  è quello del dispositivo; sul bus 0 non si cerca), funzione presente in Windows (scheda di rete → adattatore con lo
  stesso `NetCfgInstanceId`; NVMe, audio HD, xHCI → almeno un dispositivo figlio). Comando `SONDE accendi|spegni`.

### 3.9 Tracce della SMM e del firmware (D187)

- `driver/smm.c`, solo letture. `GET_SMM`: CPUID prima di tutto (produttore, famiglia, modello, bit hypervisor), poi su
  **ogni core** (affinità del filo) il conteggio delle SMI. Intel: MSR 0x34. AMD: contatore di prestazioni 0 con
  l'evento `LsSmiRx` **solo se `PERF_CTL0` è a 0**; se è già usato si dice `PERFCTR_BUSY` e non si tocca; a fine
  sessione il driver rimette `PERF_CTL0` a 0 (`IyacSmmShutdown`). Ogni `__readmsr` sta in `__try/__except`: un MSR che
  manca vale «sconosciuto». Sul primo core anche: Boot Guard (0x13A), `SMM_FEATURE_CONTROL` (0x4E0), SMRR (0x1F2/3),
  AMD `HWCR` (SmmLock), `SMM_ADDR`/`SMM_MASK`.
- Chipset Intel (bus 0, letto con l'HAL): host bridge `SMRAMC` (0x88) e `TSEGMB` (0xB8), `BIOS_CNTL` (0xDC) di LPC
  (0:1F.0) e del controller SPI (0:1F.5), base ACPI (LPC 0x40) e due registri nello spazio ACPI, `SMI_EN` e `SMI_STS`.
  Solo se il produttore è 0x8086. Nessuna scrittura. Non si legge la flash SPI.
- `SMM_SAMPLE`: un DPC per core (importanza alta) legge il TSC di continuo per 0,5-5 ms (2 ms di serie) **nello
  stesso intervallo**: la finestra parte 3 ms dopo l'accodamento, un core che arriva tardi si segna `MISSED`. Il
  driver registra al massimo 8 buchi per core (da 8 µs in su di serie). Se i DPC non finiscono entro 500 ms:
  `KeFlushQueuedDpcs` e poi si libera la memoria. Un buco che compare sullo stesso istante di quasi tutti i core è una
  SMI (o l'hypervisor); quello di un core solo è un'interruzione normale. Una misura alla volta (`DEVICE_BUSY`).
- Servizio (`smm_analisi.c` pura, `smm.c` Windows): un filo campiona i contatori ogni secondo e misura i buchi ogni
  30 secondi **solo a torneo aperto**. Calcola SMI al secondo (media e massimo), deviazione e regolarità degli
  intervalli, buchi globali, protezioni decodificate dai registri. In più: tabella WSMT, `Win32_DeviceGuard`
  (WMI: Secure Launch, misura della SMM), processi con `SeSystemEnvironmentPrivilege` **acceso** (solo il token, mai la
  memoria; fuori dalla cartella di Windows è un segnale), nomi e GUID delle variabili UEFI ogni 2 minuti (nessun
  valore). Le soglie («regolare»: almeno 20 intervalli, 80% con SMI, coefficiente di variazione ≤ 0,35) sono
  **provvisorie** (FIRMWARE_SMM.md 6): il server confronta con PC uguali.
- Limite onesto: `SMI_EN` si legge solo dove la base ACPI sta nel registro 0x40 di LPC; sui chipset più recenti il
  campo manca e il rapporto dice `smi_en` nullo.

### 3.10 Overlay nascosti (D188, solo servizio)

- `servizio/overlay.c` (giri del campionatore, solo a torneo aperto): `EnumWindows` sulle finestre visibili di altri
  processi, non nascoste (DWM cloaked), con `GetWindowDisplayAffinity`, stile a strati e trasparente, primo piano e
  quanto coprono il gioco (il suo pid arriva con il comando `GIOCO <pid>`; senza gioco si usa lo schermo principale).
  Si tengono solo le finestre escluse dalla cattura e quelle trasparenti che coprono metà del gioco. Titoli mai letti.
- Ogni 30 secondi: nelle cartelle `\BaseNamedObjects` e `\Sessions\<n>\BaseNamedObjects` si cercano sezioni, eventi e
  mutex che corrispondono ai modelli del file `dati/overlay_noti.txt`; li si apre senza permessi (serve solo il loro
  indirizzo, letto dal nostro handle nella tabella `SystemExtendedHandleInformation`) e si elencano gli altri processi
  con un handle sullo stesso oggetto. Non si apre nessun processo altrui oltre al nome del file. È estraneo chi non è
  né un programma dello stesso overlay né il gioco. Le pipe si vedono solo come presenti.
- I nomi degli overlay stanno solo nel file dei dati (con il suo SHA-256 nel rapporto). Fotogrammi dell'overlay e
  tasto dell'overlay (punti 3 e 4 di COPERTURA_E_OVERLAY.md 2.2) non sono in questa voce.

## 4. Servizio

### 4.1 Pipe

- Nome `\\.\pipe\iyokai-ac`, SDDL `D:P(D;;GA;;;NU)(A;;GA;;;SY)(A;;GRGW;;;IU)`: SYSTEM, utenti interattivi,
  rete negata. `PIPE_REJECT_REMOTE_CLIENTS`, `FILE_FLAG_FIRST_PIPE_INSTANCE` (se un altro programma ha già preso
  il nome, il servizio si ferma), una istanza.
- Il client deve essere l'eseguibile registrato in `HKLM\SOFTWARE\iYokai\AC\DesktopExe` (lo scrive
  l'installatore; solo gli amministratori lo cambiano) e girare in una sessione utente.
- Una richiesta per connessione, al massimo 70 KB, 10 secondi per leggere e per scrivere.

### 4.2 Comandi

| Comando | Risposta |
|---|---|
| `STATO` | JSON con stato, secondi attivi e rimasti, stato dell'elenco, chiave nel TPM sì/no |
| `ELENCO\n<file>` | JSON `{"elenco":"ok"}` o il motivo del rifiuto (`vecchio`, `firma_non_valida`, `formato_non_valido`, `chiave_non_configurata`). Lo manda il Desktop (`ClientAc.assicura_elenco`), mai a mano |
| `RAPPORTO <nonce>` | 4 righe: rapporto JSON, `FIRMA <128 hex>`, `CHIAVE <128 hex>`, `FORNITORE tpm\|software` |
| `AVVIO apri\|chiudi`, `GIOCO <pid>`, `SONDE accendi\|spegni` | vedi §2.1 e §3.8 |
| `RIAVVIO ora\|attesa\|forzato\|rimanda [N]` | JSON `riavvio` con codice e copertura (§2.1) |
| `SESSIONE <torneo> <sfida>` | `{sessione, chiave, fornitore, build, firma_build}`: chiave del torneo nuova, sfida del server firmata col segreto della build |
| `DOMANDA <torneo> <sfida>` | `{domanda, firma}`: domanda a sorpresa del server (D187) firmata col segreto della build |
| `OVERLAY <struttura fissa>` | `{overlay: ok\|rifiutato}`: inventario delle finestre mandato dal Desktop |
| `SCHERMI <struttura fissa>` | `{schermi: ok\|rifiutato}`: come rispondono i monitor sul canale DDC, letto dal Desktop (D235) |
| `PULIZIA <nonce>[\n<sha256>]…` | rapporto finale firmato con la sezione `pulizia` (o una riga JSON non firmata senza chiave), poi via tutto (§4.6) |
| `FINE` | `OK`, poi la sessione si chiude |

Il nonce è di 64 caratteri esadecimali minuscoli e lo sceglie il server: impedisce di rimandare un rapporto vecchio.

### 4.3 Firma del rapporto

D197: niente più chiave fissa del PC né fiducia al primo uso. A ogni `SESSIONE` nasce una **chiave del torneo** ECDSA P-256
effimera (senza nome: mai su disco), nel **TPM** (Microsoft Platform Crypto Provider) se c'è, altrimenti in memoria nel provider
software. Il servizio firma la sfida del server con il **segreto della build** (chiave ECDSA mascherata in `iyac_build.h`, diversa
per ogni torneo e giocatore); il server registra la chiave del torneo solo se quella firma vale con la chiave pubblica della build
che ha dato a quel giocatore per quel torneo (`POST /api/ac/sessione`). La chiave muore alla `PULIZIA` o al riavvio del servizio
(allora si registra di nuovo). La vecchia chiave fissa `iYokaiAC-firma-rapporti` si cancella all'avvio. La firma dimostra che il rapporto viene da quella installazione e non è stato cambiato
per strada; **non** dimostra che il PC è pulito (vedi MINACCE.md).

### 4.3.1 Manomissione e copie (D197)

Il server separa gli esiti (`core/anticheat/ac_controllo.py`). L'esclusione parte **solo per una manomissione certa**; un guasto normale non
esclude mai nessuno. **Manomissione** (`esito_manomissione`): impronta di una build di un altro torneo o di un altro giocatore, impronta
sconosciuta (file alterato), firma non valida (anche quella di una domanda a sorpresa). Esclude giocatore e squadra dal torneo con il
motivo fisso «tentata manomissione dell'anticheat» (non è un ban; gancio `al_manomissione`). **Copia trovata** (`copia_trovata`): copie
dei file dell'AC trovate dalla pulizia: solo un avviso allo staff. **Segnale allo staff** (`segnala_staff`, gancio `al_segnale`):
build della stessa persona e dello stesso torneo superata dal ricambio (`ac_build_scaduta`, segnale ogni 5 volte) e risposte tardive
(con quante e quando). Nessuna esclusione.

### 4.3.2 Ricambio e domande a sorpresa (D187)

Dopo ogni `SESSIONE` il server mette in coda la build successiva con lo stesso driver; il Desktop la scarica e la installa entro 4 ore
(`rinnova_tra`), poi rifà `SESSIONE`. Oltre 5 ore i rapporti della build vecchia si rifiutano (`ac_build_scaduta`). Ogni 2-6 minuti a caso
il server manda una domanda (`GET /api/ac/domanda`), il servizio la firma col segreto della build (`DOMANDA`), il server misura il tempo:
firma sbagliata = manomissione; oltre 20 secondi = tardiva: segnale allo staff con quante e quando (rete persa, PC sospeso, lag),
mai esclusione. Nella finestra del ricambio (build nuova scaricata, sessione non ancora rifatta) i rapporti della build in uso valgono;
dopo la nuova `SESSIONE` un rapporto della build vecchia dà `ac_build_scaduta`, non manomissione.

### 4.4 Elenco firmato

Testo ASCII, solo `\n`, massimo 64 KB, righe di massimo 200 caratteri:

```
IYAC-ELENCO 1
data 2026-12-06
dev 10EE 0666 etichetta        (vendor e device ID di una scheda da DMA nota)
ven 10EE etichetta             (produttore di FPGA)
drv <sha256 64 hex> etichetta  (driver vulnerabile noto)
firma <r||s 128 hex>
```

Etichette `[a-z0-9_-]{1,32}`. La firma (ECDSA P-256 su SHA-256) copre tutto ciò che sta prima della riga
`firma`. Il servizio **prima verifica la firma, poi legge**; un solo errore scarta l'elenco intero. La chiave
pubblica è nel codice (`servizio/elenco.c`, `IyacElencoChiave`); a zero = elenco ignorato e segnale
`elenco_non_valido`. Si costruisce con `strumenti/elenco.py`.

### 4.5 Registro nel rapporto (D188)

Un filo del servizio (`campionatore.c`, ogni 5 secondi) legge dal driver gli eventi nuovi (`eventi.c`) e li tiene con
tetto: i primi 1024 restano, poi gli ultimi 4096. Nel rapporto, sezione `registro`: i primi 500 e gli ultimi 1000
eventi, con `totale`, `omessi_nel_rapporto`, `mancanti` (salti nei numeri d'ordine) e `sovrascritti_driver`. I
percorsi hanno il nome dell'utente nascosto (`\Users\nome\` diventa `\Users\*\`). Segnali: `registro_non_letto`,
`registro_non_attivo`, `registro_eventi_persi`, `registro_non_dall_avvio` (torneo aperto e primo evento oltre i
90 secondi), `registro_senza_volume_sistema` (il driver non ha risolto `\SystemRoot`: bit `IYAC_LOG_SYSTEM_VOLUME`
assente, campo `volume_sistema`). Dalla sonda (D190) anche `bar_fuori_risorse` (`IYAC_PROBE_BAR_OUT_OF_RESOURCES`: un BAR
fuori dalle risorse date da Windows al dispositivo, non letto; da solo è un avviso per lo staff). Non ci sono ancora firma e impronta dei processi (D188 le prevede): vedi «Cosa manca».

### 4.6 Pulizia totale (D197)

`PULIZIA` a fine torneo: rapporto scritto prima (la variante si calcola sui file installati); driver tolto dall'avvio, fermato e
cancellato (SCM); file installati cancellati; ricerca sui dischi fissi (`GetLogicalDriveStrings` + `DRIVE_FIXED`) di copie dei file
per impronta (quelle mandate dal Desktop più le proprie) o per la sezione `.iyavv` dell'avviso nei PE fino a 64 MB, con un tetto di
2 minuti, senza seguire giunzioni né link. Ogni file si controlla e si cancella con un solo handle (percorso finale uguale a quello
visitato, niente reparse point: VERIFICA_SICUREZZA §11.2); le copie in uso vanno in `copie_non_tolte` (lo staff le vede), mai al
riavvio: solo i file installati, in cartelle per amministratori, si programmano al riavvio. Nel rapporto
`copie_trovate` con `\Users\*\` al posto del nome utente. Poi `HKLM\SOFTWARE\iYokai\AC`, vecchia chiave fissa e il proprio servizio
(cancellato quando si ferma); il rapporto si firma con la chiave del torneo, che poi muore. Serve un riavvio. Il servizio non scrive log
propri né eventi di Windows: non ce ne sono da togliere. `strumenti/disinstalla.ps1` fa lo stesso a mano.

## 5. Rapporto

Campi principali: `versione`, `nonce`, `ora_unix`, `driver`, `sistema`, `integrita`, `firmware`, `pci`
(con `segnali` per dispositivo), `moduli` (percorso, dimensione, sha256, `vulnerabile_noto`), `elenco`,
`segnali` globali. Esempi di segnali globali: `test_signing_attivo`, `hvci_spento`,
`protezione_dma_kernel_spenta`, `secure_boot_spento`, `uefi_in_setup_mode`, `debugger_kernel_attivo`,
`iommu_non_dichiarato_dal_firmware`, `dispositivo_dma_noto`, `pci_incoerente`, `driver_vulnerabile_caricato`,
`smbios_diverso_tra_kernel_e_utente`, `tentativi_sul_processo_ac`, `protezione_processo_non_attiva`,
`driver_non_a_richiesta`, `elenco_non_valido`.

Dati personali: il rapporto contiene percorsi dei driver di sistema e ID hardware, non file dell'utente, non
nomi utente, non elenchi di programmi. Il Desktop lo mostra al giocatore prima dell'invio.

## 6. Compilazione

```
cd ac_driver
nuget restore packages.config -PackagesDirectory packages
msbuild driver\iyac_driver.vcxproj /p:Configuration=Release /p:Platform=x64
msbuild servizio\iyac_servizio.vcxproj /p:Configuration=Release /p:Platform=x64
```

Servizio in Rust (da `ac_driver/rust`, stesso nome dell'eseguibile; la versione del compilatore la prende da sola):
```
set RUSTFLAGS=-Dwarnings -Ccontrol-flow-guard
cargo build -p iyac-servizio --release --locked --target x86_64-pc-windows-msvc
```

Uscita in `ac_driver/out/Release/` (il Rust in `rust/target/x86_64-pc-windows-msvc/release/`). Per un torneo: `strumenti/costruisci.py prepara` (sorgenti rimescolati e `iyac_build.h`), MSBuild del
solo servizio, `costruisci.py pacchetto` (zip con driver della riserva, servizio, dati, `AVVISO.txt`, `installa.ps1`; manifesto firmato
dall'owner), poi `scripts/ac_costruttore.py registra` sul server. Lotti del driver: `strumenti/riserva_driver.py` (vedi FIRMA_DRIVER.md). Il driver è linkato con `/INTEGRITYCHECK` (richiesto da
`ObRegisterCallbacks`): senza firma valida Windows non lo carica (vedi FIRMA_DRIVER.md).

## 7. Cosa manca (prossimi passi)

- Modulo AC nel Desktop: fatto il client della pipe (`desktop/iyokai_desktop/ac_avvio.py`: AVVIO, RIAVVIO, SONDE, GIOCO, RAPPORTO e invio
  a `POST /api/ac/rapporto`); manca il collegamento alla pagina Tornei. L'elenco firmato arriva al servizio dal Desktop prima del primo rapporto (R10b). Lato bot (AC2): campi del rapporto
  controllati, punteggio di rischio, avvisi, varianti per torneo; firma, chiave del PC e nonce del server verificati (AC3: `GET /api/ac/nonce`, `core/anticheat/ac_firma_logic.py`); il campo `driver.variante` lo scrive il servizio (SHA-256 di iyac.sys e del servizio).
- Costruttore automatico sul PC di costruzione (oggi i comandi si lanciano a mano: `ac_costruttore.py coda` → `costruisci.py`).
- Database lato server delle impronte firmware per modello di scheda madre.
- Prove nella VM e verifica di sicurezza esterna (VERIFICA_SICUREZZA.md) **prima** della firma di produzione.

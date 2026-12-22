# iYokai AC — piano di verifica di sicurezza (audit)

Decisione D165, SPEC D.18. **Nessuna firma di produzione** (attestazione Microsoft o WHQL) prima che tutte le
caselle delle sezioni 1-6 siano spuntate e la revisione esterna (sezione 7) sia chiusa senza problemi aperti
di gravità alta o critica. Ogni prova scrive data, build (SHA del commit e impronte di `SHA256SUMS.txt`) e
risultato. Un problema trovato diventa una issue con il test che lo dimostra.

## 0. Ambiente

- [ ] VM Hyper-V (o VMware) con Windows 11 24H2 e Windows 10 22H2, x64, aggiornate. Snapshot pulito.
- [ ] Nella VM: `bcdedit /set testsigning on`, riavvio. Certificato di prova creato **nella VM** (mai nel
      repository): `New-SelfSignedCertificate -Type CodeSigningCert`, firma di `iyac.sys` con `signtool`.
- [ ] Debugger del kernel collegato (KDNET) per le prove con Driver Verifier.
- [ ] Una seconda VM con **HVCI acceso** (Integrità della memoria) per controllare che il driver sia compatibile.
- [ ] Un PC fisico di prova con Secure Boot, Kernel DMA Protection, porte Thunderbolt/USB4 e, se possibile, una
      scheda FPGA da sviluppo (per i segnali PCI).

## 1. Compilazione e analisi statica

- [ ] Workflow `ac-driver-windows` verde: compilazione Release con `/W4 /WX`, `/analyze` senza avvisi.
- [ ] SARIF di CodeQL (artefatto `iyokai-ac-codeql-sarif`) letto: nessun risultato aperto senza spiegazione.
- [ ] **Static Driver Verifier** (`msbuild /t:sdv /p:Inputs="/check:default.sdv"` con WDK installato in locale):
      nessuna violazione delle regole KMDF.
- [ ] **CodeQL per driver** con le query di `microsoft/Windows-Driver-Developer-Supplemental-Tools`
      (le stesse richieste dal programma WHCP): nessun risultato «must-fix».
- [ ] `dumpbin /headers iyac.sys`: `/INTEGRITYCHECK`, NX, CFG presenti. `dumpbin /imports`: nessuna funzione
      vietata (stesso elenco del test Python).
- [ ] Test Python verdi (`ac_driver/tests`).

## 2. Driver Verifier

- [ ] `verifier /standard /driver iyac.sys` + riavvio, poi 20 sessioni complete (avvio, rapporto, fine) senza
      bugcheck.
- [ ] `verifier /flags 0x209BB /driver iyac.sys` (opzioni standard più I/O verification, DDI compliance,
      low resources simulation): 20 sessioni senza bugcheck; con low resources il servizio riceve errori,
      non dati a metà.
- [ ] KMDF Verifier acceso (`HKLM\...\Services\iYokaiAcDrv\Parameters\Wdf\VerifierOn = 1`,
      `VerboseOn = 1`, `DbgBreakOnError = 1`): nessuna interruzione.
- [ ] `!poolused` con tag `caYi` dopo 100 sessioni: nessuna perdita di memoria. Il driver si scarica sempre.

## 3. Fuzzing degli IOCTL

Il device è solo per SYSTEM: il fuzzer gira come SYSTEM (`psexec -s`) con il servizio fermo, oppure come
programma di prova che apre il device al posto del servizio.

- [x] Senza macchina virtuale, a ogni giro dei test (`tests/test_ac_fuzz.py`): il vero `ioctl.c` con lo stub del
      kernel sotto ASan e UBSan (60.000 richieste storte) e gli analizzatori puri del servizio con libFuzzer.
- [ ] Fuzzer sul driver vero: `strumenti/fuzz_ioctl.c`, solo in VM. Codici noti e codici a caso nella fascia
      `0x8A1C`, lunghezze giuste e sbagliate fino a 64 KB, intestazioni sbagliate. Atteso: «nessun contratto
      rotto», mai un bugcheck, mai byte scritti oltre quelli dichiarati.
- [ ] `ioctlbf` (o `ioctlfuzzer`) sul device, 24 ore con Driver Verifier acceso.
- [ ] Richieste in parallelo da più thread dello stesso processo, e chiusura dell'handle durante una richiesta.
- [ ] Un secondo processo SYSTEM che prova ad aprire il device (deve fallire: esclusivo) e un handle duplicato in
      un altro processo (gli IOCTL devono dare `STATUS_ACCESS_DENIED`).
- [ ] Un amministratore NON SYSTEM che apre il device: deve fallire.

## 4. Prove funzionali e di sicurezza in VM

- [ ] Dopo l'installazione nessun servizio parte con Windows (`sc qc iYokaiAcDrv` e `sc qc iYokaiAC`:
      `DEMAND_START`). Dopo un riavvio il driver non è caricato (`driverquery | findstr iyac`).
- [ ] Sessione completa dal Desktop: il driver si carica, il rapporto arriva, alla fine driver e servizio sono
      fermi. Con 15 minuti senza richieste la sessione si chiude da sola.
- [ ] Protezione: da un amministratore `taskkill /f /pid <servizio>` fallisce e il rapporto conta il tentativo;
      `sc stop iYokaiAC` funziona sempre. Nessun altro processo è toccato (Process Explorer su altri processi).
- [ ] Pipe: un client da un altro eseguibile è rifiutato; un client da rete non si collega; un programma che crea
      la pipe prima del servizio fa fermare il servizio; un messaggio di 71 KB è rifiutato.
- [ ] Elenco: firma sbagliata, un byte cambiato, `\r`, righe doppie, 65 KB → rifiutato con il motivo giusto.
- [ ] Rapporto: `strumenti/verifica_rapporto.py` lo accetta; nonce vecchio, rapporto cambiato, chiave diversa →
      rifiutato.
- [ ] Segnali: con test signing acceso compare `test_signing_attivo`; con debug del kernel
      `debugger_kernel_attivo`; con HVCI spento `hvci_spento`; con Secure Boot spento `secure_boot_spento`.
- [ ] SMBIOS: `smbios_coerente` è `true` sulle VM e sul PC fisico (altrimenti il confronto va tolto o corretto).
- [ ] PCI: sul PC fisico tutti i dispositivi elencati coincidono con Gestione dispositivi; nessun falso allarme
      grave su una configurazione pulita (annotare gli indizi che compaiono comunque).
- [ ] Con una scheda FPGA da sviluppo: compare `produttore_fpga` (e `id_in_elenco_dma` se l'ID è nell'elenco).
- [ ] Collegare e scollegare un dispositivo Thunderbolt **durante** `ENUM_PCI` per 50 volte: nessun bugcheck.
- [ ] Driver vulnerabile noto (in VM isolata, da una raccolta pubblica): con la sua impronta nell'elenco compare
      `driver_vulnerabile_caricato`.

## 5. Revisione del codice (interna)

Per ogni file del driver e del servizio, risposte scritte alle domande di `.claude/regole/SICUREZZA.md` §9:
da dove entra un dato non fidato, chi può chiamare, cosa succede con input vuoto/enorme/ripetuto/in parallelo,
cosa succede se una lettura fallisce, cosa esce nei log o nelle risposte, quale test lo dimostra.

- [ ] `driver/ioctl.c` (lunghezze, buffer condiviso, completamento di ogni richiesta)
- [ ] `driver/driver.c` (apertura, chiusura, scaricamento, riferimenti)
- [ ] `driver/pci.c` (riferimenti ai device, IRP sincrono, stringhe MULTI_SZ)
- [ ] `driver/firmware.c` (tetti, lettura dei flag DMAR/IVRS dentro i limiti)
- [ ] `driver/moduli.c`, `driver/sistema.c`, `driver/protezione.c`
- [ ] `servizio/elenco.c`, `servizio/pipe.c`, `servizio/json.c`, `servizio/rapporto.c`, `servizio/cripto.c`
- [ ] `strumenti/installa.ps1` (ACL della cartella, SDDL del servizio, chiave di registro)

## 6. Privacy

- [ ] Il rapporto non contiene nomi utente, file dell'utente, elenchi di programmi, indirizzi IP locali.
- [ ] Il Desktop mostra il rapporto al giocatore prima dell'invio e spiega cosa contiene.
- [ ] Testo del consenso e informativa pronti (cosa si raccoglie, quando, per quanto tempo si tiene).

## 7. Revisione esterna (prima della firma di produzione)

- [ ] Ditta di sicurezza con esperienza di driver Windows (revisione del codice + fuzzing + prove di
      sfruttamento). Ambito: tutto `ac_driver/`, l'installatore e il protocollo con il server.
- [ ] Rapporto ricevuto; problemi alti e critici corretti e verificati di nuovo dalla ditta.
- [ ] Problemi medi corretti o accettati per iscritto dall'owner con il motivo.
- [ ] Riassunto pubblico della revisione (anti-cheat dichiarato: i giocatori devono potersi fidare).

## 8. Dopo la firma

- [ ] Ogni nuova versione ripete le sezioni 1-4 (e la 7 se cambia il contratto IOCTL o il codice del kernel).
- [ ] Piano di ritiro: se si trova una falla in una versione firmata, si chiede a Microsoft di inserirla nella
      blocklist dei driver vulnerabili e si pubblica subito la versione corretta.

## 9. Prove delle voci AC1 (D187-D192): da fare su Windows

Il codice di queste voci è scritto senza WDK: qui sono verificati solo i test statici (`ac_driver/tests`) e la
sintassi del servizio. Ogni sezione dice cosa provare in VM e sul PC fisico. Un passo che dà un bugcheck o un
valore «letto» ma impossibile è un problema da aprire con il suo test.

### 9.1 Avvio con Windows durante il torneo (D188)

- [ ] VM Windows 11 e Windows 10, VBS acceso e spento: `avvio_torneo.ps1 -Azione apri`, riavvio. Dopo l'accesso
      `sc query iYokaiAcDrv` dà RUNNING **senza** che il servizio sia partito. Nessun bugcheck, nessuna finestra
      «un driver non è stato caricato».
- [ ] Il driver di avvio si carica **senza gruppo**: se `cng.sys` o altro non è ancora pronto il driver parte lo
      stesso (`IyacSha256` apre il provider al primo uso). Controllare `firmware` nel rapporto: impronte presenti.
- [ ] HVCI acceso: il driver partito con Windows non è bloccato (Event Viewer > CodeIntegrity).
- [ ] `iyac_servizio.exe prova <nonce>` dopo il riavvio: `copertura.partito_con_windows = true`,
      `caricato_dopo_secondi` ≤ 90, nessun segnale `copertura_avvio_assente`.
- [ ] Senza riavvio (apri e subito sessione): `partito_con_windows = false`, `riavvio_necessario = true`,
      segnale `copertura_avvio_assente`.
- [ ] A fine sessione con StartType 1 il driver **resta** (`sc query`); dopo `AVVIO chiudi` e una nuova sessione il
      driver si ferma a fine sessione. `sc qc iYokaiAcDrv` torna `DEMAND_START`; nessun altro servizio cambiato.
- [ ] `AVVIO apri` con `System32\drivers\iyac.sys` assente: errore 2, StartType invariato.
- [ ] Scadenza: `AVVIO apri`, poi `TorneoScadenza` nel registro portato a un momento passato: al passo seguente del
      servizio `TorneoAperto = 0` e `sc qc iYokaiAcDrv` torna `DEMAND_START` senza nessun `AVVIO chiudi`.
- [ ] Un PC che non si avvia con il driver in avvio di sistema si recupera dalla Modalità provvisoria (il driver non parte lì).
- [ ] `RIAVVIO attesa`: compare il conto alla rovescia di 5 minuti di Windows con il messaggio; `shutdown /a` lo
      annulla; con un Blocco note con testo non salvato il riavvio **non** chiude il programma in silenzio.
- [ ] `RIAVVIO rimanda` la prima volta annulla e ricomincia 5 minuti; la seconda dà `codice = 536870914`
      (`IYAC_ERR_RINVIO_USATO`). Dopo il riavvio il conto dei rinvii è 0.
- [ ] `RIAVVIO ora` con il torneo chiuso: `codice = 536870913` (`IYAC_ERR_TORNEO_CHIUSO`), nessuno spegnimento.
- [ ] `ErrorControl` normale: simulare un driver che non si carica all'avvio (file rinominato) e controllare che il
      PC parta comunque; poi `AVVIO chiudi`.
- [ ] Un client della pipe diverso dal Desktop registrato prova `AVVIO apri`: rifiutato come per ogni comando.

### 9.2 Registro dall'avvio (D188)

- [ ] Driver Verifier (`/standard` e DDI compliance) con il driver caricato **a inizio avvio** (9.1) e 20 avvii:
      nessun bugcheck; `!poolused` con tag `caYi` stabile (circa 620 KB per il registro) dopo 100 sessioni.
- [ ] `PsSetCreateProcessNotifyRoutineEx` e `PsSetLoadImageNotifyRoutineEx` rispondono `STATUS_SUCCESS` con il driver
      firmato di prova (con `/INTEGRITYCHECK`); senza firma valida lo stato è `STATUS_ACCESS_DENIED` e il rapporto dice
      `registro_non_attivo` (driver vivo, nessun crash).
- [ ] Dopo un avvio con Windows i primi eventi del registro sono i moduli già presenti (`modulo_all_avvio`) e i
      processi di sistema (`smss.exe`, `csrss.exe`): `primo_evento_ms` piccolo, nessun `registro_non_dall_avvio`.
- [ ] Aprire e chiudere 5.000 processi di prova in un minuto: il driver non perde il tempo reale, `mancanti` e
      `sovrascritti_driver` crescono, il servizio resta sotto 1% di CPU. Nessun deadlock con lo scaricamento del driver
      durante la creazione di processi (`sc stop iYokaiAcDrv` mentre se ne creano).
- [ ] Un processo che gira prima della sessione (avviato dopo il driver, prima del servizio) compare nel rapporto.
- [ ] DLL di terzi caricate più volte compaiono una sola volta; DLL di Windows mai (`immagini_non_registrate` sale).
- [ ] Privacy: nel rapporto nessun percorso con un nome utente (`\Users\*\`), nessun nome di persona.
- [ ] Un EXE lanciato da `C:\Users\<nome>\Desktop` compare con il percorso nascosto; da `D:\Giochi` con quello vero.
- [ ] Dimensione del rapporto sotto 1 MB con l'anello pieno (altrimenti c'è `rapporto_troppo_grande`).

### 9.3 Coerenza PCI Express e sonde (D189, D190)

- [ ] Lettura dei 4 KB (`PCI_EXT`) su 20 funzioni diverse (GPU, NVMe, rete, audio, USB, bridge, switch): `lunghezza` 4096
      per quelle con la capacità PCIe, 256 per le altre; Driver Verifier (`/standard`) senza bugcheck.
- [ ] Su un portatile con dispositivi in D3 o in sospensione (rete spenta, GPU ibrida spenta) la lettura non li sveglia
      e non si blocca: `Status` diverso da zero, rapporto con `spazio_esteso_non_letto`, nessun errore del driver.
- [ ] Stesso collegamento visto dal dispositivo e dalla porta sopra: nessun `pcie_link_incoerente` su un PC di serie
      (root port, switch, NVMe in M.2, GPU x16 con riduzione di velocità a riposo: la velocità scende a riposo
      su entrambi i lati, il confronto resta uguale). Se un PC di serie dà il segnale, il confronto va corretto.
- [ ] Endpoint integrati nel chipset (bus 0): nessun `porta_sopra_non_trovata`.
- [ ] `funzione_windows_assente`: scheda di rete con driver e adattatore presente = `presente`; disabilitare
      l'adattatore in Windows lo lascia `presente`; NVMe, hub radice USB e controller audio con driver = `presente`.
- [ ] Sonde: spente di serie (`sonde_accese` falso); `SONDE accendi` fuori dal torneo risponde `rifiutato`.
- [ ] Sulla scheda di prova senza driver (laboratorio, `LABORATORIO_DMA.md`): `PCI_PROBE` legge 16 byte in testa a ogni
      BAR di memoria attivo; su una scheda con il driver caricato la risposta è `IYAC_PROBE_HAS_DRIVER` e nessun byte
      è stato toccato (controllo con un analizzatore di bus o con il registro del dispositivo).
- [ ] Scrittura di prova: il Latency Timer (0x0D) torna al valore di prima (`ripristinato`); su una scheda PCIe vera il
      campo resta 0 (`LatencyAfterWrite` 0); su una scheda che lo tiene scatta `sonda_scrittura_accettata`.
      Staccare l'alimentazione tra scrittura e ripristino non è possibile da software: si prova con il ripristino
      forzato in errore (debugger) e si controlla che il driver ritenti al giro dopo.
- [ ] Nessuna sonda su un dispositivo con driver, con header di tipo diverso da 0, fuori dalla D0, con BAR di porte o
      sotto 1 MB, o su un indirizzo che tocca la RAM (provare con un BAR finto in un test del driver con il debugger).
- [ ] Driver Verifier con IRQL e Special Pool durante 1.000 sonde in fila: nessun bugcheck, memoria stabile.

### 9.4 Tracce della SMM e del firmware (D187)

- [ ] CPU Intel (almeno 2 generazioni), AMD Zen 2 e Zen 4, e una macchina virtuale: `GET_SMM` risponde sempre, con
      Driver Verifier (`/standard`, Special Pool, IRQL) senza bugcheck. Su un MSR assente (VM, CPU vecchia) il campo non
      è valido e il rapporto dice `smi_non_contate`, non si ferma nulla.
- [ ] Il contatore SMI Intel sale dopo una SMI vera (cambiare il profilo ventole con il programma del produttore, o
      scrivere 0xB2 da un driver di prova) e **resta uguale su tutti i core**.
- [ ] AMD: con `PERF_CTL0` libero il contatore parte e conta; con il contatore già usato (`perf stat`, VTune, Hyper-V
      con VBS acceso) il driver NON lo tocca e il rapporto dice `contatore_occupato`; dopo lo scaricamento del driver
      `PERF_CTL0` torna 0. L'evento 0x2B va confermato nella PPR di ogni famiglia: se non conta, correggere.
- [ ] Letture del chipset solo con produttore 0x8086; su una scheda AMD i campi sono `0xFFFFFFFF`/nulli e nessuna
      porta è letta. `SMI_EN` e `SMI_STS` si leggono dove LPC 0x40 ha la base ACPI; altrove il campo resta nullo.
- [ ] `SMM_SAMPLE`: durata 2 ms, nessun blocco udibile dell'audio in riproduzione, nessun DPC watchdog (`!dpcwatchdog`)
      con 64 core logici e con tutte le misure a 5 ms in fila; core arrivato tardi segnato `MISSED`; DPC che non
      finiscono (debugger fermo su un core) = `PARTIAL` e nessun accesso a memoria liberata (Special Pool).
- [ ] Una SMI vera (come sopra) compare come buco sullo stesso istante di quasi tutti i core, lungo alcune decine di µs.
      Con Hyper-V acceso i buchi ci sono anche senza SMI: anotare i valori normali per modello (soglie da fissare).
- [ ] Un PC con BIOS ufficiale e uno con BIOS riflashato (meglio con il cheat vero): confrontare `registri.protezioni`
      e la regolarità delle SMI a riposo e in gioco, con VBS acceso e spento. Fissare le soglie solo dopo.
- [ ] WSMT presente/assente e `Win32_DeviceGuard`: un PC con Secure Launch acceso dà `secure_launch` vero; uno senza dà
      il segnale `secure_launch_spento`. Il WMI risponde da LocalSystem entro 10 secondi.
- [ ] `SeSystemEnvironmentPrivilege`: un programma di prova che accende il privilegio compare nell'elenco con
      `di_windows` falso; il servizio non compare mai; nessun programma di Windows dà falsi allarmi (provare con
      `bcdedit`, Impostazioni, aggiornamenti in corso). Il privilegio del servizio torna com'era dopo ogni lettura.
- [ ] Variabili UEFI: l'elenco si legge da amministratore/SYSTEM senza scrivere nulla; creare una variabile di prova
      con `Set-UefiVariable` e vederla comparire come `nuova` e come `cambiata` nel rapporto.
- [ ] Fuori dal torneo (`TorneoAperto = 0`) il filo non chiama il driver e il rapporto dice `fuori_torneo`.

### 9.5 Overlay nascosti (D188)

- [ ] I modelli di `servizio/dati/overlay_noti.txt` sono PROVVISORI: con Discord, Steam, NVIDIA, Medal, Game Bar,
      Overwolf e AMD in gioco, elencare con `WinObj`/`handle64` i nomi veri degli oggetti (sezioni, eventi, mutex, pipe)
      e correggere il file. Ogni modello deve trovare l'oggetto e nessun altro.
- [ ] Overlay veri a riposo: nessun `overlay_toccato_da_estraneo`, nessun `finestra_esclusa_dalla_cattura_sul_gioco`
      e nessun `finestra_trasparente_sul_gioco_non_nota` (Game Bar e Medal usano `WDA_EXCLUDEFROMCAPTURE` per le
      loro finestre: se compare, decidere se sono da tenere come `finestra_esclusa_dalla_cattura`, segnale debole).
- [ ] Programma di prova con una finestra trasparente a tutto schermo e `SetWindowDisplayAffinity(WDA_EXCLUDEFROMCAPTURE)`:
      compare `finestra_esclusa_dalla_cattura_sul_gioco`. Con la finestra fuori dall'area del gioco compare il segnale debole.
- [ ] Programma di prova che apre lo stesso oggetto condiviso dell'overlay: compare `overlay_toccato_da_estraneo` con il
      suo `pid`; il processo dell'overlay e il gioco non compaiono come estranei.
- [ ] `NtQuerySystemInformation(64)` dal servizio (LocalSystem) restituisce gli indirizzi degli oggetti anche su
      Windows 11 24H2; se sono azzerati il rapporto dice `overlay_handle_non_letti` e va cercata un'altra via.
- [ ] Nessun titolo di finestra e nessun contenuto di processo nel rapporto (solo nome del file, classe, pid); nessun
      percorso con il nome utente. Il tempo di un giro di inventario resta sotto 50 ms con 300 finestre aperte, la
      lettura della tabella degli handle sotto 1 secondo e senza picchi di memoria oltre 100 MB.
- [ ] Fuori dal torneo il campionatore non guarda finestre né handle (`fuori_torneo`).


## 10. Prove delle voci AC4 (D187-D190, D194): da fare su Windows

### 10.1 Variante nel rapporto (D172)

- [ ] Il rapporto ha `driver.variante` di 64 cifre esadecimali; cambiando un byte di `System32\drivers\iyac.sys` o del
      file del servizio la variante cambia; senza uno dei due file è `null`.
- [ ] Registrata la variante con `aggiungi_variante` nel torneo, il rapporto è accettato; con un'altra variante il server risponde 409.

### 10.2 Firmware e SMM: SMI_EN con la base confermata, BIOS dal tipo 0 (D187)

- [ ] Su Intel il rapporto ha `smm.base_acpi_confermata` vero e `smi_en` letto; con `pm_base` diverso da `PM1a_EVT_BLK` della FADT
      (controllare con `acpidump`) `smi_en` è `null` e nessuna porta è stata letta (provare con un debugger/ETW sulle IN del driver).
- [ ] Su un PC senza tabella FACP leggibile o su AMD nessuna schermata blu, `smi_en` `null`.
- [ ] `firmware.bios` ha produttore, versione e data uguali a `wmic bios get manufacturer,smbiosbiosversion,releasedate`; testi senza
      caratteri di controllo, lunghi al massimo 63.

### 10.3 PCIe: AER della porta, SR-IOV, VPD e ROM, sonde a tempi casuali (D190)

- [ ] Ogni funzione ha `vpd`, `rom_registro`, `rom_abilitata`, `sriov`, `firma_capacita`, `compatibile_xilinx7` e `aer_porta`
      (0 = nessun errore, 1 = non correggibile, 2 = correggibile, 3 = tutti e due). Il registro ROM è solo letto: il bit di
      abilitazione non viene mai scritto (confrontare `rom_registro` prima e dopo con `lspci`/RWEverything).
- [ ] Una scheda con SR-IOV (NIC di server) mostra `sriov_totali`/`sriov_attivi` uguali a quelli di Windows (`Get-NetAdapterSriov`).
- [ ] Con un errore AER vero sulla porta (scheda su un adattatore difettoso, o prova in VM) compare `porta_aer_non_correggibile`.
- [ ] Con `SONDE accendi` e a torneo aperto, `sonde_casuali.domande` cresce a intervalli irregolari (20-179 s); spegnendo le sonde
      o chiudendo il torneo si ferma. `false_con_risposta` resta 0 su PC veri (se no, i registri riservati dopo l'ultima
      capacità + 0x200 non sono 0 su quella scheda: allargare la distanza); `diverse_da_prima` resta 0.
- [ ] NON FATTI (serve lavoro in laboratorio): lettura del VPD (richiede una scrittura nel registro indirizzo della capacità),
      intestazione della ROM (si può solo se il firmware l'ha già accesa), errori dell'IOMMU/WHEA, confronto con il profilo
      del blocco Xilinx PG054 (il servizio manda `firma_capacita` e `compatibile_xilinx7`; la tabella di confronto va costruita con le schede di laboratorio).

### 10.4 Overlay: impostazioni del client e cattura di prova (D188)

Scelta (D197): il servizio sta nella sessione 0 e non vede il desktop dell'utente (EnumWindows, GetDC e PrintWindow restano vuoti).
Finestre, cattura e impostazioni le fa iYokai Desktop (`iYokai.exe`) nella sessione dell'utente e le manda con `OVERLAY <struttura fissa>`
(solo flag e conteggi: mai immagini, titoli o memoria di altri processi). Il servizio ne controlla la forma (`IyacAiutanteConvalida`)
prima di usarla. L'aiutante separato `iyac_aiutante.exe` non c'è più. Il Desktop è sotto il controllo del giocatore: un cheat può mandare
un inventario vuoto o falso con una forma valida. Sono segnali deboli, mai prova da soli (D164).

- [ ] In modalità torneo con un overlay in gioco il rapporto ha `overlay.giri` che cresce e `finestre` non vuoto; `OVERLAY` con byte a
      caso risponde `rifiutato` e il servizio non va giù; fuori dal torneo `OVERLAY` è rifiutato.

- [ ] Con Discord installato il rapporto ha `overlay.cliente.letto` vero e le voci con «overlay» nella chiave (nessun'altra voce,
      nessun nome utente). Verificare i nomi veri delle chiavi nel `settings.json` di Discord (`%APPDATA%\discord`): se il tasto
      dell'overlay non sta in quel file (Discord lo tiene nelle impostazioni dell'account) `voci` resta vuoto e `overlay_spento` è `null`:
      in quel caso il punto 3 di COPERTURA_E_OVERLAY.md 2.2 va chiuso con un'altra via.
- [ ] Con l'overlay di Discord spento nelle impostazioni e una finestra sua sopra il gioco compare
      `overlay_cliente_spento_ma_finestra_sul_gioco`; con l'overlay acceso no.
- [ ] Programma di prova con `SetWindowDisplayAffinity(WDA_EXCLUDEFROMCAPTURE)` sul gioco: `finestre[].cattura` vale 1 (PrintWindow
      vede il contenuto) o 2 (nero: compare `overlay_escluso_non_catturabile`). Su Windows 10 e 11 e con la GPU di sistema diversa.
- [ ] Nessuna chiamata a `OpenProcess`/`ReadProcessMemory` verso altri processi (Process Monitor); un'applicazione che non risponde
      non blocca il servizio (`IsHungAppWindow`); al massimo 4 catture per giro, una per finestra al minuto.
- [ ] NON FATTO: miniature DWM (`DwmRegisterThumbnail` vuole una finestra di destinazione: serve il Desktop) e fotogramma
      salvato per i moderatori (D173).

### 10.5 Firmware: seconda sorgente di tempo, APERF/MPERF, porta 0x64, log TCG (D187)

- [ ] `smm.tempo_secondario` ha `pmt_ticks` e `tsc_ticks` nella stessa finestra di 1000 us. Su PC veri `pmt_ticks` ≈ 3580 (3,579545 MHz
      per 1 ms) e `tsc_ticks`/`pmt_ticks` ≈ frequenza TSC / 3,579545 MHz con scarto sotto il 2%; da misurare su PC diversi (Intel, AMD,
      portatili con risparmio energetico) per fissare la soglia lato server. Con Hyper-V acceso il rapporto tra i due non deve cambiare.
- [ ] Senza `PM_TMR_BLK` nella FADT (o fuori da 0x100-0xFFFC) `timer_acpi` è falso e non si legge nessuna porta del timer.
- [ ] `aperf`/`mperf` presenti solo se CPUID.6:ECX[0]; mai errori su CPU senza; il rapporto `aperf/mperf` a riposo e sotto carico è plausibile.
- [ ] `kbc_0x64`: con tastiera PS/2 o emulazione legacy USB il byte è plausibile (0x1C/0x14 a riposo); 0xFF su PC senza controller. La
      porta 0x60 non si legge mai (toglierebbe un tasto dal buffer): controllare con un tracciatore di porte che nessuna IN 0x60 parte dal driver.
- [ ] `firmware.tpm_presente`, `log_tcg_lunghezza` e `log_tcg_sha256` su un PC con TPM 2.0 (e senza TPM: `tpm_assente`); l'impronta cambia
      dopo un riavvio con un'altra configurazione di avvio. Nessun comando mandato al TPM (solo `Tbsi_Get_TCG_Log`).
- [ ] **Quote del TPM (D205).** Sezione `tpm`: `versione` 2, `produttore` (es. 0x494E5443 «INTC»), `firmware`, `ek_pub` (blob RSA),
      `ek_certificato`, `aik` (IdBinding: inizia con TPM2B_PUBLIC), `dichiarazione` (NCRYPT_TPM_PLATFORM_ATTESTATION_STATEMENT),
      `errore` 0. Da confermare su Windows: (a) la magia della dichiarazione (attesa 'plat') e che `quote` sia TPMS_ATTEST o TPM2B_ATTEST;
      (b) che `extraData` della quote sia il nonce del rapporto (o la sua impronta: il server accetta le due forme); (c) che
      `PCP_EKNVCERT`/`PCP_EKCERT` diano un DER (su Intel PTT il certificato arriva dal registro dopo il primo contatto di Windows con
      ekop.intel.com); (d) che i PCR 0-7 rifatti dal server con `log_eventi` coincidano con quelli firmati (nessun `tpm_pcr_diversi_dal_log`).
- [ ] La AIK è effimera (nessun nome): dopo `PULIZIA` e dopo una nuova `SESSIONE` non resta nessuna chiave in
      `certutil -csp "Microsoft Platform Crypto Provider" -key`. Nessun comando distruttivo: solo `TPM2_GetCapability` con
      `Tbsip_Submit_Command` (un test lo controlla); `tpm.msc` dopo la prova mostra lo stesso stato di prima.
- [ ] **Attivazione della AIK (D205).** `SESSIONE` risponde anche con `aik` (IdBinding) ed `ek_pub`; il server controlla gli attributi
      (fixedTPM, fixedParent, sensitiveDataOrigin, restricted, sign, niente decrypt), fa MakeCredential con l'EK (seme RSA-OAEP con
      etichetta «IDENTITY», KDFa, AES-128-CFB, HMAC esterno) e un segreto casuale monouso (in `ac_tpm_attivazioni` solo il suo SHA-256,
      scade in 10 minuti). `ATTIVA <credenziale>` fa `NCryptSetProperty` di `PCP_TPM12_IDACTIVATION` sulla AIK e poi `NCryptGetProperty`
      del segreto; il Desktop lo manda a `POST /api/ac/attiva`. La quote è «valida» solo se firmata dalla AIK attivata in quella sessione
      (stessa chiave del torneo) e con lo stesso EK del rapporto; altrimenti `tpm_aik_non_legata` (peso 35). L'attivazione prova solo
      che chi risponde ha la privata di QUELL'EK, e l'EK arriva dal client: per «valida» serve anche il certificato EK con la stessa
      chiave e la catena fino a una radice nota di `data/tpm_radici`; altrimenti `ek_non_verificato` con `tpm_ek_non_verificato`
      (peso 25). Un TPM 2.0 senza certificato (né `PCP_EKNVCERT` dalla NV né `PCP_EKCERT` scaricato da Windows) dà anche
      `tpm_ek_certificato_assente` (peso 15). Da confermare su Windows:
      (a) che il PCP accetti l'attivazione su una AIK effimera (senza nome); (b) che il formato TPM2B_ID_OBJECT + TPM2B_ENCRYPTED_SECRET
      sia quello atteso (come PCPTool); (c) i tempi: creare la AIK nella `SESSIONE` (RSA 2048 nel TPM) deve stare sotto i 10 secondi
      della pipe. EK solo RSA del modello standard (nameAlg SHA-256, AES-128): un EK ECC dà `tpm_aik_non_legata`.
- [ ] Tipo di TPM: Intel PTT (firmware_cpu), AMD fTPM, Pluton, Infineon/Nuvoton saldato (portatile o PC di marca), modulo sull'header di una
      scheda ASUS/MSI/Gigabyte (`tpm_modulo_esterno`), Hyper-V con vTPM (`tpm_virtuale`). Catena EK verso `data/tpm_radici` valida sui PC veri.
- [ ] **HWID (D205, D205-bis).** Sezione `hwid` solo con SHA-256; il server salva solo HMAC (`ac_hwid`). Tracce: `installazione_ore`,
      `aggiornamento` (chiave `HKLM\SYSTEM\Setup\Source OS` o profilo utente più vecchio di InstallDate: niente `windows_recente`),
      `discord_dopo_ore` (assente se Discord è più vecchio di InstallDate), `mac_sovrascritti` (NetworkAddress solo su schede fisiche PCI,
      scritto dopo l'installazione), `driver_senza_file` (driver del kernel installati nella prima settimana, evento 7045, col file tolto;
      percorsi normalizzati; senza file non c'è firmatario da leggere, quindi è solo un punto di dettaglio), `servizi_dopo`, `setupapi`
      (installazioni del TPM dopo Windows; i dischi solo contati), `dispositivi`: `disco_sistema` (il disco di Windows; esterno se
      rimovibile su un nodo padre, USB, SD o VHD; stesso modello di un disco tolto = rienumerato dal driver RST/VMD), `rete_pci` (schede
      PCI fisse) e `tpm`: nuovi tra i presenti (`DIGCF_PRESENT`), tolti solo entro 7 giorni dall'installazione e al massimo 8. Il
      MachineGuid si confronta solo tra sessioni con la stessa installazione (la data della chiave Cryptography non si usa più).
      Prove dei falsi positivi: reinstallazione con un disco USB, con il driver Intel RST, con una VPN e con CPU-Z: mai 2 coincidenze.
      Le soglie (48 ore, 2 ore per Discord, 10 minuti di margine, 7 giorni) vanno tarate su PC veri.
- [ ] NON FATTI: FLOCKDN e PR0-PR4 della SPI Intel (registri
      MMIO nel BAR SPIBAR del controller 0:1F.5: serve mappare memoria fisica del chipset, da disegnare con cura), registri SMI
      della FCH AMD (MMIO ACPI a 0xFED80000 del chipset: stesso motivo).


## 11. AC immacolato (D197, D187): cosa si prova e limiti onesti

### 11.1 Prove su Windows
- [ ] `SESSIONE` con una build vera: chiave nel TPM (`fornitore tpm`) e niente in `certutil -csp "Microsoft Platform Crypto Provider" -key`
      dopo la `PULIZIA`; con la build di sviluppo risponde `0x20000004`.
- [ ] `RIAVVIO forzato` a T-5: avviso del Desktop, un minuto di Windows, poi i programmi si chiudono; `RIAVVIO rimanda 120` una volta sola,
      il secondo rinvio è rifiutato; con il driver già partito con Windows risponde `0x20000003`.
- [ ] `PULIZIA`: dopo, `sc query iYokaiAC` e `sc query iYokaiAcDrv` non trovano niente, `HKLM\SOFTWARE\iYokai\AC` non c'è, la cartella di
      Program Files e `iyac.sys` non ci sono (o sono in `PendingFileRenameOperations`). Una copia di `iyac_servizio.exe` rinominata in
      `D:\x\a.bin` compare in `copie_trovate` e sparisce; una giunzione verso `C:\Windows` non si segue; il tempo resta sotto 2 minuti.
- [ ] Domande a sorpresa: con il servizio sospeso (Process Explorer, Suspend) per 30 s la risposta arriva tardi (`tardiva`): lo staff
      riceve un segnale con quante e quando, il giocatore **non** è escluso. Una firma sbagliata invece esclude giocatore e squadra.
- [ ] Ricambio: dopo 4 ore il Desktop scarica il pacchetto nuovo, reinstalla il servizio e rifà `SESSIONE`; i rapporti continuano.
      Un rapporto della build vecchia dopo la nuova sessione dà `ac_build_scaduta` (nessuna esclusione; segnale allo staff ogni 5).

### 11.2 Minaccia: cancellazione arbitraria come SYSTEM durante la pulizia

**Minaccia.** La pulizia gira come SYSTEM e cancella copie trovate anche in cartelle scrivibili dall'utente. Se il controllo (è un file
nostro?) e la cancellazione usassero il percorso due volte, tra i due passi l'utente potrebbe cambiare una cartella del percorso in una
giunzione verso `C:\Windows\...` e far cancellare a SYSTEM un file a sua scelta: da lì si arriva ai privilegi di sistema. Con
`MOVEFILE_DELAY_UNTIL_REBOOT` è peggio: il percorso si risolve al riavvio, quando la giunzione può essere ovunque.

**Difesa (pulizia.c).** Un solo handle per file: `CreateFileW` con `GENERIC_READ | DELETE`, `FILE_FLAG_OPEN_REPARSE_POINT`, condivisione
solo in lettura; si rifiuta se `FileAttributeTagInfo` dice reparse point o cartella, o se `GetFinalPathNameByHandleW` non coincide con
il percorso visitato (niente condivisioni di rete). PE e SHA-256 si leggono da quell'handle e la cancellazione è
`SetFileInformationByHandle(FileDispositionInfoEx, DELETE | POSIX_SEMANTICS)` sullo stesso handle (ripiego `FileDispositionInfo`): si
cancella l'oggetto controllato, qualunque cosa diventi il percorso. Una copia in uso fuori dalle nostre cartelle va nel rapporto
(`copie_non_tolte`, lo staff la vede) e non si programma mai al riavvio. `MOVEFILE_DELAY_UNTIL_REBOOT` resta solo per i file installati,
in `System32\drivers` e nella cartella del servizio in Programmi, che `installa.ps1` rende solo per SYSTEM e amministratori (proprietario,
permessi e nessun reparse point controllati, se no corregge e poi si ferma). `disinstalla.ps1` (amministratore, per percorso) le copie
fuori dalle nostre cartelle le elenca soltanto.

- [ ] Prova: copia di `iyac_servizio.exe` in `C:\Users\<utente>\x\a.bin`; durante la ricerca (rallentata con molti file) cambiare `x` in
      una giunzione verso `C:\Windows\System32` con dentro un `a.bin` finto: nessun file di sistema sparisce, la copia o è tolta o è in
      `copie_non_tolte`. Con `a.bin` aperto da un altro programma: `copie_non_tolte`, niente in `PendingFileRenameOperations`.
- [ ] Prova: dopo `installa.ps1` gli utenti non scrivono in `Programmi\iYokai AC` e `dati` (`icacls`); con un permesso di scrittura aggiunto
      a mano, rilanciare `installa.ps1`: lo toglie.

### 11.3 Limiti onesti (da dire all'owner e ai giocatori)
- Il segreto della build sta nel file del servizio, solo mascherato: chi lo estrae (debugger da amministratore, dump del processo prima
  che il driver lo protegga) può firmare sessioni e domande come la build vera. Rimescolare e ricambiare ogni 4 ore alza il costo e
  stringe la finestra, non lo rende impossibile. Una chiave nel TPM legata alla misura dell'avvio sarebbe più forte: non è ancora fatta.
- Le domande a tempo misurano la rete oltre al servizio: 20 secondi sono larghi apposta. Un emulatore veloce con il segreto estratto
  risponde in tempo.
- La pulizia cerca copie per impronta e per la sezione `.iyavv`; un file modificato apposta (sezione rinominata, byte cambiati) non si
  riconosce. Dischi rimovibili e di rete non si guardano. Con il tempo scaduto la ricerca è parziale (`tempo_scaduto`).
- Il riavvio forzato chiude i programmi aperti: va detto prima del torneo, nell'informativa.
- L'inventario delle finestre viene dal Desktop, sotto il controllo del giocatore: segnale debole.
- Il driver delle varianti della riserva cambia solo nel sale: il comportamento è identico, cambia l'impronta. Serve a ritirare in fretta
  una variante studiata, non a nascondere il codice.

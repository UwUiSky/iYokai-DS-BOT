# iYokai AC — copertura dall'accensione e overlay nascosti

Decisione: D188. Issue: #179. Completa D172 (AC temporaneo per torneo) e D173 (overlay nei tornei).

## 1. Copertura dall'accensione alla chiusura del torneo

### 1.1 Cosa cambia
- Oggi il driver parte **su richiesta** (`iyac.inf`, StartType 3). Per i tornei che chiedono l'AC diventa
  **avvio con Windows** (StartType 1, avvio di sistema: prima di ogni processo utente) **solo finché il torneo è aperto**. Alla chiusura
  si toglie e si torna allo stato di prima (D172).
- Dall'avvio il driver registra:
  - processi creati e chiusi (`PsSetCreateProcessNotifyRoutineEx`), con percorso, firma e impronta;
  - immagini caricate, driver compresi (`PsSetLoadImageNotifyRoutineEx`);
  - driver già caricati prima di noi (elenco dei moduli del kernel all'avvio del driver).
- Ciò che succede **prima** del driver (firmware, boot manager, driver di avvio precedenti) lo copre il **log
  dell'avvio misurato** (TCG log + quote del TPM, FIRMWARE_SMM.md 2.4).
- La registrazione va in un file cifrato con la chiave della macchina. Il servizio la manda al server quando parte.
  Si vede quindi anche ciò che è girato prima che il servizio fosse pronto.

### 1.2 Il riavvio
- Il riavvio fa parte del **consenso** al torneo (D172). Lo si dice **prima** di accettare.
- Dopo l'installazione: avviso con **«Riavvia ora»** oppure conto alla rovescia di 5 minuti, rimandabile **una
  volta** (salvare il lavoro aperto). Mai un riavvio senza avviso.
- Finché il PC non si è riavviato con il driver attivo dall'avvio, il giocatore **non può entrare nelle partite**
  del torneo. Il pannello del torneo lo mostra («copertura dall'avvio: no»).
- Il server accetta la sessione solo se il driver dichiara di essere partito con Windows. Lo confermano il tempo
  di avvio del sistema e il primo evento registrato.

### 1.3 Limite onesto
Un driver che parte con Windows non è il primo in assoluto: driver di avvio caricati prima di noi, bootkit e un
hypervisor maligno restano possibili. Contro questi valgono Secure Boot, HVCI, l'avvio misurato (segnali già
raccolti) e, nei tornei di livello alto, Secure Launch (FIRMWARE_SMM.md 2.5). Il driver «ELAM» (primo tra i
driver) è riservato da Microsoft ai prodotti antimalware: **non è disponibile** per un anticheat.

## 2. Overlay «legittimi» usati dai cheat

### 2.1 Il trucco
Il cheat disegna il wall o l'ESP **sullo stesso livello** di un overlay vero (Discord, Medal, NVIDIA, Steam,
Xbox Game Bar, Overwolf, AMD) per sembrare legittimo e restare «stream proof». Due varianti:
- **finestra rubata**: usa la finestra trasparente in primo piano di un programma firmato, o ne crea una uguale,
  e la esclude dalla cattura (`SetWindowDisplayAffinity(WDA_EXCLUDEFROMCAPTURE)`): nelle registrazioni e nelle
  dirette non c'è, sullo schermo sì;
- **memoria dell'overlay**: scrive nel buffer condiviso che il modulo dell'overlay (es. Discord) copia dentro il
  gioco, aperto con tasti diversi da quelli che il client si aspetta.

### 2.2 Cosa facciamo (tutto a torneo aperto, durante le partite)
1. **Inventario delle finestre sopra il gioco**, ogni pochi secondi: in primo piano, trasparenti, che non
   prendono il clic, che coprono la finestra del gioco. Per ognuna: processo proprietario, firma, impronta e
   **affinità di visualizzazione** (`GetWindowDisplayAffinity`). Una finestra esclusa dalla cattura che copre il
   gioco durante una partita è un **segnale forte**: un programma normale non ha motivo di farlo.
2. **Chi tocca la memoria degli overlay.** Per ogni overlay noto teniamo l'elenco dei suoi oggetti di
   comunicazione (memoria condivisa, pipe, finestre). Il servizio guarda **quali processi hanno handle aperti** su
   quegli oggetti. Un processo che non è l'overlay né il gioco è un segnale forte.
3. **Overlay acceso senza il suo tasto.** Leggiamo dalle impostazioni del client (es. Discord) il tasto
   dell'overlay e se l'overlay è acceso. Se l'overlay mostra contenuto mentre è spento nelle impostazioni, o
   senza che il suo tasto sia stato premuto, è un segnale. Teniamo solo «il tasto dell'overlay è stato premuto
   sì/no», mai cosa scrive il giocatore.
4. **Cattura di ciò che il cheat disegna.**
   - Per la variante «memoria dell'overlay» il disegno sta nel buffer condiviso: lo leggiamo **noi**, come fa
     l'overlay, e ne salviamo un fotogramma quando scatta il segnale 2 o 3.
   - Per la variante «finestra esclusa» le API pubbliche di cattura (Desktop Duplication,
     Windows.Graphics.Capture) la lasciano fuori **per scelta di Windows**. Da provare in laboratorio, in ordine:
     `PrintWindow` con contenuto completo, miniature DWM, cattura dell'encoder della scheda video. Se nessuna
     passa, **la prova è l'esclusione stessa**: una zona nera nella cattura dove sullo schermo c'è una finestra
     (confronto tra l'inventario del punto 1 e il fotogramma catturato).
   - Non si cambia l'affinità delle finestre altrui dal kernel (strutture interne di win32k): è fragile e rischia
     schermate blu.
5. I fotogrammi vanno solo ai moderatori del torneo, cifrati, e si cancellano con le regole di D173.

**Dove gira il controllo (AC4).** Il servizio sta nella sessione 0 e non vede il desktop dell'utente: `EnumWindows`, `GetDC`,
`PrintWindow` e `GetWindowDisplayAffinity` lì non trovano nulla. I punti 1, 3 e 4 di questo elenco li fa perciò iYokai Desktop
(`iYokai.exe`, D197: l'aiutante separato non c'è più), nella sessione dell'utente, e li manda al servizio con `OVERLAY`. Legge
solo le impostazioni dell'utente e restituisce flag e conteggi; il servizio controlla la forma del risultato. Viene da un programma
dell'utente: è un segnale debole (D164). Gli handle
sugli oggetti (punto 2) non hanno bisogno del desktop e restano nel servizio.

### 2.3 Hypervisor: perché non ne scriviamo uno nostro
- Su Windows 11 la VBS è quasi sempre accesa: Hyper-V occupa già il livello dell'hypervisor. Un hypervisor
  nostro dovrebbe spegnerla (meno sicurezza per il giocatore) o annidarsi (instabile, lento).
- Un hypervisor non vede comunque l'immagine composta. Quella sta nella memoria della scheda video e la fa il DWM.
- Quello che serve davvero, cioè codice che un cheat nel kernel non può toccare, lo dà la **VBS stessa**:
  - si chiede **HVCI acceso** (già un segnale);
  - si mettono le parti delicate (chiave della macchina, firma del rapporto, controlli di integrità) in un
    **enclave VBS**, che Windows 11 permette ai programmi firmati.
  È protezione a livello di hypervisor senza scrivere un hypervisor.
- Più in basso c'è solo la SMM (FIRMWARE_SMM.md).

## 3. Prove necessarie
1. Riavvio e avvio del driver con Windows su 10 e 11, con VBS acceso e spento; rimozione pulita alla chiusura.
2. Overlay veri (Discord, Medal, NVIDIA, Steam, Game Bar) a riposo: nessun falso allarme dei punti 1-3.
3. Un cheat di prova nostro con la finestra esclusa e uno che scrive nel buffer di un overlay: tutti e due presi.
4. Prove delle vie di cattura del punto 4 su NVIDIA, AMD e Intel.

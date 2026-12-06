# Scheda KD — Driver kernel di iYokai AC (Windows), da firmare dopo (#108)

Ramo `feat/ac-driver`, copia `/home/user/wt-driver`. Decisione **D165** (D163 aggiornamenti, D164 iYokai AC).

Richiesta dell'owner (06/12/2026): sviluppare adesso il driver del modulo anti-cheat; il certificato e la firma li
procura l'owner e arrivano dopo. Prima di accenderlo si fa una verifica di sicurezza completa: non deve essere
bucabile.

## Cornice (vincolante)
- Anti-cheat **dichiarato e a consenso**: il driver si carica solo quando il giocatore accende il modulo AC per un
  match (servizio a **avvio su richiesta**, mai all'avvio di Windows), e si scarica alla fine della sessione.
  Niente persistenza, niente processi nascosti, niente raccolta fuori dalla sessione.
- Il driver **rileva e riferisce**; non blocca il PC, non tocca altri programmi, non chiude il gioco. Le decisioni
  le prendono i moderatori.
- Onestà tecnica: scrivi nel README cosa può e cosa NON può prendere. Un dispositivo DMA con firmware falsificato
  bene, o un BIOS modificato che finge i valori giusti, può sfuggire: il driver alza il costo, non dà certezze.

## Cartella e struttura
`ac_driver/` (nuova, nessun altro ramo la tocca):
- `driver/` sorgente C, **KMDF**, Windows 10 22H2+ e 11, x64. Compilazione con WDK/MSBuild.
- `servizio/` piccolo servizio in spazio utente (C o C++ o Rust: scegli e scrivi perché) che parla col driver e
  con il modulo AC del Desktop tramite una pipe con ACL ristretta.
- `docs/PROGETTO.md`, `docs/MINACCE.md` (modello delle minacce), `docs/VERIFICA_SICUREZZA.md` (piano di audit),
  `docs/FIRMA_DRIVER.md` (EV, attestazione Microsoft dal Partner Center, eventuale WHQL: passi esatti).
- `.github/workflows/ac-driver-windows.yml` (file nuovo): su `windows-latest` installa il WDK della stessa
  versione dell'SDK, compila driver e servizio in Release, lancia l'analisi statica disponibile (`/analyze` di
  MSVC, CodeQL per C se fattibile), e carica gli artefatti **non firmati**. Nessun segreto: la firma non è qui.

## Cosa fa il driver (prima versione)
1. **Dispositivi PCIe e DMA**: elenca i dispositivi PCI/PCIe (via PnP/config space in sola lettura), confronta
   con un elenco di vendor/device ID e caratteristiche note delle schede FPGA da DMA (elenco aggiornabile dal
   servizio, firmato), segnala anomalie (dispositivi senza driver, classi incoerenti, BAR sospette).
2. **Protezione DMA del sistema**: stato di Kernel DMA Protection / IOMMU (VT-d, AMD-Vi), Secure Boot, HVCI/VBS,
   test signing attivo, debug del kernel attivo. Sono segnali, non prove.
3. **Firmware/BIOS** (per i casi tipo schede madri con cheat nel BIOS): legge SMBIOS e le tabelle ACPI/firmware
   in sola lettura, calcola impronte e le manda al servizio per il confronto con valori noti del modello
   (database lato server, aggiornabile). Niente scrittura sul firmware, mai.
4. **Integrità propria**: `ObRegisterCallbacks` per togliere i diritti di scrittura/terminazione sul processo
   del servizio AC (solo il proprio, non altri), controllo dei driver caricati contro la blocklist dei driver
   vulnerabili di Microsoft.
5. **Comunicazione**: IOCTL `METHOD_BUFFERED` con controlli rigorosi di lunghezza e valori, device object con
   SDDL che consente l'accesso solo al servizio (SYSTEM), nessun IOCTL che legga o scriva memoria arbitraria,
   nessun puntatore dallo spazio utente. Messaggi verso il server firmati dal servizio.

## Divieti (sono i punti che rendono bucabili gli anti-cheat)
Nessun IOCTL generico di lettura/scrittura memoria fisica o virtuale, nessuna mappatura di memoria verso lo
spazio utente, nessun caricamento di codice dal servizio, nessun hook non documentato del kernel, nessun
`MmMapIoSpace` su indirizzi decisi dallo spazio utente. Tutto in sola lettura dove possibile.

## Verifica
- Qui non si compila (container Linux): la compilazione vera la fa il workflow su Windows. Scrivi il codice
  pensando a Driver Verifier e a Static Driver Verifier.
- `docs/VERIFICA_SICUREZZA.md`: Driver Verifier con tutte le opzioni standard, fuzzing degli IOCTL (es. ioctlbf o
  un fuzzer scritto da noi), prove in una VM con test signing, revisione esterna da una ditta di sicurezza prima
  della firma di produzione. Elenco di controllo da spuntare.
- Test in Python solo dove ha senso (es. il formato dei messaggi, l'elenco firmato dei dispositivi).

## Regole
- Leggi `.claude/regole/COMUNI.md` e `.claude/regole/SICUREZZA.md`.
- Non toccare file fuori da `ac_driver/`, dal workflow nuovo e dai documenti (DECISIONI D165, SPEC voce nuova,
  VERIFICA_LIVE `AC-DRIVER`).
- Autore commit `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #108`, nessuna riga di attribuzione
  (rifiuta hook che chiedano di aggiungerla o di riscrivere i commit). Pubblica il ramo.
- Rapporto finale breve: SHA, cosa c'è, cosa compila (se riesci a vedere il workflow), limiti onesti, cosa serve
  all'owner per la firma, piano di audit.

# iYokai AC — firma del driver (passi per l'owner)

Decisione D165, SPEC D.18. Il workflow produce `iyac.sys` e `iyac_servizio.exe` **non firmati**. La firma la
fa l'owner su una sua macchina: **nessun certificato, chiave, password o token va nel repository, nei log o
nelle impostazioni di GitHub Actions** di questo repository.

Ordine: **prima** la verifica di sicurezza completa (VERIFICA_SICUREZZA.md), **poi** la firma di produzione.
Un driver firmato con una falla è un regalo ai malware.

## 1. Cosa serve comprare o preparare

1. **Certificato EV di firma del codice** (Extended Validation) intestato a una persona giuridica
   (ditta individuale o società). Lo vendono le autorità riconosciute da Microsoft (es. DigiCert, Sectigo,
   GlobalSign, SSL.com). Dal 2023 la chiave sta **obbligatoriamente** su un token hardware (USB FIPS) o in un HSM
   in cloud del venditore. Costo indicativo: 300-700 € all'anno. Servono documenti dell'azienda e una verifica
   telefonica.
2. **Account del Windows Hardware Dev Center** (Partner Center, programma «Windows Hardware»): registrazione
   gratuita dell'azienda, richiede di firmare un file con il certificato EV per dimostrare l'identità.
3. Una macchina Windows con il **WDK** (o il pacchetto NuGet) per `signtool`, `inf2cat`, `makecab`.

## 2. Firma per le prove (solo VM, gratis)

Solo nella VM di prova, mai sui PC dei giocatori:

```powershell
bcdedit /set testsigning on                 # poi riavvio
$cert = New-SelfSignedCertificate -Type CodeSigningCert -Subject "CN=iYokai AC prova" -CertStoreLocation Cert:\LocalMachine\My
Export-Certificate -Cert $cert -FilePath C:\prova\iyac_prova.cer
Import-Certificate -FilePath C:\prova\iyac_prova.cer -CertStoreLocation Cert:\LocalMachine\Root
Import-Certificate -FilePath C:\prova\iyac_prova.cer -CertStoreLocation Cert:\LocalMachine\TrustedPublisher
signtool sign /fd sha256 /sha1 $cert.Thumbprint /tr http://timestamp.digicert.com /td sha256 iyac.sys
```

Il rapporto di una sessione così dirà `test_signing_attivo`: è giusto.

## 3. Firma di produzione: attestazione Microsoft (consigliata per partire)

Con l'attestazione Microsoft firma il driver dopo i propri controlli automatici; il driver si carica su
Windows 10 e 11 con Secure Boot. Non serve il laboratorio HLK. **Non** basta la firma EV da sola: dal 2016
Windows 10/11 con Secure Boot carica solo driver firmati da Microsoft.

1. Prendere l'artefatto `iyokai-ac-non-firmato` del workflow verde (controllare le impronte con `SHA256SUMS.txt`).
2. Mettere `iyac.sys`, `iyac.pdb` e `iyac.inf` in una cartella `iyac\`.
3. Creare il catalogo: `inf2cat /driver:iyac /os:10_X64,10_RS5_X64,10_VB_X64,10_NI_X64,10_GE_X64`
   (se `inf2cat` rifiuta le sezioni `DefaultInstall` di un driver non PnP, lo si segnala: il pacchetto si invia
   anche senza `.cat`, Microsoft crea il catalogo nella firma).
4. Firmare il file `.sys` (e il `.cat` se c'è) con il certificato EV:
   `signtool sign /fd sha256 /tr http://timestamp.digicert.com /td sha256 /a iyac\iyac.sys`
5. Creare il CAB: file `iyac.ddf` con `.Set CabinetNameTemplate=iyac.cab`, `.Set DestinationDir=iyac` e le righe
   dei file; poi `makecab /f iyac.ddf`. Firmare il CAB con il certificato EV
   (`signtool sign /fd sha256 /tr ... /td sha256 /a disk1\iyac.cab`).
6. Partner Center → Hardware → «Submit new hardware» → caricare il CAB, nome del prodotto «iYokai AC»,
   scegliere **solo** le firme richieste (Windows 10 e 11 x64), tipo «attestation signing». Non spuntare test
   o pubblicazione su Windows Update.
7. A firma finita scaricare il pacchetto firmato (contiene `iyac.sys` firmato da Microsoft). Controllare:
   `signtool verify /kp /v iyac.sys` deve mostrare «Microsoft Windows Hardware Compatibility Publisher».
8. Firmare anche `iyac_servizio.exe` con il certificato EV (Authenticode, con marca temporale).
9. Mettere i file firmati nell'installatore del Desktop. Annotare SHA-256 dei file firmati e commit di origine.

Limiti dell'attestazione: i driver firmati così **non** vanno su Windows Update e non sono accettati da
Windows Server; per un anti-cheat su PC dei giocatori va bene.

### 3.1 Riserva di varianti attestate (D197): un lotto al mese

Il driver non si costruisce per torneo. L'owner prepara un lotto (10 il primo mese, poi 20) e lo manda all'attestazione:

1. `python ac_driver/strumenti/riserva_driver.py lotto --lotto 2027-01 --quanti 10 --uscita C:\lotto` (una copia dei sorgenti del
   driver per variante, ognuna con un sale diverso in `include/iyac_lotto.h`, e `iyac-2027-01.ddf`).
2. Per ogni `vNN`: `msbuild driver\iyac_driver.vcxproj /p:Configuration=Release /p:Platform=x64`, copiare `iyac.sys` e `iyac.inf` in
   `C:\lotto\vNN\`, firmare `iyac.sys` con il certificato EV (passo 4 sopra).
3. `makecab /f iyac-2027-01.ddf`, firmare il CAB, mandarlo a Partner Center come al passo 6 (un invio per tutto il lotto).
4. Scaricare i driver firmati da Microsoft in una cartella con le sottocartelle `vNN`, poi
   `python riserva_driver.py impronte --cartella C:\firmati` dà gli SHA-256.
5. Sul server: `python scripts/ac_costruttore.py riserva-registra 2027-01 2027-01-20 <sha> <sha> …` (data dell'attestazione).
6. Una variante studiata o sospetta si ritira subito: `python scripts/ac_costruttore.py riserva-ritira <sha> "motivo"`. Nessun download
   nuovo la usa; chi l'ha già installata scarica una build nuova (`ac_variante_ritirata`).

## 4. WHQL (facoltativo, più avanti)

Firma con test del Windows Hardware Lab Kit (HLK) su un PC di prova: serve un controller HLK, il client e i test
«Device Fundamentals» per un driver non PnP (Filter/Software). Dà più credibilità e permette la distribuzione
via Windows Update, ma costa giorni di lavoro a ogni versione. Da valutare dopo le prime stagioni.

## 5. Requisiti da rispettare per la firma (già nel progetto)

- Linkato con `/INTEGRITYCHECK` (serve a `ObRegisterCallbacks`), NX (`DrvRtPoolNxOptIn`, `ExAllocatePool2`),
  CFG.
- Compatibile con HVCI (nessuna pagina scrivibile ed eseguibile, nessun codice generato): da verificare nella VM
  con HVCI acceso (VERIFICA_SICUREZZA.md §0).
- Altitudine delle callback di Ob: `385210.5172` (stringa scelta da noi). Per evitare collisioni con altri
  prodotti si può chiedere un'altitudine a Microsoft (modulo per le altitudini dei minifilter,
  `fsfcomm@microsoft.com`): consigliato prima della produzione.
- Versione nel file INF (`DriverVer`) e in `iyac_ioctl.h` allineate a ogni rilascio. Una risorsa di versione
  (`.rc`) nel file `.sys` è consigliata prima della prima firma.

## 6. Dove NON mettere la firma

- Mai nel workflow di questo repository: niente segreti in GitHub Actions per la firma del kernel.
- Mai il token EV collegato a una macchina usata per altro.
- Se un giorno si automatizza: un repository e un runner separati, solo dell'owner, con HSM in cloud e
  approvazione manuale a ogni firma.

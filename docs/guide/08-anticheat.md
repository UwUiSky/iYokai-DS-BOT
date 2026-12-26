# 8. L'anticheat (iYokai AC)

Due pezzi, solo per **Windows 10 e 11 a 64 bit**: un driver (`iyac.sys`) e un servizio (`iyac_servizio.exe`).

> **Oggi non si può distribuire.** Windows carica solo driver firmati da Microsoft, e la firma richiede un certificato a pagamento intestato a una ditta. Finché non c'è, `AC_MODULO_DISPONIBILE` nel `.env` resta `0`.

## 8.1 Averlo già compilato

GitHub lo compila a ogni modifica: **Actions** → **ac-driver-windows** → l'ultima esecuzione verde → **Artifacts** → `iyokai-ac-non-firmato`. Dentro c'è `SHA256SUMS.txt` per controllare i file.

## 8.2 Compilarlo tu

1. Installa **Visual Studio 2022** (Community va bene), con il carico di lavoro **Sviluppo di applicazioni desktop con C++**.
2. Scarica `nuget.exe` da <https://www.nuget.org/downloads> e mettilo in una cartella del PATH.
3. Apri **Developer PowerShell for VS 2022**, dalla cartella del repository:

   ```powershell
   cd ac_driver
   nuget restore packages.config -PackagesDirectory packages
   msbuild driver\iyac_driver.vcxproj /m /p:Configuration=Release /p:Platform=x64
   msbuild servizio\iyac_servizio.vcxproj /m /p:Configuration=Release /p:Platform=x64
   ```

   `nuget restore` scarica da solo gli strumenti di Windows per i driver, nella versione giusta.
4. I file sono in `ac_driver\out\Release`.
5. **Servizio in Rust** (nuovo, da provare accanto a quello in C): installa Rust da <https://rustup.rs>, poi dalla stessa finestra:

   ```powershell
   cd rust
   $env:RUSTFLAGS = "-Dwarnings -Ccontrol-flow-guard"
   cargo build -p iyac-servizio --release --locked --target x86_64-pc-windows-msvc
   cd ..
   ```

   Il file è `ac_driver\rust\target\x86_64-pc-windows-msvc\release\iyac_servizio.exe` e prende il posto di quello in C.

**Controlli**, gli stessi che fa GitHub:

```powershell
msbuild driver\iyac_driver.vcxproj /t:Rebuild /p:Configuration=Release /p:Platform=x64 /p:RunCodeAnalysis=true /p:CodeAnalysisTreatWarningsAsErrors=true
python -m pip install cryptography pytest
python -m pytest -q tests
```

## 8.3 Provarlo

**Solo in una macchina virtuale, mai sul tuo PC**: un errore in un driver blocca Windows. Serve la modalità di prova dei driver e un certificato fatto in casa: [FIRMA_DRIVER.md, punto 2](../../ac_driver/docs/FIRMA_DRIVER.md).

## 8.4 Firmarlo davvero

In breve: certificato **EV** (circa 300-700 € l'anno, serve una ditta), account Microsoft Partner Center, invio del driver, Microsoft lo rimanda firmato. Passo per passo: [FIRMA_DRIVER.md](../../ac_driver/docs/FIRMA_DRIVER.md). Prima della firma si fa tutta la [verifica di sicurezza](../../ac_driver/docs/VERIFICA_SICUREZZA.md).

Solo dopo: `AC_MODULO_DISPONIBILE=1`.

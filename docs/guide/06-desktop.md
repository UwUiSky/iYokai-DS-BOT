# 6. iYokai Desktop

Il programma per PC. Prima serve il [pannello acceso](04-pannello-web.md): il programma parla con quello.

## 6.1 Avviarlo dal sorgente

Windows, Linux o macOS, con Python dalla 3.12 alla 3.14. Dalla cartella del repository:

```bash
cd desktop
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requisiti-gui.txt
pip install -r requisiti-facoltativi.txt   # Windows e macOS: codice nel deposito sicuro
python -m iyokai_desktop gui
```

**Collegarlo:**

1. Scrivi l'indirizzo del pannello. Sul PC di prova: `http://127.0.0.1:8422`.
2. Premi **Collega**: compare un codice come `ABC-DEF`, valido 5 minuti.
3. Su Discord: `/desktop collega` con quel codice → **Conferma**.

Le clip dello schermo e le notifiche native funzionano solo su Windows.

## 6.2 Compilare l'exe e l'installatore

Solo su **Windows 10 o 11 a 64 bit**.

1. Installa **Python 3.13** da <https://www.python.org/downloads/windows/>, con **Add python.exe to PATH**.
2. Installa **Inno Setup 6** da <https://jrsoftware.org/isdl.php>. Poi aggiungi la sua cartella al PATH della finestra:

   ```powershell
   $env:Path += ";C:\Program Files (x86)\Inno Setup 6"
   ```

3. Il compilatore C lo scarica Nuitka da solo la prima volta.
4. Dalla cartella del repository:

   ```powershell
   cd desktop
   py -3.13 -m venv .venv
   .venv\Scripts\Activate.ps1
   python -m pip install --require-hashes -r requisiti-costruzione.lock
   powershell -File costruzione/costruisci.ps1 -Versione 0.1.0
   ```

Ci vuole parecchio, soprattutto la prima volta. Alla fine:

- il programma: `desktop\build\avvio_exe.dist\iYokai.exe`
- l'installatore: `desktop\build\installatore\iYokai-Setup-0.1.0.exe`

**Con la logica in Rust** (in prova): installa anche **Rust** da <https://rustup.rs> (se ti propone i **Visual Studio Build Tools**, accetta:
servono) e aggiungi `-Rust` in fondo all'ultimo comando. La finestra è
la stessa; cambia il motore sotto. Senza `-Rust` si costruisce la versione di sempre.

Il numero in `-Versione` deve essere uguale a `VERSIONE` in `iyokai_desktop\__init__.py`: per una versione nuova cambia prima quello.

**Senza un PC Windows:** GitHub → **Actions** → **desktop-windows** → l'ultima esecuzione verde → **Artifacts** → `iyokai-desktop-windows` (con la logica in Rust: `iyokai-desktop-windows-rust`).

## 6.3 Pubblicare una versione

La firma dei rilasci impedisce a chiunque altro di mandare un aggiornamento finto ai tuoi utenti.

**Una volta sola**, sul tuo PC:

```bash
python3 scripts/firma_rilascio.py genera-chiavi --privata ~/chiavi/iyokai-rilasci.key --scrivi-pubblica desktop/iyokai_desktop/chiave_rilasci.py
```

- La chiave **privata** resta sul tuo PC, con una copia al sicuro. Se la perdi, i programmi già installati non accettano più aggiornamenti.
- La **pubblica** stampata va in `RILASCI_CHIAVE_PUBBLICA` nel `.env` del bot.

**Per ogni versione:**

1. Compila come sopra, aggiungendo `-ChiavePrivata C:\percorso\iyokai-rilasci.key`.
2. Prepara il rilascio, dalla cartella del repository:

   ```powershell
   python scripts\firma_rilascio.py rilascio --versione 0.1.0 --canale stabile --installatore desktop\build\installatore\iYokai-Setup-0.1.0.exe --integrita desktop\build\avvio_exe.dist\integrita.json --privata C:\percorso\iyokai-rilasci.key --uscita rilascio
   ```

3. Copia il contenuto di `rilascio` in `/opt/iyokai/data/rilasci/` sul server. Il bot lo vede entro 30 secondi.

## 6.4 «Windows ha protetto il PC»

Compare perché il programma non ha un certificato a pagamento. Si va su **Ulteriori informazioni** → **Esegui comunque**. Le strade per toglierlo sono in [FIRMA.md](../../desktop/costruzione/FIRMA.md).

Altro sul programma: [desktop/README.md](../../desktop/README.md).

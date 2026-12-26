# Costruisce iYokai.exe (Nuitka standalone) e, se c'è Inno Setup, l'installatore per utente (senza admin).
# Uso, dalla cartella desktop/ su Windows:  powershell -File costruzione/costruisci.ps1 -Versione 0.1.0
# -Rust: la logica del programma e' quella in Rust (desktop\rust, D237), compilata qui; serve rustup. Senza, resta quella in Python.
# Firma: spenta di base. Si accende con -Firma e le variabili descritte in costruzione/FIRMA.md.
# Nuitka compila il codice Python in C (non e' un semplice pacchetto di sorgenti): alza il costo di una copia modificata, non lo azzera.
# Rilasci (AG, D163): -RilasciUrl (o IYOKAI_RILASCI_URL) e' l'indirizzo del pannello che ospita ffmpeg; se manca o non risponde si usa
# la copia fissa nel nostro repository GitHub e, per ultima, BtbN.
# Integrita': con la chiave pubblica scritta in iyokai_desktop\chiave_rilasci.py la costruzione firma l'elenco dei file installati
# (serve la chiave PRIVATA: IYOKAI_CHIAVE_PRIVATA o -ChiavePrivata FILE; mai nel repository). Senza chiave pubblica e' una build di sviluppo.
param([string]$Versione = "0.1.0", [switch]$Firma, [string]$RilasciUrl = $env:IYOKAI_RILASCI_URL, [string]$ChiavePrivata = "", [switch]$Rust)
$ErrorActionPreference = "Stop"
$radice = Split-Path -Parent $PSScriptRoot
Set-Location $radice
# La versione dell'installatore e quella del programma devono essere la stessa: l'elenco firmato dei file la porta.
$versioneCodice = (Select-String -Path "iyokai_desktop\__init__.py" -Pattern '^VERSIONE = "(.*)"').Matches[0].Groups[1].Value
if ($versioneCodice -ne $Versione) { throw "-Versione ($Versione) non e' la VERSIONE del programma ($versioneCodice): cambiala prima in iyokai_desktop\__init__.py" }
$modulo = "iyokai_nativo.pyd"
$argomentiRust = @("--nofollow-import-to=iyokai_nativo")
if ($Rust) {
  Push-Location rust  # qui valgono rust-toolchain.toml e .cargo\config.toml
  try {
    cargo build --release --locked -p iyokai-modulo
    if ($LASTEXITCODE -ne 0) { throw "La logica in Rust non si compila" }
    $pacchettiRust = (cargo metadata --locked --format-version 1 | ConvertFrom-Json).packages | Where-Object { $_.source }
    if ($LASTEXITCODE -ne 0) { throw "Le librerie Rust non si elencano" }
  } finally { Pop-Location }
  Copy-Item rust\target\release\iyokai_nativo.dll $modulo -Force
  $argomentiRust = @("--include-module=iyokai_nativo")
}
python -m nuitka --mode=standalone --enable-plugin=pyside6 --windows-console-mode=disable `
  --include-package=iyokai_desktop --include-data-dir=iyokai_desktop/lingue=iyokai_desktop/lingue `
  --output-dir=build --output-filename=iYokai.exe --assume-yes-for-downloads `
  --company-name="iYokai" --product-name="iYokai Desktop" --file-version="$Versione.0" --product-version="$Versione" `
  @argomentiRust avvio_exe.py
if ($LASTEXITCODE -ne 0) { throw "Nuitka non è riuscito" }
if ((Test-Path "build\avvio_exe.dist\$modulo") -ne [bool]$Rust) { throw "Il modulo Rust non e' come chiesto (-Rust: $Rust)" }
# ffmpeg (registrazione delle clip): se costruzione\ffmpeg\ffmpeg.exe manca, lo scarica da solo (AU, D161).
# Build fissata: BtbN/FFmpeg-Builds, rilascio datato (non "latest"), Windows x64 GPL, ffmpeg 8.1. Ha ddagrab, gfxcapture, NVENC, AMF, QSV e x264
# (controllato sul binario del rilascio). Lo SHA-256 dello zip e' scritto qui sotto: se non coincide si ferma, e il file scaricato si butta.
# Per cambiare versione: nuovo rilascio, nuovo nome dello zip e NUOVO SHA (da checksums.sha256 del rilascio, poi ricalcolato sul file),
# e $ffmpegCopia con il nuovo commit. Al push su main .github/workflows/ffmpeg-copia.yml crea da solo la copia fissa (zip + sorgente).
# Le build di BtbN spariscono dopo qualche settimana: la copia nel nostro repository resta, con lo stesso SHA.
$ffmpegRilascio = "autobuild-2026-12-19-13-21"
$ffmpegZip = "ffmpeg-n8.1.4-43-gfc652537fd-win64-gpl-8.1.zip"
$ffmpegSha256 = "d0369dcb8b6aa43ca2cc98f3410a4c2d8c239931ebc34127e86d6370a0526838"
$ffmpegCopia = "https://github.com/UwUiSky/iYokai-DS-BOT/releases/download/ffmpeg-fc652537fd"
$ffmpegCartella = Join-Path $PSScriptRoot "ffmpeg"
$ffmpeg = Join-Path $ffmpegCartella "ffmpeg.exe"
if (-not (Test-Path $ffmpeg)) {
  if ($ffmpegSha256 -notmatch '^[0-9a-f]{64}$') { throw "Manca lo SHA-256 di ffmpeg nello script: non scarico senza controllo" }
  # Prima il nostro server (scripts/ospita_ffmpeg.py), poi la copia fissa nel repository, poi BtbN: lo SHA-256 e' lo stesso per tutte.
  $fonti = @()
  if ($RilasciUrl -match '^https://') { $fonti += ($RilasciUrl.TrimEnd('/') + "/scarica/ffmpeg/$ffmpegZip") }
  $fonti += "$ffmpegCopia/$ffmpegZip"
  $fonti += "https://github.com/BtbN/FFmpeg-Builds/releases/download/$ffmpegRilascio/$ffmpegZip"
  $lavoro = Join-Path ([System.IO.Path]::GetTempPath()) ("iyokai-ffmpeg-" + [guid]::NewGuid().ToString("N"))
  New-Item -ItemType Directory -Force $lavoro | Out-Null
  try {
    $zip = Join-Path $lavoro $ffmpegZip
    $controllato = $false
    foreach ($url in $fonti) {
      try {
        Write-Host "Scarico ffmpeg ($ffmpegZip) da $url ..."
        Invoke-WebRequest -Uri $url -OutFile $zip -UseBasicParsing
        $trovato = (Get-FileHash -Algorithm SHA256 -Path $zip).Hash.ToLowerInvariant()
        if ($trovato -eq $ffmpegSha256) { $controllato = $true; break }
        Write-Host "SHA-256 diverso dal previsto (atteso $ffmpegSha256, trovato $trovato): butto il file e provo la fonte dopo"
        Remove-Item $zip -Force -ErrorAction SilentlyContinue
      } catch { Write-Host "Non riuscito: $($_.Exception.Message)" }
    }
    if (-not $controllato) { throw "SHA-256 di ffmpeg diverso dal previsto o scaricamento non riuscito da tutte le fonti: non lo uso" }
    Expand-Archive -Path $zip -DestinationPath (Join-Path $lavoro "x") -Force
    $radiceZip = Get-ChildItem (Join-Path $lavoro "x") -Directory | Select-Object -First 1
    New-Item -ItemType Directory -Force $ffmpegCartella | Out-Null
    Copy-Item (Join-Path $radiceZip.FullName "bin\ffmpeg.exe") $ffmpegCartella -Force
    Copy-Item (Join-Path $radiceZip.FullName "LICENSE.txt") (Join-Path $ffmpegCartella "LICENSE-ffmpeg.txt") -Force
  } finally { Remove-Item -Recurse -Force $lavoro -ErrorAction SilentlyContinue }
}
if (-not (Test-Path $ffmpeg)) { throw "ffmpeg.exe non c'e' in costruzione\ffmpeg\ e non si e' potuto scaricare (vedi README, sezione Clip)" }
New-Item -ItemType Directory -Force "build\avvio_exe.dist\ffmpeg" | Out-Null
Copy-Item "$PSScriptRoot\ffmpeg\*" "build\avvio_exe.dist\ffmpeg\" -Force
New-Item -ItemType Directory -Force "build\avvio_exe.dist\licenze" | Out-Null
Copy-Item "$PSScriptRoot\licenze\*" "build\avvio_exe.dist\licenze\" -Force
if ($Rust) {
  # I testi delle licenze delle librerie Rust, presi dai loro stessi pacchetti.
  $testi = foreach ($p in $pacchettiRust) {
    "==== $($p.name) $($p.version) - $($p.license)"
    Get-ChildItem (Split-Path $p.manifest_path) -File | Where-Object { $_.Name -match '^(LICEN[CS]E|COPYING|UNLICENSE|NOTICE)' } | ForEach-Object { Get-Content $_.FullName -Encoding UTF8 }
  }
  $testi | Set-Content "build\avvio_exe.dist\licenze\LICENZE-RUST.txt" -Encoding UTF8
}
if ($Firma) { & "$PSScriptRoot\firma.ps1" "build\avvio_exe.dist\iYokai.exe" }
# Prova che l'exe parte (ogni pagina si costruisce) senza rete e senza toccare le impostazioni vere.
$env:QT_QPA_PLATFORM = "offscreen"
$env:IYOKAI_PROVA_RUST = if ($Rust) { "si" } else { "no" }
& "build\avvio_exe.dist\iYokai.exe" gui --autotest
if ($LASTEXITCODE -ne 0) { throw "L'autotest dell'exe è fallito" }
# Integrita' (AG, D163): DOPO la firma dell'exe (cambia lo SHA) e PRIMA dell'installatore. Con la chiave pubblica scritta serve la privata.
$chiavePubblica = (Select-String -Path "iyokai_desktop\chiave_rilasci.py" -Pattern '^CHIAVE_PUBBLICA = "(.*)"').Matches[0].Groups[1].Value
if ($chiavePubblica -match '^[A-Za-z0-9+/]{43}=$') {
  $argomentiChiave = @()
  if ($ChiavePrivata) { $argomentiChiave = @("--privata", $ChiavePrivata) } elseif (-not $env:IYOKAI_CHIAVE_PRIVATA) { throw "C'e' la chiave pubblica ma manca la privata: usa -ChiavePrivata FILE o la variabile IYOKAI_CHIAVE_PRIVATA (mai nel repository)" }
  python "$radice\..\scripts\firma_rilascio.py" integrita "build\avvio_exe.dist" --versione $Versione @argomentiChiave
  if ($LASTEXITCODE -ne 0) { throw "La firma dell'elenco dei file non e' riuscita" }
} else {
  Write-Host "ATTENZIONE: iyokai_desktop\chiave_rilasci.py non ha la chiave pubblica: build di sviluppo, senza controllo dei file e degli aggiornamenti."
  if ($Firma) { throw "Una build firmata (-Firma) deve avere anche la chiave dei rilasci" }
}
$iscc = Get-Command iscc -ErrorAction SilentlyContinue
if ($iscc) {
  $env:IYOKAI_VERSIONE = $Versione
  $argomenti = @("costruzione\iyokai-desktop.iss")
  if ($Firma) { $argomenti += "/DFirma" }
  iscc @argomenti
  if ($LASTEXITCODE -ne 0) { throw "Inno Setup non è riuscito" }
  if ($Firma) { & "$PSScriptRoot\firma.ps1" "build\installatore\iYokai-Setup-$Versione.exe" }
  Write-Host "Per pubblicare: python scripts\firma_rilascio.py rilascio --versione $Versione --installatore build\installatore\iYokai-Setup-$Versione.exe --integrita build\avvio_exe.dist\integrita.json --uscita <cartella> (poi copiala in data/rilasci/ del server)."
} else { Write-Host "Inno Setup (iscc) non trovato: l'installatore non è stato creato." }

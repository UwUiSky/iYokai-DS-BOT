# Costruisce iYokaiDesktop.exe (Nuitka standalone) e, se c'è Inno Setup, l'installatore per utente (senza admin).
# Uso, dalla cartella desktop/ su Windows:  powershell -File costruzione/costruisci.ps1 -Versione 0.1.0
# Firma: spenta di base. Si accende con -Firma e le variabili descritte in costruzione/FIRMA.md.
param([string]$Versione = "0.1.0", [switch]$Firma)
$ErrorActionPreference = "Stop"
$radice = Split-Path -Parent $PSScriptRoot
Set-Location $radice
python -m nuitka --mode=standalone --enable-plugin=pyside6 --windows-console-mode=disable `
  --include-package=iyokai_desktop --include-data-dir=iyokai_desktop/lingue=iyokai_desktop/lingue `
  --output-dir=build --output-filename=iYokaiDesktop.exe --assume-yes-for-downloads `
  --company-name="iYokai" --product-name="iYokai Desktop" --file-version="$Versione.0" --product-version="$Versione" `
  avvio_exe.py
if ($LASTEXITCODE -ne 0) { throw "Nuitka non è riuscito" }
# ffmpeg (registrazione delle clip): se costruzione\ffmpeg\ffmpeg.exe manca, lo scarica da solo (AU, D161).
# Build fissata: BtbN/FFmpeg-Builds, rilascio datato (non "latest"), Windows x64 GPL, ffmpeg 8.1. Ha ddagrab, gfxcapture, NVENC, AMF, QSV e x264
# (controllato sul binario del rilascio). Lo SHA-256 dello zip e' scritto qui sotto: se non coincide si ferma, e il file scaricato si butta.
# Per cambiare versione: nuovo rilascio, nuovo nome dello zip e NUOVO SHA (da checksums.sha256 del rilascio, poi ricalcolato sul file).
$ffmpegRilascio = "autobuild-2026-12-05-12-43"
$ffmpegZip = "ffmpeg-n8.1.4-3-gdda796fddf-win64-gpl-8.1.zip"
$ffmpegSha256 = "087c06d4a020bbce39d8834d0aeaa7a4c77f88344a9e10df4657655df25faea8"
$ffmpegCartella = Join-Path $PSScriptRoot "ffmpeg"
$ffmpeg = Join-Path $ffmpegCartella "ffmpeg.exe"
if (-not (Test-Path $ffmpeg)) {
  if ($ffmpegSha256 -notmatch '^[0-9a-f]{64}$') { throw "Manca lo SHA-256 di ffmpeg nello script: non scarico senza controllo" }
  $url = "https://github.com/BtbN/FFmpeg-Builds/releases/download/$ffmpegRilascio/$ffmpegZip"
  $lavoro = Join-Path ([System.IO.Path]::GetTempPath()) ("iyokai-ffmpeg-" + [guid]::NewGuid().ToString("N"))
  New-Item -ItemType Directory -Force $lavoro | Out-Null
  try {
    $zip = Join-Path $lavoro $ffmpegZip
    Write-Host "Scarico ffmpeg ($ffmpegZip)..."
    Invoke-WebRequest -Uri $url -OutFile $zip -UseBasicParsing
    $trovato = (Get-FileHash -Algorithm SHA256 -Path $zip).Hash.ToLowerInvariant()
    if ($trovato -ne $ffmpegSha256) { throw "SHA-256 di ffmpeg diverso dal previsto (atteso $ffmpegSha256, trovato $trovato): non lo uso" }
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
if ($Firma) { & "$PSScriptRoot\firma.ps1" "build\avvio_exe.dist\iYokaiDesktop.exe" }
# Prova che l'exe parte (ogni pagina si costruisce) senza rete e senza toccare le impostazioni vere.
$env:QT_QPA_PLATFORM = "offscreen"
& "build\avvio_exe.dist\iYokaiDesktop.exe" gui --autotest
if ($LASTEXITCODE -ne 0) { throw "L'autotest dell'exe è fallito" }
$iscc = Get-Command iscc -ErrorAction SilentlyContinue
if ($iscc) {
  $env:IYOKAI_VERSIONE = $Versione
  $argomenti = @("costruzione\iyokai-desktop.iss")
  if ($Firma) { $argomenti += "/DFirma" }
  iscc @argomenti
  if ($LASTEXITCODE -ne 0) { throw "Inno Setup non è riuscito" }
  if ($Firma) { & "$PSScriptRoot\firma.ps1" "build\installatore\iYokaiDesktop-Setup-$Versione.exe" }
} else { Write-Host "Inno Setup (iscc) non trovato: l'installatore non è stato creato." }

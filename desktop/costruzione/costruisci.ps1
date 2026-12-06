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
# ffmpeg (registrazione delle clip): una build di ffmpeg con ddagrab, NVENC/AMF/QSV e x264 va messa in costruzione\ffmpeg\ (ffmpeg.exe e il suo file di
# licenza; non sta nel repository). Finisce accanto al programma, in ffmpeg\ffmpeg.exe, ed entra anche nell'installatore.
$ffmpeg = Join-Path $PSScriptRoot "ffmpeg\ffmpeg.exe"
if (-not (Test-Path $ffmpeg)) { throw "Manca costruzione\ffmpeg\ffmpeg.exe: serve per le clip (vedi README, sezione Clip)" }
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

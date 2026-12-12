<#
  ac_driver/strumenti/avvio_torneo.ps1
  ====================================
  Porta il driver di iYokai AC ad avvio con Windows (apri) o lo rimette su richiesta (chiudi).
  Serve solo come ripiego da amministratore: di norma lo fa il servizio iYokaiAC con il comando AVVIO,
  quando il torneo con l'AC si apre e quando si chiude. Il driver resta ad avvio con Windows SOLO finche'
  il torneo e' aperto (D188). Non tocca nessun altro servizio.
  Funzioni coperte: SPEC D.18, D188.

  Uso (PowerShell da amministratore):
    .\avvio_torneo.ps1 -Azione apri      # StartType 1: dopo il riavvio il driver parte con Windows
    .\avvio_torneo.ps1 -Azione chiudi    # StartType 3: torna su richiesta (e riavvia nulla)
#>
[CmdletBinding()]
param([Parameter(Mandatory = $true)][ValidateSet('apri', 'chiudi')][string]$Azione)

$ErrorActionPreference = 'Stop'

$principale = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principale.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw "Serve una PowerShell da amministratore."
}

function Invoke-Sc([string[]]$Argomenti) {
    & sc.exe @Argomenti | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "sc.exe $($Argomenti -join ' ') -> $LASTEXITCODE" }
}

$chiave = 'HKLM:\SOFTWARE\iYokai\AC'
if ($Azione -eq 'apri') {
    $file = Join-Path $env:SystemRoot 'System32\drivers\iyac.sys'
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { throw "Manca il driver: $file (esegui installa.ps1)" }
    Invoke-Sc @('config', 'iYokaiAcDrv', 'start=', 'system')
    New-Item -Path $chiave -Force | Out-Null
    Set-ItemProperty -Path $chiave -Name 'TorneoAperto' -Value 1 -Type DWord
    Write-Host "Driver ad avvio con Windows. Riavvia il PC per attivare la copertura dall'accensione."
} else {
    Invoke-Sc @('config', 'iYokaiAcDrv', 'start=', 'demand')
    New-Item -Path $chiave -Force | Out-Null
    Set-ItemProperty -Path $chiave -Name 'TorneoAperto' -Value 0 -Type DWord
    Set-ItemProperty -Path $chiave -Name 'RiavvioRinvii' -Value 0 -Type DWord
    Write-Host "Driver di nuovo su richiesta."
}

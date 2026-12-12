<#
  ac_driver/strumenti/disinstalla.ps1
  ===================================
  Toglie iYokai AC: ferma e cancella i due servizi, toglie i file e la chiave di registro.
  Con -ChiaveFirma cancella anche la chiave di firma dei rapporti (il PC andrà registrato di nuovo).
  Funzioni coperte: SPEC D.18, D165.
#>
[CmdletBinding()]
param([switch]$ChiaveFirma)

$ErrorActionPreference = 'Continue'

$principale = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principale.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw "Serve una PowerShell da amministratore."
}

foreach ($nome in @('iYokaiAC', 'iYokaiAcDrv')) {
    & sc.exe stop $nome | Out-Null
}
Start-Sleep -Seconds 2
foreach ($nome in @('iYokaiAC', 'iYokaiAcDrv')) {
    & sc.exe delete $nome | Out-Null
}

Remove-Item -LiteralPath (Join-Path $env:ProgramFiles 'iYokai AC') -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath (Join-Path $env:SystemRoot 'System32\drivers\iyac.sys') -Force -ErrorAction SilentlyContinue
Remove-Item -Path 'HKLM:\SOFTWARE\iYokai\AC' -Recurse -Force -ErrorAction SilentlyContinue

if ($ChiaveFirma) {
    foreach ($ksp in @('Microsoft Platform Crypto Provider', 'Microsoft Software Key Storage Provider')) {
        try {
            $provider = New-Object System.Security.Cryptography.CngProvider($ksp)
            $chiave = [System.Security.Cryptography.CngKey]::Open('iYokaiAC-firma-rapporti', $provider,
                [System.Security.Cryptography.CngKeyOpenOptions]::MachineKey)
            $chiave.Delete()
        } catch {
            # chiave assente in questo provider: niente da fare
        }
    }
}
Write-Host "iYokai AC rimosso."

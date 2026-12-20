<#
  ac_driver/strumenti/installa.ps1
  ================================
  Installa iYokai AC: copia il servizio in "Programmi\iYokai AC" e il driver in System32\drivers (dove lo
  cerca il caricatore se un torneo lo porta ad avvio con Windows), crea i due servizi A AVVIO SU RICHIESTA
  (all'avvio di Windows il driver parte solo finche' un torneo con l'AC e' aperto: lo decide il servizio con
  il comando AVVIO, oppure avvio_torneo.ps1), permette agli utenti interattivi solo di avviare, fermare e
  interrogare il servizio iYokaiAC, registra l'eseguibile del Desktop ammesso sulla pipe.
  Finestre e overlay li guarda iYokai Desktop nella sessione dell'utente (D197: niente aiutante).
  Funzioni coperte: SPEC D.18, D165, D197.

  Uso (PowerShell da amministratore):
    .\installa.ps1 -Sorgente C:\percorso\out\Release -DesktopExe "C:\Program Files\iYokai\iYokai.exe"
  Il driver deve essere firmato (o, solo nella VM di prova, test signing acceso): vedi docs/FIRMA_DRIVER.md.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Sorgente,
    [Parameter(Mandatory = $true)][string]$DesktopExe
)

$ErrorActionPreference = 'Stop'

$principale = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principale.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw "Serve una PowerShell da amministratore."
}

$driver = Join-Path $Sorgente 'iyac.sys'
$servizio = Join-Path $Sorgente 'iyac_servizio.exe'
foreach ($f in @($driver, $servizio)) {
    if (-not (Test-Path -LiteralPath $f -PathType Leaf)) { throw "Manca il file: $f" }
}
$desktop = (Resolve-Path -LiteralPath $DesktopExe).ProviderPath
# SC4-6: il client ammesso alla pipe è SOLO iYokai.exe installato (cartella degli amministratori), mai python.exe o altro.
$atteso = Join-Path (Join-Path $env:ProgramFiles 'iYokai') 'iYokai.exe'
if (-not [string]::Equals($desktop, $atteso, [System.StringComparison]::OrdinalIgnoreCase)) { throw "DesktopExe deve essere $atteso" }

# Cartella con permessi stretti: scrivono solo SYSTEM e amministratori, gli utenti leggono.
$destinazione = Join-Path $env:ProgramFiles 'iYokai AC'
New-Item -ItemType Directory -Force -Path $destinazione | Out-Null
# La pulizia (servizio SYSTEM) cancella qui e programma al riavvio solo qui: nessun utente deve poter scrivere (D197).
function Set-CartellaProtetta([string]$Percorso) {
    & icacls.exe $Percorso /setowner '*S-1-5-32-544' /T /C | Out-Null
    & icacls.exe $Percorso /reset /T /C | Out-Null
    & icacls.exe $Percorso /inheritance:r /grant:r '*S-1-5-18:(OI)(CI)F' '*S-1-5-32-544:(OI)(CI)F' '*S-1-5-32-545:(OI)(CI)RX' | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "icacls non riuscito su $Percorso" }
}
function Test-CartellaProtetta([string]$Percorso) {
    $ammessi = @('S-1-5-18', 'S-1-5-32-544')   # SYSTEM, Administrators
    $scrittura = [Security.AccessControl.FileSystemRights]'Write, AppendData, CreateFiles, CreateDirectories, Delete, DeleteSubdirectoriesAndFiles, ChangePermissions, TakeOwnership, WriteAttributes, WriteExtendedAttributes'
    foreach ($voce in @(Get-Item -LiteralPath $Percorso -Force) + @(Get-ChildItem -LiteralPath $Percorso -Recurse -Force)) {
        if ($voce.Attributes -band [IO.FileAttributes]::ReparsePoint) { return $false }
        $acl = Get-Acl -LiteralPath $voce.FullName
        if ($acl.GetOwner([Security.Principal.SecurityIdentifier]).Value -notin $ammessi) { return $false }
        foreach ($r in $acl.GetAccessRules($true, $true, [Security.Principal.SecurityIdentifier])) {
            if ($r.AccessControlType -eq 'Allow' -and $r.IdentityReference.Value -notin $ammessi -and ($r.FileSystemRights -band $scrittura)) {
                return $false
            }
        }
    }
    return $true
}
Set-CartellaProtetta $destinazione
Copy-Item -LiteralPath $servizio -Destination $destinazione -Force
# Avviso in chiaro contro il reverse engineering (D197), accanto ai file.
$avviso = Join-Path $Sorgente 'AVVISO.txt'
if (Test-Path -LiteralPath $avviso -PathType Leaf) { Copy-Item -LiteralPath $avviso -Destination $destinazione -Force }
# Dati degli overlay noti (dati\overlay_noti.txt): il servizio li legge accanto al proprio eseguibile.
$datiOrigine = Join-Path $Sorgente 'dati'
if (Test-Path -LiteralPath $datiOrigine -PathType Container) {
    Copy-Item -LiteralPath $datiOrigine -Destination $destinazione -Recurse -Force
}
# Cartella del servizio e dati: solo SYSTEM e amministratori scrivono, gli utenti al massimo leggono. Se no si corregge, poi si ricontrolla.
if (-not (Test-CartellaProtetta $destinazione)) { Set-CartellaProtetta $destinazione }
if (-not (Test-CartellaProtetta $destinazione)) { throw "Permessi della cartella del servizio non sicuri: $destinazione" }

# Il driver sta in System32\drivers (solo SYSTEM e amministratori scrivono): e' il posto da cui un driver di avvio si carica.
$driverDest = Join-Path $env:SystemRoot 'System32\drivers\iyac.sys'
Copy-Item -LiteralPath $driver -Destination $driverDest -Force
$servizioDest = Join-Path $destinazione 'iyac_servizio.exe'

function Invoke-Sc([string[]]$Argomenti) {
    & sc.exe @Argomenti | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "sc.exe $($Argomenti -join ' ') -> $LASTEXITCODE" }
}

# Driver: tipo kernel, avvio su richiesta. Lo avvia solo il servizio iYokaiAC.
Invoke-Sc @('create', 'iYokaiAcDrv', 'type=', 'kernel', 'start=', 'demand', 'error=', 'normal',
            'binPath=', 'System32\drivers\iyac.sys', 'DisplayName=', 'iYokai AC (driver)')

# Servizio: LocalSystem, avvio su richiesta, nessun riavvio automatico se si ferma.
Invoke-Sc @('create', 'iYokaiAC', 'type=', 'own', 'start=', 'demand', 'error=', 'normal',
            'binPath=', "`"$servizioDest`"", 'obj=', 'LocalSystem', 'DisplayName=', 'iYokai AC')
Invoke-Sc @('description', 'iYokaiAC', "Anti-cheat dichiarato di iYokai: gira solo durante una sessione accesa dal giocatore.")
Invoke-Sc @('failure', 'iYokaiAC', 'reset=', '0', 'actions=', '""')

# Gli utenti interattivi (IU) possono avviare (RP), fermare (WP) e interrogare il servizio; niente altro.
Invoke-Sc @('sdset', 'iYokaiAC',
            'D:(A;;CCLCSWRPWPDTLOCRRC;;;SY)(A;;CCDCLCSWRPWPDTLOCRSDRCWDWO;;;BA)(A;;CCLCSWRPWPLOCRRC;;;IU)')

# Eseguibile del Desktop ammesso sulla pipe (HKLM: scrivono solo gli amministratori).
New-Item -Path 'HKLM:\SOFTWARE\iYokai\AC' -Force | Out-Null
Set-ItemProperty -Path 'HKLM:\SOFTWARE\iYokai\AC' -Name 'DesktopExe' -Value $desktop -Type String

Write-Host "iYokai AC installato. Nessun servizio parte con Windows: la sessione la accende il giocatore dal Desktop."
Write-Host "Solo durante un torneo con l'AC il driver passa ad avvio con Windows (avvio_torneo.ps1 o comando AVVIO del servizio)."

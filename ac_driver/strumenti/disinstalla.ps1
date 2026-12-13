<#
  ac_driver/strumenti/disinstalla.ps1
  ===================================
  Toglie iYokai AC a mano, come il comando PULIZIA del servizio (D197): ferma e cancella i due servizi, toglie i file,
  la chiave HKLM\SOFTWARE\iYokai\AC e la vecchia chiave fissa di firma; cerca sui dischi fissi copie dei file dell'AC
  (nome iyac* o sezione .iyavv dell'avviso nei file .exe/.sys/.dll fino a 64 MB), senza seguire giunzioni, con un tetto
  di tempo, e le ELENCA soltanto: cancellare per percorso, da amministratore, file in cartelle scrivibili dagli utenti si
  presta a farsi cancellare altro con una giunzione (la pulizia del servizio lo fa con un solo handle). Al riavvio si
  programmano solo i file installati, in cartelle solo per amministratori. La chiave del torneo non sta mai su disco.
  Funzioni coperte: SPEC D.18, D165, D197.

  Uso (PowerShell da amministratore):  .\disinstalla.ps1 [-Minuti 2] [-SenzaRicerca]
#>
[CmdletBinding()]
param(
    [ValidateRange(1, 30)][int]$Minuti = 2,
    [switch]$SenzaRicerca
)

$ErrorActionPreference = 'Continue'

$principale = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principale.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw "Serve una PowerShell da amministratore."
}

Add-Type -Namespace IyacPulizia -Name Nativo -MemberDefinition @'
[DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
public static extern bool MoveFileEx(string esistente, string nuovo, int flag);
'@
$alRiavvio = 0
$rimossi = 0
function Remove-IyacFile([string]$Percorso) {
    if (-not (Test-Path -LiteralPath $Percorso -PathType Leaf)) { return }
    try {
        Remove-Item -LiteralPath $Percorso -Force -ErrorAction Stop
        $script:rimossi++
    } catch {
        # in uso: si cancella al prossimo riavvio (MOVEFILE_DELAY_UNTIL_REBOOT = 4)
        if ([IyacPulizia.Nativo]::MoveFileEx($Percorso, $null, 4)) { $script:alRiavvio++ }
    }
}

# 1. Servizi: niente più avvio con Windows, fermi, cancellati.
& sc.exe config iYokaiAcDrv start= demand | Out-Null
foreach ($nome in @('iYokaiAC', 'iYokaiAcDrv')) { & sc.exe stop $nome | Out-Null }
Start-Sleep -Seconds 2
foreach ($nome in @('iYokaiAC', 'iYokaiAcDrv')) { & sc.exe delete $nome | Out-Null }

# 2. File installati, registro, vecchia chiave fissa di firma (AC3).
$cartella = Join-Path $env:ProgramFiles 'iYokai AC'
$sha = @{}
foreach ($f in @((Join-Path $env:SystemRoot 'System32\drivers\iyac.sys'), (Join-Path $cartella 'iyac_servizio.exe'))) {
    if (Test-Path -LiteralPath $f -PathType Leaf) { $sha[(Get-FileHash -LiteralPath $f -Algorithm SHA256).Hash] = $true }
}
Remove-IyacFile (Join-Path $env:SystemRoot 'System32\drivers\iyac.sys')
if (Test-Path -LiteralPath $cartella) {
    Get-ChildItem -LiteralPath $cartella -Recurse -File -Force -ErrorAction SilentlyContinue | ForEach-Object { Remove-IyacFile $_.FullName }
    Remove-Item -LiteralPath $cartella -Recurse -Force -ErrorAction SilentlyContinue
}
Remove-Item -Path 'HKLM:\SOFTWARE\iYokai\AC' -Recurse -Force -ErrorAction SilentlyContinue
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

# 3. Copie sui dischi fissi: nome iyac*, o PE con la sezione .iyavv dell'avviso, o impronta dei file installati.
function Test-IyacAvviso([string]$Percorso) {
    try {
        $s = [IO.File]::Open($Percorso, 'Open', 'Read', 'ReadWrite,Delete')
        try {
            $testa = New-Object byte[] 4096
            $n = $s.Read($testa, 0, 4096)
        } finally { $s.Dispose() }
    } catch { return $false }
    if ($n -lt 64 -or $testa[0] -ne 0x4D -or $testa[1] -ne 0x5A) { return $false }
    return ([Text.Encoding]::ASCII.GetString($testa, 0, $n)).Contains(".iyavv`0`0")
}

$copie = @()
if (-not $SenzaRicerca) {
    $fine = (Get-Date).AddMinutes($Minuti)
    $dischi = Get-CimInstance Win32_LogicalDisk -Filter 'DriveType = 3' | ForEach-Object { $_.DeviceID + '\' }
    $pila = New-Object System.Collections.Stack
    foreach ($d in $dischi) { $pila.Push($d) }
    while ($pila.Count -gt 0 -and (Get-Date) -lt $fine) {
        $qui = $pila.Pop()
        try { $voci = [IO.Directory]::EnumerateFileSystemEntries($qui) } catch { continue }
        try {
            foreach ($voce in $voci) {
                if ((Get-Date) -ge $fine) { break }
                try { $info = Get-Item -LiteralPath $voce -Force -ErrorAction Stop } catch { continue }
                if ($info.Attributes -band [IO.FileAttributes]::ReparsePoint) { continue }   # niente giunzioni né link
                if ($info.PSIsContainer) { $pila.Push($voce); continue }
                if ($info.Length -lt 64 -or $info.Length -gt 64MB) { continue }
                $ext = $info.Extension.ToLowerInvariant()
                $nome = $info.Name.ToLowerInvariant()
                if (-not ($nome.StartsWith('iyac') -or $ext -in @('.exe', '.sys', '.dll'))) { continue }
                $nostro = (Test-IyacAvviso $voce)
                if (-not $nostro -and $nome.StartsWith('iyac')) {
                    $nostro = $sha.ContainsKey((Get-FileHash -LiteralPath $voce -Algorithm SHA256).Hash)
                }
                if ($nostro) { $copie += $voce }   # solo elencate: cancellarle per percorso da amministratore non è sicuro
            }
        } catch { continue }
    }
    if ((Get-Date) -ge $fine) { Write-Warning "Tempo finito: la ricerca delle copie non ha visto tutti i dischi." }
}

foreach ($c in $copie) { Write-Host "Copia trovata (controllala e cancellala a mano): $c" }
Write-Host "iYokai AC rimosso. File tolti: $rimossi; al prossimo riavvio: $alRiavvio; copie trovate: $($copie.Count)."
Write-Host "Riavvia il PC per finire la pulizia."

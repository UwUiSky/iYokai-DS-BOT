# avvia.ps1
# =========
# Avvio completo di iYokai su Windows, nell'ordine giusto:
#   1. controlla il file .env;
#   2. prepara l'ambiente Python e installa i requisiti (solo se sono cambiati);
#   3. controlla che il database PostgreSQL risponda (se è locale e DB_DOCKER=1 lo accende con Docker);
#   4. accende il Lavalink locale (Docker Desktop) e aspetta che risponda; Lavalink è FACOLTATIVO: se manca o non
#      risponde c'è solo un avviso, il bot parte lo stesso e la musica si riattiva da sola quando Lavalink torna;
#   5. avvia il bot.
# Uso (PowerShell, dalla cartella del bot):  .\avvia.ps1   oppure  .\avvia.ps1 -SenzaLavalink
#   -Installa: se manca Python 3.11 (o PostgreSQL, o Docker per Lavalink) lo installa con winget, accettando i contratti dei pacchetti.
#              Senza -Installa lo script dice solo il comando winget esatto: su Windows installare chiede conferme, le dai tu.
# Se manca il .env lo crea da .env.example con i segreti che sono solo nostri già generati; resta da compilare solo ciò che hai tu.
# Se Windows blocca lo script: powershell -ExecutionPolicy Bypass -File .\avvia.ps1
# Nessun segreto qui: password e chiavi si leggono dal .env.

param([switch]$SenzaLavalink, [switch]$Installa)

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

$AttesaLavalink = 90    # secondi al massimo: poi il bot parte lo stesso (Lavalink è facoltativo)
$AttesaDb = 60          # secondi

function Info($testo) { Write-Host "[avvio] $testo" }
function Errore($testo) { Write-Host "[avvio] ERRORE: $testo" -ForegroundColor Red; exit 1 }
function Avviso($testo) { Write-Host "[avvio] AVVISO: $testo" -ForegroundColor Yellow }

# Legge una variabile dal .env senza eseguirne il contenuto.
function Leggi-Env($nome) {
    $riga = Get-Content .env | Where-Object { $_ -match "^$nome=" } | Select-Object -Last 1
    if (-not $riga) { return "" }
    $valore = $riga.Substring($nome.Length + 1).Trim()
    return $valore.Trim('"').Trim("'")
}

# Cartelle di lavoro (il bot le crea anche da solo all'avvio)
New-Item -ItemType Directory -Force logs, data | Out-Null

# Programma che manca: con -Installa lo installa con winget, altrimenti dice il comando esatto e si ferma.
function Serve-Winget($id, $nome) {
    $comando = "winget install --id $id -e --accept-package-agreements --accept-source-agreements"
    if (-not $Installa) { Errore "manca $nome. Installalo con:  $comando   (oppure rilancia questo script con -Installa)" }
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) { Errore "manca $nome e winget non c'è: installa $nome a mano." }
    Info "Installo $nome con winget"
    Invoke-Expression $comando
    if ($LASTEXITCODE -ne 0) { Errore "winget non è riuscito a installare $nome." }
    Errore "$nome installato: chiudi e riapri PowerShell, poi rilancia .\avvia.ps1."
}

# Python 3.11 (comando py)
$py311 = $false
if (Get-Command py -ErrorAction SilentlyContinue) { py -3.11 --version 2>$null | Out-Null; $py311 = ($LASTEXITCODE -eq 0) }
if (-not (Test-Path ".venv\Scripts\python.exe") -and -not $py311) { Serve-Winget "Python.Python.3.11" "Python 3.11" }

# 1. Il file .env
if (-not (Test-Path .env)) {
    if (-not $py311) { Errore "manca il file .env. Copia .env.example in .env e compilalo." }
    Info "Creo il file .env da .env.example (segreti nostri già generati)"
    py -3.11 scripts\prepara_env.py prepara --env .env --esempio .env.example
    if ($LASTEXITCODE -ne 0) { Errore "non riesco a creare il .env." }
    $mancanti = (py -3.11 scripts\prepara_env.py mancanti --env .env) -join ", "
    if ($mancanti) { Errore "compila nel .env (solo tu li hai): $mancanti. Poi rilancia .\avvia.ps1." }
}

# 2. Ambiente Python e requisiti
$Py = ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) {
    Info "Creo l'ambiente Python in .venv"
    py -3.11 -m venv .venv
    if ($LASTEXITCODE -ne 0) { Errore "non riesco a creare .venv: serve Python 3.11 (comando py)." }
}
$Impronta = (Get-FileHash requirements.lock -Algorithm SHA256).Hash
$Salvata = if (Test-Path .venv\.requisiti) { Get-Content .venv\.requisiti -Raw } else { "" }
if ($Salvata -ne $Impronta) {
    Info "Installo i requisiti (requirements.lock)"
    & $Py -m pip install --upgrade pip | Out-Null
    & $Py -m pip install -r requirements.lock
    if ($LASTEXITCODE -ne 0) { Errore "installazione dei requisiti non riuscita." }
    Set-Content -Path .venv\.requisiti -Value $Impronta -NoNewline
}

# 3. Database
$env:DB_URL = Leggi-Env "DATABASE_URL"
if (-not $env:DB_URL) { Errore "manca DATABASE_URL nel .env." }
$ProvaDb = @"
import asyncio, os, asyncpg
async def prova():
    c = await asyncpg.connect(os.environ["DB_URL"], timeout=5)
    await c.fetchval("SELECT 1")
    await c.close()
asyncio.run(prova())
"@
function Db-Risponde { & $Py -c $ProvaDb 2>$null | Out-Null; return $LASTEXITCODE -eq 0 }
if (Db-Risponde) {
    Info "Database pronto"
} else {
    if ((Leggi-Env "DB_DOCKER") -eq "1") {
        if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { Errore "DB_DOCKER=1 ma Docker non c'è." }
        Info "Accendo PostgreSQL (Docker)"
        $env:POSTGRES_PASSWORD = & $Py -c 'import os,urllib.parse as u;print(u.unquote(u.urlsplit(os.environ["DB_URL"]).password or ""))'
        Push-Location deploy\postgres
        docker compose up -d
        $esito = $LASTEXITCODE
        Pop-Location
        if ($esito -ne 0) { Errore "docker compose del database non è partito." }
    } else {
        $urlDb = $env:DB_URL
        if ($urlDb -match "@(127\.0\.0\.1|localhost)[:/]" -and -not (Get-Service -Name "postgresql*" -ErrorAction SilentlyContinue) -and -not (Get-Command docker -ErrorAction SilentlyContinue)) {
            Serve-Winget "PostgreSQL.PostgreSQL.17" "PostgreSQL (dopo l'installazione crea l'utente e il database come in deploy\postgres\README.md)"
        }
        Info "Il database non risponde ancora: aspetto (PostgreSQL deve essere acceso, vedi deploy\postgres\README.md)"
    }
    $inizio = Get-Date
    while (-not (Db-Risponde)) {
        if (((Get-Date) - $inizio).TotalSeconds -ge $AttesaDb) {
            Errore "il database non risponde dopo ${AttesaDb}s. Controlla che PostgreSQL sia acceso e che DATABASE_URL sia giusta."
        }
        Start-Sleep -Seconds 2
    }
    Info ("Database pronto in {0:N0}s" -f ((Get-Date) - $inizio).TotalSeconds)
}
Remove-Item env:DB_URL, env:POSTGRES_PASSWORD -ErrorAction SilentlyContinue

# 4. Lavalink locale
$Host_ = Leggi-Env "LAVALINK_HOST"
$Porta = Leggi-Env "LAVALINK_PORT"; if (-not $Porta) { $Porta = "2333" }
$Password = Leggi-Env "LAVALINK_PASSWORD"

function Lavalink-Risponde {
    try {
        $r = Invoke-WebRequest -Uri "http://${Host_}:$Porta/version" -Headers @{ Authorization = $Password } -TimeoutSec 3 -UseBasicParsing
        return $r.StatusCode -eq 200
    } catch { return $false }
}

if ($SenzaLavalink) {
    Info "Lavalink saltato (-SenzaLavalink)"
} elseif ($Host_ -ne "127.0.0.1" -and $Host_ -ne "localhost") {
    Info "Nessun Lavalink locale nel .env (LAVALINK_HOST=$Host_): uso i nodi indicati lì"
} else {
    if (-not $Password -or $Password -eq "CAMBIAMI") {
        Avviso "LAVALINK_PASSWORD non è impostata nel .env: salto Lavalink. Il bot parte lo stesso, senza musica."
    } elseif (Lavalink-Risponde) {
        Info "Lavalink è già acceso"
    } elseif (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
        if ($Installa) { Serve-Winget "Docker.DockerDesktop" "Docker Desktop (per Lavalink)" }
        Avviso "Lavalink locale non risponde e Docker non c'è. Per installarlo:  winget install --id Docker.DockerDesktop -e --accept-package-agreements --accept-source-agreements  (o rilancia con -Installa). Il bot parte lo stesso: la musica si riattiva da sola quando Lavalink torna."
    } else {
        Info "Accendo Lavalink (Docker)"
        $env:LAVALINK_PASSWORD = $Password
        foreach ($nome in "MAIN_RADIO_LOCAL_FOLDER","MUSICA_CARTELLA_OWNER","SPOTIFY_CLIENT_ID","SPOTIFY_CLIENT_SECRET","APPLE_MUSIC_TOKEN","TIDAL_TOKEN","YANDEX_MUSIC_TOKEN") {
            $valore = Leggi-Env $nome
            if ($valore) { Set-Item -Path "env:$nome" -Value $valore }
        }
        Push-Location deploy\lavalink
        docker compose up -d
        $esito = $LASTEXITCODE
        Pop-Location
        if ($esito -ne 0) {
            Avviso "docker compose non è partito (Docker Desktop è acceso?). Il bot parte lo stesso, senza musica per ora."
        } else {
            Info "Aspetto che Lavalink risponda (al massimo ${AttesaLavalink}s)"
            $inizio = Get-Date
            while (-not (Lavalink-Risponde)) {
                if (((Get-Date) - $inizio).TotalSeconds -ge $AttesaLavalink) {
                    Avviso "Lavalink non risponde dopo ${AttesaLavalink}s (guarda: cd deploy\lavalink; docker compose logs lavalink). Il bot parte lo stesso: la musica si riattiva da sola quando Lavalink risponde."
                    break
                }
                Start-Sleep -Seconds 3
            }
            if (Lavalink-Risponde) { Info ("Lavalink pronto in {0:N0}s" -f ((Get-Date) - $inizio).TotalSeconds) }
        }
    }
}

# 5. Il bot
Info "Avvio il bot"
& $Py main.py
exit $LASTEXITCODE

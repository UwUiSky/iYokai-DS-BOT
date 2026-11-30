# Firma un file con signtool. Passo FACOLTATIVO e spento: l'owner per ora non firma (vedi FIRMA.md).
# Servono SIGNTOOL_ARGOMENTI (es. "/fd SHA256 /tr https://... /td SHA256 /f certificato.pfx /p ...") nell'ambiente:
# mai nel repository. Senza, lo script dice che non firma ed esce senza errore.
param([Parameter(Mandatory = $true)][string]$File)
if (-not $env:SIGNTOOL_ARGOMENTI) { Write-Host "Firma non configurata: $File resta non firmato."; exit 0 }
signtool sign $env:SIGNTOOL_ARGOMENTI.Split(" ") $File
if ($LASTEXITCODE -ne 0) { throw "signtool non è riuscito" }

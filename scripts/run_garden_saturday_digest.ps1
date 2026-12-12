<#
.SYNOPSIS
    Executa o envio do resumo semanal de jardinagem (Sábado às 10h) no Bot Telegram Minha Casa.
#>
$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$LogDir = Join-Path $RepoRoot "logs\avisos-jardim-sabado"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$Stamp = Get-Date -Format "yyyy-MM-dd_HH-mm-ss"
$LogFile = Join-Path $LogDir "$Stamp-runner.log"

$PythonExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $PythonExe)) {
    $PythonExe = "python"
}

Set-Location $RepoRoot
$ScriptPath = Join-Path $RepoRoot "scripts\run_garden_saturday_digest.py"
& $PythonExe $ScriptPath *>&1 | Tee-Object -FilePath $LogFile
exit $LASTEXITCODE

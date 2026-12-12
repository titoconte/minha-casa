<#
.SYNOPSIS
    Inicia o Bot dedicado do Telegram do projeto Minha Casa (@cuidador_casa_bot) em background sem duplicar instâncias.
.DESCRIPTION
    Garante instância única, valida o `.env` local (fora do Git), configura UTF-8 e `PYTHONPATH=src`
    e inicia `python -m minha_casa.bot.telegram_bot` desacoplado do shell (fora do Job Object) com logs em `logs/`.
#>
[CmdletBinding()]
param(
    [switch]$CheckOnly
)

$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$EnvFile = Join-Path $RepoRoot ".env"
$LogDir = Join-Path $RepoRoot "logs"

function Test-BotEnvConfigured {
    <#
    .SYNOPSIS
        Verifica se existe arquivo .env com um token real configurado (diferente do placeholder).
    #>
    param([string]$PathToEnv)
    if (-not (Test-Path $PathToEnv)) {
        return $false
    }
    $Raw = Get-Content -Path $PathToEnv -Raw -Encoding UTF8
    if ($Raw -notmatch "MINHA_CASA_BOT_TOKEN\s*=\s*\S+") {
        return $false
    }
    if ($Raw -match "seu_token_do_botfather_aqui") {
        return $false
    }
    return $true
}

function Resolve-PythonExecutable {
    <#
    .SYNOPSIS
        Retorna o caminho completo do interpretador Python 3.13 disponível no ambiente.
    #>
    $VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
    if (Test-Path $VenvPython) {
        return $VenvPython
    }
    $Cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($Cmd -and $Cmd.Source) {
        return $Cmd.Source
    }
    return "C:\Users\titoc\AppData\Local\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\python.exe"
}

if (-not (Test-Path $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
}

if (-not (Test-BotEnvConfigured -PathToEnv $EnvFile)) {
    Write-Output "AVISO: Configure MINHA_CASA_BOT_TOKEN em '$EnvFile' (copie de .env.example) antes de iniciar o bot."
    exit 1
}

if ($CheckOnly) {
    Write-Output "OK: .env configurado e pronto para iniciar o Bot Minha Casa."
    exit 0
}

$Existing = Get-CimInstance Win32_Process -Filter "Name like '%python%'" -ErrorAction SilentlyContinue | Where-Object {
    $_.CommandLine -and $_.CommandLine -like "*minha_casa.bot.telegram_bot*"
}
if ($Existing) {
    Write-Output "Bot Minha Casa já está em execução (PID: $($Existing.ProcessId -join ', '))."
    exit 0
}

$env:PYTHONPATH = Join-Path $RepoRoot "src"
$env:PYTHONUTF8 = "1"
$PythonExe = Resolve-PythonExecutable
$StdoutLog = Join-Path $LogDir "bot_stdout.log"
$StderrLog = Join-Path $LogDir "bot_stderr.log"

$Proc = Start-Process `
    -FilePath $PythonExe `
    -ArgumentList "-m", "minha_casa.bot.telegram_bot" `
    -WorkingDirectory $RepoRoot `
    -WindowStyle Hidden `
    -RedirectStandardOutput $StdoutLog `
    -RedirectStandardError $StderrLog `
    -PassThru

Write-Output "Bot Minha Casa iniciado em background (PID: $($Proc.Id))."
exit 0

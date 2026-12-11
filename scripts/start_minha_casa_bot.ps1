<#
.SYNOPSIS
    Inicia o Bot dedicado do Telegram do projeto Minha Casa em modo local.
.DESCRIPTION
    Valida a presença do arquivo `.env` com `MINHA_CASA_BOT_TOKEN`, configura `PYTHONPATH=src`
    e inicia `python -m minha_casa.bot.telegram_bot` gravando logs em `logs/bot.log`.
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

Set-Location $RepoRoot
$env:PYTHONPATH = Join-Path $RepoRoot "src"
Write-Output "Iniciando Bot Telegram Minha Casa..."
python -m minha_casa.bot.telegram_bot 2>&1 | Tee-Object -FilePath (Join-Path $LogDir "bot.log") -Append

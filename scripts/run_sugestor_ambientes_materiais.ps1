<#
.SYNOPSIS
    Executa a rodada agendada do agente Sugestor de Ambientes com Materiais Reais via agy.exe CLI.
.DESCRIPTION
    Lê `.agents/skills/sugestor-ambientes-materiais/scheduled_prompt.md`, pesquisa sugestões de melhoria
    para os ambientes reais da casa com materiais reais compráveis em Florianópolis/BR, grava relatório
    em 2 camadas no repositório e no Obsidian, importa sugestões no SQLite e notifica no Bot Telegram.
#>
[CmdletBinding()]
param(
    [string]$AgyPath = "C:\Users\titoc\AppData\Local\agy\bin\agy.exe",
    [string]$ObsidianVault = "C:\Users\titoc\OneDrive\Documentos\obsidian\Minha-Casa",
    [string]$Timeout = "15m",
    [ValidateSet("low", "medium", "high", "xhigh", "max")]
    [string]$Effort = "medium",
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$PromptFile = Join-Path $RepoRoot ".agents\skills\sugestor-ambientes-materiais\scheduled_prompt.md"
$LogDir = Join-Path $RepoRoot "logs\sugestor-materiais"

$Today = Get-Date -Format "yyyy-MM-dd"
$Timestamp = Get-Date -Format "yyyy-MM-dd_HH-mm-ss"

if (-not (Test-Path $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
}

$RunLogFile = Join-Path $LogDir "$Timestamp-runner.log"
$AgyLogFile = Join-Path $LogDir "$Timestamp-agy.log"

function Write-SugestorLog {
    <#
    .SYNOPSIS
        Registra uma mensagem com timestamp no console e no arquivo de log local da execução.
    #>
    param([string]$Message)
    $Line = "[{0}] {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $Message
    Write-Output $Line
    Add-Content -Path $RunLogFile -Value $Line -Encoding UTF8
}

function Test-SugestorReport {
    <#
    .SYNOPSIS
        Valida que o relatório de sugestões com materiais reais existe e possui Camada 1 e Camada 2.
    #>
    param([string]$ReportPath)
    if (-not (Test-Path $ReportPath)) {
        Write-SugestorLog "ERRO: Relatório esperado não encontrado em $ReportPath"
        return $false
    }
    $Content = Get-Content -Path $ReportPath -Raw -Encoding UTF8
    if (($Content -notmatch "Camada 1") -or ($Content -notmatch "Camada 2")) {
        Write-SugestorLog "ERRO: Relatório $ReportPath sem seções obrigatórias Camada 1 e Camada 2."
        return $false
    }
    return $true
}

Write-SugestorLog "Iniciando rodada Sugestor de Ambientes com Materiais Reais (data=$Today, timeout=$Timeout, effort=$Effort)."

if (-not (Test-Path $AgyPath)) {
    Write-SugestorLog "ERRO: Executável agy.exe não encontrado em $AgyPath"
    exit 2
}

if (-not (Test-Path $PromptFile)) {
    Write-SugestorLog "ERRO: Prompt agendado não encontrado em $PromptFile"
    exit 3
}

$PromptBody = Get-Content -Path $PromptFile -Raw -Encoding UTF8
$FullPrompt = "Data de referência desta execução: $Today.`n`n$PromptBody"

if ($DryRun) {
    Write-SugestorLog "DRY-RUN habilitado. Comando que seria executado:"
    Write-SugestorLog "$AgyPath --print <scheduled_prompt.md> --add-dir `"$ObsidianVault`" --mode auto --effort $Effort --print-timeout $Timeout --log-file `"$AgyLogFile`""
    exit 0
}

Set-Location $RepoRoot
$env:PYTHONPATH = Join-Path $RepoRoot "src"

Write-SugestorLog "Executando agy.exe em modo --print no workspace $RepoRoot..."
& $AgyPath `
    --print $FullPrompt `
    --add-dir $ObsidianVault `
    --mode auto `
    --effort $Effort `
    --print-timeout $Timeout `
    --log-file $AgyLogFile 2>&1 | Tee-Object -FilePath $RunLogFile -Append

$AgyExitCode = $LASTEXITCODE
Write-SugestorLog "agy.exe finalizado com código de saída: $AgyExitCode"

if ($AgyExitCode -ne 0) {
    Write-SugestorLog "ERRO: Execução do agy.exe falhou (exit=$AgyExitCode)."
    exit $AgyExitCode
}

$RepoReport = Join-Path $RepoRoot "docs\pesquisas\$Today-sugestoes-ambientes-materiais.md"
$ObsidianReport = Join-Path $ObsidianVault "02-Pesquisas\$Today-sugestoes-ambientes-materiais.md"

$RepoOk = Test-SugestorReport -ReportPath $RepoReport
$ObsidianOk = Test-SugestorReport -ReportPath $ObsidianReport

if (-not ($RepoOk -and $ObsidianOk)) {
    Write-SugestorLog "ERRO: Validação pós-execução falhou."
    exit 4
}

Write-SugestorLog "Rodada Sugestor de Ambientes com Materiais Reais concluída e validada com sucesso."
exit 0

<#
.SYNOPSIS
    Executa a rodada semanal do subagente UX/UI Auditor do projeto Minha Casa via agy.exe CLI.
.DESCRIPTION
    Lê `.agents/skills/ux-ui-auditor/weekly_prompt.md`, executa `agy.exe --print` com acesso ao
    repositório `minha_Casa` e ao vault Obsidian `Minha-Casa`, grava logs locais em
    `logs/ux-ui-auditor/` (fora do Git) e valida a entrega dos relatórios de 2 camadas.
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
$PromptFile = Join-Path $RepoRoot ".agents\skills\ux-ui-auditor\weekly_prompt.md"
$LogDir = Join-Path $RepoRoot "logs\ux-ui-auditor"

$Today = Get-Date -Format "yyyy-MM-dd"
$Timestamp = Get-Date -Format "yyyy-MM-dd_HH-mm-ss"

if (-not (Test-Path $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
}

$RunLogFile = Join-Path $LogDir "$Timestamp-runner.log"
$AgyLogFile = Join-Path $LogDir "$Timestamp-agy.log"

function Write-AuditLog {
    <#
    .SYNOPSIS
        Registra uma mensagem com timestamp no console e no arquivo de log local da auditoria.
    #>
    param([string]$Message)
    $Line = "[{0}] {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $Message
    Write-Output $Line
    Add-Content -Path $RunLogFile -Value $Line -Encoding UTF8
}

function Test-AuditTwoLayerReport {
    <#
    .SYNOPSIS
        Valida que a auditoria UX/UI foi gravada e contém as seções Camada 1 e Camada 2.
    #>
    param([string]$ReportPath)
    if (-not (Test-Path $ReportPath)) {
        Write-AuditLog "ERRO: Auditoria esperada não encontrada em $ReportPath"
        return $false
    }
    $Content = Get-Content -Path $ReportPath -Raw -Encoding UTF8
    if (($Content -notmatch "Camada 1") -or ($Content -notmatch "Camada 2")) {
        Write-AuditLog "ERRO: Auditoria $ReportPath não contém as seções obrigatórias Camada 1 e Camada 2."
        return $false
    }
    return $true
}

Write-AuditLog "Iniciando rodada UX/UI Auditor Minha Casa (data=$Today, timeout=$Timeout, effort=$Effort)."

if (-not (Test-Path $AgyPath)) {
    Write-AuditLog "ERRO: Executável agy.exe não encontrado em $AgyPath"
    exit 2
}

if (-not (Test-Path $PromptFile)) {
    Write-AuditLog "ERRO: Prompt semanal não encontrado em $PromptFile"
    exit 3
}

$PromptBody = Get-Content -Path $PromptFile -Raw -Encoding UTF8
$FullPrompt = "Data de referência desta execução: $Today.`n`n$PromptBody"

if ($DryRun) {
    Write-AuditLog "DRY-RUN habilitado. Comando que seria executado:"
    Write-AuditLog "$AgyPath --print <weekly_prompt.md> --add-dir `"$ObsidianVault`" --mode auto --effort $Effort --print-timeout $Timeout --log-file `"$AgyLogFile`""
    exit 0
}

Set-Location $RepoRoot
Write-AuditLog "Executando agy.exe em modo --print no workspace $RepoRoot..."

& $AgyPath `
    --print $FullPrompt `
    --add-dir $ObsidianVault `
    --mode auto `
    --effort $Effort `
    --print-timeout $Timeout `
    --log-file $AgyLogFile 2>&1 | Tee-Object -FilePath $RunLogFile -Append

$AgyExitCode = $LASTEXITCODE
Write-AuditLog "agy.exe finalizado com código de saída: $AgyExitCode"

if ($AgyExitCode -ne 0) {
    Write-AuditLog "ERRO: Execução do agy.exe falhou (exit=$AgyExitCode)."
    exit $AgyExitCode
}

$RepoReport = Join-Path $RepoRoot "docs\auditorias\$Today-auditoria-ux-ui.md"
$ObsidianReport = Join-Path $ObsidianVault "03-Auditorias-UX-UI\$Today-auditoria-ux-ui.md"

$RepoOk = Test-AuditTwoLayerReport -ReportPath $RepoReport
$ObsidianOk = Test-AuditTwoLayerReport -ReportPath $ObsidianReport

if (-not ($RepoOk -and $ObsidianOk)) {
    Write-AuditLog "ERRO: Validação pós-auditoria falhou."
    exit 4
}

Write-AuditLog "Rodada UX/UI Auditor concluída e validada com sucesso."
exit 0

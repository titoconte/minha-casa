<#
.SYNOPSIS
    Registra a tarefa agendada de pesquisas e sugestões de ambientes com materiais reais no Windows.
.DESCRIPTION
    Agenda `scripts/run_sugestor_ambientes_materiais.ps1` duas vezes por semana (Segunda e Sexta às 11h00),
    sem conflitar com as demais tarefas agendadas do ecossistema.
#>
[CmdletBinding()]
param(
    [string]$TaskName = "MinhaCasa-Sugestoes-Ambientes-Materiais",
    [DayOfWeek[]]$DaysOfWeek = @([DayOfWeek]::Monday, [DayOfWeek]::Friday),
    [string]$Time = "11:00"
)

$ErrorActionPreference = "Stop"

function Register-MaterialsSuggestionTask {
    <#
    .SYNOPSIS
        Cria ou atualiza a tarefa recorrente no Agendador de Tarefas do Windows.
    #>
    param(
        [string]$Name,
        [DayOfWeek[]]$Days,
        [string]$AtTime,
        [string]$ScriptPath
    )

    $Action = New-ScheduledTaskAction `
        -Execute "powershell.exe" `
        -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$ScriptPath`""

    $Trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek $Days -At $AtTime
    $Settings = New-ScheduledTaskSettingsSet `
        -AllowStartIfOnBatteries `
        -DontStopIfGoingOnBatteries `
        -StartWhenAvailable

    Register-ScheduledTask `
        -TaskName $Name `
        -Action $Action `
        -Trigger $Trigger `
        -Settings $Settings `
        -Description "Pesquisa 2x/semana de sugestões por ambiente com materiais reais (Floripa/Pet-Safe) + envio no Bot Telegram + encadeamento PO." `
        -Force | Out-Null
}

$RunnerScript = (Resolve-Path (Join-Path $PSScriptRoot "run_sugestor_ambientes_materiais.ps1")).Path
Register-MaterialsSuggestionTask -Name $TaskName -Days $DaysOfWeek -AtTime $Time -ScriptPath $RunnerScript
Write-Output "Tarefa agendada '$TaskName' registrada com sucesso ($($DaysOfWeek -join ', ') às $Time)."

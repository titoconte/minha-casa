<#
.SYNOPSIS
    Registra a tarefa semanal do subagente UX/UI Auditor do projeto Minha Casa no Windows Task Scheduler.
.DESCRIPTION
    Agenda `scripts/run_ux_ui_auditor.ps1` toda quarta-feira às 13h35 (após a rodada de pesquisa).
#>
[CmdletBinding()]
param(
    [string]$TaskName = "MinhaCasa-UX-UI-Auditor",
    [DayOfWeek]$DayOfWeek = [DayOfWeek]::Wednesday,
    [string]$Time = "13:35"
)

$ErrorActionPreference = "Stop"

function Register-UxUiAuditWeeklyTask {
    <#
    .SYNOPSIS
        Cria ou atualiza a tarefa semanal do auditor UX/UI no Agendador de Tarefas do Windows.
    #>
    param(
        [string]$Name,
        [DayOfWeek]$Day,
        [string]$AtTime,
        [string]$ScriptPath
    )

    $Action = New-ScheduledTaskAction `
        -Execute "powershell.exe" `
        -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$ScriptPath`""

    $Trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek $Day -At $AtTime
    $Settings = New-ScheduledTaskSettingsSet `
        -AllowStartIfOnBatteries `
        -DontStopIfGoingOnBatteries `
        -StartWhenAvailable

    Register-ScheduledTask `
        -TaskName $Name `
        -Action $Action `
        -Trigger $Trigger `
        -Settings $Settings `
        -Description "Auditoria semanal de UX/UI do projeto Minha Casa + encadeamento PO Orchestrator." `
        -Force | Out-Null
}

$RunnerScript = (Resolve-Path (Join-Path $PSScriptRoot "run_ux_ui_auditor.ps1")).Path
Register-UxUiAuditWeeklyTask -Name $TaskName -Day $DayOfWeek -AtTime $Time -ScriptPath $RunnerScript
Write-Output "Tarefa agendada '$TaskName' registrada com sucesso ($DayOfWeek às $Time)."

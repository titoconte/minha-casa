<#
.SYNOPSIS
    Registra a tarefa semanal do Casa & Jardim Research Radar no Agendador de Tarefas do Windows.
.DESCRIPTION
    Agenda `scripts/run_casa_jardim_research_agent.ps1` toda quarta-feira às 13h00 (horário livre
    sem conflito com os demais projetos do ecossistema do Tito).
#>
[CmdletBinding()]
param(
    [string]$TaskName = "MinhaCasa-CasaJardim-Research-Radar",
    [DayOfWeek]$DayOfWeek = [DayOfWeek]::Wednesday,
    [string]$Time = "13:00"
)

$ErrorActionPreference = "Stop"

function Register-ResearchWeeklyTask {
    <#
    .SYNOPSIS
        Cria ou atualiza a tarefa semanal no Windows Task Scheduler para o agente de pesquisa.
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
        -Description "Pesquisa semanal Casa & Jardim (Reformas, Decoração e Jardinagem Floripa) + encadeamento PO Orchestrator." `
        -Force | Out-Null
}

$RunnerScript = (Resolve-Path (Join-Path $PSScriptRoot "run_casa_jardim_research_agent.ps1")).Path
Register-ResearchWeeklyTask -Name $TaskName -Day $DayOfWeek -AtTime $Time -ScriptPath $RunnerScript
Write-Output "Tarefa agendada '$TaskName' registrada com sucesso ($DayOfWeek às $Time)."

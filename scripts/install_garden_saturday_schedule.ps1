<#
.SYNOPSIS
    Registra a tarefa agendada de avisos semanais de jardinagem aos Sábados às 10h00 no Windows.
.DESCRIPTION
    Agenda `scripts/run_garden_saturday_digest.ps1` todo sábado às 10h00 para enviar o resumo
    de clima de Floripa, janelas de poda (Mirtilo/Amora), adubação pet-safe e insumos no Telegram.
#>
[CmdletBinding()]
param(
    [string]$TaskName = "MinhaCasa-Avisos-Jardim-Sabado",
    [DayOfWeek[]]$DaysOfWeek = @([DayOfWeek]::Saturday),
    [string]$Time = "10:00"
)

$ErrorActionPreference = "Stop"

function Register-GardenSaturdayTask {
    <#
    .SYNOPSIS
        Cria ou atualiza a tarefa recorrente de sábado às 10h no Agendador de Tarefas do Windows.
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
        -Description "Envia resumo semanal de jardinagem aos Sábados 10h no Bot Minha Casa (clima Floripa, poda, adubação pet-safe e insumos)." `
        -Force | Out-Null
}

$RunnerScript = (Resolve-Path (Join-Path $PSScriptRoot "run_garden_saturday_digest.ps1")).Path
Register-GardenSaturdayTask -Name $TaskName -Days $DaysOfWeek -AtTime $Time -ScriptPath $RunnerScript
Write-Output "Tarefa agendada '$TaskName' registrada com sucesso ($($DaysOfWeek -join ', ') às $Time)."

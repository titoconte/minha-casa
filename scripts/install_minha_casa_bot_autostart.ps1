<#
.SYNOPSIS
    Registra o auto-start + watchdog periódico do Bot Telegram Minha Casa no Windows Task Scheduler.
.DESCRIPTION
    Cria/atualiza a tarefa `MinhaCasa-Telegram-Bot-AutoStart` com gatilho ao logon e verificação
    a cada 10 minutos (watchdog leve que só sobe o bot se ele tiver caído), sem limite de 72h.
#>
[CmdletBinding()]
param(
    [string]$TaskName = "MinhaCasa-Telegram-Bot-AutoStart",
    [int]$WatchdogMinutes = 10
)

$ErrorActionPreference = "Stop"

function Register-BotAutoStartTask {
    <#
    .SYNOPSIS
        Registra a tarefa de auto-start e watchdog do Bot Minha Casa sem ExecutionTimeLimit de 72h.
    #>
    param(
        [string]$Name,
        [string]$ScriptPath,
        [int]$IntervalMinutes
    )

    $Action = New-ScheduledTaskAction `
        -Execute "powershell.exe" `
        -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$ScriptPath`""

    $LogonTrigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
    $WatchdogTrigger = New-ScheduledTaskTrigger `
        -Once `
        -At ((Get-Date).AddMinutes(1)) `
        -RepetitionInterval (New-TimeSpan -Minutes $IntervalMinutes) `
        -RepetitionDuration (New-TimeSpan -Days 3650)

    $Settings = New-ScheduledTaskSettingsSet `
        -AllowStartIfOnBatteries `
        -DontStopIfGoingOnBatteries `
        -StartWhenAvailable `
        -MultipleInstances IgnoreNew `
        -ExecutionTimeLimit (New-TimeSpan -Days 0) `
        -RestartCount 3 `
        -RestartInterval (New-TimeSpan -Minutes 2)

    Register-ScheduledTask `
        -TaskName $Name `
        -Action $Action `
        -Trigger @($LogonTrigger, $WatchdogTrigger) `
        -Settings $Settings `
        -Description "Mantém o Bot dedicado do Telegram do projeto Minha Casa (@cuidador_casa_bot) ativo no logon e via watchdog a cada $IntervalMinutes min." `
        -Force | Out-Null
}

$StartScript = (Resolve-Path (Join-Path $PSScriptRoot "start_minha_casa_bot.ps1")).Path
Register-BotAutoStartTask -Name $TaskName -ScriptPath $StartScript -IntervalMinutes $WatchdogMinutes
Start-ScheduledTask -TaskName $TaskName
Start-Sleep -Seconds 3
Write-Output "Tarefa de auto-start + watchdog '$TaskName' registrada e iniciada (AtLogOn + a cada $WatchdogMinutes min)."

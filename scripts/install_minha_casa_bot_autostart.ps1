<#
.SYNOPSIS
    Registra o auto-start do Bot Telegram Minha Casa no logon do Windows.
.DESCRIPTION
    Cria a tarefa `MinhaCasa-Telegram-Bot-AutoStart` no Windows Task Scheduler executando
    `scripts/start_minha_casa_bot.ps1` em background ao fazer logon.
#>
[CmdletBinding()]
param(
    [string]$TaskName = "MinhaCasa-Telegram-Bot-AutoStart"
)

$ErrorActionPreference = "Stop"

function Register-BotAutoStartTask {
    <#
    .SYNOPSIS
        Registra ou atualiza a tarefa de inicialização automática do Bot Telegram no logon do usuário.
    #>
    param(
        [string]$Name,
        [string]$ScriptPath
    )

    $Action = New-ScheduledTaskAction `
        -Execute "powershell.exe" `
        -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$ScriptPath`""

    $Trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
    $Settings = New-ScheduledTaskSettingsSet `
        -AllowStartIfOnBatteries `
        -DontStopIfGoingOnBatteries `
        -RestartCount 3 `
        -RestartInterval (New-TimeSpan -Minutes 2)

    Register-ScheduledTask `
        -TaskName $Name `
        -Action $Action `
        -Trigger $Trigger `
        -Settings $Settings `
        -Description "Inicia automaticamente o Bot dedicado do Telegram do projeto Minha Casa no logon." `
        -Force | Out-Null
}

$StartScript = (Resolve-Path (Join-Path $PSScriptRoot "start_minha_casa_bot.ps1")).Path
Register-BotAutoStartTask -Name $TaskName -ScriptPath $StartScript
Write-Output "Tarefa de auto-start '$TaskName' registrada com sucesso (AtLogOn para $env:USERNAME)."

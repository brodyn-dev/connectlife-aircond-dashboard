# Registers (or removes) the "ConnectLife Watchdog" scheduled task for the current user.
#   .\install_watchdog.ps1            install: runs at logon, then every 2 minutes
#   .\install_watchdog.ps1 -Remove    uninstall
param([switch]$Remove)

$name = 'ConnectLife Watchdog'

if ($Remove) {
    Unregister-ScheduledTask -TaskName $name -Confirm:$false -ErrorAction SilentlyContinue
    Write-Host "Removed '$name'."
    return
}

$script = Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) 'watchdog.ps1'

# conhost --headless keeps PowerShell from flashing a console window every run.
$action = New-ScheduledTaskAction -Execute 'conhost.exe' `
    -Argument ('--headless powershell.exe -NoProfile -ExecutionPolicy Bypass -File "{0}"' -f $script)

$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$trigger.Repetition = (New-ScheduledTaskTrigger -Once -At (Get-Date) `
    -RepetitionInterval (New-TimeSpan -Minutes 2)).Repetition

$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 1)

Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings `
    -Description 'Restarts the ConnectLife dashboard if it stops answering on port 5000.' -Force | Out-Null
Write-Host "Installed '$name' (at logon, every 2 minutes)."

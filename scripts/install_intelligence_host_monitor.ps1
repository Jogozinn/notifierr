$ErrorActionPreference = 'Stop'
$pulseProject = Split-Path -Parent $PSScriptRoot
$pulseScript = Join-Path $PSScriptRoot 'intelligence_host_heartbeat.ps1'
$pulseAction = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument ('-WindowStyle Hidden -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "{0}"' -f $pulseScript) -WorkingDirectory $pulseProject
$pulseTimer = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 15)
$pulseLogon = New-ScheduledTaskTrigger -AtLogOn -User ([System.Security.Principal.WindowsIdentity]::GetCurrent().Name)
$pulseSettings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -RestartCount 2 -RestartInterval (New-TimeSpan -Minutes 5) -ExecutionTimeLimit (New-TimeSpan -Minutes 2) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'Notifierr - Intelligence Host Pulse' -Action $pulseAction -Trigger @($pulseTimer,$pulseLogon) -Settings $pulseSettings -Description 'Authenticated host contact every 15 minutes; hosted scanner detects missing contact independently. No AI execution.' -Force | Out-Null
Get-ScheduledTaskInfo -TaskName 'Notifierr - Intelligence Host Pulse' | Select-Object LastRunTime,LastTaskResult,NextRunTime

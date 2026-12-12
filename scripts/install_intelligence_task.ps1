$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
$taskScript = Join-Path $PSScriptRoot 'run_intelligence.ps1'
$taskAction = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument ('-WindowStyle Hidden -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "{0}"' -f $taskScript) -WorkingDirectory $taskRoot
$taskTrigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Hours 6)
$taskLogon = New-ScheduledTaskTrigger -AtLogOn -User ([System.Security.Principal.WindowsIdentity]::GetCurrent().Name)
$taskSettings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -RestartCount 2 -RestartInterval (New-TimeSpan -Minutes 15) -ExecutionTimeLimit (New-TimeSpan -Minutes 45) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'Notifierr - Codex Review' -Action $taskAction -Trigger @($taskTrigger,$taskLogon) -Settings $taskSettings -Description 'Six-hour authenticated Codex intelligence reviews; durable production lease, findings and execution health.' -Force | Out-Null
# The previous sync runner can invoke the broken legacy AI path. Research downloads
# remain available manually; the new runner includes its own current/archive feed.
$taskOldSync = Get-ScheduledTask -TaskName 'Notifierr - Research Sync' -ErrorAction SilentlyContinue
if ($taskOldSync) { $taskOldSync | Disable-ScheduledTask | Out-Null }
Get-ScheduledTask -TaskName 'Notifierr - Codex Review' | Get-ScheduledTaskInfo | Select-Object LastRunTime,LastTaskResult,NextRunTime

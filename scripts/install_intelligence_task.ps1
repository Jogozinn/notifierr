$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
$taskScript = Join-Path $PSScriptRoot 'run_intelligence.ps1'
$taskExisting = Get-ScheduledTask -TaskName 'Notifierr - Codex Review' -ErrorAction SilentlyContinue
$taskTimer = @($taskExisting.Triggers | Where-Object { $_.StartBoundary -and $_.Repetition.Interval -eq 'PT6H' } | Select-Object -First 1)
if ($taskTimer.Count -gt 0) {
    $taskTriggers = @($taskExisting.Triggers)
    $taskAnchor = [DateTimeOffset]::Parse($taskTimer[0].StartBoundary).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
} else {
    $taskFirstRun = (Get-Date).AddMinutes(1)
    $taskTriggers = @((New-ScheduledTaskTrigger -Once -At $taskFirstRun -RepetitionInterval (New-TimeSpan -Hours 6)), (New-ScheduledTaskTrigger -AtLogOn -User ([System.Security.Principal.WindowsIdentity]::GetCurrent().Name)))
    $taskAnchor = ([DateTimeOffset]$taskFirstRun).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
}
$taskAction = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument ('-WindowStyle Hidden -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "{0}" -ScheduleAnchor "{1}"' -f $taskScript,$taskAnchor) -WorkingDirectory $taskRoot
$taskSettings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -RestartCount 2 -RestartInterval (New-TimeSpan -Minutes 15) -ExecutionTimeLimit (New-TimeSpan -Minutes 45) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'Notifierr - Codex Review' -Action $taskAction -Trigger $taskTriggers -Settings $taskSettings -Description 'Six-hour authenticated Codex intelligence reviews; durable production lease and anchor-aligned catch-up.' -Force | Out-Null
# The previous sync runner can invoke the broken legacy AI path. Research downloads
# remain available manually; the new runner includes its own current/archive feed.
$taskOldSync = Get-ScheduledTask -TaskName 'Notifierr - Research Sync' -ErrorAction SilentlyContinue
if ($taskOldSync) { $taskOldSync | Disable-ScheduledTask | Out-Null }
Get-ScheduledTask -TaskName 'Notifierr - Codex Review' | Get-ScheduledTaskInfo | Select-Object LastRunTime,LastTaskResult,NextRunTime

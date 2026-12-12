param([string]$RequestKey = '', [string]$ScheduleAnchor = '')
$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
$taskConfigRoot = Join-Path $env:LOCALAPPDATA 'Notifierr\Automation'
$taskConfig = Get-Content -LiteralPath (Join-Path $taskConfigRoot 'config.json') -Raw | ConvertFrom-Json
$taskSecret = (Get-Content -LiteralPath (Join-Path $taskConfigRoot 'intelligence-token.dpapi') -Raw).Trim() | ConvertTo-SecureString
$taskPython = Join-Path $taskRoot '.venv\Scripts\python.exe'
$taskLogRoot = Join-Path $taskRoot 'audit\intelligence'
New-Item -ItemType Directory -Path $taskLogRoot -Force | Out-Null
$taskLog = Join-Path $taskLogRoot ('runner-{0}-utf8.log' -f (Get-Date -Format 'yyyy-MM-dd'))
$env:NOTIFIERR_API_URL = [string]$taskConfig.ApiUrl
$env:NOTIFIERR_INTELLIGENCE_TOKEN = [System.Net.NetworkCredential]::new('', $taskSecret).Password
Push-Location $taskRoot
try {
    $taskArguments = @('-m', 'backend.scripts.intelligence_review', '--codex', [string]$taskConfig.CodexExe)
    if ($RequestKey) { $taskArguments += @('--request-key', $RequestKey) }
    if ($ScheduleAnchor) { $taskArguments += @('--schedule-anchor', $ScheduleAnchor) }
    & $taskPython @taskArguments 2>&1 | Out-File -FilePath $taskLog -Append -Encoding utf8 -Width 4096
    $taskExitCode = $LASTEXITCODE
    if ($taskExitCode -ne 0) { throw "Intelligence review failed (exit $taskExitCode). See $taskLog" }
} finally {
    Pop-Location
    Remove-Item Env:NOTIFIERR_API_URL -ErrorAction SilentlyContinue
    Remove-Item Env:NOTIFIERR_INTELLIGENCE_TOKEN -ErrorAction SilentlyContinue
    $taskSecret = $null
}

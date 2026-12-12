$ErrorActionPreference = 'Stop'
$pulseRoot = Join-Path $env:LOCALAPPDATA 'Notifierr\Automation'
$pulseConfig = Get-Content -LiteralPath (Join-Path $pulseRoot 'config.json') -Raw | ConvertFrom-Json
$pulseSecret = (Get-Content -LiteralPath (Join-Path $pulseRoot 'intelligence-token.dpapi') -Raw).Trim() | ConvertTo-SecureString
$pulseUrl = [string]$pulseConfig.ApiUrl
if (-not $pulseUrl.StartsWith('https://')) { throw 'Host heartbeat requires HTTPS.' }
$pulseHasher = [System.Security.Cryptography.SHA256]::Create()
try {
    $pulseIdentity = [System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value + ':' + $env:COMPUTERNAME
    $pulseDigest = $pulseHasher.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($pulseIdentity))
    $pulseHostId = 'windows:' + ([System.BitConverter]::ToString($pulseDigest).Replace('-', '').ToLowerInvariant()).Substring(0,32)
    $pulseToken = [System.Net.NetworkCredential]::new('', $pulseSecret).Password
    $pulseHeaders = @{ 'X-Notifierr-Intelligence-Token' = $pulseToken }
    $pulseBody = @{ host_id = $pulseHostId } | ConvertTo-Json -Compress
    $pulseResult = Invoke-RestMethod -Method Post -Uri ($pulseUrl.TrimEnd('/') + '/intelligence/host-heartbeat') -Headers $pulseHeaders -ContentType 'application/json' -Body $pulseBody -TimeoutSec 30
    [pscustomobject]@{ state=$pulseResult.state; last_contact_at=$pulseResult.last_contact_at } | ConvertTo-Json -Compress
} finally {
    $pulseHasher.Dispose()
    $pulseToken = $null
    $pulseSecret = $null
    $pulseHeaders = $null
}

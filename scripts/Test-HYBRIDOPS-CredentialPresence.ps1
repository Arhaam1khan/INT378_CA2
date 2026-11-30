[CmdletBinding()]
param()

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$envPath = Join-Path $projectRoot '.env'
$grafanaConfigured = $false
if (Test-Path -LiteralPath $envPath) {
    $line = Get-Content -LiteralPath $envPath | Where-Object { $_ -match '^GF_SECURITY_ADMIN_PASSWORD=(.+)$' } | Select-Object -First 1
    $grafanaConfigured = [bool]$line -and $line -notmatch 'GENERATE_LOCALLY|replace-with|CHANGE_ME'
}
if ($grafanaConfigured) {
    Write-Output 'Local Grafana password: configured'
} else {
    Write-Output 'Local Grafana password: missing or placeholder'
}
Write-Output 'Jenkins GitHub, Docker Hub, and optional application credentials: checked by Jenkins credential binding when their stages are enabled; values are never printed.'
Write-Output 'AWS credentials: not checked; configure an explicitly named IAM Identity Center or temporary-credential profile before an AWS plan.'

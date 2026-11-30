[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$envPath = Join-Path $projectRoot '.env'
$examplePath = Join-Path $projectRoot '.env.example'

if (Test-Path -LiteralPath $envPath) {
    Write-Output 'Local environment file already exists; it was left unchanged.'
    exit 0
}
if (-not (Test-Path -LiteralPath $examplePath)) {
    throw 'The .env.example template is missing.'
}

$template = Get-Content -LiteralPath $examplePath -Raw
$randomBytes = [byte[]]::new(48)
$rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
try { $rng.GetBytes($randomBytes) } finally { $rng.Dispose() }
$password = [Convert]::ToBase64String($randomBytes).TrimEnd('=').Replace('+', '-').Replace('/', '_')
$content = [regex]::Replace(
    $template,
    '(?m)^GF_SECURITY_ADMIN_PASSWORD=.*$',
    "GF_SECURITY_ADMIN_PASSWORD=$password"
)
[System.IO.File]::WriteAllText($envPath, $content, [System.Text.UTF8Encoding]::new($false))
Write-Output 'Created .env with a cryptographically random Grafana administrator password. The value was not displayed.'

[CmdletBinding()]
param(
    [ValidatePattern('^[0-9]+\.[0-9]+\.[0-9]+$')]
    [string]$Version = '0.32.1',
    [string]$ExpectedSha256
)

$ErrorActionPreference = 'Stop'
$service = Get-Service -Name windows_exporter -ErrorAction SilentlyContinue
if ($service) {
    Write-Output "Windows Exporter is already installed (service state: $($service.Status)); no installer was downloaded."
    if ($service.Status -ne 'Running') { Start-Service -Name windows_exporter }
    $existingMetrics = Invoke-WebRequest -Uri 'http://127.0.0.1:9182/metrics' -TimeoutSec 10 -UseBasicParsing
    if ($existingMetrics.StatusCode -ne 200) { throw 'Existing exporter metrics endpoint did not return HTTP 200.' }
    foreach ($metric in @('windows_cpu_time_seconds_total', 'windows_memory_available_bytes', 'windows_logical_disk_free_bytes', 'windows_net_bytes_received_total')) {
        if ($existingMetrics.Content -notmatch [regex]::Escape($metric)) { throw "Existing Exporter is missing expected metric $metric; no installer was run." }
    }
    Write-Output 'Existing Windows Exporter endpoint returned HTTP 200.'
    exit 0
}

$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($identity)
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Installation requires an elevated PowerShell window. Reopen PowerShell with Run as administrator.'
}
$system = Get-CimInstance Win32_OperatingSystem
if ($system.OSArchitecture -notmatch '64-bit|ARM 64-bit') { throw "Unsupported operating-system architecture: $($system.OSArchitecture)." }
if ($system.OSArchitecture -match 'ARM') { throw 'This installer is pinned to AMD64; use the official ARM64 release for this host.' }

$firewallProfiles = Get-NetFirewallProfile -ErrorAction Stop
$enabledProfiles = @($firewallProfiles | Where-Object Enabled)
if ($enabledProfiles.Count -eq 0 -or @($enabledProfiles | Where-Object DefaultInboundAction -ne 'Block').Count -gt 0) {
    throw 'Windows Firewall is not enabled with a default inbound block policy. Configure the firewall safely before installing an exporter that listens for Docker Desktop scrapes.'
}

$releaseUrl = "https://api.github.com/repos/prometheus-community/windows_exporter/releases/tags/v$Version"
$headers = @{ 'User-Agent' = 'HYBRIDOPS-WindowsExporter-Installer'; 'Accept' = 'application/vnd.github+json' }
$release = Invoke-RestMethod -Uri $releaseUrl -Headers $headers -TimeoutSec 30
$assetName = "windows_exporter-$Version-amd64.msi"
$asset = $release.assets | Where-Object name -eq $assetName | Select-Object -First 1
if (-not $asset) { throw "Official release metadata did not contain $assetName." }
$downloadUri = "https://github.com/prometheus-community/windows_exporter/releases/download/v$Version/$assetName"
if ($asset.browser_download_url -ne $downloadUri) { throw 'Release asset URL did not match the expected official repository URL.' }

$temporaryRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("hybridops-exporter-" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $temporaryRoot | Out-Null
$msiPath = Join-Path $temporaryRoot $assetName
try {
    Invoke-WebRequest -Uri $downloadUri -OutFile $msiPath -TimeoutSec 120
    $expected = $ExpectedSha256
    if (-not $expected -and $asset.digest -match '^sha256:([A-Fa-f0-9]{64})$') { $expected = $Matches[1] }
    $actual = (Get-FileHash -LiteralPath $msiPath -Algorithm SHA256).Hash
    if ($expected) {
        if ($actual -ine $expected) { throw 'Downloaded installer SHA-256 did not match release metadata.' }
        Write-Output 'Official release SHA-256 verified.'
    } else {
        $signature = Get-AuthenticodeSignature -LiteralPath $msiPath
        if ($signature.Status -ne [System.Management.Automation.SignatureStatus]::Valid) {
            throw 'This release exposes no checksum through GitHub metadata and the MSI signature is not trusted by Windows. Verify the official self-signed certificate manually or pass a verified -ExpectedSha256; installer was not run.'
        }
        Write-Output 'Authenticode signature verified.'
    }

    $arguments = @(
        '/i', "`"$msiPath`"", '/qn', '/norestart',
        'ENABLED_COLLECTORS=cpu,memory,logical_disk,net,os',
        'LISTEN_ADDR=0.0.0.0', 'LISTEN_PORT=9182', 'REMOVE=FirewallException'
    )
    $process = Start-Process -FilePath 'msiexec.exe' -ArgumentList $arguments -Wait -PassThru
    if ($process.ExitCode -notin @(0, 3010)) { throw "windows_exporter MSI exited with code $($process.ExitCode)." }
} finally {
    Remove-Item -LiteralPath $temporaryRoot -Recurse -Force -ErrorAction SilentlyContinue
}

$service = Get-Service -Name windows_exporter -ErrorAction Stop
if ($service.Status -ne 'Running') { Start-Service -Name windows_exporter }
$metricsUri = 'http://127.0.0.1:9182/metrics'
$metrics = $null
for ($attempt = 0; $attempt -lt 12; $attempt++) {
    try { $metrics = Invoke-WebRequest -Uri $metricsUri -TimeoutSec 5 -UseBasicParsing; break }
    catch { Start-Sleep -Seconds 5 }
}
if (-not $metrics -or $metrics.StatusCode -ne 200) { throw 'Windows Exporter service installed but the local metrics endpoint did not become healthy.' }
foreach ($metric in @('windows_cpu_time_seconds_total', 'windows_memory_available_bytes', 'windows_logical_disk_free_bytes', 'windows_net_bytes_received_total')) {
    if ($metrics.Content -notmatch [regex]::Escape($metric)) { throw "Metrics endpoint is missing the expected collector metric $metric." }
}
Write-Output 'Windows Exporter service is running and CPU, memory, logical-disk, and network metrics are present.'
Write-Output 'No exporter firewall exception was installed. Windows Firewall must remain enabled with inbound blocked by default.'

[CmdletBinding()]
param(
    [switch]$StartDockerDesktop,
    [ValidateRange(10, 300)][int]$WaitSeconds = 90
)

$ErrorActionPreference = 'Continue'
$problems = [System.Collections.Generic.List[string]]::new()
$os = Get-CimInstance Win32_OperatingSystem
$computer = Get-CimInstance Win32_ComputerSystem
Write-Output "Windows: $($os.Caption) | version $($os.Version) | build $($os.BuildNumber) | architecture $($os.OSArchitecture)"
Write-Output "Hardware architecture: $($computer.SystemType)"

$dockerCandidates = @(
    (Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'),
    (Join-Path ${env:ProgramFiles(x86)} 'Docker\Docker\Docker Desktop.exe'),
    (Join-Path $env:LOCALAPPDATA 'Programs\DockerDesktop\Docker Desktop.exe')
)
$dockerDesktopPath = $dockerCandidates | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -First 1
if (-not $dockerDesktopPath) {
    $uninstallKeys = @(
        'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Docker Desktop',
        'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\Docker Desktop'
    )
    foreach ($key in $uninstallKeys) {
        $entry = Get-ItemProperty -LiteralPath $key -ErrorAction SilentlyContinue
        if ($entry.InstallLocation) {
            $candidate = Join-Path $entry.InstallLocation 'Docker Desktop.exe'
            if (Test-Path -LiteralPath $candidate) { $dockerDesktopPath = $candidate; break }
        }
    }
}
if ($dockerDesktopPath) { Write-Output "Docker Desktop: installed at $dockerDesktopPath" }
else { Write-Output 'Docker Desktop: not detected'; $problems.Add('Install Docker Desktop for Windows, then select the Linux container engine.') }

$docker = Get-Command docker -ErrorAction SilentlyContinue
$dockerProcess = Get-Process -Name 'Docker Desktop' -ErrorAction SilentlyContinue
if (-not $docker) {
    Write-Output 'Docker CLI: not found'
    $problems.Add('Install Docker Desktop or add its CLI directory to PATH.')
} else {
    Write-Output "Docker CLI: $($docker.Source)"
    if ($StartDockerDesktop -and $dockerDesktopPath) {
        if (-not $dockerProcess) {
            Write-Output 'Starting Docker Desktop because -StartDockerDesktop was explicitly supplied.'
            Start-Process -FilePath $dockerDesktopPath -WindowStyle Hidden | Out-Null
        }
        $deadline = (Get-Date).AddSeconds($WaitSeconds)
        $engineType = $null
        do {
            $engineType = & docker info --format '{{.OSType}}' 2>$null
            if ($LASTEXITCODE -eq 0 -and $engineType) { break }
            Start-Sleep -Seconds 5
        } while ((Get-Date) -lt $deadline)
        if ($LASTEXITCODE -eq 0 -and $engineType) {
            Write-Output "Docker engine OS type: $engineType"
            if ($engineType -ne 'linux') { $problems.Add('Docker is using Windows containers. Switch Docker Desktop to Linux containers.') }
        } else {
            Write-Output 'Docker daemon: unavailable after the startup wait.'
            $problems.Add('Open Docker Desktop, wait for Engine running, and confirm the desktop-linux context. Do not reset Docker or delete volumes.')
        }
    } elseif ($dockerProcess) {
        $engineType = & docker info --format '{{.OSType}}' 2>$null
        if ($LASTEXITCODE -eq 0 -and $engineType) {
            Write-Output "Docker engine OS type: $engineType"
            if ($engineType -ne 'linux') { $problems.Add('Docker is using Windows containers. Switch Docker Desktop to Linux containers.') }
        } else {
            Write-Output 'Docker Desktop process is running, but the engine is unavailable. No startup wait was requested.'
            $problems.Add('Wait for Engine running, or rerun with -StartDockerDesktop to request a startup wait. Do not reset Docker or delete volumes.')
        }
    } else {
        Write-Output 'Docker Desktop process: not running; daemon was not repeatedly queried.'
        $problems.Add('Start Docker Desktop manually, or rerun this script with -StartDockerDesktop to request a normal startup.')
    }
    $context = & docker context show 2>$null
    if ($LASTEXITCODE -eq 0) { Write-Output "Active Docker context: $context" }
    else { Write-Output 'Active Docker context: unavailable' }
    $compose = & docker compose version 2>$null
    if ($LASTEXITCODE -eq 0) { Write-Output "Compose: $compose" }
    else { Write-Output 'Compose: unavailable'; $problems.Add('Install or update Docker Desktop to provide the Compose plugin.') }
}

$portWarnings = 0
foreach ($port in @(80, 3000, 3001, 9090, 9100, 9182)) {
    $listeners = @(Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue)
    if ($listeners.Count -eq 0) {
        Write-Output "Port $port`: available"
    } else {
        $owners = ($listeners | ForEach-Object {
            $proc = Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue
            if ($proc) { "$($proc.ProcessName) (PID $($_.OwningProcess))" } else { "PID $($_.OwningProcess)" }
        } | Select-Object -Unique) -join ', '
        Write-Output "Port $port`: in use by $owners. No process was stopped."
        if ($port -in @(3000, 3001, 9090, 9182)) { $portWarnings++ }
    }
}

$exporter = Get-Service -Name windows_exporter -ErrorAction SilentlyContinue
if ($exporter) { Write-Output "Windows Exporter service: $($exporter.Status)" }
else { Write-Output 'Windows Exporter service: not installed'; $problems.Add('Run scripts/Install-WindowsExporter.ps1 from an elevated PowerShell window.') }

$pythonFound = $false
foreach ($name in @('python', 'python3', 'py')) {
    $command = Get-Command $name -ErrorAction SilentlyContinue
    if ($command) {
        $probe = & $command.Source --version 2>$null
        if ($LASTEXITCODE -eq 0 -and ($probe -join ' ') -match '^Python\s+\d') {
            Write-Output "Optional host Python: $name is available ($($probe -join ' '))"
            $pythonFound = $true
            break
        }
    }
}
if (-not $pythonFound) { Write-Output 'Optional host Python: not installed; the controller and tests run in the Python container.' }
if ($portWarnings -gt 0) {
    Write-Output 'Port notice: confirm each listed listener is the expected service before starting a container. The script will not stop or reconfigure it.'
}

if ($problems.Count -gt 0) {
    Write-Output 'Action needed:'
    foreach ($problem in $problems) { Write-Output " - $problem" }
    exit 1
}
Write-Output 'Bootstrap checks found no blocking prerequisite issues.'

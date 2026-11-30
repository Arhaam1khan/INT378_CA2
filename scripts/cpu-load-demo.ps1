[CmdletBinding()]
param(
    [ValidateRange(10, 300)][int]$Seconds = 75,
    [ValidateRange(0, 64)][int]$Workers = 0,
    [ValidateRange(10, 90)][int]$DutyCycle = 65
)

$logicalProcessors = [Environment]::ProcessorCount
if ($Workers -eq 0) {
    $Workers = [Math]::Max(1, [Math]::Min(8, [Math]::Ceiling($logicalProcessors * 0.35)))
} else {
    $Workers = [Math]::Min($Workers, [Math]::Min(8, $logicalProcessors))
}

Write-Host 'HYBRIDOPS controlled CPU load' -ForegroundColor Cyan
Write-Host "Logical processors: $logicalProcessors"
Write-Host "Workers: $Workers | Duty cycle per worker: $DutyCycle% | Duration: $Seconds seconds"
Write-Warning 'CPU load creates heat and may reduce responsiveness. Watch Task Manager and stop with Ctrl+C if the system becomes too hot or sluggish.'

$jobs = @()
$cancelled = $false
try {
    for ($i = 0; $i -lt $Workers; $i++) {
        $jobs += Start-Job -ArgumentList $Seconds, $DutyCycle -ScriptBlock {
            param([int]$Duration, [int]$Duty)
            $overall = [System.Diagnostics.Stopwatch]::StartNew()
            $busyMilliseconds = [Math]::Max(1, 100.0 * $Duty / 100.0)
            $sleepMilliseconds = [Math]::Max(1, [int](100.0 - $busyMilliseconds))
            while ($overall.Elapsed.TotalSeconds -lt $Duration) {
                $cycle = [System.Diagnostics.Stopwatch]::StartNew()
                while ($cycle.Elapsed.TotalMilliseconds -lt $busyMilliseconds) {
                    [void][Math]::Sqrt(987654.321)
                }
                Start-Sleep -Milliseconds $sleepMilliseconds
            }
        }
    }
    Write-Host 'Load is running. Press Ctrl+C to stop early; all worker jobs will be cleaned up.'
    Wait-Job -Job $jobs -Timeout ($Seconds + 10) | Out-Null
    if (@($jobs | Where-Object State -eq 'Failed').Count -gt 0) { throw 'One or more CPU workers failed.' }
} catch [System.Management.Automation.PipelineStoppedException] {
    $cancelled = $true
} finally {
    if ($jobs.Count -gt 0) {
        Stop-Job -Job $jobs -ErrorAction SilentlyContinue
        Remove-Job -Job $jobs -Force -ErrorAction SilentlyContinue
    }
}

if ($cancelled) {
    Write-Host 'CPU load was cancelled and worker jobs were stopped.' -ForegroundColor Yellow
} else {
    Write-Host 'CPU load test finished and worker jobs were stopped. Wait for the low-CPU observation window before expecting scale-in.' -ForegroundColor Green
}

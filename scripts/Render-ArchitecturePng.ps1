[CmdletBinding()]
param(
    [string]$OutputPath
)

$ErrorActionPreference = 'Stop'
if (-not $OutputPath) { $OutputPath = Join-Path $PSScriptRoot '..\docs\HYBRIDOPS-Architecture.png' }
Add-Type -AssemblyName System.Drawing
$width, $height = 1600, 1000
$bitmap = [System.Drawing.Bitmap]::new($width, $height)
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$graphics.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$graphics.Clear([System.Drawing.Color]::FromArgb(247, 249, 252))

$fontTitle = [System.Drawing.Font]::new('Arial', 28, [System.Drawing.FontStyle]::Bold)
$fontSub = [System.Drawing.Font]::new('Arial', 14)
$fontLane = [System.Drawing.Font]::new('Arial', 16, [System.Drawing.FontStyle]::Bold)
$fontNode = [System.Drawing.Font]::new('Arial', 11, [System.Drawing.FontStyle]::Bold)
$fontBody = [System.Drawing.Font]::new('Arial', 9)
$center = [System.Drawing.StringFormat]::new()
$center.Alignment = [System.Drawing.StringAlignment]::Center
$center.LineAlignment = [System.Drawing.StringAlignment]::Center

function Get-Color([int]$r, [int]$g, [int]$b) { [System.Drawing.Color]::FromArgb($r, $g, $b) }
function Draw-Text([string]$Text, [single]$X, [single]$Y, [single]$W, [single]$H, [System.Drawing.Font]$Font, [System.Drawing.Color]$Color, [bool]$Centered = $false) {
    $brush = [System.Drawing.SolidBrush]::new($Color)
    try {
        if ($Centered) { $graphics.DrawString($Text, $Font, $brush, [System.Drawing.RectangleF]::new($X, $Y, $W, $H), $center) }
        else { $graphics.DrawString($Text, $Font, $brush, $X, $Y) }
    } finally { $brush.Dispose() }
}
function Draw-Lane([int]$Y, [int]$H, [string]$Label, [System.Drawing.Color]$Fill, [System.Drawing.Color]$Stroke) {
    $rect = [System.Drawing.Rectangle]::new(34, $Y, 1532, $H)
    $brush = [System.Drawing.SolidBrush]::new($Fill)
    $pen = [System.Drawing.Pen]::new($Stroke, 2)
    try { $graphics.FillRoundedRectangle($brush, $rect, 18); $graphics.DrawRoundedRectangle($pen, $rect, 18) }
    catch {
        $graphics.FillRectangle($brush, $rect)
        $graphics.DrawRectangle($pen, $rect)
    } finally { $brush.Dispose(); $pen.Dispose() }
    Draw-Text $Label 58 ($Y + 18) 1450 28 $fontLane (Get-Color 29 41 57)
}
function Draw-Node([int]$X, [int]$Y, [int]$W, [int]$H, [string]$Title, [string[]]$Lines, [System.Drawing.Color]$Border, [bool]$Target = $false) {
    $rect = [System.Drawing.Rectangle]::new($X, $Y, $W, $H)
    $fill = [System.Drawing.SolidBrush]::new([System.Drawing.Color]::White)
    $pen = [System.Drawing.Pen]::new($Border, 2)
    if ($Target) { $pen.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dash }
    try { $graphics.FillRectangle($fill, $rect); $graphics.DrawRectangle($pen, $rect) }
    finally { $fill.Dispose(); $pen.Dispose() }
    Draw-Text $Title $X ($Y + 8) $W 24 $fontNode (Get-Color 29 41 57) $true
    $content = $Lines -join "`n"
    Draw-Text $content ($X + 4) ($Y + 33) ($W - 8) ($H - 38) $fontBody (Get-Color 52 64 84) $true
}
function Draw-Arrow([int]$X1, [int]$Y1, [int]$X2, [int]$Y2, [bool]$Target = $false) {
    $color = if ($Target) { Get-Color 183 121 31 } else { Get-Color 82 101 121 }
    $pen = [System.Drawing.Pen]::new($color, 2.2)
    $pen.CustomEndCap = [System.Drawing.Drawing2D.AdjustableArrowCap]::new(5, 5, $true)
    if ($Target) { $pen.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dash }
    try { $graphics.DrawLine($pen, $X1, $Y1, $X2, $Y2) } finally { $pen.Dispose() }
}
function Draw-TargetPath([System.Drawing.Point[]]$Points) {
    for ($i = 0; $i -lt ($Points.Length - 1); $i++) {
        $pen = [System.Drawing.Pen]::new((Get-Color 183 121 31), 2.2)
        $pen.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dash
        if ($i -eq $Points.Length - 2) { $pen.CustomEndCap = [System.Drawing.Drawing2D.AdjustableArrowCap]::new(5, 5, $true) }
        try { $graphics.DrawLine($pen, $Points[$i], $Points[$i + 1]) } finally { $pen.Dispose() }
    }
}

try {
    Draw-Text 'HYBRIDOPS - Hybrid Cloud DevSecOps Platform' 50 18 1500 42 $fontTitle (Get-Color 29 41 57) $true
    Draw-Text 'Current demo: Windows monitoring + simulation; local static delivery. AWS routing is gated target state.' 50 58 1500 28 $fontSub (Get-Color 71 84 103) $true

    Draw-Lane 105 270 'Application delivery - configured in Jenkins; runtime verification required' (Get-Color 238 244 251) (Get-Color 145 167 187)
    $xs = @(62, 250, 438, 626, 814, 1002, 1190, 1378)
    $titles = @('GitHub', 'Jenkins', 'Validation', 'Tests + Quality', 'Security Scan', 'Docker Build', 'Registry', 'Deployment')
    $lines = @(
        @('Portfolio source', 'Allowlisted'), @('Trusted Linux', 'agent'), @('HTTPS, repo,', 'branch checks'),
        @('Python, npm,', 'lint, audit'), @('Trivy FS + image', 'High/critical gate'),
        @('Static export', 'Nginx runtime'), @('Optional Docker Hub', 'Jenkins credential'), @('Candidate check', 'Rollback on failure')
    )
    for ($i = 0; $i -lt $xs.Count; $i++) { Draw-Node $xs[$i] 210 160 104 $titles[$i] $lines[$i] (Get-Color 65 97 125) }
    for ($i = 0; $i -lt 7; $i++) { Draw-Arrow ($xs[$i] + 160) 262 ($xs[$i + 1] - 8) 262 }
    Draw-Text 'Registry publishing is optional' 1110 324 320 24 $fontBody (Get-Color 71 84 103) $true

    Draw-Lane 405 250 'Windows host observability and policy - simulation mode' (Get-Color 237 247 240) (Get-Color 99 167 124)
    $mx = @(92, 342, 592, 842, 1092, 1342)
    $mt = @('Windows 11', 'Windows Exporter', 'Prometheus', 'Grafana', 'Scaling Controller', 'Decision Log')
    $ml = @(@('CPU, RAM, disk,', 'network counters'), @('Native service', 'TCP 9182'), @('Docker :9090', 'host.docker.internal'), @('Docker :3001', 'Provisioned dashboard'), @('Python container', 'Fresh sustained metrics'), @('JSON events', '_SIMULATED states'))
    for ($i = 0; $i -lt $mx.Count; $i++) { Draw-Node $mx[$i] 495 190 100 $mt[$i] $ml[$i] (Get-Color 56 135 90) }
    for ($i = 0; $i -lt 5; $i++) { Draw-Arrow ($mx[$i] + 190) 545 ($mx[$i + 1] - 8) 545 }
    Draw-Text 'No Terraform apply, AWS API call, or traffic change is performed by the controller.' 250 604 1100 24 $fontBody (Get-Color 71 84 103) $true

    Draw-Lane 675 250 'AWS overflow and traffic routing - gated target state, not connected' (Get-Color 255 247 232) (Get-Color 207 154 56)
    $ax = @(272, 542, 812, 1082, 1352)
    $at = @('Explicit Approval', 'Terraform / CFN', 'EC2 Overflow', 'Health Check', 'Traffic Router')
    $al = @(@('Named temporary profile', 'and budget review'), @('Default no resources', 'reviewed plan'), @('Public immutable image', 'No role, IMDSv2'), @('Only after real boot', 'success can route'), @('Activate / drain', 'not implemented'))
    for ($i = 0; $i -lt $ax.Count; $i++) { Draw-Node $ax[$i] 765 $(if ($i -eq 4) {190} else {200}) 100 $at[$i] $al[$i] (Get-Color 183 121 31) $true }
    for ($i = 0; $i -lt 4; $i++) { Draw-Arrow ($ax[$i] + 200) 815 ($ax[$i + 1] - 8) 815 $true }
    $approvalPath = [System.Collections.Generic.List[System.Drawing.Point]]::new()
    $approvalPath.Add([System.Drawing.Point]::new(1437, 594)); $approvalPath.Add([System.Drawing.Point]::new(1550, 594))
    $approvalPath.Add([System.Drawing.Point]::new(1550, 740)); $approvalPath.Add([System.Drawing.Point]::new(372, 740))
    $approvalPath.Add([System.Drawing.Point]::new(372, 762)); Draw-TargetPath $approvalPath.ToArray()
    Draw-Text 'Manual opt-in boundary' 430 706 320 24 $fontBody (Get-Color 140 93 29) $true
    $imagePath = [System.Collections.Generic.List[System.Drawing.Point]]::new()
    $imagePath.Add([System.Drawing.Point]::new(1270, 314)); $imagePath.Add([System.Drawing.Point]::new(1550, 314))
    $imagePath.Add([System.Drawing.Point]::new(1550, 750)); $imagePath.Add([System.Drawing.Point]::new(912, 750))
    $imagePath.Add([System.Drawing.Point]::new(912, 762)); Draw-TargetPath $imagePath.ToArray()

    Draw-Arrow 60 960 120 960
    Draw-Text 'Implemented/configured flow' 132 948 210 25 $fontBody (Get-Color 52 64 84)
    Draw-Arrow 360 960 420 960 $true
    Draw-Text 'Gated target-state integration' 432 948 260 25 $fontBody (Get-Color 52 64 84)
    Draw-Text 'No live AWS or routing action claimed' 1120 948 420 25 $fontBody (Get-Color 71 84 103) $true

    $resolvedPath = [System.IO.Path]::GetFullPath($OutputPath)
    $bitmap.Save($resolvedPath, [System.Drawing.Imaging.ImageFormat]::Png)
    Write-Output "Rendered architecture PNG to $resolvedPath"
} finally {
    $center.Dispose(); $fontTitle.Dispose(); $fontSub.Dispose(); $fontLane.Dispose(); $fontNode.Dispose(); $fontBody.Dispose()
    $graphics.Dispose(); $bitmap.Dispose()
}

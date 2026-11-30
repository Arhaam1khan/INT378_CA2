[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [ValidateSet('init', 'validate', 'plan', 'apply', 'destroy')]
    [string]$Action,
    [Parameter(Mandatory)]
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string]$AwsProfile,
    [ValidateSet('ap-south-1')]
    [string]$AwsRegion = 'ap-south-1'
)

$ErrorActionPreference = 'Stop'
$terraformDir = (Resolve-Path (Join-Path $PSScriptRoot '..\terraform')).Path

if ($Action -in @('apply', 'destroy')) {
    $expected = if ($Action -eq 'apply') { 'APPROVE HYBRIDOPS AWS APPLY' } else { 'APPROVE HYBRIDOPS AWS DESTROY' }
    Write-Output "This action can create billable resources or delete infrastructure. Review the Terraform plan and AWS account first."
    $approval = Read-Host "Type exactly: $expected"
    if ($approval -cne $expected) { throw 'Approval text did not match; no Terraform action was run.' }
}

if ($Action -in @('plan', 'apply', 'destroy')) {
    $awsCli = Get-Command aws -ErrorAction SilentlyContinue
    if (-not $awsCli) { throw 'AWS CLI was not found. Install AWS CLI v2 and configure an explicit IAM Identity Center or temporary-credential profile.' }
    $identityJson = & $awsCli.Source sts get-caller-identity --profile $AwsProfile --output json 2>$null
    if ($LASTEXITCODE -ne 0) { throw 'AWS identity check failed for the explicitly named profile. Refresh its approved temporary session; no credentials were printed.' }
    $identity = $identityJson | ConvertFrom-Json
    if ($identity.Arn -match ':root$') { throw 'AWS root identity is prohibited. Use an IAM Identity Center or temporary role profile.' }
    Write-Output "AWS identity verified for explicit profile $AwsProfile (identity $($identity.Arn)); Terraform region: $AwsRegion."
}

Push-Location $terraformDir
try {
    switch ($Action) {
        'init' { & terraform init -input=false }
        'validate' { & terraform validate }
        'plan' {
            & terraform plan -var="aws_profile=$AwsProfile" -var="aws_region=$AwsRegion" -var='enable_aws_provisioning=true' -var='aws_action_approval=APPROVE-HYBRIDOPS-AWS-PROVISIONING'
        }
        'apply' {
            & terraform apply -var="aws_profile=$AwsProfile" -var="aws_region=$AwsRegion" -var='enable_aws_provisioning=true' -var='aws_action_approval=APPROVE-HYBRIDOPS-AWS-PROVISIONING'
        }
        'destroy' {
            & terraform destroy -var="aws_profile=$AwsProfile" -var="aws_region=$AwsRegion" -var='enable_aws_provisioning=true' -var='aws_action_approval=APPROVE-HYBRIDOPS-AWS-PROVISIONING'
        }
    }
    if ($LASTEXITCODE -ne 0) { throw "Terraform $Action failed with exit code $LASTEXITCODE." }
} finally {
    Pop-Location
}

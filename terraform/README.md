# Temporary AWS classroom deployment

The Terraform deployment creates only a security group, one EC2 instance, and its encrypted root EBS volume. It creates no IAM role, policy attachment, instance profile, SSH rule, load balancer, NAT gateway, or VPC. The EC2 instance uses its public IPv4 address in an existing public subnet, installs Docker, pulls a public HYBRIDOPS portfolio image, and starts it with an HTTP health check.

Provisioning defaults off (`enable_aws_provisioning = false`). Plans, applies, and destroys must use the PowerShell wrapper and its existing typed approval checks. No Terraform action was run while preparing this change.

## Inputs

1. Copy `terraform.tfvars.example` to ignored `terraform.tfvars` in this directory. Replace all placeholders. Do not commit `terraform.tfvars`.
2. Use an existing VPC and public subnet in `ap-south-1`, a current Amazon Linux 2023 AMI from that region, and the matching VPC CIDR.
3. Set `app_cidr` to your current public IPv4 address followed by `/32` (for example, the format is `198.51.100.25/32`; that documentation address is not a usable personal address). Terraform rejects broader CIDRs and IPv6 values. If your public IP changes, update this input and review the new plan.
4. Set `container_image` to the public Docker Hub URI and immutable tag for the HYBRIDOPS portfolio image. No registry credential is used or put in user data.
5. Keep `aws_region = "ap-south-1"`. Terraform and the wrapper reject other regions.

The security group permits inbound TCP/80 only from `app_cidr`. It has no SSH ingress. Outbound TCP/80 and TCP/443 allow OS package installation and pulling the public container image; DNS egress is scoped to the supplied VPC CIDR. The EC2 instance enforces IMDSv2 tokens, and its encrypted 8 GiB gp3 root disk is deleted with the instance.

There is deliberately no SSH or Systems Manager access path. If boot or application health checks fail, inspect EC2 status checks and console system output from the AWS console, then use the approved Terraform workflow to replace or destroy the instance. Do not broaden ingress to troubleshoot.

## Credentials and permissions

Use the explicitly named AWS profile described in [`CREDENTIAL-SETUP.md`](../docs/CREDENTIAL-SETUP.md), with the temporary PowerUserAccess session referenced in the classroom setup. The Terraform resources require EC2 and security-group lifecycle actions plus read-only discovery of the existing VPC, subnet, and AMI. This template makes no IAM API calls and requires no `iam:PassRole` permission. Do not use root credentials or an implicit default profile.

## Commands

From the project root in PowerShell, after completing the inputs:

```powershell
Copy-Item terraform/terraform.tfvars.example terraform/terraform.tfvars
./scripts/Invoke-HYBRIDOPS-Terraform.ps1 -Action init -AwsProfile hybridops-demo
./scripts/Invoke-HYBRIDOPS-Terraform.ps1 -Action validate -AwsProfile hybridops-demo
./scripts/Invoke-HYBRIDOPS-Terraform.ps1 -Action plan -AwsProfile hybridops-demo
```

Review the plan, ingress `/32`, region, account, public image, budget, and costs. Only after that review and explicit operator approval, run:

```powershell
./scripts/Invoke-HYBRIDOPS-Terraform.ps1 -Action apply -AwsProfile hybridops-demo
```

The wrapper asks for the existing typed approval and Terraform also requires its final confirmation. After the presentation, review and destroy only the resources tracked by this state:

```powershell
./scripts/Invoke-HYBRIDOPS-Terraform.ps1 -Action destroy -AwsProfile hybridops-demo
```

Destroy requires its separate typed approval. Confirm the EC2 instance and security group are gone and check for other manually created project resources; the template does not manage those. EBS is configured to delete on instance termination. Retain state until cleanup is verified, then store/delete state securely according to the classroom process. EC2 runtime, EBS, public IPv4, and data transfer may incur charges.

The CloudFormation comparison template also defaults to no resources and uses the same public `/32` ingress model. It no longer creates an instance role or profile. It is optional; do not deploy both templates for the same demonstration.

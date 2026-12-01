# Deployment guide

## 1. AWS infrastructure and costs

Choose the AWS region, existing VPC and a public subnet with a route to an Internet Gateway. The AWS account needs EC2, IAM, ECR, CodeBuild, S3, CloudWatch and Systems Manager services available in that region. The EC2 host needs outbound access to AWS APIs, ECR and public package sources. The template creates no NAT Gateway.

Create an AWS Budget in the AWS Billing console before provisioning. AWS Budgets → Create budget → Cost budget → set a monthly amount and add email alerts at useful thresholds. Review Cost Explorer and Free Tier eligibility; this code does not create or verify a budget. EC2, encrypted EBS, public IPv4, ECR/S3 storage, CloudWatch use and data transfer can cost money.

Copy `terraform/terraform.tfvars.example` to `terraform/terraform.tfvars`, fill in the existing VPC/subnet IDs, and follow [terraform/README.md](../terraform/README.md) to plan and apply. Use a named profile or temporary credentials for this operator step. Review the plan before applying. Record the output values for Jenkins.

## 2. Jenkins configuration

On the trusted Debian Jenkins installation:

1. Install the Pipeline, Credentials, and AWS Credentials plugins. Label the trusted agent `hybridops-linux`; install Python 3, Git, AWS CLI v2, `curl`, and `unzip`.
2. Create a Pipeline job named `hybridops-deploy`, loading this repository's `Jenkinsfile` from SCM. Give its service user permission to build that job.
3. Add secret-text credentials IDs `aws-access-key-id`, `aws-secret-access-key`, and `dashboard-callback-token`. The AWS credential should be a dedicated restricted deployment identity using the example [IAM policy](../iam/jenkins-deploy-policy.example.json), with the placeholders replaced. Rotate credentials regularly. Do not use AdministratorAccess.
4. Add Jenkins global environment values from Terraform outputs: `AWS_DEFAULT_REGION`, `CODEBUILD_PROJECT`, `EC2_INSTANCE_ID`, `REPORTS_BUCKET`, `ECR_REPOSITORY_URI`, and `DASHBOARD_CALLBACK_URL`. `DASHBOARD_CALLBACK_URL` must be reachable from the Jenkins agent. Restart Jenkins or reload configuration if required.
5. Keep the Jenkins controller and agent private. The Jenkins agent does not need Docker access; CodeBuild executes submitted application code in an isolated build.

## 3. Dashboard setup on Debian 13

Copy the project to the Debian host and run `sudo ./scripts/install-dashboard.sh`. It creates a low-privilege service user, a venv, and the `hybridops-dashboard` systemd unit. On first install it creates protected credentials at `/etc/hybridops/dashboard.env`. Read the generated dashboard password and callback token as root; store the callback token as the Jenkins `dashboard-callback-token` credential.

Edit that environment file:

- Set `JENKINS_URL` to the private Jenkins base URL.
- Set `JENKINS_USER` and `JENKINS_API_TOKEN` to a Jenkins account permitted to trigger only the pipeline job.
- Set `BIND_ADDRESS` to the homelab NetBird interface IPv4 address. `127.0.0.1` is the safe default until configured.
- Keep the file mode at `0600`. Set `COOKIE_SECURE=true` when HTTPS is used. For direct HTTP inside NetBird, its VPN tunnel encrypts traffic; leave the cookie flag false.

Then run `sudo systemctl restart hybridops-dashboard`. Verify locally with `curl http://127.0.0.1:8080/` and check `sudo systemctl status hybridops-dashboard`. Do not add router forwarding. If Debian's firewall is enabled, any firewall change is a separate manual step: allow TCP 8080 only on the NetBird interface and only from the trusted NetBird address range. This installer does not change firewall rules or other services.

## 4. Submit a deployment

Open `http://<homelab-NetBird-IP>:8080`, sign in, paste a public HTTPS GitHub URL such as `https://github.com/owner/repository`, optionally enter a branch, acknowledge AWS costs and click **Deploy to AWS**. A blank branch selects the GitHub default branch. Supported inputs are Node.js, Next.js and static HTML applications; unsupported layouts stop with a clear build error.

The dashboard will display the active stage. A successful final status means the CodeBuild scan passed, image reached ECR, Systems Manager completed the EC2 update, the container passed its health check and Jenkins received a successful HTTP response from the application URL.

## 5. Remove project AWS resources

After the demo, run `scripts/destroy-aws.sh`. It displays the Terraform destroy plan and requires the exact text `DESTROY HYBRIDOPS` before applying. This removes only resources in this project's Terraform state, including this project's report bucket and ECR images. Confirm that the resources are gone, then check the AWS billing console. Retain Terraform state until cleanup is verified.

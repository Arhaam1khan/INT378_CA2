# HYBRIDOPS

HYBRIDOPS is a small private dashboard and deployment pipeline. Paste a public GitHub repository, choose a branch if needed, and Jenkins asks AWS CodeBuild to build and scan it. A passing image is stored in ECR and deployed to one EC2 host using Systems Manager.

The homelab runs only the dashboard and Jenkins orchestration. Submitted repository code runs in AWS CodeBuild, never on the homelab Jenkins agent.
REPORT: https://drive.google.com/file/d/1NztM3gXasNuGADYVDWKYrs__iQvOvvtG/view?usp=sharing
## Deployment flow

```mermaid
flowchart LR
  U[User on NetBird] --> D[Flask dashboard]
  D -->|validated URL and branch| J[Jenkins on homelab]
  J -->|start build| B[AWS CodeBuild]
  B --> T[Tests, Gitleaks, Trivy]
  T -->|passing image| E[AWS ECR]
  E --> S[AWS Systems Manager]
  S --> EC2[One EC2 application host]
  EC2 --> H[HTTP health check]
  H --> D
```

## Tools

Flask, HTML/CSS/vanilla JavaScript, Jenkins, AWS CodeBuild, Gitleaks, Trivy, Docker, AWS ECR, EC2, Systems Manager, Terraform, CloudFormation, CloudWatch Logs/metrics, Prometheus, Node Exporter, and Grafana.

Supported inputs are Node.js apps with a `start` script, Next.js apps with `build` and `start` scripts, and static sites with `index.html` (optionally built into `out/`, `dist/`, or `build/`). This is not universal framework support.

## Run the dashboard locally

Python 3.10+ is required. Install the dashboard and configure secrets without committing them:

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
export FLASK_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')"
export DASHBOARD_PASSWORD='set-a-private-password'
export COOKIE_SECURE=false
python app.py
```

Open `http://127.0.0.1:8080`. On Debian, `scripts/install-dashboard.sh` installs a systemd service and generates a password and callback token in `/etc/hybridops/dashboard.env`. Set the bind address to the homelab NetBird interface after installation. The dashboard does not configure a firewall or public port forwarding. See [the deployment guide](docs/deployment-guide.md).

## Configure the AWS deployment

1. Create a budget and configure temporary AWS credentials for the infrastructure operator.
2. Create the AWS resources with Terraform in `terraform/` (or use the CloudFormation alternative). Terraform creates one `t3.micro` by default, ECR, CodeBuild, S3 reports, IAM roles and CloudWatch log groups. It does not create a VPC, subnet, NAT Gateway, or load balancer.
3. Configure Jenkins credentials and global environment values from the Terraform outputs. Use `iam/jenkins-deploy-policy.example.json` for the limited Jenkins role.
4. Configure the dashboard's Jenkins API URL, user, token, and the matching callback token.
5. Open the dashboard, paste a GitHub URL and deploy. A blank branch uses the GitHub default branch.

Terraform infrastructure provisioning is a separate, reviewed operator step. AWS credentials or infrastructure are not simulated as success. The deployment finishes only after Systems Manager reports success and the application responds to HTTP.

## Security gates and recovery

- Invalid hosts, URL credentials, and non-HTTPS repository URLs are rejected.
- Confirmed Gitleaks findings block a build. Trivy reports HIGH findings and blocks CRITICAL vulnerabilities.
- CodeBuild has scoped ECR, report-bucket and log permissions. EC2 has SSM, scoped ECR pull, and CloudWatch permissions. Jenkins does not receive broad IAM or EC2 administration rights.
- SSH is not opened. The EC2 container keeps the previous healthy version until its replacement passes its container health check.
- Build/security reports go to a private S3 bucket and are retained for 30 days. Build/application logs go to CloudWatch with 14-day retention.

## Monitoring

`docker-compose.yml` runs Prometheus, Node Exporter and Grafana for the homelab. The EC2 CloudWatch Agent publishes CPU, memory, disk and network metrics; deployment and application logs are in CloudWatch. Monitoring is optional and is not required for deploys. See [monitoring setup](docs/monitoring.md).

## Cleanup and optional practicals

Review Terraform state, then run `terraform -chdir=terraform plan -destroy` and `terraform -chdir=terraform destroy`. This removes resources tracked by this project's state. Verify cleanup and billing in AWS. See [Terraform details](terraform/README.md).

The separate S3, Lambda/API Gateway and hardened Kubernetes practicals are in `practicals/`; none is part of the deployment pipeline. AWS Budgets must be created in your account; this repository does not create one.

## Documents

- [Architecture](docs/architecture.md)
- [Deployment guide](docs/deployment-guide.md)
- [Security](docs/security.md)
- [Monitoring](docs/monitoring.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Viva questions](docs/VIVA-QUESTIONS.md)

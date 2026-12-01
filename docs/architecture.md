# Architecture

1. The user opens Flask on a private NetBird address and submits an HTTPS GitHub repository URL and optional branch. Flask accepts only `github.com`, checks the owner/repository path, and protects forms with a session CSRF token.
2. Flask records a deployment and calls the configured Jenkins job with its repository, branch, and deployment ID. Jenkins uses a trusted `hybridops-linux` agent only for orchestration and reporting.
3. Jenkins checks the input and resolves the repository's default branch with `git ls-remote` if the branch field was empty. It starts an AWS CodeBuild run and passes the repository URL, branch and deployment ID. CodeBuild uses the trusted buildspec stored with the platform project.
4. CodeBuild clones and runs the submitted application in an isolated privileged build container. It installs dependencies, runs a declared test command when present, detects Node.js/Next.js/static apps, and generates the runtime Dockerfile.
5. Gitleaks scans source for secrets. Trivy scans source and the image. Secret findings and CRITICAL vulnerabilities block the build; HIGH findings are included in the archived report.
6. CodeBuild builds the Docker image and pushes a deployment-tagged image to the one HYBRIDOPS ECR repository. It writes scan and build reports to an encrypted private S3 bucket.
7. Jenkins asks AWS Systems Manager to run a deployment command on the one Terraform-managed EC2 instance. No SSH ingress is created. EC2 pulls the image using its instance role.
8. The new container must pass its container health check. If it fails, the old container is restarted. Jenkins then checks the public application URL and only reports success after an HTTP response succeeds.
9. Jenkins reports progress to Flask using a shared bearer token. The dashboard shows the real build, scan, image, infrastructure, deployment, URL and completion states.

Terraform provisions CodeBuild, IAM roles, ECR, S3 reports, CloudWatch log groups and the EC2 host. The optional CloudFormation template describes the same core resources. Neither template creates a VPC, subnet, NAT Gateway or load balancer. Prometheus/Grafana operate separately and are not in the deployment dependency path.

# Viva questions and answers

1. **What does HYBRIDOPS do?** A private Flask page sends a GitHub repository to Jenkins, which starts CodeBuild, scans and packages it, pushes to ECR, and deploys it to EC2 through Systems Manager.
2. **Why is Jenkins kept on the homelab?** Jenkins is the private orchestrator. Repository build scripts run in CodeBuild so untrusted code is kept off the privileged homelab Docker agent.
3. **What does CodeBuild receive?** A validated public GitHub URL, selected branch, deployment ID and the trusted project buildspec. The buildspec clones the source inside CodeBuild. The job gets a narrow role for ECR push, logs and report upload.
4. **Which apps are supported?** Node.js with a start script, Next.js with build/start scripts, and static sites with an index page. Other frameworks are rejected or fail with an unsupported-app message.
5. **How is a blank branch handled?** Jenkins reads GitHub's `HEAD` symbolic reference with `git ls-remote` and passes that branch to CodeBuild.
6. **What does Gitleaks do?** It finds exposed secrets in submitted source. Findings are redacted and block the build.
7. **What does Trivy do?** It scans source dependencies and the built image for vulnerabilities and misconfiguration. CRITICAL vulnerabilities block deployment; HIGH ones are reported for review.
8. **Why use ECR?** It is the private AWS registry for immutable-per-deployment tagged images, with image scanning and a lifecycle policy.
9. **How does EC2 receive the image?** The instance uses its IAM role to pull the ECR image; Jenkins uses SSM to request the deployment. There is no SSH port.
10. **What is the rollback behavior?** The existing container is kept while the new image is started. If its health check fails, the new container is removed and the previous one is restarted.
11. **What must be true before the dashboard says success?** CodeBuild and security checks pass, image push succeeds, SSM completes, container health passes, and Jenkins gets a successful HTTP response.
12. **How are dashboard requests protected?** URL validation, password login, session cookie flags, CSRF token checks, private NetBird binding, and a shared bearer token for Jenkins status callbacks.
13. **What does Terraform create?** ECR, CodeBuild, report S3, scoped roles, log groups, a security group and a small EC2 instance in an existing public subnet.
14. **How are costs limited?** The example uses one small instance, one app at a time, short log/report retention and an ECR lifecycle policy. The user must create an AWS Budget and destroy Terraform-managed resources after the demo.
15. **What monitoring is configured?** Prometheus/Node Exporter/Grafana monitor the homelab; CloudWatch Agent reports EC2 CPU, memory, disk, network and logs.
16. **Why no Kubernetes for the core deployment?** One Docker container on one EC2 host is easier to explain and fits the project. The hardened Kubernetes example is an isolated practical.
17. **What is not automatic?** Terraform infrastructure provisioning and cost-budget creation are reviewed operator tasks. The dashboard does not expose or configure homelab firewall rules.

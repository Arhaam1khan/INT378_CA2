# Troubleshooting

| Symptom | Check |
|---|---|
| Dashboard login fails | Read `DASHBOARD_PASSWORD` from the protected env file. Check that the browser reaches the same scheme/host the cookie was configured for. |
| Dashboard cannot reach Jenkins | Check `JENKINS_URL`, user API token, controller reachability, and that the named job is `hybridops-deploy`. Do not paste tokens in the URL. |
| Invalid GitHub URL | Use a public HTTPS URL shaped like `https://github.com/owner/repository`; omit embedded credentials and query strings. |
| Default branch cannot be found | Check that the repository is public and `git ls-remote --symref <URL> HEAD` works from the Jenkins agent. |
| CodeBuild will not start | Confirm the Jenkins AWS credentials, selected region, `codebuild:StartBuild` permission and project name from Terraform output. |
| Repository build/test fails | Open the CodeBuild CloudWatch log. The dashboard does not expose raw internal logs or secret values. Confirm package scripts and supported framework requirements. |
| Gitleaks blocks deployment | Review its redacted report. Remove and rotate any exposed credential before retrying. |
| Trivy blocks deployment | Review the archived Trivy report. Remediate CRITICAL vulnerabilities; HIGH findings are reported for review. |
| ECR push fails | Check CodeBuild's ECR role, region/repository URI and that the ECR repository exists. |
| SSM deployment cannot reach EC2 | Confirm the instance is running, appears as a managed node in Systems Manager, has the Terraform instance profile, and has outbound HTTPS access to SSM/ECR endpoints. No SSH fallback is configured. |
| Application health check fails | Check `/hybridops/application` and `/hybridops/deployments` in CloudWatch. The deployment command restores the previous container when the new image fails its container check. |
| Public app URL does not respond | Check EC2 status checks, the subnet's public route/public address, and HTTP/80 security group rule. Verify the Jenkins public HTTP check result. |
| Monitoring is unavailable | Check `docker compose ps`, Prometheus target page at `127.0.0.1:9090/targets`, Node Exporter at `127.0.0.1:9100/metrics`, and Grafana logs. |

When AWS permissions are missing, the pipeline fails and must not be reported as a live deployment. Configure the exact IAM action that is missing; do not solve it with AdministratorAccess.

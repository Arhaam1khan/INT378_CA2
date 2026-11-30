# HYBRIDOPS Presentation Guide

## Before the classroom

1. Keep the retired Debian HDD disconnected; this demo runs from the Windows project directory.
2. Run `./scripts/Initialize-HYBRIDOPS-Windows.ps1`. If Docker Desktop is stopped and you intend to start it, rerun with `-StartDockerDesktop`.
3. In elevated PowerShell, install Windows Exporter with `./scripts/Install-WindowsExporter.ps1` and verify both physical free/total memory metrics plus CPU, disk, and network metrics locally.
4. Run `./scripts/Initialize-HYBRIDOPS-Environment.ps1`; this creates a local password file without displaying its value.
5. Start monitoring with `docker compose -f docker-compose.windows.yml --env-file .env up -d`. Verify Prometheus `windows-host` is UP and Grafana loads its provisioned dashboard.
6. Confirm the trusted Linux Jenkins agent has Git, Python 3, Node.js 20/npm, Docker daemon access, curl, and Trivy. Do not use a public or shared privileged agent.

## Classroom sequence

1. **Introduce the project.** Show `QUICK-START.md`, the architecture, and the audit's distinction between implemented paths and target-state AWS/routing.
2. **Show repository submission.** In Jenkins choose **Build with Parameters**. Use the allowlisted `https://github.com/Arhaam1khan/portfolio.git` and `main`. Keep publishing and optional credentials disabled for an unauthenticated public checkout.
3. **Run CI.** Show platform unit tests, repository/branch validation, app checkout, `npm ci`, available npm test, lint, npm audit, Trivy filesystem scan, static export, and Docker build.
4. **Show security controls.** Explain the allowlist, severity gate, secret-safe scan summaries, optional Jenkins credentials, and why an arbitrary public repo cannot run on this privileged agent.
5. **Show image and deployment.** Show immutable build tag. Candidate Nginx image is started on a random loopback port and checked first. Only after it passes does the deployment script switch port 3000; a failed production health check restores the prior container/image.
6. **Open the application.** Visit `http://127.0.0.1:3000/` on the Jenkins Docker host. This pipeline binds loopback; it is not a LAN-accessible public web app.
7. **Show monitoring.** Open Prometheus targets at `http://127.0.0.1:9090/targets`, then Grafana at `http://127.0.0.1:3001`. The password is read locally from `.env`; do not display it in a recording or terminal.
8. **Show baseline metrics.** Point out the actual Windows CPU, physical RAM percent and 30%/40% thresholds, C: disk, receive/transmit, and exporter-up panels.
9. **Show the CPU load generator.** Run `./scripts/cpu-load-demo.ps1 -Seconds 75 -DutyCycle 65` to demonstrate the CPU dashboard only. CPU load does not drive the memory scaler and must not be described as doing so.
10. **Show the memory scaling policy.** Start the Compose demo controller if not already running. Its `memory_percent` comes from both live physical-memory metrics. If actual RAM remains below threshold, show the deterministic unit-test acceptance scenario and clearly identify its values as synthetic test fixtures. The controller has not created an EC2 instance.
11. **Explain AWS/routing.** Show the simplified Terraform/CloudFormation templates, absence of an EC2 IAM role and SSH rule, IMDSv2, encrypted root disk, public IPv4 `/32` ingress, and approval gates. Explain that a production adapter must provision, health-check, route, drain, and destroy safely. Do not claim automatic routing exists.
12. **Show scale-in.** Show a scale-in event only after live physical memory stays below 30% for 60 seconds and cooldown permits it. Otherwise use the documented unit-test scenario; do not invent a live event.
13. **Close with costs and limitations.** Point to the budget requirement, EC2/EBS/public IPv4/transfer costs, and the unverified Docker Desktop scrape path if it could not be tested.

## Honest fallback when a dependency is unavailable

- If Docker Desktop is unavailable, show bootstrap diagnostics, configuration, and unit tests that do not need Docker. Mark Prometheus/Grafana, application image, and Jenkins Docker deployment as blocked.
- If Windows Exporter cannot be reached from a container, show its local metrics and the exact scrape failure. Do not open a broad firewall port or invent dashboard values.
- If Jenkins is unavailable, explain the pipeline and provide a manual portfolio build only as a manual fallback; do not describe it as a Jenkins run.
- If AWS credentials/approval are absent, show only a plan or templates after a named profile is explicitly configured. Do not run apply/destroy. AWS and automatic traffic switching remain design-only.

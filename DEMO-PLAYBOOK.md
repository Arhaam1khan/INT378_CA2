# HYBRIDOPS Classroom Demonstration Playbook

Use [QUICK-START.md](QUICK-START.md) for commands and [docs/PRESENTATION-GUIDE.md](docs/PRESENTATION-GUIDE.md) for the full talk track.

## Before class

- Keep the failed Debian HDD disconnected; use only this workspace on healthy storage.
- Run `scripts/Initialize-HYBRIDOPS-Windows.ps1`. Start Docker Desktop only with `-StartDockerDesktop` when intended.
- Install Windows Exporter in elevated PowerShell with `scripts/Install-WindowsExporter.ps1` if missing.
- Create local Grafana `.env` with the random-password initializer.
- Start the Windows monitoring compose stack and verify Prometheus target and dashboard.
- Confirm trusted Linux Jenkins agent prerequisites and run a clean pipeline once if available.
- Do not use a privileged Jenkins worker for untrusted repositories.

## Live sequence

1. Show the project, implementation audit, and architecture with current versus target-state components.
2. In Jenkins **Build with Parameters**, submit the default allowlisted portfolio repo and `main`. Keep optional credential/publish toggles off for the public repo/local demo.
3. Show test, validation, checkout, `npm ci`, available tests, lint, npm audit, Trivy scans, static build, Docker image, and archived sanitized summaries.
4. Show candidate-first local deployment, health check, image tag, and rollback behavior. Open `http://127.0.0.1:3000/` on the Docker host.
5. Open Prometheus `http://127.0.0.1:9090/targets` and Grafana `http://127.0.0.1:3001`. Do not display `.env` in a terminal or recording.
6. Start the Compose `demo` controller profile. Explain its JSON logs, sustained physical-memory policy, hysteresis, cooldown, staleness, and sample count. The CPU load generator is for the CPU dashboard and does not trigger scaling.
7. Run `scripts/cpu-load-demo.ps1 -Seconds 75 -DutyCycle 65`. Compare actual Grafana/Task Manager CPU to threshold and adjust threshold based on observed load if necessary.
8. Explain that all scale lifecycle output is simulation-only. There is no automatic AWS apply or actual router operation.
9. Show Terraform/CloudFormation gates and cost controls. AWS apply/destroy require explicit operator action and are not part of a routine classroom build.
10. Stop the stack using Compose `down` without `-v`, preserving monitoring data.

## If a prerequisite fails

- Docker engine unavailable: show bootstrap report; mark container-dependent checks blocked. Do not reset Docker Desktop or delete volumes.
- Exporter reachable only locally: show local metrics, record Prometheus scrape blockage, and do not add a broad firewall rule.
- Jenkins not installed/configured: explain the prepared pipeline and label any manual app run as manual.
- AWS credentials/budget/approval absent: do not apply or destroy. Demonstrate the simulation and state that EC2/health-aware routing remain design-only.

## AWS preparation checklist (only for a separately approved exercise)

1. Configure a budget, MFA-backed IAM Identity Center or short-lived role profile, and least-privilege permissions.
2. Supply local non-secret infrastructure inputs: VPC/subnet/CIDRs, AMI, region, public immutable image tag.
3. Run Terraform init, validate, and plan through `scripts/Invoke-HYBRIDOPS-Terraform.ps1` with the explicit profile. Review account, region, ingress, image, plan, and charges.
4. Apply only with explicit typed approval, then verify the instance boot-health result and account resources.
5. The project does not yet orchestrate cloud routing; do not shift traffic unless a separate tested router adapter is implemented.
6. After an approved deployment, explicitly approve destroy and verify no billable resources remain.

# HYBRIDOPS
## Hybrid Cloud Auto-Scaling and Automated DevSecOps Deployment Platform

**Course:** INT378 - Advancements in Cloud and DevOps (2026–27)  
**Demonstration application:** [Arhaam1khan/portfolio](https://github.com/Arhaam1khan/portfolio)  
**Project repository:** [Arhaam1khan/INT378_CA2](https://github.com/Arhaam1khan/INT378_CA2)

HYBRIDOPS combines a Windows/Linux monitoring demo, a Jenkins pipeline for a static Next.js application, and guarded infrastructure templates for a possible AWS overflow node. The controller defaults to simulation. No automatic EC2 provisioning, production traffic routing, or real AWS deployment is claimed.

## Quick start

Start with [QUICK-START.md](QUICK-START.md). For Windows setup, use [docs/WINDOWS-SETUP.md](docs/WINDOWS-SETUP.md). The Windows exporter and Docker Desktop Linux engine must be operational for live monitoring. Python on the Windows host is optional: the controller runs in `Dockerfile.controller`.

```powershell
./scripts/Initialize-HYBRIDOPS-Windows.ps1
# If you explicitly want a normal Docker Desktop startup:
./scripts/Initialize-HYBRIDOPS-Windows.ps1 -StartDockerDesktop -WaitSeconds 120
# In elevated PowerShell, if Windows Exporter is not installed:
./scripts/Install-WindowsExporter.ps1
./scripts/Initialize-HYBRIDOPS-Environment.ps1
docker compose -f docker-compose.windows.yml --env-file .env config --quiet
docker compose -f docker-compose.windows.yml --env-file .env up -d
```

Grafana is at `http://127.0.0.1:3001`; Prometheus is at `http://127.0.0.1:9090`. Their host ports bind to loopback. The generated Grafana password is local to ignored `.env` and is never printed by the initializer.

## What is implemented

- Windows Exporter setup script and Windows host bootstrap diagnostics.
- Prometheus CPU, memory, disk, network, and target-availability configuration for Windows Exporter; Grafana provisioning/dashboard is present.
- A typed Python scaling policy driven by Windows physical RAM free/total metrics. It requires both fresh samples, strict 40%/30% hysteresis thresholds, 30/60-second windows, cooldown, and the one-instance limit.
- The policy runs in `HYBRIDOPS_MODE=SIMULATE` by default. The Compose demo profile builds/runs the controller without host Python; AWS provisioning remains disabled.
- Jenkins pipeline stages for an allowlisted GitHub portfolio, tests, lint, npm audit, Trivy filesystem/image scans, immutable image build, optional Docker Hub publishing, candidate-first local deployment, health check, rollback, and reports.
- Terraform and CloudFormation examples are gated; Terraform apply/destroy use an explicitly named profile and typed operator confirmation. AWS access is not needed for local simulation.
- Credential setup, audit, coverage, test result, Windows/load/demo, presentation, and viva documentation.

## Current demonstration flow

1. Windows Exporter exposes real host metrics on TCP 9182.
2. Prometheus runs as a Linux container and scrapes `host.docker.internal:9182`.
3. Grafana reads the Prometheus service and displays a provisioned Windows dashboard.
4. The controller queries Prometheus and emits structured, explicitly simulated scale decisions.
5. Jenkins builds the separate static-export portfolio repository and serves its Nginx image at loopback port 3000 after candidate health validation.

The host Docker engine and Windows Exporter were unavailable in the supplied environment state. Therefore live scrape, dashboard, controller container, portfolio build, and Jenkins deployment still require runtime verification. See [docs/IMPLEMENTATION-AUDIT.md](docs/IMPLEMENTATION-AUDIT.md) and [docs/TEST-RESULTS.md](docs/TEST-RESULTS.md).

## Jenkins

Create a trusted **Linux Jenkins agent** labeled `hybridops-linux` with Python 3, Git, Node.js 20/npm, Docker CLI access to its daemon, curl, and Trivy. Configure a Pipeline from SCM for this project and choose **Build with Parameters**. The URL is configurable as a parameter but the classroom allowlist accepts only the portfolio repository. `PUBLISH_IMAGE` defaults off. If optional credentials are needed, add them in Jenkins Credentials; never paste tokens into parameters or source. Jenkins binds to loopback port 3000 for local rollout.

The pipeline does not deploy arbitrary URLs or automatically deploy to AWS. A manual fallback is a manual deployment, not a Jenkins success.

## AWS and cost controls

Local simulation needs no AWS, GitHub, or Docker Hub credentials. AWS templates are optional and disabled by default. Before any apply, configure an AWS Budget, use IAM Identity Center or temporary credentials under an explicitly named profile, review the plan, and approve the wrapper prompt. Never use AWS root credentials. An EC2 instance, encrypted EBS volume, public IPv4 address, and network transfer may incur charges. See [docs/CREDENTIAL-SETUP.md](docs/CREDENTIAL-SETUP.md) and [terraform/README.md](terraform/README.md).

The controller is not connected to an AWS adapter or traffic router. Interface contracts and safety gates are provided, but provisioning, cloud health activation, connection draining, and automatic cleanup remain design/integration work.

## Architecture and documentation

- [Architecture diagram source](docs/architecture.mmd) — solid green paths are configured/current; dashed amber paths are target state.
- [Implementation audit](docs/IMPLEMENTATION-AUDIT.md)
- [Technical report](docs/TECHNICAL-REPORT.md)
- [Credential setup](docs/CREDENTIAL-SETUP.md)
- [Windows setup](docs/WINDOWS-SETUP.md)
- [Load/scaling demo](docs/LOAD-TEST-AND-SCALING-DEMO.md)
- [INT378 coverage matrix](docs/COVERAGE-MATRIX.md)
- [Test results](docs/TEST-RESULTS.md)
- [Presentation guide](docs/PRESENTATION-GUIDE.md)
- [Viva questions](docs/VIVA-QUESTIONS.md)

The supplied project prompt is used as the syllabus topic list; a separate syllabus file was not present in the workspace. The portfolio repository is not copied or modified by this project.

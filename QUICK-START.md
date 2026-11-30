# HYBRIDOPS Quick Start

This is a local Windows simulation. It does not require AWS, GitHub, or Docker Hub credentials. Docker Desktop's Linux engine and Windows Exporter are required for live monitoring. The scaler is simulation-only.

## Windows 11 start

From PowerShell in this project directory:

```powershell
./scripts/Initialize-HYBRIDOPS-Windows.ps1
```

If Docker Desktop is installed but stopped and you want the script to start it:

```powershell
./scripts/Initialize-HYBRIDOPS-Windows.ps1 -StartDockerDesktop -WaitSeconds 120
```

In an elevated PowerShell window, install the official metrics exporter if it is not already present:

```powershell
./scripts/Install-WindowsExporter.ps1
```

Generate a local Grafana password and start the loopback-only monitoring stack:

```powershell
./scripts/Initialize-HYBRIDOPS-Environment.ps1
docker compose -f docker-compose.windows.yml --env-file .env config --quiet
docker compose -f docker-compose.windows.yml --env-file .env up -d
```

Open Prometheus `http://127.0.0.1:9090/targets` and Grafana `http://127.0.0.1:3001`. Grafana username is `admin`; read its password locally from `.env`. Do not paste it into chat or print it in logs.

## Run the memory controller and CPU dashboard demonstration

```powershell
$env:SCALE_OUT_THRESHOLD = '40'
$env:SCALE_IN_THRESHOLD = '30'
$env:SCALE_OUT_SECONDS = '30'
$env:SCALE_IN_SECONDS = '60'
$env:SCALE_COOLDOWN_SECONDS = '10'
docker compose -f docker-compose.windows.yml --env-file .env --profile demo up -d --build controller
docker compose -f docker-compose.windows.yml logs -f controller
```

In another PowerShell window:

```powershell
./scripts/cpu-load-demo.ps1 -Seconds 75 -DutyCycle 65
```

The controller reads actual Windows physical free/total memory and logs the calculated `memory_percent`; the CPU load generator remains for the CPU dashboard and does not drive scaling. The controller needs memory above 40% for 30 seconds to scale out and below 30% for 60 seconds to scale in. All simulated lifecycle outcomes have a `_SIMULATED` suffix; no EC2 node or route is changed.

## Jenkins application pipeline

Configure a trusted Linux Jenkins agent labeled `hybridops-linux` with Python 3, Git, Node.js 20/npm, Docker CLI/daemon, curl, and Trivy. Create a Pipeline from SCM for this project and select **Build with Parameters**. Use the default allowlisted portfolio URL and branch `main`; leave publish, GitHub credential, and app-secret options disabled unless configured in Jenkins Credentials. The local deployment runs candidate-first on loopback port 3000 with rollback.

## AWS

AWS is optional and disabled by default. Use an explicitly named IAM Identity Center or temporary-credentials profile, a configured budget, and the guarded Terraform PowerShell wrapper. Read [Credential Setup](docs/CREDENTIAL-SETUP.md) before planning. Never use AWS root credentials. No real cloud deployment or automatic traffic routing is claimed.

## Stop without deleting monitoring data

```powershell
docker compose -f docker-compose.windows.yml --env-file .env --profile demo down
```

This preserves named volumes. Avoid `-v` unless intentionally deleting Prometheus and Grafana data. See [Windows Setup](docs/WINDOWS-SETUP.md) for troubleshooting and [Presentation Guide](docs/PRESENTATION-GUIDE.md) for the classroom sequence.

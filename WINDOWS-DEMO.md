# HYBRIDOPS Windows 11 Demonstration

The retired Debian HDD is not part of this demo. Keep it disconnected. The temporary demonstration host is Windows 11 x64.

## Components

- Windows: native Windows Exporter, PowerShell load generator, browser.
- Docker Desktop Linux engine: Prometheus, Grafana, and optional scaling-controller image.
- Trusted Linux Jenkins agent: portfolio checkout/build/scan and Nginx container delivery.
- AWS: optional templates only; no automatic provisioning or traffic switching is active.

## Start the demonstration

Read [docs/WINDOWS-SETUP.md](docs/WINDOWS-SETUP.md) before starting. In short:

```powershell
./scripts/Initialize-HYBRIDOPS-Windows.ps1
# Only if Docker Desktop is installed but stopped and startup is intended:
./scripts/Initialize-HYBRIDOPS-Windows.ps1 -StartDockerDesktop -WaitSeconds 120
```

In elevated PowerShell if Windows Exporter is not installed:

```powershell
./scripts/Install-WindowsExporter.ps1
```

Initialize the local Grafana password and start monitoring:

```powershell
./scripts/Initialize-HYBRIDOPS-Environment.ps1
docker compose -f docker-compose.windows.yml --env-file .env config --quiet
docker compose -f docker-compose.windows.yml --env-file .env up -d
```

Open Prometheus at `http://127.0.0.1:9090/targets` and Grafana at `http://127.0.0.1:3001`. The controller and load sequence is documented in [docs/LOAD-TEST-AND-SCALING-DEMO.md](docs/LOAD-TEST-AND-SCALING-DEMO.md). The controller defaults to simulation and uses the container's internal Prometheus URL.

## Portfolio/Jenkins

The Linux Jenkins pipeline builds the Next.js static export and Nginx image from the allowlisted portfolio repo. It performs a candidate health check before switching the local loopback deployment on port 3000, retains a rollback image, and validates the resulting HTTP endpoint. Build and Jenkins recovery instructions are in [docs/PRESENTATION-GUIDE.md](docs/PRESENTATION-GUIDE.md).

## Stop

```powershell
docker compose -f docker-compose.windows.yml --env-file .env --profile demo down
```

Named Prometheus/Grafana volumes are preserved. Do not add `-v` unless intentionally deleting demo data. Never delete Docker contexts, volumes, or unrelated containers to troubleshoot. For credentials, follow [docs/CREDENTIAL-SETUP.md](docs/CREDENTIAL-SETUP.md).

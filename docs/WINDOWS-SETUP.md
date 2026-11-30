# HYBRIDOPS Windows 11 Setup

This setup uses Windows Exporter natively and runs Prometheus, Grafana, and the scaling simulator in Linux containers. Docker Desktop's Linux engine must be running for those containers. Python on Windows is optional.

## Requirements and ports

- Windows 11 x64 and PowerShell 5.1 or later.
- Docker Desktop with Linux containers and Compose v2.
- Windows Exporter 64-bit MSI (CPU, memory, logical disk, network, and OS collectors).
- Loopback ports: 3000 (portfolio), 3001 (Grafana), 9090 (Prometheus); 9182 (Windows Exporter). Port 9100 is used by the Linux-only stack.
- Node.js 20, Git, and Docker access are required only on the Linux Jenkins build agent.

## 1. Diagnose the host before starting anything

Open PowerShell in `HYBRIDOPS-Project` and run:

```powershell
./scripts/Initialize-HYBRIDOPS-Windows.ps1
```

It reports Windows architecture, Docker Desktop and CLI status, active context, Linux engine status, Compose, listening ports, Exporter service, and optional host Python. It does not stop processes or alter Docker contexts/volumes. If Docker Desktop is installed but stopped, request a normal start explicitly:

```powershell
./scripts/Initialize-HYBRIDOPS-Windows.ps1 -StartDockerDesktop -WaitSeconds 120
```

If the engine remains unavailable, start Docker Desktop from the Start menu and wait for **Engine running**. In Docker Desktop, choose **Switch to Linux containers** if needed. Rerun the diagnostics. Do not reset Docker Desktop or remove WSL distributions/volumes as troubleshooting steps.

## 2. Install Windows Exporter

Open an elevated PowerShell window in this project and run:

```powershell
./scripts/Install-WindowsExporter.ps1
```

The installer uses the pinned official `prometheus-community/windows_exporter` release, checks GitHub's release SHA-256 metadata (or a trusted Authenticode signature), installs the CPU, memory, logical-disk, network, and OS collectors, and verifies service health plus required metric names at `http://127.0.0.1:9182/metrics`. It refuses to install unless Windows Firewall is enabled with inbound traffic blocked by default. It does not install the MSI's optional firewall exception.

Manual fallback: use the official [release page](https://github.com/prometheus-community/windows_exporter/releases), choose the AMD64 MSI, verify the published checksum or official signing certificate using the [project installation instructions](https://github.com/prometheus-community/windows_exporter#installation), then from elevated PowerShell run the equivalent command with the actual downloaded MSI path:

```powershell
msiexec /i .\windows_exporter-0.32.1-amd64.msi /qn /norestart --% ENABLED_COLLECTORS=cpu,memory,logical_disk,net,os LISTEN_ADDR=0.0.0.0 LISTEN_PORT=9182 REMOVE=FirewallException
```

Keep the default inbound firewall policy blocking. Do not add a broad public rule for port 9182. The install script is preferred because it validates release metadata/signature and verifies the resulting metrics.

Verify locally:

```powershell
Get-Service windows_exporter
(Invoke-WebRequest http://127.0.0.1:9182/metrics -UseBasicParsing).Content | Select-String 'windows_cpu_time_seconds_total|windows_memory_physical_free_bytes|windows_memory_physical_total_bytes|windows_logical_disk_free_bytes|windows_net_bytes_received_total'
```

## 3. Initialize Grafana and start monitoring

Create a local random Grafana administrator password (the script does not display it):

```powershell
./scripts/Initialize-HYBRIDOPS-Environment.ps1
```

Start Prometheus and Grafana. `config --quiet` validates without printing the resolved password:

```powershell
docker compose -f docker-compose.windows.yml --env-file .env config --quiet
docker compose -f docker-compose.windows.yml --env-file .env up -d
docker compose -f docker-compose.windows.yml --env-file .env ps
```

Open Prometheus at `http://127.0.0.1:9090/targets`. The `windows-host` target must become **UP**. Open Grafana at `http://127.0.0.1:3001` and use username `admin` plus the password stored locally in `.env`. The `HYBRIDOPS - Windows Host Overview` dashboard is provisioned automatically. Data persists in named volumes; ordinary `down` does not delete them.

The Prometheus container scrapes `host.docker.internal:9182`. Check that path without exposing the endpoint publicly:

```powershell
docker compose -f docker-compose.windows.yml exec prometheus wget -qO- http://host.docker.internal:9182/metrics
```

If local Windows metrics work but this request fails, inspect Docker Desktop networking and Windows Firewall logging/profile before adding a firewall exception. Do not guess the Docker subnet or open the port to all networks. Any exception must be restricted to the verified Docker Desktop source/range, TCP 9182 only, and the private/local profile; remove it after the demo. If the Docker host route cannot be made safe, use the local exporter endpoint for investigation and document Prometheus scraping as blocked rather than exposing it.

Useful PromQL checks in Prometheus:

```promql
100 * (1 - avg by(instance) (rate(windows_cpu_time_seconds_total{mode="idle"}[1m])))
100 * (1 - windows_memory_physical_free_bytes / windows_memory_physical_total_bytes)
100 * (1 - windows_logical_disk_free_bytes{volume="C:"} / windows_logical_disk_size_bytes{volume="C:"})
sum by(nic) (rate(windows_net_bytes_received_total[2m]))
sum by(nic) (rate(windows_net_bytes_sent_total[2m]))
up{job="windows-host"}
```

## 4. Run the simulation controller without Windows Python

The Compose `demo` profile builds the small Python controller image and connects it to Prometheus over the Compose network:

```powershell
$env:SCALE_OUT_THRESHOLD = '40'
$env:SCALE_IN_THRESHOLD = '30'
$env:SCALE_OUT_SECONDS = '30'
$env:SCALE_IN_SECONDS = '60'
$env:SCALE_COOLDOWN_SECONDS = '10'
docker compose -f docker-compose.windows.yml --env-file .env --profile demo up -d --build controller
docker compose -f docker-compose.windows.yml logs -f controller
```

Its default mode is `simulate`. It cannot provision AWS, call Terraform, or edit a router. Every simulated lifecycle state has a `_SIMULATED` suffix. To stop the stack while preserving data:

```powershell
docker compose -f docker-compose.windows.yml --env-file .env --profile demo down
```

Do not add `-v` unless intentionally deleting Prometheus history and Grafana dashboards/data.

## 5. Windows Exporter and firewall troubleshooting

- Confirm service: `Get-Service windows_exporter`.
- Confirm local endpoint and collector metric names with the command above.
- Check local port ownership: `Get-NetTCPConnection -State Listen -LocalPort 9182`.
- Check enabled firewall profiles: `Get-NetFirewallProfile | Select-Object Name, Enabled, DefaultInboundAction`.
- Check existing exporter rules before changing anything: `Get-NetFirewallRule | Where-Object DisplayName -Match 'windows_exporter' | Select-Object DisplayName, Enabled, Profile, Direction, Action`.
- If the endpoint is healthy on Windows but not reachable from Prometheus, test `host.docker.internal` from the Prometheus container and verify Docker Desktop is using its Linux engine. A firewall allowance is a last resort and must match the verified Docker source only.

## 6. Jenkins and application

Jenkins uses a Linux agent and performs the static Next.js export, Docker build, scans, safe local deployment, and HTTP health checks. Configure its tools and credential IDs as described in [Credential Setup](CREDENTIAL-SETUP.md). The web application binds to loopback port 3000 in the provided deployment script. Jenkins and Docker daemon access are for a trusted operator only.

## References

- [Windows Exporter project and installation](https://github.com/prometheus-community/windows_exporter)
- [CPU collector metrics](https://github.com/prometheus-community/windows_exporter/blob/main/docs/collector.cpu.md)
- [Memory collector metrics](https://github.com/prometheus-community/windows_exporter/blob/main/docs/collector.memory.md)
- [Logical disk collector metrics](https://github.com/prometheus-community/windows_exporter/blob/main/docs/collector.logical_disk.md)
- [Network collector metrics](https://github.com/prometheus-community/windows_exporter/blob/main/docs/collector.net.md)
- [Docker Desktop host networking](https://docs.docker.com/desktop/features/networking/networking-how-tos/)

# HYBRIDOPS Implementation Audit

**Audit basis:** repository files present in this workspace and the supplied project/environment brief. The portfolio repository itself is not checked out here, and no Jenkins or AWS account was accessed. The current host state below also reflects the supplied environment notes; live Docker, exporter, and AWS paths still require runtime verification.

## Existing functionality

- Static portfolio packaging exists as a multi-stage Node-to-Nginx Dockerfile. The source app is intended to use Next.js static export and remains a separate repository.
- Prometheus and Grafana configurations exist for Linux and Windows. Grafana Windows and Linux datasource/dashboard provisioning directories are present and are mounted by their respective Compose files.
- Windows Prometheus already targets `host.docker.internal:9182`. Windows scrape interval is five seconds. The dashboard has CPU, memory, C: disk, and network views.
- `scale_controller.py` now uses configurable Windows physical free/total memory metrics, validates both fresh samples, and applies strict 40%/30% thresholds with 30/60-second sustained windows. AWS remains disconnected and simulation-only.
- Jenkins has a portfolio allowlist, Node/npm quality steps, Trivy calls, optional Docker Hub publishing through Jenkins Credentials, and local deployment stages.
- Terraform and CloudFormation templates define a restricted HTTP security group and public EC2 instance that pulls a public image. The temporary classroom instance has no IAM role, instance profile, or SSH ingress.
- `.env.example`, local Grafana password support, Terraform state exclusions, and credential documentation are present.

## Gaps and defects found

- The Windows exporter was not installed and port 9182 was not serving metrics in the supplied host notes. Docker Desktop's Linux engine was also reported inaccessible, so the Windows scrape path was unverified.
- No Windows prerequisite bootstrap or installer script existed. The old Windows instructions expected host Python and described a one-line `.env` generator rather than a maintained bootstrap.
- Windows Compose had no health checks and did not contain the controller container. Startup did not wait for Prometheus readiness.
- The memory dashboard and scaler now use `windows_memory_physical_free_bytes` and `windows_memory_physical_total_bytes`. The CPU panel and CPU load generator remain available; CPU no longer drives scaling.
- The original controller supported only the Linux Node Exporter query by default. It accepted invalid duration values, lacked minimum-sample and stale-sample protection, and did not reset sustained windows on a missing metric. Its logs were plain text.
- The original load script capped explicit workers at four and had only basic job cleanup; no dedicated explanation described threshold calibration.
- Jenkins deleted the active container before candidate health validation, deployed directly to the production name, used report-only security scans, and performed a broad global Docker image prune. No rollback stage or archived deployment report existed.
- Terraform used provider default credential resolution, created resources whenever applied, and did not require an approval guard. It lacked an EC2 boot-health check and explicit IMDSv2/root-volume settings.
- Automatic AWS orchestration, AWS health checks, a working cloud traffic router, connection draining, and automatic safe scale-in were not implemented. They must remain reported as design-only until separately integrated and verified.
- Some documentation described old host-Python commands, direct Terraform apply, a CloudFormation alternative without a provisioning guard, or a LAN app URL that did not match the actual loopback bind.

## Security findings

- Jenkins arbitrary repository builds can execute build scripts. The fixed classroom allowlist is retained; do not expose this job to untrusted users or a shared privileged worker.
- Jenkins had destructive replacement of the live container and global pruning. The revised deployment script uses a healthy candidate first, retains the old image, and restores the prior container on failure; it does not prune unrelated images.
- Optional registry, GitHub, and app-secret values belong in Jenkins Credentials. Static application secrets are not currently required. Runtime app-secret files are mounted read-only only when explicitly enabled.
- AWS credentials must be supplied through an explicitly named IAM Identity Center/temporary profile. Terraform defaults to zero resources and guarded apply/destroy goes through the approval wrapper. AWS root credentials are never used.
- Terraform state, `.env`, AWS credential files, private keys, plans, and secret files are excluded by `.gitignore`. No values are present in the committed template.
- Windows Exporter must be network-reachable from Docker Desktop for scraping. The installer does not create a firewall exception; any later rule must be scoped to a verified Docker source and TCP 9182.

## Dependencies and installation requirements

| Area | Requirement | Current evidence/status |
|---|---|---|
| Windows demo | Windows 11 x64, PowerShell, Docker Desktop Linux engine and Compose | Docker CLI/Compose available per brief; Linux engine unavailable in supplied observation |
| Windows metrics | Official Windows Exporter AMD64, CPU/memory/logical-disk/network/OS collectors | Not installed in supplied observation; installer script added |
| Controller | Python 3.12 container image; no Windows host Python required | Dockerfile and Compose service added; not built because Docker daemon unavailable |
| Application build | Linux Jenkins agent with Git, Node.js 20/npm, Docker CLI/daemon, Trivy, curl, Python 3 | Jenkins service/plugin/tool installation not verified; source app is separate |
| Terraform | Terraform 1.6+ and AWS provider 5.x; named IAM Identity Center or temporary profile only | Terraform CLI present in environment; no AWS action performed |
| Local credentials | PowerShell random `.env` initializer | Added; no external account is needed for simulation |

## Validation of metrics and mounts

- Linux Node Exporter CPU: `node_cpu_seconds_total{mode="idle"}`. Linux memory/disk/network panels continue to use Node Exporter names.
- Windows Exporter CPU: `windows_cpu_time_seconds_total{mode="idle"}`; scaling memory: `windows_memory_physical_free_bytes` and `windows_memory_physical_total_bytes`; disk: `windows_logical_disk_free_bytes` and `windows_logical_disk_size_bytes`; network: `windows_net_bytes_received_total` and `windows_net_bytes_sent_total`.
- All four Grafana provisioning directories mounted by the two Compose files were found in the workspace.
- Windows Prometheus and Grafana use the same internal Compose service names; controller query profile and Prometheus service URL are Windows-compatible.
- Live endpoint, dashboard rendering, target health, and controller decisions remain blocked until Docker Desktop and Windows Exporter are operational. The unit acceptance fixtures are synthetic and are not represented as host measurements.

## Implementation priority and status

1. **Windows demonstration readiness:** bootstrap and exporter installer added; Prometheus/Grafana provisioning and controller container updated. Host exporter/Docker runtime behavior remains unverified.
2. **CI/CD:** candidate-first deployment, rollback, required scans, safe report summaries, and build/report stages added. Jenkins is not available for an end-to-end run in the supplied environment.
3. **AWS:** resource gating and typed approvals are implemented in Terraform tooling. Real provisioning and automated routing remain opt-in/manual boundaries; no AWS credentials or approval were supplied.
4. **Academic deliverables:** audit, Windows setup, load/demo guide, presentation guide, viva preparation, syllabus mapping, quick start, test results, and architecture artifacts are aligned with the implemented boundaries. See [`TEST-RESULTS.md`](TEST-RESULTS.md) for commands actually attempted and their outcomes.

# HYBRIDOPS Code Walkthrough

## 1. `Jenkinsfile` - pipeline orchestration

The Jenkins pipeline is for a trusted Linux agent. It checks out this platform repository, runs Python tests, validates submission parameters via `hybridops.validation`, then checks out only the allowlisted portfolio. It installs from lockfile, runs any app test script if present, lint, npm audit, Trivy filesystem scan, Next.js static build, Docker image creation and image scan. Publishing is optional and binds `dockerhub-creds` only for that stage. Deployment is local-only or skipped by explicit parameter. Reports are archived after raw Trivy JSON (which could contain secret matches) is deleted and sanitized severity counts are written.

## 2. `hybridops/validation.py` - repository intake

Validation requires HTTPS, host `github.com`, no URL user-info/query/fragment/alternate port, and exactly the portfolio repository path. Branch/tag characters and optional Docker Hub image path are checked before checkout or shell use. Unit tests cover malicious host, user-info, alternate protocols, traversal, injection, and bad registry values.

## 3. `scripts/deploy-static-container.sh` - safe local rollout

The helper starts a candidate image on a random loopback port and checks its HTTP response before touching the live container. It tags the previous image, stops and renames the previous container, starts the candidate at the selected port, and verifies again. On failure it removes the failed candidate and restores the prior container. It avoids global pruning and can mount a Jenkins secret file read-only for an application configured to use it.

## 4. `Dockerfile.static` and `nginx.conf` - static delivery

The Node 20 builder installs from package lock and creates `out/`. The final Nginx image contains only the static output and serving configuration, plus an HTTP health check. The portfolio source and its GitHub Pages workflow stay in the separate portfolio repository.

## 5. Monitoring configs and Grafana provisioning

`prometheus.windows.yml` scrapes `host.docker.internal:9182` every five seconds. Windows rules alert on sustained CPU, exporter loss, and low C: space. The Windows dashboard queries actual Windows Exporter metric families for CPU, available/total memory, disk free/size, network bytes, and `up` status. Windows and Linux Grafana datasources use their respective internal/loopback Prometheus addresses. All mounted provisioning directories exist.

`docker-compose.windows.yml` binds Prometheus/Grafana host ports to `127.0.0.1`, preserves named data volumes, adds health checks/resource limits, and offers the controller under the `demo` profile. Its Prometheus URL uses the Compose service name.

## 6. `scale_controller.py` and policy

`ScalingPolicy` is pure state logic and uses monotonic time. The command-line loop queries fresh Prometheus samples, supports Linux Node Exporter and Windows Exporter query profiles, and emits JSON logs. Invalid, absent, or stale measurements reset sustained windows. Hysteresis, minimum valid sample count, cooldown, and a one-target cap prevent spikes and oscillation. `HYBRIDOPS_MODE` defaults to `simulate`; non-sim modes are refused. Simulated lifecycle states have `_SIMULATED` suffixes. `scaling_policy.yaml` records documented defaults; Windows Compose overrides them for a short classroom demo.

`Dockerfile.controller` packages Python 3.12 without third-party dependencies and runs as a non-root user. A Windows host Python installation is optional.

## 7. Load generator

`scripts/cpu-load-demo.ps1` starts temporary PowerShell jobs with configurable duration, worker count, and duty cycle. Automatic worker selection uses the detected logical processor count and a cap. `finally` stops and removes the jobs; the demo warns about heat and responsiveness. Thresholds must be calibrated from real Grafana/Task Manager measurements.

## 8. AWS and routing interfaces

`terraform/main.tf` defaults `enable_aws_provisioning=false`; the PowerShell wrapper requires a named IAM Identity Center/temporary profile, verifies identity and region, allows a read-only plan, and prompts separately for apply/destroy. EC2 requires IMDSv2, encrypted root storage, a restricted ingress CIDR, and an app container health check. `terraform/cloudformation.yaml` defaults `ConfirmProvisioning=NO` and has no resources unless explicitly confirmed.

`hybridops/adapters.py` defines cloud and router contracts plus fail-closed opt-in checks. The actual AWS provider and traffic router are not implemented or called by the policy. Unit tests use mocks to test contracts without contacting AWS. Health-aware traffic activation, draining, and cloud cleanup are target-state integration work.

## 9. Credentials and data protection

`scripts/Initialize-HYBRIDOPS-Environment.ps1` writes a random local Grafana password to ignored `.env` without printing it. `.gitignore` excludes environment files, AWS credential paths, Terraform state/plans, keys, and secret files. Jenkins uses credentials IDs for optional GitHub checkout, Docker Hub push, and runtime secret-file mount. `docs/CREDENTIAL-SETUP.md` documents permissions and revocation. No credentials are committed or embedded in the image, user data, or Compose files.

## 10. Tests and evidence

`tests/test_scaling_policy.py`, `tests/test_deployment_validation.py`, `tests/test_adapters.py`, and `tests/test_security_report_sanitizer.py` exercise physical-memory boundaries, sustained windows, unavailable/stale metrics, validation, opt-in gates, mocks, and secret-safe report output. The memory test inputs are synthetic fixtures, not recorded host readings. Actual execution status is recorded in `docs/TEST-RESULTS.md`; Docker, Jenkins, exporter, and AWS results are not inferred from files alone.

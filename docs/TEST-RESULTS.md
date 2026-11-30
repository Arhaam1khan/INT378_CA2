# HYBRIDOPS Verification Results

**Run date:** 30 November 2026  
**Workspace:** `HYBRIDOPS-Project` on Windows  
**Scope:** Static checks and locally available tooling only. No credentials were printed, and no AWS resources or live application deployments were created.

## Passed

| Check | Result | Notes |
|---|---|---|
| PowerShell syntax | Passed | All `scripts/*.ps1` files parsed with `System.Management.Automation.Language.Parser`. |
| Windows Compose configuration | Passed | Re-run after memory-policy edits: `docker compose -f docker-compose.windows.yml --env-file .env.example config --quiet` exited 0. Docker CLI warned it could not read the user's Docker config. |
| Linux Compose configuration | Passed | `docker compose -f docker-compose.yml --env-file .env.example config --quiet` exited 0, with the same Docker config access warning. |
| Terraform formatting | Passed | `terraform fmt -check -recursive` re-run after removing IAM resources and adding `/32` and region validations; exit 0. |
| Terraform deployment guard scan | Passed | Static scan confirmed no instance IAM resources or SSH ingress in either IaC template; `/32` and `ap-south-1` guards are present. |
| Deployment shell syntax | Passed | `bash -n scripts/deploy-static-container.sh` exited 0 using Git for Windows Bash. |
| Windows Grafana dashboard JSON | Passed | Parsed `grafana/windows-dashboards/windows-host-overview.json` with PowerShell `ConvertFrom-Json`. |
| Stale policy reference scan | Passed | No legacy CPU-scaling defaults or former physical-memory metric references remained in the active memory policy, dashboard, alert, and demo documentation at the time of the scan. |

## Blocked or not run

| Check | Status | Reason |
|---|---|---|
| Python unit tests, including new memory acceptance fixtures | Blocked | `python -m unittest discover -s tests -v` failed because the `python.exe` Windows Store alias cannot be accessed. The tests were not executed; their deterministic percentages are synthetic fixtures, not reported host measurements. |
| Controller image rebuild | Blocked | `docker compose -f docker-compose.windows.yml --env-file .env build controller` exited 1. Compose reported Buildx is missing and could not access the build context. No image was rebuilt. |
| Docker runtime, container health, live scrape, dashboard rendering | Blocked | Docker CLI is present, but a prior `docker info` check reported the engine unavailable. Compose parsing does not prove runtime behavior. |
| Node/npm portfolio build and tests | Blocked | Neither `node` nor `npm` is installed on this host. The portfolio source repository is not checked out in this workspace. |
| Terraform validation | Blocked | `terraform validate -no-color` was attempted and reports the AWS provider is unavailable. Earlier `terraform init -backend=false -input=false` could not reach `registry.terraform.io`. No AWS action was attempted. |
| CloudFormation validation | Not run | `cfn-lint`/CloudFormation CLI validation tooling was not available in the environment. |
| Jenkins pipeline | Not run | A Jenkins service was not detected, and the required Linux agent tools/runtime are unavailable here. |
| Windows Exporter install and live metrics | Not run | The exporter service is not installed. The installer requires an elevated operator session and downloads the pinned official release. |
| AWS plan/apply/destroy | Not run | AWS remains optional and disabled by default; no named profile, account review, budget review, or separate apply/destroy approval was provided. |
| Prometheus rule evaluation | Not run | `promtool` was not available, so the alert rule YAML and PromQL were not runtime-validated. |

## Re-run after installing prerequisites

From the project directory, run the Python suite in a trusted Python 3.12+ environment:

```powershell
python -m unittest discover -s tests -v
```

Then install Docker Buildx / restore access to the project build context and run `docker compose -f docker-compose.windows.yml --env-file .env build controller`. Run `terraform init -backend=false` and `terraform validate` from `terraform/` when the AWS provider can be downloaded. Runtime and Jenkins checks are documented in [`QUICK-START.md`](../QUICK-START.md) and [`WINDOWS-SETUP.md`](WINDOWS-SETUP.md). Keep all AWS actions behind the approval process in [`CREDENTIAL-SETUP.md`](CREDENTIAL-SETUP.md).

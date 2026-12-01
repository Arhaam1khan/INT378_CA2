# Test and acceptance results

## Automated local checks

- `terraform fmt -recursive`: passed.
- `terraform fmt -check -recursive`: passed.
- `git diff --check`: passed (Git reported line-ending conversion warnings on Windows).
- JSON parsing for the IAM policy and dashboard manifest: passed.
- Python unit tests in `tests/`: not run. This environment has no usable Python interpreter; the installed `python` command resolves to a Windows Store alias and fails.
- Terraform initialization and provider-backed validation: blocked. Terraform 1.15.8 is installed, but network access to `registry.terraform.io` is denied, so the AWS provider could not be downloaded. `terraform validate` therefore cannot load the provider.
- Docker build: not run. Docker Desktop is installed, but its daemon is unavailable.

## Required portfolio AWS acceptance run

**Status: NOT COMPLETED.** The required portfolio deployment and live AWS acceptance checks could not run in this environment:

- No AWS credentials or configured CLI profile are available; `aws sts get-caller-identity` fails.
- The environment cannot install missing runtimes or download Terraform providers because outbound network access is denied.
- The host has no running Docker daemon and no usable Node.js/npm runtime.

The portfolio repository was inspected read-only. Its `package.json` declares Next.js build and start scripts, and it does not declare a test script. No source changes were made to the portfolio. No AWS resources were created, and no AWS charges were incurred by this run.

Run the acceptance deployment from a configured operator environment after supplying the required AWS identity and runtime access. Record the build, Gitleaks, Trivy, ECR, SSM deployment, public health-check, and rollback outcomes here.
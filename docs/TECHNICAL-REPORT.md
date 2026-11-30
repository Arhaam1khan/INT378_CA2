# HYBRIDOPS
## Hybrid Cloud Auto-Scaling and Automated DevSecOps Deployment Platform

**Course:** INT378 - Advancements in Cloud and DevOps  
**Session:** 2026-27  
**Demonstration target:** 1 December 2026  
**Primary demonstration repository:** https://github.com/Arhaam1khan/portfolio.git  
**Project/submission repository:** https://github.com/Arhaam1khan/INT378_CA2.git

---

# 1. Executive Summary

HYBRIDOPS is a hybrid-cloud DevOps/DevSecOps project with two workflows: automated repository deployment and a hybrid-capacity control design. For the first demonstration, a user enters a GitHub HTTPS URL and branch in Jenkins Build with Parameters. The pipeline validates the known portfolio allowlist, checks out the application, installs dependencies, runs lint and dependency checks, scans the source tree, builds a static Docker image, scans it and deploys it to the homelab. Prometheus and Windows Exporter collect host metrics; Grafana presents an automatically provisioned dashboard. A Python controller reads both physical RAM metrics and demonstrates sustained-threshold decisions in simulation mode. Terraform and CloudFormation templates define a possible AWS EC2 overflow target, but the simulator does not call AWS or modify routing.

The intended placement model is **homelab first, AWS burst capacity second**. The homelab is the normal execution environment; AWS is a temporary capacity extension. The application used for the first demonstration is the user's Next.js portfolio. Its static export makes it a suitable example for duplicate deployment. Jenkins Build with Parameters is the first version of the repository-submission interface; a separate end-user portal and API are future work.

A critical engineering boundary must be stated: starting an EC2 instance does not migrate a live process from the homelab. The application must be packaged, deployed on the cloud target, verified healthy and then exposed through a traffic-routing layer. Stateful applications additionally need replicated or shared data services and session handling. The current implementation demonstrates local automated deployment, monitoring and simulated scale decisions. Real AWS provisioning, health-aware traffic switching and automatic scale-in are target-state integrations, not completed behavior.

# 2. Problem Statement

A single homelab has finite CPU, memory, storage and network capacity. If concurrent users increase, response time can degrade and resource contention can occur. Continuously operating cloud servers for normal low demand can create unnecessary costs. Separately, manual application deployment introduces repeatable human steps and can omit security checks.

HYBRIDOPS addresses these problems through two coordinated but separate workflows:

1. **Continuous delivery workflow:** A user submits a GitHub repository URL. The platform validates the source and build configuration, runs quality and security checks, builds a container image and deploys the application.
2. **Capacity workflow:** Monitoring detects sustained resource pressure. The supplied controller evaluates policy and emits simulation-only scale decisions. Provisioning, health-aware routing, draining, and cleanup are target-state adapter operations and are not automatically wired.

# 3. Project Objectives

- Demonstrate a homelab as the default application runtime.
- Integrate AWS compute as temporary overflow capacity.
- Automate provisioning with Infrastructure as Code.
- Accept a GitHub repository URL and initiate a controlled deployment pipeline.
- Build and run applications as Docker containers.
- Apply source, dependency, secret and image security checks.
- Test the scaling policy with automated unit tests and document acceptance behavior in Given/When/Then scenarios.
- Collect CPU, memory, disk and network metrics.
- Visualize performance and deployment state.
- Use scale-out and scale-in thresholds with sustained windows, cooldowns and health checks.
- Track cloud usage and limit accidental costs.
- Explain each component and its syllabus mapping.

# 4. Scope and Assumptions

## 4.1 Demonstration scope

The first target is the portfolio repository, `Arhaam1khan/portfolio`. Its observed package manifest identifies it as a Next.js 16.2.1 / React 19.2.4 application. It has a package lock and scripts for `npm run build`, `npm run start` and `npm run lint`; no `test` script was present in the inspected package manifest. Its committed `next.config.ts` uses `output: "export"` and `images.unoptimized: true`. It already contains a GitHub Actions workflow that builds the `out/` directory and deploys GitHub Pages. HYBRIDOPS adds an independent Nginx-container runtime path and leaves the Pages workflow unchanged.

The `Arhaam1khan/INT378_CA2` repository was inspected and, at the time of inspection, contained only a minimal README. It is therefore appropriate as the project documentation/submission repository, but should not be described as an existing application implementation.

## 4.2 Hardware constraint

The homelab HDD has reported an error, and replacement SSD and RAM are expected on 1 December 2026. Do not make the failed HDD a required part of tomorrow's deployment. Do not format, repartition or write to the suspect disk until data recovery and disk health have been assessed. The demo can run from a verified SSD, or from another stable machine if hardware installation is delayed. The project uses containers and GitHub as reproducible source/build inputs, not the suspect HDD as its only copy.

## 4.3 What is not claimed

The initial version does not claim automatic failover for every arbitrary repository, zero-downtime migration of stateful workloads, multi-region high availability, or a production-grade autoscaler. These require additional engineering and testing. A simulation mode is valid for showing the decision logic when AWS provisioning cannot be safely completed, provided it is clearly labelled.

# 5. High-Level Architecture

```mermaid
flowchart LR
  GIT[GitHub portfolio] --> JEN[Jenkins Linux agent]
  JEN --> VAL[Allowlist and URL validation]
  VAL --> TEST[Python / npm tests, lint, audit]
  TEST --> SCAN[Trivy filesystem and image scans]
  SCAN --> BUILD[Static export and Docker build]
  BUILD --> IMAGE[Versioned Nginx image]
  IMAGE -. optional .-> REG[Docker Hub]
  IMAGE --> DEPLOY[Candidate check, deploy, rollback]
  DEPLOY --> APP[Local Nginx portfolio :3000]
  WIN[Windows host] --> EXP[Windows Exporter :9182]
  EXP --> PROM[Prometheus :9090]
  PROM --> GRAF[Grafana :3001]
  PROM --> CTRL[Scaling controller container]
  CTRL --> DEC[Simulation-only policy decisions]
  DEC -. explicit profile + approval .-> TF[Terraform / CloudFormation]
  TF -. guarded target state .-> EC2[EC2 overflow node]
  EC2 -. after real health check .-> ROUTER[Traffic router / drain]
  APP -. home target, routing not wired .-> ROUTER
```

## 5.1 Request path

The current local app uses a loopback port mapping; it has no integrated reverse proxy for cloud targets. The intended target-state sequence is provision, deploy same immutable image, health-check, activate route, stop new cloud traffic on scale-in, drain, confirm home health, then remove AWS resources. `hybridops/adapters.py` defines the future cloud/router contract and validates opt-in requirements, but no provider or router implementation is attached to the controller.

## 5.2 Deployment path

1. Jenkins runs platform tests, then validates the HTTPS host/path against the single-repository allowlist and validates the branch/tag syntax.
2. It checks out the app anonymously by default; an optional fine-grained read token is bound through Jenkins Credentials.
3. It runs `npm ci`, the declared app test script if present, lint, and `npm audit` with a high-severity gate.
4. Trivy scans the filesystem and candidate image. Reports are reduced to counts/severity before archive so secret values are not printed or stored in reports. High/critical findings fail the pipeline.
5. Docker builds a versioned image from the Node build stage and Nginx static runtime. Docker Hub publishing is optional and uses `dockerhub-creds`.
6. A candidate container starts on a random loopback port and is health-checked before the existing deployment is stopped. The deploy helper retains the previous image and restores the prior container if production health fails.
7. Final health is checked at loopback port 3000 and sanitized reports are archived. The pipeline is implemented in a Jenkinsfile; no Jenkins runtime was available for end-to-end verification.

# 6. Component Selection: Why, Where and How

## 6.1 Linux homelab and Windows demonstration host

**Why:** Provides a self-managed, lower-cost normal execution environment. Because the homelab disk was retired, the current temporary demonstration host is Windows 11.

**Where:** Debian is the intended/primary homelab host; Windows 11 hosts the current demo.

**How:** The Windows host runs Windows Exporter natively. Docker Desktop's Linux engine runs Prometheus, Grafana, and the optional controller container. Admin ports bind to loopback. The failed HDD is not touched.

## 6.2 GitHub

**Why:** Source control, change history, branch/tag selection, webhooks and reproducible code retrieval.

**Where:** Remote source repository.

**How:** The user supplies a repository URL. The platform validates it against an allowlist and triggers Jenkins. A webhook can be added later for push-triggered delivery. Tokens must be stored in Jenkins Credentials and must never be committed.

## 6.3 Jenkins

**Why:** Orchestrates repeatable build, test, scan and deploy stages and provides visible logs for a live demonstration.

**Where:** Homelab or a separate isolated management VM/container.

**How:** A Jenkinsfile defines stages. Credentials are injected only for the stage that needs them. Jenkins must not be exposed publicly or granted unrestricted Docker host access in a production environment. For this student demo, access should be restricted to the trusted network.

## 6.4 Docker

**Why:** Packages the application and runtime so the same image can be executed on local and cloud compute.

**Where:** Trusted Linux Jenkins build agent and local Docker host; AWS EC2 is only a template target.

**How:** A multi-stage Dockerfile runs the Next.js static export build and copies only `out/` into Nginx. Jenkins starts a candidate on an ephemeral loopback port and checks it before switching the production deployment to loopback port 3000. Container CPU and memory limits are applied. The previous image is retained for rollback.

## 6.5 Terraform and CloudFormation

**Why:** Infrastructure as Code makes provisioning repeatable, reviewable and reversible. Terraform is the primary implementation; CloudFormation is included for syllabus comparison.

**Where:** Infrastructure repository directory and AWS account.

**How:** Terraform provisions EC2 only when explicitly opted in and after typed approval. It requires an explicitly named AWS profile. The EC2 template requires IMDSv2 and an encrypted root volume, uses a scoped inbound CIDR, and performs an application container health check in user data. CloudFormation has a `ConfirmProvisioning=NO` default; provisioning requires explicit confirmation. The resources are not wired to the policy controller or router.

## 6.6 Prometheus and exporters

**Why:** A scaling decision needs measured evidence. Node Exporter exposes Linux host counters; Windows Exporter exposes Windows performance counters. Prometheus scrapes and stores time series.

**Where:** Prometheus runs in a Linux container. In the Windows demo it scrapes `host.docker.internal:9182`; in the Linux stack it scrapes Node Exporter on loopback.

**How:** CPU remains monitored with `windows_cpu_time_seconds_total`; the scaling controller uses physical RAM from `windows_memory_physical_free_bytes` and `windows_memory_physical_total_bytes`. Disk and network continue using Windows Exporter metrics. Prometheus alerts on CPU, memory thresholds, missing memory metrics, and exporter unavailability. The Windows scrape path must be verified on the actual Docker Desktop host; port 9182 is never exposed publicly.

## 6.7 Grafana

**Why:** Makes system health visible to the presenter and evaluator.

**Where:** Monitoring stack.

**How:** Datasource and dashboard provisioning YAML are mounted into Grafana. The Windows dashboard shows CPU, memory, C: volume, network receive/transmit, and exporter scrape health. The local admin password is randomly generated into ignored `.env`; Grafana binds to loopback.

## 6.8 DevSecOps controls

- Source validation and repository allowlisting prevent arbitrary repository execution.
- Dependency audit identifies known vulnerable packages.
- Trivy filesystem/image scans detect vulnerabilities, secrets, and misconfiguration; high/critical findings fail the pipeline. Archived summaries contain counts only.
- Jenkins credentials store deployment secrets.
- A short-lived named operator profile controls Terraform. The temporary EC2 instance has no IAM role or AWS API permissions.
- Docker deployment uses CPU/memory limits and loopback publishing. Nginx serves static assets.
- Security reports and build logs provide audit evidence.

The classroom pipeline blocks on high/critical findings. Jenkins credentials are used only in the optional checkout, publish, or runtime-secret stage that needs them.

## 6.9 AWS cost controls

AWS EC2 incurs charges based on instance type, region, storage, data transfer and other service dimensions. Enable an AWS Budget alert before provisioning. Use Cost Explorer for retrospective analysis. Terminate resources after the demo and check for unattached volumes, elastic IPs, snapshots and other billable resources. Verify current regional pricing in the AWS calculator before selecting an instance type.

# 7. Autoscaling Logic

## 7.1 Why thresholds need a time window

A brief memory spike should not request overflow. The controller evaluates sustained physical RAM utilization and requires multiple fresh samples. Separate strict scale-out and scale-in thresholds provide hysteresis.

Production-oriented defaults in `scaling_policy.yaml` and the short Windows demo settings in `docker-compose.windows.yml` are intentionally different:

- Physical-memory policy: scale out strictly above 40% for 30 seconds; scale in strictly below 30% for 60 seconds; sample every 5 seconds. Cooldown remains configurable and the maximum remains one overflow target.
- Windows demo defaults: simulation mode, 10-second configurable cooldown, and three valid samples minimum. `scaling_policy.yaml` retains the general 600-second cooldown value; local Compose supplies its demo override.
- Controller staleness default: 30 seconds; monotonic time drives durations.
- AWS provisioning and scale-in are not controller actions. They require a separate operator workflow.

These thresholds are demonstration policy values, not universal production recommendations. Calibrate production policies against actual request latency, CPU, memory, throughput, and error rates. The retained CPU load generator exercises the CPU dashboard only; the controller uses live physical memory metrics and must not inject fabricated values.

## 7.2 State machine

```text
HOME_ONLY
  | sustained measured utilization exceeds threshold
  v
SCALE_OUT_REQUIRED
  | current implementation: simulation only
  v
PROVISIONING_SIMULATED
  | no AWS resource exists
  v
HEALTH_CHECK_SIMULATED
  | no cloud health request occurs
  v
HYBRID_ACTIVE_SIMULATED
  | sustained low utilization after cooldown
  v
DRAINING_SIMULATED
  | no traffic is changed
  v
HOME_ONLY_AFTER_SCALE_IN_SIMULATED
```

The actual extension contract is isolated in `hybridops/adapters.py`. It defines an overflow-provider interface and traffic-router interface. The controller does not call them. The approval helper requires `HYBRIDOPS_MODE=aws`, `ENABLE_AWS_AUTOSCALING=true`, an explicit named profile, immutable image tag, and operator approval; the live adapter orchestration still needs implementation.

```text
Future adapter sequence only:
PROVISIONING -> CLOUD_TARGET_HEALTHY -> HYBRID_ACTIVE
-> SCALE_IN_REQUIRED -> DRAINING -> HOME_ONLY
```

If a future provisioning, deployment or health check fails, the adapter must keep traffic on the home target and record failure. This fail-open behavior is a required design, not an observed live AWS result.

## 7.3 Scale-out pseudocode

```python
if cpu_samples_are_fresh_and_sustained():
    emit("SCALE_OUT_REQUIRED")
    # Current controller ends here: simulate mode does not call AWS or a router.
    # A future operator-approved adapter must provision, deploy, check health,
    # then enable the cloud target in the traffic router.
```

## 7.4 Scale-in pseudocode

```python
if cpu_samples_are_fresh_and_low_for_the_full_window():
    emit("SCALE_IN_REQUIRED")
    # Current controller reports a simulated drain; it cannot remove a target.
```

## 7.5 Data and session caveat

For the portfolio demo, application state is not expected to be stored locally, so two instances can serve the same site. A production app with sessions, uploads or a database needs externalized session storage, object storage and a managed/replicated database. Traffic routing alone cannot synchronize local files or database writes.

# 8. Automated Repository Deployment Workflow

## 8.1 User experience

The user/operator enters the repository URL and branch in Jenkins **Build with Parameters**. The Jenkinsfile validates the URL against a single-repository allowlist and stops before checkout if the value does not match. The Jenkins build page shows stage progress and logs. After a successful local deployment, the portfolio is available at `http://127.0.0.1:3000` on the Docker host. There is no separate end-user web portal, registration flow or API in this version.

## 8.2 Security requirements

A repository URL is untrusted input. Never interpolate it directly into a shell command. Validate with strict parsing, enforce HTTPS and a GitHub host allowlist, reject local paths and non-Git protocols, and allow only explicitly approved repositories for the classroom demo. For general multi-user service, build in ephemeral isolated workers without mounting the Docker socket or host secrets. A repository can contain malicious build scripts; a successful `npm install` or build is code execution.

## 8.3 Pipeline stages

| Stage | Purpose | Evidence |
|---|---|---|
| Platform unit tests | Verify policy and adapter-gate behavior before app build | `unittest` results |
| Validate | Reject unsafe URL/ref | Validation log |
| Checkout | Retrieve selected code | Commit SHA |
| Install | Reproducible dependency install | npm ci output |
| Lint | Detect configured lint defects | ESLint output |
| Dependency audit | Find vulnerable dependencies | npm audit JSON report |
| Filesystem scan | Detect secrets, vulnerable dependencies and misconfiguration | Trivy summary counts; raw findings removed |
| Build | Compile production app | Build output |
| Containerize | Produce portable image | Image tag/digest |
| Image scan | Detect OS/package vulnerabilities and secrets | Trivy summary counts; raw findings removed |
| Optional publish | Push immutable build tag to Docker Hub | Registry tag/digest |
| Deploy | Candidate health test then local replacement with rollback | Candidate and production HTTP checks |
| Health check | Verify service availability | HTTP response |

# 9. Portfolio Application Adaptation

The supplied project brief identifies the portfolio as a Next.js App Router application using Next.js 16, React 19 and Node.js 20-compatible build tooling. The portfolio source/package manifest is not included in this workspace, so exact package versions and component inventory have not been independently rechecked during this implementation.

Per the supplied project brief, the portfolio uses `output: "export"` and `images.unoptimized: true`; its existing GitHub Pages workflow must remain untouched. HYBRIDOPS packages generated `out/` into Nginx. Docker Hub publishing is optional in Jenkins and is required for the sample EC2 user-data to pull a public image. This repository never checks out or modifies the portfolio's source in place; Jenkins checks it into a build workspace.

# 10. Network and Security Architecture

- Jenkins UI: trusted LAN/private VPN only.
- Windows Prometheus: Linux container bound to `127.0.0.1:9090`, scraping `host.docker.internal:9182`.
- Linux Prometheus and Node Exporter: host-network containers bound to loopback `127.0.0.1:9090` and `127.0.0.1:9100`.
- Grafana: loopback port 3001 with provisioned datasource/dashboards and generated admin password.
- Application: candidate and production Nginx deployments bind to loopback port 3000; no cloud route is integrated.
- AWS administration: this temporary instance has no remote administration role or SSH ingress. Use the AWS console for the classroom demonstration and terminate the instance afterward.
- AWS application ingress: permit only the intended router/load-generator source range, not all internet sources by default.
- AWS API access: the instance receives no AWS API access; operator credentials stay on the local machine and are never copied to EC2.
- GitHub access: read-only checkout credentials for private repositories; do not grant write access unless a feature requires it.

# 11. Test Plan and Demonstration Evidence

| Test | Procedure | Expected outcome |
|---|---|---|
| Repository validation | Submit approved portfolio URL | Validation passes |
| Invalid URL rejection | Submit non-GitHub or malformed URL | Pipeline stops before checkout |
| Platform unit tests | `python3 -m unittest discover -s tests -v` | See actual results in `docs/TEST-RESULTS.md` |
| CI build | Run npm ci, lint and build | Stage logs show result |
| Docker build | Build image | Tagged image exists |
| Security scan | Run Trivy | Report generated |
| Local deployment | Run container | HTTP health check passes |
| Metrics | Open Prometheus targets | Windows target status depends on Docker Desktop/network reachability |
| Dashboard | Open Grafana | CPU/memory/disk/network visible |
| Load test | Generate controlled local traffic/CPU | Dashboard shows load change |
| Scale policy | Run controller against Prometheus | Simulated state transition prints |
| Terraform validation | Set VPC/subnet/AMI/image variables; run plan | Reviewed EC2 plan (no apply required) |
| Cloud target (optional) | Manually apply only after cost/security checks | EC2 runs the public image |
| Traffic shift | Implement and test a router adapter | Not part of the current simulator |
| Scale-in | Exercise low-load policy in simulator | Drain/remove decision is printed, not executed |
| Cleanup | Terraform destroy and inspect billing | No demo compute remains |

Capture screenshots of Jenkins stage results, Grafana dashboard, Prometheus target status, the running portfolio, Terraform plan/apply output (redacted), AWS console instance state, and the architecture diagram.

# 12. One-Day Execution Plan

## Windows demonstration setup
- Keep the failed HDD disconnected and untouched.
- Run the Windows bootstrap; start Docker Desktop only when explicitly requested.
- Install and verify Windows Exporter with its pinned release script and local metric checks.
- Generate the local Grafana password and start the Windows Compose stack.
- Verify Docker Desktop can reach `host.docker.internal:9182`; do not open a broad firewall rule.
- Configure a trusted Linux Jenkins agent and verify the portfolio pipeline if available.

## Before presentation
- Test the demo without relying on internet if possible (cached image/local build).
- Terraform resource creation defaults off. Use an explicitly named IAM Identity Center or temporary-credential profile and the typed-approval wrapper before apply or destroy; confirm budget, account, and region first. See `docs/CREDENTIAL-SETUP.md`.
- AWS is optional. Do not run it for the presentation without the named role, budget, reviewed plan and explicit apply/destroy approval.
- If the Windows host or Jenkins is blocked, show the diagnostics and label those runtime components blocked; do not fabricate data or results.
- Demonstrate threshold/state transitions in simulation mode when AWS is not separately approved. Keep the `_SIMULATED` labels visible.

# 13. Limitations and Future Enhancements

- Add a dedicated authenticated portal/API for repository submission and Jenkins build-status polling.
- Expand repository onboarding only with authorization, per-user quotas, webhook signature validation and ephemeral isolated build workers.
- Add isolated ephemeral Jenkins agents, image signing and digest verification.
- Implement the cloud provider adapter and reverse proxy with health-aware upstream updates and connection draining.
- Add AWS Auto Scaling Group or ECS/EKS for managed orchestration rather than hand-built instance lifecycle logic.
- Add CloudWatch alarms and AWS Systems Manager Session Manager.
- Add an encrypted remote Terraform state backend with locking for team deployments.
- Add Kubernetes deployment and NetworkPolicy/RBAC hardening where a cluster is available.
- Add AWS Budget and Cost Explorer evidence.
- Add 12-factor configuration, health endpoints, stateless sessions and external object/database storage.
- Extend local candidate rollback to a health-aware blue/green router rollout.

# 14. Syllabus Mapping

The detailed matrix labels each topic **Implemented**, **Demonstrated**, **Documented/design only**, or **Future extension** in [`COVERAGE-MATRIX.md`](COVERAGE-MATRIX.md). In brief: Jenkins, Docker static build, Python policy, monitoring configuration, Terraform/CloudFormation templates, and credential guards exist. Actual Windows scraping, Jenkins execution, cloud provisioning, cloud health/routing, and billing evidence are environment-dependent or not implemented. Azure comparison, Lambda, API Gateway, CloudWatch, Kubernetes controls, and A/B traffic remain documented/future topics.

## 14.1 Agile methods, testing practices and additional syllabus concepts

SAFe and LeSS are frameworks for coordinating work across multiple teams; they are not services that need to be installed into the homelab. For this one-day project, work is divided into small increments: local deployment, monitoring, scale-policy simulation, cloud IaC, and evidence/reporting. If the project grows to multiple contributors, SAFe or LeSS can provide coordination structures around shared goals, backlogs and cross-team dependencies.

The Python `unittest` suite covers threshold transitions, malformed/missing/stale metrics, URL validation, AWS opt-in gates, mocked adapter calls, and scan-report secret sanitization. Jenkins runs the suite before the app build. `tests/acceptance.feature` remains a Given/When/Then BDD specification, not an executed Cucumber suite. The portfolio source manifest is not present in this workspace; Jenkins runs its test script if one is declared.

A/B testing is a future traffic-management extension: once a real router exists, two healthy image versions could receive weighted traffic while Prometheus tracks latency and error rate. It is not enabled in the current demonstration. Product strategy is represented by the primary user story (submit an approved repository and obtain a verified deployment) and measurable outcomes such as deployment lead time, failure rate, p95 latency, CPU headroom, overflow duration and cloud compute-hours. Distributed collaboration can use GitHub branches, pull requests, issue tracking and code review. Known technical debt is recorded explicitly: isolated build workers, a live scaler adapter, router updates/draining, non-report-only release security policy, image signing, remote Terraform state, rollback and replicated stateful data.

Kubernetes security is a mapped extension rather than a prerequisite for the Docker demo. If a cluster is added, the image can use namespace separation, non-root security context, resource limits, readiness/liveness probes, RBAC, and NetworkPolicy. AWS Lambda, API Gateway, and CloudWatch are optional serverless extensions, not current components. Azure is included as a documented provider comparison; AWS is the IaC template target.

# 15. Conclusion

HYBRIDOPS demonstrates the relationship between application delivery, infrastructure observability, infrastructure as code, cloud elasticity and security. Its central architectural principle is to keep the homelab as the default execution environment and use AWS only when measured demand justifies additional capacity. Jenkins provides a delivery pipeline, Docker makes the workload portable, Prometheus and Grafana provide telemetry, and Terraform/CloudFormation describe an optionally provisioned cloud target. Health checks, cooldowns, least privilege and cost controls make the design safer; automated traffic draining remains future integration work.

The strongest presentation is a verified local deployment plus Prometheus/Grafana monitoring and an honest scaling-policy simulation. The controller does not call Terraform, and traffic switching is not wired. During this workspace verification, Docker's server was unavailable and Windows Exporter was not installed, so runtime evidence must be captured after those dependencies are restored. Actual command outcomes are recorded in [`TEST-RESULTS.md`](TEST-RESULTS.md); the Python unit suite and Jenkins end-to-end pipeline could not run because a Python interpreter and Node/npm are unavailable on this host.

---

# Appendix A - Repository References

- Portfolio source: https://github.com/Arhaam1khan/portfolio
- Portfolio existing Pages workflow: `.github/workflows/deploy-pages.yml`
- Portfolio package manifest: `package.json`
- Project submission repository: https://github.com/Arhaam1khan/INT378_CA2
- Course source: INT378: Advancements in Cloud and DevOps syllabus, Session 2026-27, pages 1-2.

# Appendix B - Presenter Talking Points

**Why hybrid cloud?** It uses local resources efficiently during normal demand and adds cloud capacity when actual load requires it.

**Why Docker?** The same Nginx image containing the exported portfolio can run on the homelab and EC2, reducing environment differences.

**Why Prometheus?** Scaling decisions need observable and queryable metrics, not manual guesses.

**Why sustained thresholds?** They reduce reactions to short spikes and avoid rapid scale-in/scale-out oscillation.

**Why Terraform?** The cloud resources are declared as code, reviewed, repeated and destroyed consistently.

**Why DevSecOps?** Repository code is untrusted. Quality checks, dependency and secret scanning, image scanning, least privilege and controlled deployment reduce risk.

**What is the limitation?** Stateless apps can be replicated and traffic-shifted. Stateful workloads require a data replication and session architecture; simply starting EC2 does not migrate the workload.


# Appendix C - Implementation Status and Code Walkthrough

## C.1 Implemented in the supplied starter project

| Capability | Status | Evidence / boundary |
|---|---|---|
| GitHub URL intake | Implemented pipeline validation | Exact portfolio allowlist; not a public end-user portal |
| Local build/deploy | Implemented Jenkins code | Candidate-first helper; trusted Linux agent and runtime verification required |
| Static image | Implemented Dockerfile/Nginx | Static export expected from the separate portfolio repository |
| Filesystem/image scans | Implemented fail gate and sanitized summary | High/critical findings fail; Jenkins execution remains unverified |
| Local monitoring | Implemented configuration | Windows scrape/dashboard requires Docker and exporter verification |
| Scaling policy | Implemented simulation plus tests | No AWS API calls or route changes |
| AWS EC2 IaC | Implemented guarded Terraform/CloudFormation templates | Not applied and not wired to controller |
| AWS traffic switching | Interface contract only | Provider/router implementation, health-aware routing, and draining remain work |
| Arbitrary public repository onboarding | Not implemented | Unsafe without authentication and isolated ephemeral build workers |

## C.2 Jenkinsfile walkthrough

The Jenkinsfile runs platform tests, validates parameters with the tested Python validation module, checks out the allowlisted portfolio, installs dependencies, runs declared tests if present, lint, dependency audit, and Trivy scans. Scanner JSON is reduced to severity counts so secret matches are not logged or archived. High/critical findings fail the pipeline. Docker builds a versioned image; optional publishing binds Jenkins credentials. The deployment helper checks a candidate on a random loopback port, switches port 3000 only after candidate health, and restores the prior container on production failure.

The Jenkins agent must be Linux and have Python 3, Node.js 20, Docker CLI/daemon, Trivy, Git and curl. Since the build runs repository-controlled scripts, do not expose this worker to arbitrary public submissions.

## C.3 Dockerfile and Nginx walkthrough

The first Docker stage installs dependencies and runs the expected Next.js static export. The final Nginx stage contains only the `out/` files and static web server. This follows the supplied portfolio configuration brief; the portfolio source is not included in this workspace. The deployment helper maps loopback port 3000 to container port 80.

## C.4 Monitoring walkthrough

Linux Compose runs Prometheus, Node Exporter and Grafana. Windows Compose runs Prometheus and Grafana in Docker Desktop, scraping Windows Exporter at `host.docker.internal:9182`; the optional controller connects to `http://prometheus:9090`. Windows dashboards use upstream Windows Exporter metric names. Host ports are loopback-bound, named volumes persist, and health checks coordinate startup. Runtime scraping remains to be verified.

## C.5 Scaling simulator walkthrough

The controller queries the configurable Windows physical-memory free and total byte metrics. It requires both fresh finite numeric samples, validates byte ranges and a nonzero total, then calculates `100 * (1 - free / total)`. Scale-out is strictly above 40% for 30 seconds; scale-in is strictly below 30% for 60 seconds. Sampling is every five seconds, cooldown remains configurable, and the maximum overflow count stays at one. Mode defaults to `SIMULATE`; simulated lifecycle states have `_SIMULATED` suffixes and no cloud resource or route is changed. CPU monitoring and the CPU load generator remain available for the dashboard, but CPU does not drive scaling.

## C.6 Terraform and CloudFormation walkthrough

Terraform defaults to zero resources and requires a named AWS profile. Its wrapper checks AWS identity and restricts deployment to `ap-south-1`, plans without applying, and requires separate typed approval for apply/destroy. It creates a security group with TCP/80 ingress from one validated public IPv4 `/32`, and one EC2 instance with IMDSv2, encrypted root disk, Docker installation, public image pull, and boot-health loop. It creates no IAM resources or SSH ingress. CloudFormation has a `ConfirmProvisioning=NO` default and the same no-role/no-SSH design. Neither template creates a router. Review the plan and budget before applying.

## C.7 Tests and Agile/BDD artifacts

The Python suite uses only the standard library and mocks; no test creates a cloud resource. `tests/acceptance.feature` records Gherkin cases but is not executed by Cucumber. SAFe and LeSS are organizational frameworks, not runtime components. A/B testing needs a real weighted traffic router and is not currently implemented.

## C.8 Viva explanation

The homelab is the primary runtime because it is already available and avoids cloud compute cost during normal operation. Prometheus supplies evidence of resource pressure. A sustained threshold and cooldown prevent the platform from reacting to short spikes. Docker provides a consistent application package. Terraform and CloudFormation represent repeatable cloud provisioning. Jenkins connects source control to quality checks, security checks and deployment. The temporary EC2 instance has no IAM role or AWS API access. The missing production piece is the orchestration adapter that deploys the cloud image, verifies it and updates a router; the current simulator makes the policy visible without falsely claiming that integration is already operational.

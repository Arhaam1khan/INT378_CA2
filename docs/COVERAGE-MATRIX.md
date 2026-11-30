# INT378 Syllabus Coverage Matrix

The matrix follows the topics listed in the supplied project prompt. No separate syllabus file was present in the workspace during this implementation; confirm exact syllabus wording with the course copy before submission.

Status labels: **Implemented** means code/configuration exists; **Demonstrated** means there is an executable local procedure but runtime evidence is still environment-dependent; **Documented/design only** means the idea is explained but not integrated end-to-end; **Future extension** means it is not part of the current demo.

| Unit/topic | Status | HYBRIDOPS evidence |
|---|---|---|
| I: AWS services and EC2 overflow | Documented/design only | `terraform/main.tf`, `terraform/cloudformation.yaml`; no AWS deployment run |
| I: Azure comparison | Documented/design only | Provider comparison in technical report; Azure not provisioned |
| I: Resource provisioning and optimization | Demonstrated | `scale_controller.py` evaluates sustained Windows physical RAM use and emits simulation-only decisions |
| I: Docker Hub | Implemented, optional | Jenkins publish stage uses `dockerhub-creds`; default is off |
| I: Docker architecture and lifecycle | Implemented | `Dockerfile.static`, `docker-compose.windows.yml`, deployment script |
| I: Scalable application architecture | Documented/design only | Stateless static portfolio and target overflow flow; no automatic cloud routing |
| II: Terraform | Implemented, guarded | `terraform/main.tf`, `scripts/Invoke-HYBRIDOPS-Terraform.ps1` |
| II: AWS CloudFormation | Implemented template, guarded by parameter | `terraform/cloudformation.yaml`; no stack deployed or validated against AWS |
| II: Templates and state | Implemented/documented | IaC templates; `.gitignore` excludes state/plans; remote locking is documented |
| II: Validation, plan, apply | Implemented workflow, runtime unverified | Wrapper exposes init/validate/plan/apply/destroy; apply/destroy demand typed approval |
| II: Terraform and CloudFormation comparison | Documented/design only | `terraform/README.md`, technical report |
| III: Jenkins automation/GitHub | Implemented pipeline, not end-to-end verified | `Jenkinsfile`; strict portfolio allowlist and optional Jenkins credentials |
| III: CI/CD | Implemented pipeline, runtime unverified | Stages cover checkout through health check and report archive |
| III: TDD | Implemented tests, execution environment-dependent | Python unittest suite for scaling policy and integration approval contracts |
| III: BDD | Demonstrated as specification only | `tests/acceptance.feature`; no Cucumber runner |
| III: SAFe and LeSS | Documented/design only | `docs/AGILE-AND-TESTING.md` |
| III: A/B testing | Future extension | Requires weighted router and parallel healthy versions |
| III: Technical debt management | Documented/design only | Audit/priorities and limitations in project documentation |
| IV: Prometheus | Implemented configuration | Windows and Linux scrape configs/alerts; Windows target runtime still to verify |
| IV: Grafana | Implemented provisioning/dashboard | Linux and Windows datasource/dashboard files |
| IV: Exporters | Implemented configuration; Windows install pending | Node Exporter for Linux; pinned Windows Exporter installer for Windows |
| IV: CPU, RAM, disk, network | Implemented queries/panels | Windows exporter metrics and Linux Node Exporter metrics |
| IV: Alerts and sustained evaluation | Implemented configuration | Prometheus alert rules and monotonic Python policy |
| V: IAM and least privilege | Implemented template/documented | Temporary named operator profile; classroom EC2 has no instance role or IAM permissions |
| V: Container security | Implemented controls | Static Nginx runtime, resource caps, loopback binding, Trivy image scan |
| V: Dependency/security scans | Implemented pipeline, runtime unverified | npm audit and Trivy filesystem/image scan with fail threshold |
| V: Secrets management | Implemented | Jenkins Credentials, generated local Grafana password, ignored secret paths |
| V: CI/CD security | Implemented controls | Allowlist, HTTPS/host validation, optional credentials, candidate deployment |
| V: Kubernetes security | Future extension | RBAC, NetworkPolicy, pod security context are not used in this Docker demo |
| VI: 12-factor methodology | Documented/design only | Config separation and stateless static content; not a full application methodology audit |
| VI: Stateless application deployment | Demonstrated design | Static-export portfolio served by Nginx |
| VI: Lambda/API Gateway | Future extension | Not included in the EC2 overflow implementation |
| VI: CloudWatch | Future extension | No CloudWatch dashboards/alarms are configured |
| VI: Cost optimization/billing | Documented/design only | AWS budgets required before apply; compute, EBS, public IPv4 and transfer costs documented |
| VI: Governance/compliance | Documented/design only | Least-privilege and private administrative interfaces are documented; no compliance certification is claimed |

# HYBRIDOPS Viva Questions and Answers

Answers describe this repository's actual implementation and identify design-only paths.

1. **Why use hybrid cloud?** Local compute handles normal demand; a cloud overflow path is designed for temporary capacity. The controller currently demonstrates decisions in simulation only.
2. **Why use AWS?** The IaC example targets one temporary EC2 overflow node without an instance role. It is a teaching target, not a deployed service.
3. **Why not run everything in AWS?** Local-first operation avoids routine cloud cost and keeps the homelab as primary capacity; the demo also works without AWS credentials.
4. **What runs in the Windows demo?** Windows Exporter runs natively; Prometheus, Grafana, and the Python controller run as Linux containers in Docker Desktop.
5. **Why Docker?** It packages the static Nginx runtime consistently and gives Jenkins a repeatable image to scan and deploy.
6. **What is the Docker client/daemon split?** The CLI sends requests to a Docker daemon. In this environment the CLI exists, but daemon availability must be checked separately.
7. **Why Jenkins?** The Jenkinsfile models repository validation, tests, scans, image build, optional publish, deployment, and health verification in one pipeline.
8. **Why Terraform?** It describes AWS infrastructure declaratively and supports reviewable plans; provisioning defaults off and is approval-gated.
9. **Why CloudFormation too?** It is an AWS-native comparison template. The template conditions default to no overflow resources until explicit confirmation.
10. **How is Terraform state protected?** State, plans, and variable files are ignored by Git. Team deployments should use encrypted, access-controlled remote state with locking.
11. **Why Prometheus?** It scrapes time-series metrics and evaluates alert rules from Windows Exporter or Node Exporter.
12. **Why Grafana?** It presents provisioned dashboards for host CPU, memory, disk, network, and exporter availability.
13. **Why use an exporter?** Windows and Linux expose different native metrics. Exporters translate operating-system counters into Prometheus metrics.
14. **Which Windows CPU metric is used?** `windows_cpu_time_seconds_total{mode="idle"}`; utilization is one minus the average idle rate.
15. **How is the scaling memory metric calculated?** The controller requires fresh `windows_memory_physical_free_bytes` and `windows_memory_physical_total_bytes`, then calculates `100 * (1 - free / total)`. The dashboard shows that same percentage.
16. **How are disk and network monitored?** Logical disk free/size bytes produce usage; rates of `windows_net_bytes_received_total` and `windows_net_bytes_sent_total` show traffic.
17. **How does scale-out work in the demo?** Valid physical RAM samples must remain strictly above 40% for 30 seconds, with at least three samples, after which a simulation decision is logged.
18. **What is hysteresis?** Scale-out is strictly above 40%; scale-in is strictly below 30%. Values at 40% and 30% do not trigger either direction.
19. **Why cooldown?** It prevents new decisions immediately after a transition and gives the system time to settle.
20. **Why use a monotonic clock?** Wall-clock corrections cannot shorten or extend the sustained threshold duration.
21. **What happens when metrics are missing or stale?** The controller resets sustained windows, logs a structured warning, and never scales in based on unavailable data.
22. **How are minimum samples used?** A sustained duration alone is insufficient; the configured number of valid measurements must also be observed.
23. **What does `_SIMULATED` mean?** No cloud instance, health check, routing change, drain, or deletion actually occurred. The suffix prevents a policy demo from being confused with live infrastructure.
24. **How does traffic switch today?** It does not switch automatically. `TrafficRouter` is a contract for a future implementation; current Jenkins deploys locally on loopback.
25. **What happens if AWS provisioning fails?** No AWS adapter is wired into the controller. A future implementation must fail open to the home target and avoid activating an unhealthy cloud target.
26. **How would connection draining work?** A router would stop new requests to the cloud target, wait for in-flight requests, confirm home health, then destroy overflow. This is design-only here.
27. **How are secrets protected?** Local Grafana gets a generated `.env` password; GitHub/Docker Hub/app secrets use Jenkins Credentials. AWS uses named IAM Identity Center or temporary profiles.
28. **Why not use AWS root credentials?** Root is unrestricted and unsuitable for routine provisioning. The operator should use least-privilege role sessions with MFA.
29. **What AWS permissions does the EC2 instance receive?** None. The temporary classroom instance has no IAM role or instance profile; operator credentials remain local.
30. **How are application secrets handled?** The static portfolio requires none. If needed, Jenkins binds a secret file at runtime read-only; it is not baked into the image or Compose file.
31. **What does Trivy scan?** Jenkins scans the checked-out filesystem and built image for vulnerabilities, secrets, and misconfiguration, and blocks high/critical findings.
32. **How does rollback work?** A candidate container is health-checked first. The prior image/container is retained while the production port is switched; a failed health check restores the old container.
33. **Why Nginx?** The portfolio uses static export, so Nginx serves `out/` without shipping the Node build environment in the final runtime image.
34. **What is 12-factor methodology?** It is a set of practices for portable services, including config separation and stateless processes. The static app follows some principles, but no complete 12-factor audit is claimed.
35. **How are costs controlled?** AWS is disabled by default, a budget is required before apply, the example uses one small instance, and compute, EBS, public IPv4, and data transfer must be reviewed.
36. **Why an EC2 instance?** It is a simple, explainable overflow target for the course demo. A managed container service could be preferable for production.
37. **What about stateful applications?** Static files are stateless, but databases, uploads, and sessions need shared storage/replication and recovery design; this project does not migrate them.
38. **What is the Jenkins repository allowlist for?** Build scripts execute code. Restricting the demo to the known portfolio prevents arbitrary repositories from running on a privileged Docker agent.
39. **What is the purpose of the Windows bootstrap script?** It reports OS, Docker, context, Compose, port, exporter, and optional Python status, and only starts Docker Desktop when explicitly requested.
40. **Does Windows Exporter expose a public endpoint?** The installer installs no firewall exception and refuses an enabled firewall profile without a default inbound block. Any needed Docker path must be narrowly scoped.
41. **What is tested by the BDD feature file?** Nothing automatically; `tests/acceptance.feature` is a written specification. Python unit tests are executable with the controller's interpreter.
42. **Why not Kubernetes?** The first demonstration is a small Docker deployment. Kubernetes RBAC, NetworkPolicy, and pod security are future cluster extensions, not implemented features.
43. **What are Azure, Lambda, API Gateway, and CloudWatch doing here?** They are comparisons or syllabus extensions only; the implementation does not provision them.
44. **What is the largest current limitation?** End-to-end execution depends on a running Docker Desktop engine, Windows Exporter reachability, and a configured Linux Jenkins agent; real AWS/routing integration is not complete.
45. **How does the controller handle unavailable memory metrics?** It requires both fresh, finite, numeric free and total byte samples; missing, stale, malformed, or physically invalid values reset the sustained windows and suppress scaling.

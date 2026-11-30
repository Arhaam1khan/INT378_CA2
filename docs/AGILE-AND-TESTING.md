# Agile, TDD, BDD and product strategy mapping

This project is small enough for a focused one-day build, so it does not require implementing SAFe or LeSS as software. They are Agile scaling frameworks and belong in the team's delivery method, not in the runtime architecture.

## Product goal and user story

**Product goal:** provide a controlled homelab-first deployment platform that can explain and observe how additional cloud capacity would be requested when demand exceeds the local host's capacity.

**User story:** As a project operator, I want to submit an approved GitHub repository and branch, so that the platform can build, scan and deploy that application to the homelab and report its deployment status.

**Acceptance criteria:** the URL is allowlisted; the selected branch is checked out; lint and dependency checks run; static export and container image are built; Trivy reports findings; the local deployment passes an HTTP health check; scaling decisions are visible and explicitly labelled as simulation.

## SAFe / LeSS / distributed collaboration

- For a single-student demonstration, use a lightweight backlog and short iteration: (1) local application deployment, (2) monitoring, (3) scaling-policy simulation, (4) AWS IaC example, (5) documentation and demo evidence.
- SAFe and LeSS are relevant if multiple teams/workstreams grow. SAFe introduces portfolio/program coordination; LeSS scales Scrum across multiple teams with shared product ownership and one product backlog. They are not extra servers or packages to install.
- Distributed collaboration is represented by GitHub issues/branches/pull requests, code review, documented ownership and repeatable CI results.
- Track technical debt explicitly: production traffic router/provider adapters, isolated ephemeral build workers, image signing, remote Terraform state, external state replication, and verified runtime integration.

## TDD and BDD evidence

- `tests/test_scaling_policy.py`, `test_deployment_validation.py`, `test_adapters.py`, and `test_security_report_sanitizer.py` use Python's standard `unittest` framework to verify sustained threshold behavior, stale/missing metrics, invalid values, safe URL validation, fail-closed AWS opt-in, mocked adapter contracts, and sanitized scan reports.
- Run tests with `python3 -m unittest discover -s tests -v`.
- `tests/acceptance.feature` documents Given/When/Then acceptance scenarios for approved deployment, invalid repository rejection, simulated scale-out and simulated scale-in. It is a BDD specification; this repository does not include a Cucumber runtime.
- The portfolio source manifest is not included in this workspace. Jenkins runs its declared npm test script if one is present and reports when none is declared.

## A/B testing fit

A/B testing is not part of the first implementation. A future router adapter can split a controlled percentage of requests between two healthy, versioned application targets, record latency/error metrics and compare a defined outcome. Do not route production users to an unverified build merely to demonstrate A/B testing.

## Metrics for product decisions

Track deployment lead time, failed deployment rate, HTTP health-check success, CPU/memory headroom, p95 latency, error rate, time spent in simulated overflow and actual AWS compute-hours. These make the project outcomes measurable and support later capacity/cost optimization.

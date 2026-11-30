# Memory Scaling and Host Monitoring Demonstration

The Windows dashboard uses live Windows Exporter data for CPU, physical RAM, disk, and network. Only physical RAM drives scaling. The controller requires fresh samples for both `windows_memory_physical_free_bytes` and `windows_memory_physical_total_bytes`, then calculates:

```text
100 * (1 - windows_memory_physical_free_bytes / windows_memory_physical_total_bytes)
```

## Policy

- Scale out strictly above 40% for 30 continuous seconds.
- Scale in strictly below 30% for 60 continuous seconds.
- Sample every 5 seconds; require at least three valid samples.
- Metric names are configurable with `MEMORY_FREE_METRIC` and `MEMORY_TOTAL_METRIC`; the defaults are the two Windows physical-memory metrics above.
- Keep the configurable cooldown and one-instance maximum.
- Values exactly at 40% or 30%, and values between them, reset both sustained windows.
- Default mode is `SIMULATE`. AWS provisioning and traffic changes are not connected.
- Missing, stale, nonnumeric, infinite, negative, impossible, or zero-total metrics suppress decisions and reset the sustained windows.

## Start the real metric path

1. Install Windows Exporter and confirm both required physical memory metrics are present at `http://127.0.0.1:9182/metrics`.
2. Start the Windows Compose monitoring stack and confirm the `windows-host` Prometheus target is **UP**.
3. Open the Windows Grafana dashboard. It retains the CPU panel and shows physical memory percentage with 30% and 40% threshold levels.
4. Start the controller with `docker compose -f docker-compose.windows.yml --env-file .env --profile demo up -d --build controller` and inspect its JSON event logs.
5. The controller logs only percentages calculated from the live Prometheus metrics. `memory_percent` is included on every `sample_evaluated` event and is `null` for unavailable samples.

The existing `scripts/cpu-load-demo.ps1` remains available to exercise the CPU dashboard. CPU load does not guarantee physical RAM usage above 40%, and it must not be presented as the scaling trigger. Do not invent or inject live metric values. If actual host memory never crosses a threshold, show the unit-test acceptance scenario and label its inputs as synthetic fixtures.

## Acceptance unit scenario

`tests/test_scaling_policy.py` uses deterministic synthetic fixtures, not host measurements, to verify this sequence: 35% remains `HOME_ONLY`; 45% sustained through 30 seconds emits `SCALE_OUT_REQUIRED`; the simulator reports `CLOUD_TARGET_HEALTHY_SIMULATED`; 25% sustained through 60 seconds emits `SCALE_IN_REQUIRED`; the simulated state returns to `HOME_ONLY`. Separate tests cover exact boundary values, missing samples, stale metrics, invalid values, sustained windows, cooldown, and the one-target safety limit.

## CPU, disk and network panels

- CPU: idle-derived CPU utilization from `windows_cpu_time_seconds_total`.
- Disk: free and size byte metrics for the C: volume.
- Network: receive and transmit rates from Windows Exporter counters.
- Exporter health: Prometheus `up{job="windows-host"}`.

The CPU load generator is unchanged. It is useful to inspect CPU response and dashboard telemetry, not to produce RAM pressure. Never use unsafe resource stress just to force the memory policy to fire.

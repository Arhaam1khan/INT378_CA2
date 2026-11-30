#!/usr/bin/env python3
"""HYBRIDOPS Windows physical-memory scaling demonstrator.

The controller defaults to SIMULATE. It has no cloud or routing adapter and
will not invoke AWS. Prometheus metric names can be configured at runtime.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

WINDOWS_MEMORY_FREE_METRIC = "windows_memory_physical_free_bytes"
WINDOWS_MEMORY_TOTAL_METRIC = "windows_memory_physical_total_bytes"
WINDOWS_MEMORY_PROFILE = (WINDOWS_MEMORY_FREE_METRIC, WINDOWS_MEMORY_TOTAL_METRIC)
PROMETHEUS_METRIC_RE = re.compile(r"^[a-zA-Z_:][a-zA-Z0-9_:]*$")


def emit(event: str, *, level: str = "INFO", **fields: Any) -> None:
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "level": level,
        "event": event,
        **fields,
    }
    print(json.dumps(record, sort_keys=True, allow_nan=False), flush=True)


@dataclass(frozen=True)
class PolicyConfig:
    scale_out_percent: float = 40.0
    scale_in_percent: float = 30.0
    scale_out_seconds: float = 30.0
    scale_in_seconds: float = 60.0
    cooldown_seconds: float = 600.0
    max_overflow_instances: int = 1
    minimum_samples: int = 3

    def __post_init__(self) -> None:
        values = (self.scale_out_percent, self.scale_in_percent,
                  self.scale_out_seconds, self.scale_in_seconds, self.cooldown_seconds)
        if not all(math.isfinite(value) for value in values):
            raise ValueError("Thresholds and durations must be finite")
        if not 0 <= self.scale_in_percent < self.scale_out_percent <= 100:
            raise ValueError("Require 0 <= scale-in threshold < scale-out threshold <= 100")
        if min(self.scale_out_seconds, self.scale_in_seconds, self.cooldown_seconds) < 0:
            raise ValueError("Durations cannot be negative")
        if self.max_overflow_instances < 1:
            raise ValueError("max_overflow_instances must be at least 1")
        if self.minimum_samples < 1:
            raise ValueError("minimum_samples must be at least 1")


class ScalingPolicy:
    """Stateful strict-threshold policy using monotonic timestamps."""

    def __init__(self, config: PolicyConfig | None = None, **overrides: Any) -> None:
        if config is not None and overrides:
            raise ValueError("Pass either a PolicyConfig or keyword settings, not both")
        self.config = config or PolicyConfig(**overrides)
        self.state = "HOME_ONLY"
        self.high_since: float | None = None
        self.low_since: float | None = None
        self.high_samples = 0
        self.low_samples = 0
        self.last_action = float("-inf")
        self.overflow_instances = 0

    def missing_sample(self) -> None:
        """Break both sustained windows; unavailable metrics never trigger action."""
        self.high_since = None
        self.low_since = None
        self.high_samples = 0
        self.low_samples = 0

    def observe(self, memory_percent: float, now: float) -> list[str]:
        if not math.isfinite(memory_percent) or not 0 <= memory_percent <= 100:
            self.missing_sample()
            raise ValueError("Memory utilization must be a finite percentage from 0 to 100")
        if not math.isfinite(now):
            self.missing_sample()
            raise ValueError("now must be a finite monotonic timestamp")

        cfg = self.config
        if memory_percent > cfg.scale_out_percent:
            self.high_since = now if self.high_since is None else self.high_since
            self.high_samples += 1
            self.low_since, self.low_samples = None, 0
        elif memory_percent < cfg.scale_in_percent:
            self.low_since = now if self.low_since is None else self.low_since
            self.low_samples += 1
            self.high_since, self.high_samples = None, 0
        else:
            # Both thresholds are strict; equality and the hysteresis band reset timers.
            self.missing_sample()

        cooldown_done = now - self.last_action >= cfg.cooldown_seconds
        if (self.state == "HOME_ONLY" and self.overflow_instances < cfg.max_overflow_instances
                and self.high_since is not None
                and now - self.high_since >= cfg.scale_out_seconds
                and self.high_samples >= cfg.minimum_samples and cooldown_done):
            self.last_action = now
            self.state = "PROVISIONING_SIMULATED"
            return ["SCALE_OUT_REQUIRED", "PROVISIONING_SIMULATED"]

        if self.state == "PROVISIONING_SIMULATED":
            self.overflow_instances = 1
            self.state = "CLOUD_TARGET_HEALTHY_SIMULATED"
            return ["CLOUD_TARGET_HEALTHY_SIMULATED"]

        if self.state == "CLOUD_TARGET_HEALTHY_SIMULATED":
            self.state = "HYBRID_ACTIVE_SIMULATED"
            return ["HYBRID_ACTIVE_SIMULATED"]

        if (self.state == "HYBRID_ACTIVE_SIMULATED" and self.low_since is not None
                and now - self.low_since >= cfg.scale_in_seconds
                and self.low_samples >= cfg.minimum_samples and cooldown_done):
            self.last_action = now
            self.state = "DRAINING_SIMULATED"
            return ["SCALE_IN_REQUIRED", "DRAINING_SIMULATED"]

        if self.state == "DRAINING_SIMULATED":
            # No router is modified; this transition exists only in the simulator.
            self.overflow_instances = 0
            self.state = "HOME_ONLY_AFTER_SCALE_IN_SIMULATED"
            return ["HOME_ONLY_AFTER_SCALE_IN_SIMULATED"]

        if self.state == "HOME_ONLY_AFTER_SCALE_IN_SIMULATED":
            self.state = "HOME_ONLY"
        return []


def prometheus_sample(base_url: str, metric: str, timeout: float = 5.0,
                      max_age_seconds: float = 30.0) -> tuple[float, float]:
    """Fetch one finite numeric Prometheus sample and its age."""
    if not PROMETHEUS_METRIC_RE.fullmatch(metric):
        raise ValueError("Prometheus metric name is invalid")
    query = f"sum({metric})"
    url = base_url.rstrip("/") + "/api/v1/query?" + urllib.parse.urlencode({"query": query})
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if not isinstance(payload, dict) or payload.get("status") != "success":
        raise RuntimeError("Prometheus instant query failed")
    data = payload.get("data")
    rows = data.get("result") if isinstance(data, dict) else None
    if not isinstance(rows, list) or not rows:
        raise RuntimeError("Prometheus metric returned no samples")
    try:
        sample = rows[0]["value"]
        if not isinstance(sample, list) or len(sample) < 2:
            raise TypeError("invalid sample shape")
        sample_time, value = float(sample[0]), float(sample[1])
    except (KeyError, IndexError, TypeError, ValueError, OverflowError) as exc:
        raise RuntimeError("Prometheus returned a malformed sample") from exc
    if not math.isfinite(sample_time) or not math.isfinite(value):
        raise RuntimeError("Prometheus returned a non-finite sample")
    current_time = time.time()
    age = max(0.0, current_time - sample_time)
    if sample_time > current_time + 1:
        raise RuntimeError("Prometheus sample timestamp is in the future")
    if age > max_age_seconds:
        raise RuntimeError("Prometheus sample is stale")
    return value, age


def memory_percent(base_url: str, free_metric: str, total_metric: str,
                   timeout: float = 5.0, max_age_seconds: float = 30.0) -> tuple[float, float]:
    """Calculate physical RAM use after validating both fresh source metrics."""
    free_bytes, free_age = prometheus_sample(base_url, free_metric, timeout, max_age_seconds)
    total_bytes, total_age = prometheus_sample(base_url, total_metric, timeout, max_age_seconds)
    if total_bytes <= 0:
        raise RuntimeError("Physical memory total must be greater than zero")
    if free_bytes < 0 or free_bytes > total_bytes:
        raise RuntimeError("Physical memory free bytes are outside the valid range")
    used_percent = 100.0 * (1.0 - free_bytes / total_bytes)
    if not math.isfinite(used_percent) or not 0 <= used_percent <= 100:
        raise RuntimeError("Calculated physical memory percentage is invalid")
    return used_percent, max(free_age, total_age)


def _env_float(name: str, default: str) -> float:
    try:
        value = float(os.getenv(name, default))
    except ValueError as exc:
        raise ValueError(f"{name} must be numeric") from exc
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite")
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prometheus", default=os.getenv("PROMETHEUS_URL", "http://127.0.0.1:9090"))
    parser.add_argument("--profile", choices=["windows_memory"],
                        default=os.getenv("METRIC_PROFILE", "windows_memory"))
    parser.add_argument("--free-metric", default=os.getenv("MEMORY_FREE_METRIC", WINDOWS_MEMORY_FREE_METRIC))
    parser.add_argument("--total-metric", default=os.getenv("MEMORY_TOTAL_METRIC", WINDOWS_MEMORY_TOTAL_METRIC))
    parser.add_argument("--interval", type=float, default=_env_float("SCALE_SAMPLE_INTERVAL_SECONDS", "5"))
    parser.add_argument("--max-staleness", type=float, default=_env_float("METRIC_MAX_AGE_SECONDS", "30"))
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args(argv)

    mode = os.getenv("HYBRIDOPS_MODE", "SIMULATE").strip().upper()
    if mode != "SIMULATE":
        emit("refusing_unsupported_mode", level="ERROR", mode=mode, supported_mode="SIMULATE")
        return 2
    if (not math.isfinite(args.interval) or not math.isfinite(args.max_staleness)
            or args.interval <= 0 or args.max_staleness <= 0):
        parser.error("interval and max-staleness must be finite and positive")
    if not PROMETHEUS_METRIC_RE.fullmatch(args.free_metric) or not PROMETHEUS_METRIC_RE.fullmatch(args.total_metric):
        parser.error("memory metric names must be valid Prometheus metric identifiers")
    try:
        config = PolicyConfig(
            scale_out_percent=_env_float("SCALE_OUT_THRESHOLD", "40"),
            scale_in_percent=_env_float("SCALE_IN_THRESHOLD", "30"),
            scale_out_seconds=_env_float("SCALE_OUT_SECONDS", "30"),
            scale_in_seconds=_env_float("SCALE_IN_SECONDS", "60"),
            cooldown_seconds=_env_float("SCALE_COOLDOWN_SECONDS", "600"),
            max_overflow_instances=int(os.getenv("MAX_OVERFLOW_INSTANCES", "1")),
            minimum_samples=int(os.getenv("MIN_HEALTHY_SAMPLES", "3")),
        )
    except (ValueError, TypeError) as exc:
        parser.error(str(exc))
    policy = ScalingPolicy(config)
    emit("controller_started", mode="SIMULATE", metric_profile=args.profile,
         free_metric=args.free_metric, total_metric=args.total_metric,
         sample_interval_seconds=args.interval, max_overflow_instances=config.max_overflow_instances,
         scale_out_threshold_percent=config.scale_out_percent,
         scale_in_threshold_percent=config.scale_in_percent)

    while True:
        try:
            percent, age = memory_percent(args.prometheus, args.free_metric, args.total_metric,
                                          max_age_seconds=args.max_staleness)
            decisions = policy.observe(percent, time.monotonic())
            emit("sample_evaluated", memory_percent=round(percent, 2), sample_age_seconds=round(age, 2),
                 state=policy.state, decisions=decisions, mode="SIMULATE")
        except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as exc:
            policy.missing_sample()
            emit("metric_unavailable", level="WARNING", memory_percent=None,
                 reason=type(exc).__name__, state=policy.state, scale_in_suppressed=True)
        if args.once:
            return 0
        time.sleep(args.interval)


if __name__ == "__main__":
    raise SystemExit(main())

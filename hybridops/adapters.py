"""Contracts and explicit opt-in checks for future cloud and routing adapters.

These protocols intentionally do not provision AWS or change traffic. The
current controller uses simulation only; a production adapter must implement
these operations and pass its own health/drain checks before integration.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class CloudTarget:
    instance_id: str
    endpoint: str
    image: str


class OverflowAdapter(Protocol):
    def provision(self, immutable_image: str) -> CloudTarget: ...

    def wait_until_healthy(self, target: CloudTarget, timeout_seconds: int) -> bool: ...

    def destroy(self, target: CloudTarget) -> None: ...


class TrafficRouter(Protocol):
    def activate(self, target: CloudTarget) -> None: ...

    def stop_new_traffic_and_drain(self, target: CloudTarget, timeout_seconds: int) -> bool: ...

    def route_home_only(self) -> None: ...


def require_aws_opt_in(*, mode: str, enabled: bool, profile: str | None,
                       image: str | None, operator_approved: bool) -> None:
    """Fail closed unless every explicit AWS readiness/approval input exists."""
    if mode != "aws":
        raise PermissionError("HYBRIDOPS_MODE must be explicitly set to aws")
    if not enabled:
        raise PermissionError("ENABLE_AWS_AUTOSCALING must be explicitly enabled")
    if not profile or profile.strip().lower() == "default":
        raise PermissionError("An explicit named IAM Identity Center or temporary-credential profile is required")
    if not image or "CHANGE_ME" in image or ":" not in image.rsplit("/", 1)[-1]:
        raise ValueError("An immutable, version-tagged application image is required")
    if not operator_approved:
        raise PermissionError("Explicit operator approval is required before a billable AWS action")

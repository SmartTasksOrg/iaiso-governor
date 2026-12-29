"""
The device adapter contract -- the entire coupling surface between the core and any
device. The core speaks only these types; every adapter translates them to and from a
vendor protocol (gNMI/NETCONF/cloud API/diagnostic bus). A new device type is a new
adapter that satisfies this contract; nothing in the core changes. See spec section 10
of the Device Governance spec.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum


class Plane(str, Enum):
    MONITOR = "monitor"      # read config/state/telemetry; diff; no change
    ENFORCE = "enforce"      # push/verify hardened config; plan-then-apply + rollback
    ATTEST = "attest"        # verify identity/integrity/provenance; emit signed evidence
    INLINE = "inline"        # allow/deny actions in real time on the decision path

    def __str__(self) -> str:
        return self.value


@dataclass
class Capabilities:
    """What an adapter can honor. The negotiated ceiling is itself recorded as evidence."""
    planes: list[Plane] = field(default_factory=list)
    interfaces: list[str] = field(default_factory=list)   # e.g. ["gnmi", "netconf"]
    identity: str | None = None                            # device URN / id

    def honors(self, plane: Plane) -> bool:
        return plane in self.planes


@dataclass
class DeviceState:
    """Normalized snapshot the core diffs against a baseline."""
    device_id: str
    vendor: str
    device_class: str
    os: str = ""
    planes: list[Plane] = field(default_factory=list)
    config_hash: str = ""
    collected_at: str = ""
    facts: dict = field(default_factory=dict)


@dataclass
class ChangePlan:
    """A dry-run plan; apply() must be reversible via `rollback`."""
    summary: str
    dry_run: dict = field(default_factory=dict)
    rollback: dict = field(default_factory=dict)


@dataclass
class Evidence:
    """An attestation claim an adapter emits (fed into the hash chain by the core)."""
    device_id: str
    plane: Plane
    claim: dict = field(default_factory=dict)
    inputs: list[str] = field(default_factory=list)


class Adapter(ABC):
    """
    Every device adapter implements this. Unsupported methods should report a lower
    plane ceiling in describe() rather than raising, so coverage degrades gracefully.
    """

    vendor: str = "generic"
    device_class: str = "device"

    @abstractmethod
    def describe(self) -> Capabilities:
        """Declare the plane ceiling and interfaces this device honors."""

    @abstractmethod
    def collect(self) -> DeviceState:
        """Monitor: a normalized snapshot."""

    def attest(self) -> Evidence:
        """Attest: verify identity/integrity/provenance. Default: not supported."""
        raise NotImplementedError("adapter does not support the attest plane")

    def plan(self, change: dict) -> ChangePlan:
        """Enforce step 1: dry-run a change, returning a reversible plan."""
        raise NotImplementedError("adapter does not support the enforce plane")

    def apply(self, plan: ChangePlan) -> dict:
        """Enforce step 2: apply a planned change (routed through the audit choke point)."""
        raise NotImplementedError("adapter does not support the enforce plane")

    def gate(self, action: dict) -> bool:
        """Inline-govern hook: allow (True) or deny (False) an action in real time."""
        raise NotImplementedError("adapter does not support the inline plane")

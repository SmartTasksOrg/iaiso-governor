"""
iaiso-governor -- the universal governor core.

One controller-level throttle driven by one resource-alignment score, with a
hash-chained evidence trail. Device adapters and other embeddings sit on this core.
"""
from ._version import __version__
from .adapter import (Adapter, Capabilities, ChangePlan, DeviceState, Evidence,
                      Plane)
from .config import Policy, Scope, rollup
from .decision import DEFAULT_THRESHOLDS, Decision, Verb, verb_for
from .evidence import Ledger
from .governor import Governor, Request
from .score import Dimensions, PROFILES, resource_index, score

__all__ = [
    "__version__",
    "Governor", "Request", "Decision", "Verb", "verb_for", "DEFAULT_THRESHOLDS",
    "Scope", "Policy", "rollup",
    "Dimensions", "score", "resource_index", "PROFILES",
    "Ledger",
    "Adapter", "Capabilities", "DeviceState", "ChangePlan", "Evidence", "Plane",
]

"""
Hierarchical policy and budgets, and scale-free score roll-up.

Budgets flow DOWN (a company budget splits across teams, services, devices, a
household); scores roll UP with the same math at every level. See spec section 4.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .decision import DEFAULT_THRESHOLDS


@dataclass
class Policy:
    """What a scope is governed by: the weight profile, the verb thresholds, and the
    hard per-dimension guards that escalate a verb regardless of the blended score
    (the layer-0 deny-by-pressure / deny-by-budget behaviour)."""
    profile: str = "composite"
    thresholds: tuple[float, float, float] = DEFAULT_THRESHOLDS
    # Hard overrides that force deny regardless of score (e.g. ("unconsented_voice",)).
    deny_tags: tuple[str, ...] = ()
    # A dimension at or above its ceiling escalates the verb even if the blend is low:
    #   pressure >= pressure_ceiling -> at least DEFER (the machine is about to fall over)
    #   resource >= resource_ceiling -> at least SHAPE (a single budget is nearly spent)
    pressure_ceiling: float = 0.95
    resource_ceiling: float = 0.95


@dataclass
class Scope:
    """
    One node in the budget tree. `budget` is this scope's slice (resource caps the
    governor normalizes against). Children inherit nothing automatically -- a parent
    allocates explicitly, so there is no central bottleneck.
    """
    name: str
    budget: dict[str, float] = field(default_factory=dict)
    policy: Policy = field(default_factory=Policy)
    parent: "Scope | None" = None

    def path(self) -> str:
        return self.name if self.parent is None else f"{self.parent.path()}/{self.name}"


def rollup(child_scores: list[tuple[float, float]], alpha: float = 0.25) -> float:
    """
    Roll child scores up to a parent: a resource-share-weighted mean plus a worst-case
    tail term, so one hot child cannot hide in the average.

        ARS_scope = (1 - alpha) * sum(share_c * ars_c) + alpha * max(ars_c)

    `child_scores` is a list of (ars, resource_share). Shares are normalized here.
    """
    if not child_scores:
        return 0.0
    total_share = sum(share for _, share in child_scores) or 1.0
    mean = sum(ars * (share / total_share) for ars, share in child_scores)
    worst = max(ars for ars, _ in child_scores)
    return (1 - alpha) * mean + alpha * worst

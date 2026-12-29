"""
Alignment-Resource Score (ARS).

One number in [0, 1] from a weighted blend of named, normalized dimensions.
The "modes" an operator cares about -- composite, pure resource/cost, controller
rate, energy-weighted -- are all weight PROFILES of this one formula, not separate
scorers. See the Universal Governor spec, section 3.

    ARS = min(1, sum_i w_i * n_i),  sum_i w_i = 1,  n_i in [0, 1]
"""
from __future__ import annotations

from dataclasses import dataclass

DIMENSIONS = ("resource", "risk", "pressure", "rate")

# Each profile is a weight vector over DIMENSIONS. Weights need not sum to 1 here;
# score() normalizes by their sum, so a profile is just "which dimensions count,
# and how much". `energy` reuses the resource dimension but expects the resource
# index to have been built from energy alone (see resource_index(energy_only=True)).
PROFILES: dict[str, dict[str, float]] = {
    "composite": {"resource": 0.40, "risk": 0.30, "pressure": 0.20, "rate": 0.10},
    "resource": {"resource": 1.0},
    "rate": {"rate": 0.60, "pressure": 0.40},
    "energy": {"resource": 1.0},
}

def clamp01(x: float) -> float:
    """Clamp to [0, 1]."""
    if x < 0.0:
        return 0.0
    if x > 1.0:
        return 1.0
    return float(x)


def resource_index(resources: dict[str, float], budget: dict[str, float],
                   *, energy_only: bool = False) -> float:
    """
    Collapse multiple resource sub-signals into one 0-1 value: the worst-constrained
    ratio (max of resource/budget) across whatever keys the scope's BUDGET defines.
    Measuring against the budget's own keys keeps the scorer domain-agnostic -- an LLM
    pool budgets `usd`/`tokens`, a network device `load`, an OTA campaign `fleet` --
    with no fixed vocabulary baked in. A resource with no budget is ignored. The max,
    not the mean, so one maxed-out resource is never hidden by slack in the others.
    With energy_only, only the `energy` key counts (the `energy` profile).
    """
    keys = ("energy",) if energy_only else budget.keys()
    ratios = []
    for k in keys:
        cap = budget.get(k)
        if cap:
            ratios.append(clamp01(resources.get(k, 0.0) / cap))
    return max(ratios) if ratios else 0.0


@dataclass
class Dimensions:
    """The four normalized (0-1) dimensions the score is built from."""
    resource: float = 0.0
    risk: float = 0.0
    pressure: float = 0.0
    rate: float = 0.0

    def as_dict(self) -> dict[str, float]:
        return {d: clamp01(getattr(self, d)) for d in DIMENSIONS}


def score(dims: Dimensions, profile: str = "composite") -> float:
    """Compute the ARS for these dimensions under a named weight profile."""
    weights = PROFILES.get(profile)
    if weights is None:
        raise ValueError(f"unknown profile {profile!r}; known: {sorted(PROFILES)}")
    total = sum(weights.values())
    if total <= 0:
        raise ValueError(f"profile {profile!r} has non-positive total weight")
    nd = dims.as_dict()
    s = sum(weights.get(d, 0.0) * nd[d] for d in DIMENSIONS) / total
    return clamp01(s)

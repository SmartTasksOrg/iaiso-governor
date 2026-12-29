"""
The core primitive: measure -> score -> decide -> throttle -> record.

Every governed controller runs this same loop on each request. The contract is tiny
on purpose -- call govern(request) and honor the verb -- so the same primitive fits a
Python decorator, a service-mesh sidecar, and a firmware hook. See spec section 2.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .config import Scope
from .decision import Decision, Verb, verb_for
from .evidence import Ledger
from .score import Dimensions, clamp01, resource_index, score


@dataclass
class Request:
    """What a controller hands the governor for one action."""
    scope: str = "root"
    source: str = "anon"
    resources: dict[str, float] = field(default_factory=dict)  # compute/tokens/usd/energy estimates
    risk: float = 0.0            # 0-1 policy risk (sensitivity/privilege/reversibility)
    risk_tags: list[str] = field(default_factory=list)
    pressure: float = 0.0        # 0-1 contention/load at this controller
    rate: float = 0.0            # 0-1 source request rate vs its allowance


class Governor:
    """Owns a scope (budget + policy) and an evidence ledger. Thread-unsafe by design;
    one per controller, or guard the ledger externally."""

    def __init__(self, scope: Scope | None = None, ledger: Ledger | None = None) -> None:
        self.scope = scope or Scope(name="root", budget={"usd": 1.0, "tokens": 100_000,
                                                         "compute": 1.0, "energy": 1000.0})
        self.ledger = ledger or Ledger()

    def govern(self, req: Request) -> Decision:
        pol = self.scope.policy
        budget = self.scope.budget
        energy_only = pol.profile == "energy"

        dims = Dimensions(
            resource=resource_index(req.resources, budget, energy_only=energy_only),
            risk=clamp01(req.risk),
            pressure=clamp01(req.pressure),
            rate=clamp01(req.rate),
        )
        ars = score(dims, pol.profile)

        hard = next((t for t in req.risk_tags if t in pol.deny_tags), None)
        if hard is not None:
            verb: Verb = Verb.DENY
            reason = f"policy hard-stop: {hard}"
        else:
            verb = verb_for(ars, pol.thresholds)
            reason = self._reason(verb, dims)
            # Hard per-dimension guards escalate the smooth verb (layer-0 behaviour):
            # a single critical signal must bind even when the blend is calm.
            if dims.pressure >= pol.pressure_ceiling:
                verb, reason = self._max(verb, Verb.DEFER, reason,
                                         "pressure at ceiling (controller overloaded)")
            if dims.resource >= pol.resource_ceiling:
                verb, reason = self._max(verb, Verb.SHAPE, reason,
                                         "a budget is near exhaustion")

        shape = self._shape(verb, dims)
        budget_left = {k: max(0.0, cap - req.resources.get(k, 0.0)) for k, cap in budget.items()}

        self.ledger.append(scope=self.scope.path(), verb=verb, ars=ars,
                           profile=pol.profile, dims=dims.as_dict(), reason=reason)
        return Decision(verb=verb, ars=ars, profile=pol.profile,
                        budget_left=budget_left, shape=shape, reason=reason)

    # ---- internals -------------------------------------------------------
    _SEVERITY = (Verb.ALLOW, Verb.SHAPE, Verb.DEFER, Verb.DENY)

    @classmethod
    def _max(cls, current: Verb, floor: Verb, reason: str, floor_reason: str):
        """Escalate to the more severe of two verbs; keep the reason of whichever wins."""
        if cls._SEVERITY.index(floor) > cls._SEVERITY.index(current):
            return floor, floor_reason
        return current, reason

    @staticmethod
    def _dominant(dims: Dimensions) -> str:
        d = dims.as_dict()
        return max(d, key=d.get)

    def _reason(self, verb: Verb, dims: Dimensions) -> str:
        if verb is Verb.ALLOW:
            return "within budget and policy"
        return f"{self._dominant(dims)} is the binding dimension"

    def _shape(self, verb: Verb, dims: Dimensions) -> dict | None:
        if verb is Verb.SHAPE:
            dom = self._dominant(dims)
            s: dict = {"rate": 0.5}
            if dom == "resource":
                s.update(model="smaller", quality="draft")
            elif dom == "pressure":
                s.update(concurrency=1)
            elif dom == "rate":
                s.update(rate=0.25)
            return s
        if verb is Verb.DEFER:
            return {"backoff_s": 30, "retry": True}
        return None

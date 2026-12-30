"""
Reconciliation with the iaiso SDK — one canonical escalation authority.

The stack has two scorers that look alike but measure different things:

- this package's **ARS** is a *stateless, per-request* risk blend (resource/risk/pressure/
  rate -> one score -> allow/shape/defer/deny). It judges a single request in isolation.
- the **iaiso SDK `PressureEngine`** is the *stateful, per-execution* pressure accumulator
  that layer0 already defers to. Its `PressureConfig` carries the canonical thresholds —
  **escalation_threshold = 0.85, release_threshold = 0.95** (fail-closed) — and emits
  `StepOutcome{OK, ESCALATED, LOCKED, RELEASED}` as pressure accumulates over a session.

So they are not duplicates to merge; they are two layers. This module reconciles them by
making the **SDK the single source of truth for escalation** and positioning the ARS as a
per-request risk frontend that *composes* into it: the final verb is the more severe of
(ARS verb, SDK outcome). The ARS can raise caution on a single risky request; it can never
talk the canonical pressure engine *down* out of an escalation or a fail-closed lock.

`iaiso` is an optional dependency; import is guarded so this package works without it.
Install with:  pip install "iaiso-governor[sdk]"   (-> iaiso>=0.4,<0.5)
"""
from __future__ import annotations

from .decision import Verb
from .governor import Governor, Request

try:
    from iaiso import PressureConfig, PressureEngine, StepInput, StepOutcome
    HAVE_IAISO = True
except Exception:  # pragma: no cover - only when the extra is absent
    HAVE_IAISO = False


# Severity order shared by both scorers (allow < shape < defer < deny).
_SEVERITY = {Verb.ALLOW: 0, Verb.SHAPE: 1, Verb.DEFER: 2, Verb.DENY: 3}


def canonical_thresholds(config=None):
    """The one source of truth for escalate/lock — the SDK's, not this package's own
    verb_for thresholds (which band a *different*, stateless quantity)."""
    if not HAVE_IAISO:
        raise RuntimeError("iaiso SDK not installed (pip install 'iaiso-governor[sdk]')")
    c = config or PressureConfig()
    return {"escalate": c.escalation_threshold, "lock": c.release_threshold}


def outcome_to_verb(outcome) -> Verb:
    """Map a canonical SDK StepOutcome onto an ARS verb. ESCALATED (>=0.85) is the
    shape/defer band; LOCKED (>=0.95) is the fail-closed deny; OK/RELEASED are allow."""
    return {
        StepOutcome.OK: Verb.ALLOW,
        StepOutcome.ESCALATED: Verb.SHAPE,
        StepOutcome.LOCKED: Verb.DENY,
        StepOutcome.RELEASED: Verb.ALLOW,
    }[outcome]


def request_to_stepinput(req: Request, verb: Verb | None = None) -> "StepInput":
    """Account an ARS request to the SDK engine in its own units. Resource/rate map to
    tokens/tool_calls; the ARS pressure dimension maps to nesting depth; the chosen verb
    rides along as the tag for the audit trail."""
    res = req.resources or {}
    return StepInput(
        tokens=int(res.get("tokens", 0)),
        tool_calls=int(res.get("tool_calls", res.get("calls", 0))),
        depth=max(0, int(round((req.pressure or 0.0) * 10))),
        model=(req.source or None),
        tag=(verb.value if verb is not None else None),
    )


class ComposedGovernor:
    """ARS risk frontend + the canonical SDK pressure engine, composed.

    `govern()` runs the stateless ARS on the request, accounts the request to the stateful
    SDK engine, and returns the more severe of the two verbs — so the SDK's escalate/lock
    thresholds are authoritative and the ARS only ever adds caution, never removes it.
    """

    def __init__(self, ars: Governor, execution_id: str, config=None, audit_sink=None):
        if not HAVE_IAISO:
            raise RuntimeError("iaiso SDK not installed (pip install 'iaiso-governor[sdk]')")
        self.ars = ars
        self.engine = PressureEngine(config or PressureConfig(), execution_id=execution_id,
                                     audit_sink=audit_sink)

    def govern(self, req: Request):
        d = self.ars.govern(req)                                  # stateless per-request blend
        outcome = self.engine.step(request_to_stepinput(req, d.verb))  # canonical stateful pressure
        sdk_verb = outcome_to_verb(outcome)
        final = max((d.verb, sdk_verb), key=lambda v: _SEVERITY[v])
        snap = self.engine.snapshot()
        return {
            "verb": final,
            "ars_verb": d.verb,
            "sdk_outcome": outcome,
            "sdk_verb": sdk_verb,
            "ars": d.ars,
            "pressure": getattr(snap, "pressure", None),
        }

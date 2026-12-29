"""
Throttle verbs and the Decision a governor returns.

Four verbs, not two, because most governance is "let it through, smaller/slower",
not allow/deny. See the Universal Governor spec, section 2.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Verb(str, Enum):
    ALLOW = "allow"   # pass unchanged
    SHAPE = "shape"   # let it through, smaller/slower (see Decision.shape)
    DEFER = "defer"   # queue / back off, retry when headroom returns
    DENY = "deny"     # refuse, with a reason

    def __str__(self) -> str:  # so json/str give "shape", not "Verb.SHAPE"
        return self.value


# allow < t1 <= shape < t2 <= defer < t3 <= deny
DEFAULT_THRESHOLDS = (0.50, 0.75, 0.90)


def verb_for(ars: float, thresholds: tuple[float, float, float] = DEFAULT_THRESHOLDS) -> Verb:
    """Map a score to a verb by policy thresholds. Prefers shape/defer over deny."""
    t1, t2, t3 = thresholds
    if ars < t1:
        return Verb.ALLOW
    if ars < t2:
        return Verb.SHAPE
    if ars < t3:
        return Verb.DEFER
    return Verb.DENY


@dataclass
class Decision:
    """
    What a controller gets back from govern(). `shape` tells the caller HOW to
    degrade, so throttling needs no out-of-band knowledge.
    """
    verb: Verb
    ars: float
    profile: str
    budget_left: dict[str, float] = field(default_factory=dict)
    shape: dict | None = None
    reason: str | None = None

    @property
    def allowed(self) -> bool:
        """True when the action may proceed in some form (allow or shape)."""
        return self.verb in (Verb.ALLOW, Verb.SHAPE)

    def to_dict(self) -> dict:
        out = {
            "verb": str(self.verb),
            "ars": round(self.ars, 4),
            "profile": self.profile,
            "budget_left": self.budget_left,
        }
        if self.shape is not None:
            out["shape"] = self.shape
        if self.reason is not None:
            out["reason"] = self.reason
        return out

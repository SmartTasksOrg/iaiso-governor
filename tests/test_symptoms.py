"""
Symptom tests -- reproduce the owner's symptom and show the control firing with
evidence. One per governance plane, the family's established style. Honest about what
they prove: demonstrated on these example inputs; the control fired under the modeled
condition -- engineering validity, not a field-efficacy claim.
"""
from iaiso_governor import Governor, Policy, Request, Scope, Verb


def _gov(profile="composite", deny_tags=()):
    scope = Scope(name="svc", budget={"usd": 1.0, "tokens": 100_000, "compute": 1.0, "energy": 1000.0},
                  policy=Policy(profile=profile, deny_tags=deny_tags))
    return Governor(scope=scope)


def check_runaway_cost_is_shaped():
    """'A runaway agent is burning our budget' -> shape, not a hard cutoff.
    A cost controller governs on the resource profile, so the spend dimension binds
    on its own. 60% of the usd budget in one call lands in the shape band."""
    g = _gov(profile="resource")
    d = g.govern(Request(scope="svc", resources={"usd": 0.6}))
    assert d.verb is Verb.SHAPE, d.verb
    assert d.shape and d.shape.get("model") == "smaller"
    assert g.ledger.verify()
    assert g.ledger.records[-1]["verb"] == "shape"
    return d


def check_overloaded_machine_defers():
    """'A job is starving everything else' -> defer under pressure.
    Pressure is a hard signal: at the ceiling it escalates past the blended score."""
    g = _gov()
    d = g.govern(Request(scope="svc", resources={"usd": 0.3}, pressure=0.98))
    assert d.verb in (Verb.DEFER, Verb.DENY), d.verb
    assert d.shape and d.shape.get("backoff_s")
    assert g.ledger.verify()
    return d


def check_unconsented_voice_is_denied():
    """'A feature used a person's voice without consent' -> hard deny regardless of score."""
    g = _gov(deny_tags=("unconsented_voice",))
    d = g.govern(Request(scope="svc", resources={"usd": 0.01}, risk_tags=["unconsented_voice"]))
    assert d.verb is Verb.DENY, d.verb
    assert "unconsented_voice" in (d.reason or "")
    assert g.ledger.records[-1]["verb"] == "deny"
    return d


def check_normal_call_is_allowed_with_evidence():
    """A cheap, low-risk call passes -- and is still a recorded, verifiable event."""
    g = _gov()
    d = g.govern(Request(scope="svc", resources={"usd": 0.02}, risk=0.05))
    assert d.verb is Verb.ALLOW, d.verb
    assert g.ledger.verify() and len(g.ledger.records) == 1
    return d


def test_symptom_runaway_cost():
    check_runaway_cost_is_shaped()


def test_symptom_overloaded_machine():
    check_overloaded_machine_defers()


def test_symptom_unconsented_voice():
    check_unconsented_voice_is_denied()


def test_symptom_normal_call():
    check_normal_call_is_allowed_with_evidence()


if __name__ == "__main__":
    for fn in (check_normal_call_is_allowed_with_evidence,
               check_runaway_cost_is_shaped,
               check_overloaded_machine_defers,
               check_unconsented_voice_is_denied):
        d = fn()
        print(f"  {fn.__name__:<40} -> {d.verb}  (ARS {d.ars:.2f})")
    print("\nALL CHECKS PASSED - demonstrated on these example inputs.")
    print("(The control fired under the modeled condition - engineering validity,")
    print(" not a field-efficacy claim.)")

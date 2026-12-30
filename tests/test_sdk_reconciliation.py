"""Reconciliation tests: the iaiso SDK PressureEngine is the canonical escalation
authority; the ARS composes into it and can only add severity, never remove it.

Requires the SDK:  pip install "iaiso-governor[sdk]"   (iaiso>=0.4,<0.5)
Run: python tests/test_sdk_reconciliation.py
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from iaiso_governor import Governor, Request, Scope, Policy, Verb
from iaiso_governor.sdk_bridge import (ComposedGovernor, canonical_thresholds,
                                       outcome_to_verb, HAVE_IAISO)
from iaiso import PressureConfig, StepOutcome

ok = 0
def check(cond, msg):
    global ok
    assert cond, "FAIL: " + msg
    ok += 1
    print("  ok  :", msg)


def test_sdk_is_present():
    check(HAVE_IAISO, "iaiso SDK is importable (reconciliation target present)")


def test_canonical_thresholds_come_from_sdk():
    t = canonical_thresholds()
    check(t["escalate"] == 0.85 and t["lock"] == 0.95,
          "escalate/lock thresholds are the SDK's 0.85 / 0.95 (single source of truth)")


def test_outcome_to_verb_mapping():
    check(outcome_to_verb(StepOutcome.OK) is Verb.ALLOW, "OK -> allow")
    check(outcome_to_verb(StepOutcome.ESCALATED) is Verb.SHAPE, "ESCALATED -> shape/defer")
    check(outcome_to_verb(StepOutcome.LOCKED) is Verb.DENY, "LOCKED -> deny (fail-closed)")
    check(outcome_to_verb(StepOutcome.RELEASED) is Verb.ALLOW, "RELEASED -> allow")


def _ars():
    return Governor(scope=Scope(name="svc",
                                budget={"usd": 1.0, "tokens": 100_000},
                                policy=Policy(profile="composite")))


def test_sdk_escalation_overrides_calm_ars():
    # Each request is individually cheap -> ARS says ALLOW every time. But accumulated
    # token pressure drives the canonical SDK engine to ESCALATED then LOCKED, and the
    # composed verb must follow the SDK up, never stay at the ARS's allow.
    cfg = PressureConfig()  # 0.85 / 0.95
    cg = ComposedGovernor(_ars(), execution_id="exec-1", config=cfg)
    verbs = []
    for _ in range(60):
        r = cg.govern(Request(scope="svc", source="gpt", resources={"tokens": 3000}))
        verbs.append(r["verb"])
        # the ARS view stays calm the whole time
        assert r["ars_verb"] is Verb.ALLOW
    check(Verb.SHAPE in verbs or Verb.DEFER in verbs,
          "accumulated SDK pressure escalates the composed verb even while ARS says allow")
    check(verbs[-1] in (Verb.SHAPE, Verb.DEFER, Verb.DENY),
          "the canonical engine, not the ARS, is the escalation authority")


def test_ars_can_add_caution_but_not_remove_it():
    # A single high-risk request: ARS raises the verb; the SDK (fresh, low pressure) says OK.
    # Composition takes the more severe -> the ARS caution survives.
    cg = ComposedGovernor(
        Governor(scope=Scope(name="svc", budget={"usd": 1.0},
                             policy=Policy(profile="resource"))),
        execution_id="exec-2")
    r = cg.govern(Request(scope="svc", source="gpt", resources={"usd": 0.6}))
    check(r["sdk_outcome"] is StepOutcome.OK, "fresh engine is calm (SDK OK)")
    check(_severity(r["verb"]) >= _severity(r["ars_verb"]),
          "composed verb is at least as severe as the ARS verb (caution is never removed)")


def _severity(v):
    return {Verb.ALLOW: 0, Verb.SHAPE: 1, Verb.DEFER: 2, Verb.DENY: 3}[v]


if __name__ == "__main__":
    for fn in (test_sdk_is_present, test_canonical_thresholds_come_from_sdk,
               test_outcome_to_verb_mapping, test_sdk_escalation_overrides_calm_ars,
               test_ars_can_add_caution_but_not_remove_it):
        print("==", fn.__name__)
        fn()
    print(f"\nPASS - {ok} checks. One canonical escalation authority (iaiso SDK); ARS composes in.")

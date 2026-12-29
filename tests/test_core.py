"""Core unit tests: scorer, profiles, decision thresholds, evidence chain, roll-up."""
from iaiso_governor import (DEFAULT_THRESHOLDS, Dimensions, Ledger, PROFILES,
                            Verb, rollup, resource_index, score, verb_for)


def test_resource_index_is_worst_constrained():
    r = {"compute": 0.5, "tokens": 90, "usd": 0.1, "energy": 10}
    b = {"compute": 1.0, "tokens": 100, "usd": 1.0, "energy": 1000}
    # tokens 90/100 = 0.9 is the worst ratio -> dominates
    assert abs(resource_index(r, b) - 0.9) < 1e-9


def test_resource_index_ignores_unbudgeted_and_clamps():
    assert resource_index({"usd": 5}, {"usd": 1}) == 1.0          # clamps to 1
    assert resource_index({"usd": 5}, {}) == 0.0                   # no budget -> 0


def test_energy_profile_uses_energy_only():
    r = {"usd": 10, "energy": 50}
    b = {"usd": 1, "energy": 100}
    # energy_only ignores the maxed usd and sees 50/100 = 0.5
    assert abs(resource_index(r, b, energy_only=True) - 0.5) < 1e-9


def test_profiles_are_one_formula():
    d = Dimensions(resource=0.8, risk=0.2, pressure=0.9, rate=0.4)
    composite = score(d, "composite")
    resource = score(d, "resource")
    rate = score(d, "rate")
    assert resource == 0.8                       # pure resource == the resource dim
    assert abs(rate - (0.6 * 0.4 + 0.4 * 0.9)) < 1e-9   # rate profile == weighted rate+pressure
    assert 0.0 <= composite <= 1.0
    assert set(PROFILES) == {"composite", "resource", "rate", "energy"}


def test_score_rejects_unknown_profile():
    try:
        score(Dimensions(), "nope")
        assert False
    except ValueError:
        pass


def test_verb_bands():
    t = DEFAULT_THRESHOLDS
    assert verb_for(0.1, t) is Verb.ALLOW
    assert verb_for(0.6, t) is Verb.SHAPE
    assert verb_for(0.8, t) is Verb.DEFER
    assert verb_for(0.95, t) is Verb.DENY


def test_evidence_chain_verifies_and_detects_tamper():
    led = Ledger()
    for i in range(5):
        led.append(scope="svc/x", verb="allow", ars=0.1 * i,
                   profile="composite", dims={"resource": 0.1 * i})
    assert led.verify()
    assert len(list(led.replay())) == 5
    # tamper with a middle record
    led.records[2]["ars"] = 0.999
    assert not led.verify()


def test_jsonl_round_trip():
    led = Ledger()
    led.append(scope="a", verb="shape", ars=0.6, profile="composite", dims={"resource": 0.6})
    back = Ledger.from_jsonl(led.to_jsonl())
    assert back.verify()
    assert back.records == led.records


def test_rollup_mean_plus_tail():
    # one hot child (0.9) among calm ones must pull the parent up via the tail term
    scores = [(0.1, 1.0), (0.1, 1.0), (0.9, 1.0)]
    r = rollup(scores, alpha=0.25)
    mean = (0.1 + 0.1 + 0.9) / 3
    assert r > mean                      # tail term lifts it above the plain mean
    assert r <= 0.9

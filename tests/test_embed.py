"""The embedding decorator honours the verb around a real call."""
import pytest

from iaiso_governor import Governor, Policy, Request, Scope
from iaiso_governor.embed import Throttled, governed


def _gov(**pol):
    return Governor(scope=Scope(name="svc", budget={"usd": 1.0},
                                policy=Policy(**pol) if pol else Policy()))


def test_allow_lets_the_call_run():
    g = _gov()
    calls = []

    @governed(g, request=lambda *a, **k: Request(scope="svc", resources={"usd": 0.01}))
    def work():
        calls.append(1)
        return "ok"

    assert work() == "ok"
    assert calls == [1]


def test_deny_blocks_the_call():
    g = _gov(deny_tags=("blocked",))
    ran = []

    @governed(g, request=Request(scope="svc", resources={"usd": 0.01}, risk_tags=["blocked"]))
    def work():
        ran.append(1)

    with pytest.raises(Throttled):
        work()
    assert ran == []            # the body never executed
    assert g.ledger.verify()


def test_shape_hook_fires_before_the_call():
    g = _gov(profile="resource")
    seen = {}

    @governed(g, request=Request(scope="svc", resources={"usd": 0.6}),
              on_shape=lambda s: seen.update(s))
    def work():
        return "done"

    assert work() == "done"
    assert seen.get("model") == "smaller"   # shaped first, then ran

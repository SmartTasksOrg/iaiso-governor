# iaiso-governor

The universal governor core: **one controller-level throttle, driven by one
resource-alignment score, with a hash-chained evidence trail.**

Every governed point in a system — a Python call site, a service-mesh sidecar, a
network device, a vehicle ECU — runs the same five-step loop:

```
measure  ->  score  ->  decide  ->  throttle  ->  record
```

- **measure** the request on four normalized dimensions: `resource`, `risk`,
  `pressure`, `rate`.
- **score** them into a single **ARS** (Alignment / Resource Score) in `[0, 1]`
  under a weight **profile** (`composite`, `resource`, `rate`, `energy`).
- **decide** one of four verbs from the score: **allow**, **shape**, **defer**,
  **deny** — plus hard per-dimension guards and policy hard-stops.
- **throttle** by returning a `shape` the caller honours (smaller model, lower
  rate, backoff).
- **record** the decision to a tamper-evident, hash-chained ledger that anyone can
  `verify()` and `replay()` offline.

This package is the **core primitive only**. Device adapters (network, automotive)
and capability packs build on the `Adapter` contract here and ship separately
(`sf-smartnetguard`, `sf-smartvehicleguard`).

## Install

```bash
pip install iaiso-governor          # from your index
pip install -e ".[dev]"             # from source, with pytest
```

## 30-second tour

```python
from iaiso_governor import Governor, Request, Scope, Policy

gov = Governor(scope=Scope(
    name="agent-pool",
    budget={"usd": 1.0, "tokens": 100_000},
    policy=Policy(profile="resource", deny_tags=("unconsented_voice",)),
))

d = gov.govern(Request(scope="agent-pool", resources={"usd": 0.6}))
print(d.verb, d.ars, d.shape)   # Verb.SHAPE 0.6 {'rate': 0.5, 'model': 'smaller', ...}

assert gov.ledger.verify()      # every decision is on the chain
```

Guard a call site with the decorator:

```python
from iaiso_governor.embed import governed, Throttled

@governed(gov, request=lambda prompt: Request(scope="agent-pool",
                                              resources={"usd": estimate(prompt)}),
          on_shape=lambda s: switch_to(s["model"]))
def answer(prompt): ...
```

## The score, exactly

`ARS = clamp01( Σ wᵢ·dᵢ / Σ wᵢ )` over the profile's weights, then two hard guards
may escalate the verb regardless of the blend:

- `pressure ≥ pressure_ceiling` → at least **defer** (the controller is overloaded);
- `resource ≥ resource_ceiling` → at least **shape** (a budget is nearly spent).

Scale-free roll-up across a fleet of scopes keeps a single hot child visible instead
of averaging it away:

```python
from iaiso_governor import rollup
rollup([(0.1, 1.0), (0.1, 1.0), (0.9, 1.0)], alpha=0.25)  # > the plain mean
```

## Evidence

The ledger is append-only and hash-chained from a fixed genesis. `verify()` re-walks
the chain; `replay()` yields each record and raises on the first tampered link;
`to_jsonl()` / `from_jsonl()` move it as plain text. No decision exists that is not on
the chain.

## Tests

```bash
pytest -q
python tests/test_symptoms.py     # the symptom demos, with the honesty banner
```

## Provenance / honesty

This core was composed in a single working session, not through the governed
sprint-battle pipeline. The symptom tests demonstrate each control firing **on the
example inputs shown** — engineering validity, not a field-efficacy claim. See
`PROOF_OF_WORK.md` in the delivery bundle.

## License

Apache-2.0.

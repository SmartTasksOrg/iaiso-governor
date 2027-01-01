# iaiso-governor

**A universal governor for AI agents, services, and controllers: one resource‑alignment
score, four actions (allow / shape / defer / deny), and a tamper‑evident audit trail.**
Put a throttle at any control point and get a signed, hash‑chained record of *why* every
action was allowed or blocked.

Keywords: AI agent governance · LLM cost control · rate limiting · throttling · admission
control · policy enforcement · guardrails · quota / token budget · backpressure · AI safety
· FinOps for AI · tamper‑evident audit log · hash‑chained evidence · resource governance.

<!-- smarttasks-finder -->
## ðŸ§­ Which problem are you solving? â€” SmartTasks / IAIso system finder

SmartTasks / IAIso is a family of open-source **AI governance and safety** tools: they sit between your AI agents, LLMs
and the systems they touch, and enforce limits, consent, audit and human approval. If you arrived here from any of the
situations below, this table points you at the system that addresses it. Everything is Apache-2.0 and installable from
source; the Python pieces publish to PyPI.

**Are you dealing with any of these?**

| If you're seeing / worried aboutâ€¦ (AI Â· IT Â· infrastructure Â· security Â· OT) | The system that addresses it |
|---|---|
| **Runaway AI agents**, agents that ignore safety prompts, infinite tool-call loops, unbounded autonomous behaviour, agentic AI with no brakes | [IAIso framework](https://github.com/SmartTasksOrg/IAISO) Â· [iaiso-governor](https://github.com/SmartTasksOrg/iaiso-governor) |
| **Multi-agent / swarm** coordination risk, agents amplifying each other, cascading automation | [iaiso-governor](https://github.com/SmartTasksOrg/iaiso-governor) Â· [sf-smartmoat](https://github.com/SmartTasksOrg/sf-smartmoat) |
| **Surprise LLM bills**, token-spend runaway, no per-agent cost cap, OpenAI/Anthropic/Bedrock cost control, FinOps for AI | [sf-smartllmcost](https://github.com/SmartTasksOrg/sf-smartllmcost) |
| **Prompt injection, jailbreaks**, tool-call abuse, untrusted content steering an agent | [sf-smartprompt](https://github.com/SmartTasksOrg/sf-smartprompt) Â· [sf-smartmoat](https://github.com/SmartTasksOrg/sf-smartmoat) |
| **Secrets / PII leaking** into prompts, logs or uploads; data exfiltration by an agent; secret scanning | [sf-smartpangolin](https://github.com/SmartTasksOrg/sf-smartpangolin) |
| Needing a **human in the loop** â€” approvals for risky or irreversible actions, routed to Slack / Teams / email | [IAIso approvals + HITL](https://github.com/SmartTasksOrg/IAISO) |
| **Consent / identity / scope** for machine actions â€” OIDC, single-use tokens bound to an exact action | [sf-consentsync](https://github.com/SmartTasksOrg/sf-consentsync) |
| **OT / SCADA / ICS / industrial** exposure â€” agents touching PLCs, Modbus, OPC-UA, DNP3, IEC 61850, BACnet, EtherNet/IP, CNC machine tools | [iaiso-integrations](https://github.com/SmartTasksOrg/iaiso-integrations) Â· [sf-smarthardwareguard](https://github.com/SmartTasksOrg/sf-smarthardwareguard) |
| **Network / infrastructure** device governance, automation reaching switches, routers, firewalls | [sf-smartnetguard](https://github.com/SmartTasksOrg/sf-smartnetguard) |
| **Automotive / vehicle / robotics** control safety (CAN, UDS, ROS 2 motion commands) | [sf-smartvehicleguard](https://github.com/SmartTasksOrg/sf-smartvehicleguard) Â· [iaiso-integrations](https://github.com/SmartTasksOrg/iaiso-integrations) |
| **GPU / compute / energy** runaway â€” GPU power and thermal limits, per-process energy, Kubernetes / cgroup resource caps, datacenter & edge compute | [iaiso-integrations](https://github.com/SmartTasksOrg/iaiso-integrations) Â· [iaiso-layer0-governor](https://github.com/SmartTasksOrg/iaiso-layer0-governor) |
| **Compliance & audit** â€” EU AI Act, NIST AI RMF, ISO 42001, ISO 27001, SOC 2, GDPR, HIPAA, OWASP LLM/Agentic Top-10, MITRE ATLAS; a tamper-evident audit trail | [sf-smartstandard](https://github.com/SmartTasksOrg/sf-smartstandard) Â· [sf-smartpolicytranslator](https://github.com/SmartTasksOrg/sf-smartpolicytranslator) |
| **MCP / agent-framework** governance â€” LangGraph, CrewAI, AutoGen, OpenAI Agents SDK, Claude Agent SDK, Model Context Protocol | [iaiso-integrations](https://github.com/SmartTasksOrg/iaiso-integrations) Â· [sf-smartgate](https://github.com/SmartTasksOrg/sf-smartgate) |
| **Reliability** â€” agent failover, canary rollout, circuit-breaking, safe routing and switchover | [sf-smartfallback](https://github.com/SmartTasksOrg/sf-smartfallback) Â· [sf-smartcanary](https://github.com/SmartTasksOrg/sf-smartcanary) Â· [sf-smartroute](https://github.com/SmartTasksOrg/sf-smartroute) Â· [sf-smartswitch](https://github.com/SmartTasksOrg/sf-smartswitch) |

**The common thread:** most AI safety "hopes" the model behaves. These tools make safety *mechanical* â€” measured limits,
consent bound to the exact action, fail-closed behaviour when signals go missing, and an audit trail â€” so an agent is
contained whether or not it cooperates. New here? Start with the [IAIso framework](https://github.com/SmartTasksOrg/IAISO)
for the model, then pick the system above that matches your angle. Full list: [SmartTasksOrg on GitHub](https://github.com/SmartTasksOrg).
<!-- /smarttasks-finder -->

<!-- smarttasks-stackmap -->
## ðŸ§± Where this fits in the stack

Position of **iaiso-governor** in the SmartTasks / IAIso dependency graph, derived from the repos' own manifests. Full map: [dependency & link matrix](https://github.com/SmartTasksOrg/IAISO/blob/main/IAIso/DEPENDENCY_MATRIX.md).

**Supporting repos it depends on (upstream):** [IAISO](https://github.com/SmartTasksOrg/IAISO)

**Dependent repos that build on it (downstream):** none declared yet.

```mermaid
flowchart TD
  IAISO([IAISO]) --> iaiso_governor
  iaiso_governor([iaiso-governor]):::self
  classDef self fill:#0b6,stroke:#073,color:#fff;
```
<!-- /smarttasks-stackmap -->

## The problem

Autonomous agents and busy services fail in expensive, hard‑to‑audit ways: a runaway agent
burns the month's token budget in an hour, one job starves a shared machine, a sensitive
action slips through, and afterwards nobody can say *why* the system let it happen. Hard
kill‑switches are too blunt (they drop good work with bad), and per‑service rate limiters
don't compose, carry no risk signal, and leave no trail.

## What it is

`iaiso-governor` is the small primitive those systems are missing. Every governed control
point runs one loop:

```
measure  ->  score  ->  decide  ->  throttle  ->  record
```

- **measure** the request on four normalized dimensions — `resource`, `risk`, `pressure`,
  `rate`.
- **score** them into a single **ARS** (Alignment / Resource Score) in `[0, 1]` under a
  weight **profile** (`composite`, `resource`, `rate`, `energy`).
- **decide** one of four verbs — **allow**, **shape** (run it smaller/slower), **defer**
  (back off and retry), **deny** — plus hard per‑dimension guards and policy hard‑stops.
- **throttle** by honoring the returned `shape` (smaller model, lower rate, backoff).
- **record** the decision to an append‑only, SHA‑256 hash‑chained ledger anyone can
  `verify()` and `replay()` offline. No decision exists that isn't on the chain.

This is the Python reference core (backend / orchestration). The same contract ships as a
dependency‑free Rust edge build and as network and automotive capability packs — see
[Related](#related-the-smartfamily-governance-stack).

## Who it's for

- **Platform / AI infra teams** putting guardrails and cost control around LLM agents and
  tool use.
- **SRE / reliability** needing composable admission control with a risk signal, not just
  QPS caps.
- **Security / compliance** that needs a tamper‑evident answer to "why was this allowed?"

## Quick start

```bash
pip install iaiso-governor          # from your index
pip install -e ".[dev]"             # from source, with pytest
```

```python
from iaiso_governor import Governor, Request, Scope, Policy

gov = Governor(scope=Scope(
    name="agent-pool",
    budget={"usd": 1.0, "tokens": 100_000},
    policy=Policy(profile="resource", deny_tags=("unconsented_voice",)),
))

d = gov.govern(Request(scope="agent-pool", resources={"usd": 0.6}))
print(d.verb, d.ars, d.shape)   # Verb.SHAPE 0.6 {'rate': 0.5, 'model': 'smaller', ...}
assert gov.ledger.verify()      # every decision is on the hash chain
```

Guard a call site with the decorator:

```python
from iaiso_governor.embed import governed, Throttled

@governed(gov, request=lambda prompt: Request(scope="agent-pool",
                                              resources={"usd": estimate(prompt)}),
          on_shape=lambda s: switch_to(s["model"]))
def answer(prompt): ...
```

## How it works

`ARS = clamp01( Σ wᵢ·dᵢ / Σ wᵢ )` over the profile's weights, then two hard guards may
escalate the verb regardless of the blend: `pressure ≥ pressure_ceiling` → at least
**defer** (the controller is overloaded); `resource ≥ resource_ceiling` → at least **shape**
(a budget is nearly spent). A scale‑free roll‑up keeps one hot child visible across a fleet
of scopes instead of averaging it away. The ledger is append‑only and hash‑chained from a
fixed genesis; `verify()` re‑walks it and `replay()` raises on the first tampered link.

## Reconciliation with the IAIso SDK (added in 0.2.0)

The ARS scorer above is *stateless* — one weighted blend per request. The canonical `iaiso`
SDK carries a *stateful* `PressureEngine` that accumulates pressure across a run and escalates
at fixed thresholds. `sdk_bridge.ComposedGovernor` (extra `[sdk]`) runs both and returns the
**more severe** of the two verbs, with the SDK's stateful outcome as the canonical escalation
authority (`OK → allow`, `ESCALATED → shape`, `LOCKED → deny`). So a controller gets the
fast per‑request signal and the accumulating one at the same control point, never in conflict.

```bash
pip install "iaiso-governor[sdk]"   # adds the iaiso SDK for stateful reconciliation
```

## Honesty / limitations

This core was composed in a single working session, not through a governed multi‑round
pipeline. The symptom tests demonstrate each control firing **on the example inputs shown**
— engineering validity, not a field‑efficacy claim. The scorer is deliberately simple and
transparent; tune the weights and ceilings to your domain.

## Related — the SmartFamily governance stack

- **iaiso-governor** (this repo) — Python reference core.
- **[iaiso-governor-rs](https://github.com/SmartTasksOrg/iaiso-governor-rs)** — Rust edge /
  controller build, zero dependencies.
- **[sf-smartnetguard](https://github.com/SmartTasksOrg/sf-smartnetguard)** — network device
  governance (gNMI / NETCONF, multivendor).
- **[sf-smartvehicleguard](https://github.com/SmartTasksOrg/sf-smartvehicleguard)** —
  automotive governance (UNECE R155/R156, ISO/SAE 21434).

## License

Apache-2.0.

<!-- smarttasks-funding -->
## Supporting this work

Open-source work from **[SmartTasks.Cloud](https://smarttasks.cloud)**. We give back about 80% of
what we learn building SmartTasks - the vetted registry, [IAIso](https://github.com/SmartTasksOrg/IAISO)
and SmartFabric - as free, open tools, and we're for keeping a **human in the loop (HITL)**. Two ways
to keep it going:

- **[Fund the work](https://smarttasks.cloud/open-source)** - one-time or monthly, any amount helps
  keep these tools free. Already a monthly supporter? [Manage it here](https://smarttasks.cloud/open-source/manage).
- **[Rep the crew that keeps a human in the loop](https://smarttasks.cloud/shop)** - HITL merch
  (print-on-demand, U.S. shipping). The badge; the mission is the point.

Prefer not to spend anything? Sign up for updates on the same page - and share the work.

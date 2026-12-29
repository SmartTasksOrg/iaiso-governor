"""
Append-only, hash-chained evidence. Every governed decision is a first-class,
verifiable event -- a Monitor diff, an Attest claim, an Inline deny are all the
same shape. The chain can be re-checked offline (verify) and re-walked (replay),
so the evidence is falsifiable by anyone, not trusted on assertion.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

GENESIS = "sha256:" + "0" * 64


def _sha(payload: str) -> str:
    return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Ledger:
    """
    A hash chain of evidence records. Each record carries `prev` (the previous
    record's self-hash) and `self` (the hash of its own body). Appending is O(1);
    verifying walks the whole chain.
    """

    def __init__(self) -> None:
        self.records: list[dict] = []
        self._prev: str = GENESIS

    def append(self, *, scope: str, verb: str, ars: float, profile: str,
               dims: dict[str, float], ts: str | None = None, **extra) -> dict:
        body = {
            "seq": len(self.records),
            "prev": self._prev,
            "scope": scope,
            "verb": str(verb),
            "ars": round(float(ars), 4),
            "profile": profile,
            "dims": {k: round(float(v), 4) for k, v in dims.items()},
            "ts": ts or _now(),
        }
        for k, v in extra.items():
            body[k] = v
        body["self"] = _sha(json.dumps(body, sort_keys=True))
        self.records.append(body)
        self._prev = body["self"]
        return body

    def verify(self) -> bool:
        """Re-check every link and every self-hash. True iff the chain is intact."""
        prev = GENESIS
        for r in self.records:
            if r.get("prev") != prev:
                return False
            body = {k: v for k, v in r.items() if k != "self"}
            if _sha(json.dumps(body, sort_keys=True)) != r.get("self"):
                return False
            prev = r["self"]
        return True

    def replay(self):
        """Yield each record in order after re-verifying its self-hash. Raises on tamper."""
        prev = GENESIS
        for r in self.records:
            body = {k: v for k, v in r.items() if k != "self"}
            if r.get("prev") != prev or _sha(json.dumps(body, sort_keys=True)) != r.get("self"):
                raise ValueError(f"evidence chain broken at seq {r.get('seq')}")
            prev = r["self"]
            yield r

    def to_jsonl(self) -> str:
        return "\n".join(json.dumps(r, sort_keys=True) for r in self.records)

    @classmethod
    def from_jsonl(cls, text: str) -> "Ledger":
        led = cls()
        led.records = [json.loads(line) for line in text.splitlines() if line.strip()]
        led._prev = led.records[-1]["self"] if led.records else GENESIS
        return led

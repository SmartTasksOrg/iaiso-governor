"""
Embedding helpers -- the cheapest way to put the governor at a controller point.

A decorator for in-process calls and a context manager, both over the same
Governor.govern() contract. Richer embeddings (sidecar, gateway, OS hook, firmware)
speak the same request/decision shapes over a transport; see protocol notes in the spec.
"""
from __future__ import annotations

import functools
from typing import Callable

from .decision import Verb
from .governor import Governor, Request


class Throttled(Exception):
    """Raised when a governed call is denied (or deferred, if configured to raise)."""

    def __init__(self, decision):
        self.decision = decision
        super().__init__(decision.reason or str(decision.verb))


def governed(governor: Governor, *, request: Callable[..., Request] | Request,
             on_shape: Callable[[dict], None] | None = None,
             raise_on_defer: bool = False):
    """
    Decorator: run the governor before the wrapped call.

    - allow -> call proceeds.
    - shape -> call proceeds; on_shape(decision.shape) is invoked first if given.
    - defer -> raise Throttled (if raise_on_defer) else proceed after on_shape.
    - deny  -> raise Throttled, the call never runs.
    """
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            req = request(*args, **kwargs) if callable(request) else request
            d = governor.govern(req)
            if d.verb is Verb.DENY:
                raise Throttled(d)
            if d.verb is Verb.DEFER and raise_on_defer:
                raise Throttled(d)
            if d.shape and on_shape:
                on_shape(d.shape)
            return fn(*args, **kwargs)
        wrapper.governor = governor
        return wrapper
    return decorator

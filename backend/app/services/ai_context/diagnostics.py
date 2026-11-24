"""Request-local, content-free context diagnostics shared across fallback paths."""

from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
import json


_diagnostics: ContextVar[list[dict] | None] = ContextVar("ai_context_diagnostics", default=None)


def current_diagnostics() -> list[dict]:
    return list(_diagnostics.get() or [])


def record_diagnostics(item: dict) -> None:
    records = _diagnostics.get()
    item["callSequence"] = len(records) + 1 if records is not None else 1
    if records is not None:
        records.append(item)
    # Match the backend's stdout logging path: an unconfigured INFO logger
    # would silently lose diagnostics for requests without durable sessions.
    print(json.dumps({"event": "ai_context_assembly", **item}, separators=(",", ":")))


@contextmanager
def diagnostic_scope():
    """Nested services share one sequence; concurrent requests never share lists."""
    if _diagnostics.get() is not None:
        yield
        return
    token = _diagnostics.set([])
    try:
        yield
    finally:
        _diagnostics.reset(token)


def capture_context_diagnostics(function):
    @wraps(function)
    def wrapped(*args, **kwargs):
        with diagnostic_scope():
            return function(*args, **kwargs)
    return wrapped

"""Application prompt limits, independent of provider context-window claims."""

from dataclasses import dataclass
from typing import Protocol

from ...core.config import get_settings


class SizeCounter(Protocol):
    def count(self, text: str) -> int: ...


class Utf8Counter:
    def count(self, text: str) -> int:
        return len(text.encode("utf-8"))


@dataclass(frozen=True)
class ContextBudgetPolicy:
    max_bytes: int
    history_bytes: int = 8192
    session_bytes: int = 8192
    memory_bytes: int = 16384
    audit_bytes: int = 8192
    version: str = "context-v1"

    def __post_init__(self):
        if self.max_bytes <= 0 or min(self.history_bytes, self.session_bytes, self.memory_bytes, self.audit_bytes) < 0:
            raise ValueError("Context budgets require a positive total and non-negative section limits.")

    @classmethod
    def for_stage(cls, stage: str) -> "ContextBudgetPolicy":
        settings = get_settings()
        limits = {
            "agent": settings.ai_context_agent_max_bytes,
            "writer": settings.ai_context_writer_max_bytes,
            "verifier": settings.ai_context_verifier_max_bytes,
            "fallback": settings.ai_context_fallback_max_bytes,
        }
        return cls(max_bytes=limits[stage])


class ContextBudgetExceeded(RuntimeError):
    """Mandatory input cannot fit; callers must not send a partial request."""

    code = "context_budget_exceeded"

    def __init__(self, stage: str, required_bytes: int, max_bytes: int):
        self.stage = stage
        self.required_bytes = required_bytes
        self.max_bytes = max_bytes
        super().__init__(f"{self.code}: {stage} requires {required_bytes} bytes; limit is {max_bytes}.")

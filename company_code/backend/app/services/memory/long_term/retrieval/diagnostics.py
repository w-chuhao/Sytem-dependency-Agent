"""Sanitized console diagnostics for live long-term-memory recall."""

import json
import logging
from time import perf_counter
from typing import Any


LOGGER = logging.getLogger("uvicorn.error")


class RecallDiagnostics:
    """Emit bounded structured recall events without memory or query content."""

    def __init__(self, enabled: bool, logger: logging.Logger | None = None):
        self.enabled = enabled
        self.logger = logger or LOGGER
        self.started_at = perf_counter()

    def emit(self, event: str, **fields: Any) -> None:
        """Write one JSON event when recall diagnostics are enabled."""
        if not self.enabled:
            return
        safe_fields = {key: self._safe_value(value) for key, value in fields.items()}
        self.logger.info("memory_recall %s", json.dumps({"event": event, **safe_fields}, sort_keys=True))

    def complete(self, returned_count: int, fallback_used: bool) -> None:
        """Emit the terminal event with bounded timing data."""
        self.emit(
            "completed",
            returned_count=returned_count,
            fallback_used=fallback_used,
            elapsed_ms=round((perf_counter() - self.started_at) * 1000, 2),
        )

    def fail(self, error: Exception) -> None:
        """Emit a terminal failure event without exception content."""
        self.emit(
            "failed",
            error_type=type(error).__name__,
            elapsed_ms=round((perf_counter() - self.started_at) * 1000, 2),
        )

    def _safe_value(self, value: Any) -> Any:
        if value is None or isinstance(value, (bool, int, float)):
            return value
        if isinstance(value, str):
            return value[:120]
        if isinstance(value, (list, tuple, set)):
            return [self._safe_value(item) for item in list(value)[:20]]
        if isinstance(value, dict):
            return {str(key)[:60]: self._safe_value(item) for key, item in list(value.items())[:20]}
        return str(value)[:120]

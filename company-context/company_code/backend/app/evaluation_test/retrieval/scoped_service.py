"""Scope enforcement for benchmark calls through production retrieval code."""

from typing import Any


class ScopedLongTermMemoryService:
    """Force all recall calls through one evaluation-only scope."""

    def __init__(self, service: Any, scope_id: str):
        normalized_scope = str(scope_id or "").strip()
        if not normalized_scope.startswith("retrieval-eval-"):
            raise ValueError("Evaluation scope IDs must start with 'retrieval-eval-'.")
        self.service = service
        self.scope_id = normalized_scope

    def recall_memories(
        self,
        user_id: str,
        query: str,
        memory_type: str = "",
        system_ids: list[str] | None = None,
        limit: int = 5,
        **_kwargs: Any,
    ) -> list[dict[str, Any]]:
        """Recall with the facade-owned scope, ignoring caller scope overrides."""
        return self.service.recall_memories(
            user_id,
            query,
            memory_type=memory_type,
            system_ids=system_ids or [],
            limit=limit,
            scope_id=self.scope_id,
        )

    def __getattr__(self, name: str) -> Any:
        return getattr(self.service, name)

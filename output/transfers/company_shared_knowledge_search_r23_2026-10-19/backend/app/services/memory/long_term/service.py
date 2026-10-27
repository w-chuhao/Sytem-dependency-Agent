"""Stable facade for governed long-term-memory persistence and recall."""

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from ....core.config import get_settings
from ....repositories.ingestion_pipeline_repository import IngestionPipelineRepository
from ....repositories.long_term_memory_repository import LongTermMemoryRepository
from ...ai_model import AIEmbeddingClient
from .constants import (
    DEFAULT_MEMORY_SCOPE_ID,
    LONG_TERM_MEMORY_TYPES,
    MAX_EMBEDDING_TEXT_LENGTH,
    MIN_LONG_TERM_MEMORY_CONFIDENCE,
)
from .metadata import map_memory_row, metadata_to_repository, optional_datetime, proposal_from_row
from .online_evaluation import LongTermMemoryRecallEvaluationGate, LongTermMemoryRecallVerifier
from .retrieval import LongTermMemoryRecallService
from .search_projection import project_memory
from .write_guard import LongTermMemoryWriteGuard


class LongTermMemoryService:
    """Coordinate long-term-memory persistence, review, and recall."""

    def __init__(
        self,
        repository: LongTermMemoryRepository | None = None,
        embedding_client: AIEmbeddingClient | None = None,
        pipeline_repository: IngestionPipelineRepository | None = None,
        recall_verifier: LongTermMemoryRecallVerifier | None = None,
    ):
        self.repository = repository or LongTermMemoryRepository()
        self.embedding_client = embedding_client or AIEmbeddingClient()
        self.pipeline_repository = pipeline_repository or IngestionPipelineRepository()
        self.settings = get_settings()
        self.recall_evaluation_gate = LongTermMemoryRecallEvaluationGate(
            verifier=recall_verifier or LongTermMemoryRecallVerifier(),
            settings=self.settings,
            verifier_top_k=5,
        )
        self.recall_service = LongTermMemoryRecallService(
            self.repository,
            self.pipeline_repository,
            self.embedding_client,
            self.recall_evaluation_gate,
            self.settings,
        )
        self.write_guard = LongTermMemoryWriteGuard()

    def save_memory(
        self,
        user_id: str,
        proposal: dict[str, Any],
        source_session_id: str | None = None,
        scope_id: str = DEFAULT_MEMORY_SCOPE_ID,
    ) -> dict[str, Any]:
        """Persist one normalized memory proposal."""
        normalized_user_id = self._required_user_id(user_id)
        normalized_scope_id = self._normalize_scope_id(scope_id)
        embedding_text = str(proposal.get("embeddingText") or "").strip()
        embedding = proposal.get("_embedding") if isinstance(proposal.get("_embedding"), list) else None
        if embedding is None:
            embedding = self.embedding_client.embed_text(embedding_text, "long-term memory embedding")
        row = self.repository.insert_memory(
            {
                "id": uuid4(),
                "user_id": normalized_user_id,
                "scope_id": normalized_scope_id,
                "memory_type": proposal["memoryType"],
                "title": proposal["title"],
                "summary": proposal["summary"],
                "details": proposal.get("details") or {},
                "system_ids": proposal.get("systemIds") or [],
                **metadata_to_repository(proposal),
                "source_session_id": self._optional_uuid(source_session_id),
                "source_event_ids": [],
                "evidence_references": proposal.get("evidenceReferences") or [],
                "confidence": proposal.get("confidence") or MIN_LONG_TERM_MEMORY_CONFIDENCE,
                "embedding_text": embedding_text,
                "embedding_provider": "ai",
                "embedding_model": self.settings.ai_embedding_model,
                "embedding": embedding,
                "status": proposal.get("status") or "active",
                "expires_at": self._optional_datetime(proposal.get("expiresAt")),
            }
        )
        if row["status"] == "active":
            project_memory(self.repository, row["id"], row["status"])
        return self._map_memory(row)

    def update_status(self, memory_id: str | UUID, status: str) -> dict[str, Any] | None:
        row = self.repository.update_status(UUID(str(memory_id)), status)
        if row:
            project_memory(self.repository, row["id"], row["status"])
        return self._map_memory(row) if row else None

    def list_pending_review_memories(
        self,
        user_id: str,
        memory_type: str = "",
        limit: int = 30,
        scope_id: str = DEFAULT_MEMORY_SCOPE_ID,
    ) -> list[dict[str, Any]]:
        self._required_user_id(user_id)
        normalized_scope_id = self._normalize_scope_id(scope_id)
        normalized_type = str(memory_type or "").strip()
        if normalized_type and normalized_type not in LONG_TERM_MEMORY_TYPES:
            raise ValueError("Unsupported long-term memory type.")
        rows = self.repository.list_memories_by_status(
            normalized_scope_id,
            "pending_review",
            normalized_type,
            max(1, min(100, int(limit or 30))),
        )
        return [self._map_memory(row) for row in rows]

    def get_memory_for_review(
        self,
        user_id: str,
        memory_id: str | UUID,
        scope_id: str = DEFAULT_MEMORY_SCOPE_ID,
    ) -> dict[str, Any] | None:
        self._required_user_id(user_id)
        row = self.repository.get_memory(UUID(str(memory_id)), self._normalize_scope_id(scope_id))
        return self._map_memory(row) if row else None

    def approve_pending_memory(
        self,
        user_id: str,
        memory_id: str | UUID,
        scope_id: str = DEFAULT_MEMORY_SCOPE_ID,
    ) -> dict[str, Any]:
        self._required_user_id(user_id)
        normalized_scope_id = self._normalize_scope_id(scope_id)
        row = self.repository.get_memory(UUID(str(memory_id)), normalized_scope_id)
        if not row:
            raise ValueError("Long-term memory was not found.")
        if row.get("status") != "pending_review":
            raise ValueError("Only pending_review memories can be approved.")
        decision = self.write_guard.validate(self._proposal_from_row(row), {})
        if not decision.allowed:
            raise ValueError(f"Long-term memory cannot be approved: {decision.reason}")
        updated = self.repository.update_review_status(UUID(str(memory_id)), normalized_scope_id, "active")
        if not updated:
            raise ValueError("Long-term memory review status changed before approval.")
        project_memory(self.repository, updated["id"], updated["status"])
        return self._map_memory(updated)

    def reject_pending_memory(
        self,
        user_id: str,
        memory_id: str | UUID,
        scope_id: str = DEFAULT_MEMORY_SCOPE_ID,
    ) -> dict[str, Any]:
        self._required_user_id(user_id)
        normalized_scope_id = self._normalize_scope_id(scope_id)
        row = self.repository.get_memory(UUID(str(memory_id)), normalized_scope_id)
        if not row:
            raise ValueError("Long-term memory was not found.")
        if row.get("status") != "pending_review":
            raise ValueError("Only pending_review memories can be rejected.")
        updated = self.repository.update_review_status(UUID(str(memory_id)), normalized_scope_id, "rejected")
        if not updated:
            raise ValueError("Long-term memory review status changed before rejection.")
        project_memory(self.repository, updated["id"], updated["status"])
        return self._map_memory(updated)

    def save_many(
        self,
        user_id: str,
        proposals: list[dict[str, Any]],
        source_session_id: str | None = None,
        scope_id: str = DEFAULT_MEMORY_SCOPE_ID,
    ) -> list[dict[str, Any]]:
        saved = []
        for proposal in proposals:
            try:
                saved.append(self.save_memory(user_id, proposal, source_session_id, scope_id))
            except Exception as error:
                print("[MemoryTool] saveLongTermMemory failed:", str(error))
        return saved

    def recall_memories(
        self,
        user_id: str,
        query: str,
        memory_type: str = "",
        system_ids: list[str] | None = None,
        limit: int = 5,
        scope_id: str = DEFAULT_MEMORY_SCOPE_ID,
        symptom_labels: list[str] | None = None,
        cause_labels: list[str] | None = None,
        resolution_labels: list[str] | None = None,
        incident_class: str = "",
        dependency_path_system_ids: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Recall memories through structured retrieval and online evaluation."""
        self._required_user_id(user_id)
        return self.recall_service.recall(
            query,
            memory_type,
            system_ids,
            limit,
            self._normalize_scope_id(scope_id),
            symptom_labels,
            cause_labels,
            resolution_labels,
            incident_class,
            dependency_path_system_ids,
        )

    def _map_memory(self, row: dict[str, Any]) -> dict[str, Any]:
        return map_memory_row(row)

    def _proposal_from_row(self, row: dict[str, Any]) -> dict[str, Any]:
        return proposal_from_row(row)

    def _required_user_id(self, user_id: str) -> str:
        normalized = str(user_id or "").strip()
        if not normalized:
            raise ValueError("userId is required for long-term memory.")
        return normalized

    def _normalize_scope_id(self, scope_id: str) -> str:
        normalized = str(scope_id or "").strip()
        return normalized or DEFAULT_MEMORY_SCOPE_ID

    def _optional_uuid(self, value: str | None) -> UUID | None:
        if not value:
            return None
        try:
            return UUID(str(value))
        except ValueError:
            return None

    def _optional_datetime(self, value: Any) -> datetime | None:
        return optional_datetime(value)


__all__ = [
    "DEFAULT_MEMORY_SCOPE_ID",
    "LONG_TERM_MEMORY_TYPES",
    "MAX_EMBEDDING_TEXT_LENGTH",
    "MIN_LONG_TERM_MEMORY_CONFIDENCE",
    "LongTermMemoryService",
    "LongTermMemoryWriteGuard",
]

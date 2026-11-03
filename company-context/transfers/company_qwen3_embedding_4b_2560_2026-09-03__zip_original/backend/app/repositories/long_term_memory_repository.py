"""Repository logic for long term memory repository."""

from typing import Any, Callable
from uuid import UUID

from ..core.config import get_settings
from ..core.postgres import postgres_connection


# Owns SQL for governed cross-session long-term memories.
class LongTermMemoryRepository:
    """Encapsulates long term memory repository behavior."""
    def __init__(self, connection_factory: Callable[[], Any] = postgres_connection):
        """Internal helper for initialize the instance."""
        self.connection_factory = connection_factory
        self.settings = get_settings()

    def insert_memory(self, memory: dict[str, Any]) -> dict[str, Any]:
        """Perform insert memory."""
        with self.connection_factory() as connection:
            row = connection.execute(
                """
                INSERT INTO long_term_memories (
                    id,
                    user_id,
                    scope_id,
                    memory_type,
                    title,
                    summary,
                    details,
                    system_ids,
                    symptom_labels,
                    cause_labels,
                    resolution_labels,
                    incident_class,
                    dependency_path_system_ids,
                    source_timestamp,
                    source_session_id,
                    source_event_ids,
                    evidence_references,
                    confidence,
                    embedding_text,
                    embedding_provider,
                    embedding_model,
                    embedding,
                    embedding_updated_at,
                    status,
                    expires_at
                )
                VALUES (
                    %(id)s,
                    %(user_id)s,
                    %(scope_id)s,
                    %(memory_type)s,
                    %(title)s,
                    %(summary)s,
                    %(details)s,
                    %(system_ids)s,
                    %(symptom_labels)s,
                    %(cause_labels)s,
                    %(resolution_labels)s,
                    %(incident_class)s,
                    %(dependency_path_system_ids)s,
                    %(source_timestamp)s,
                    %(source_session_id)s,
                    %(source_event_ids)s,
                    %(evidence_references)s,
                    %(confidence)s,
                    %(embedding_text)s,
                    %(embedding_provider)s,
                    %(embedding_model)s,
                    %(embedding)s::halfvec,
                    CASE WHEN %(embedding)s IS NULL THEN NULL ELSE now() END,
                    %(status)s,
                    %(expires_at)s
                )
                RETURNING *
                """,
                {
                    **memory,
                    "symptom_labels": memory.get("symptom_labels"),
                    "cause_labels": memory.get("cause_labels"),
                    "resolution_labels": memory.get("resolution_labels"),
                    "incident_class": memory.get("incident_class"),
                    "dependency_path_system_ids": memory.get("dependency_path_system_ids"),
                    "source_timestamp": memory.get("source_timestamp"),
                    "details": self._json(memory.get("details") or {}),
                    "evidence_references": self._json(memory.get("evidence_references") or []),
                    "embedding": self._vector(memory.get("embedding")),
                },
            ).fetchone()
        return dict(row)

    def update_status(self, memory_id: UUID, status: str) -> dict[str, Any] | None:
        """Update status."""
        with self.connection_factory() as connection:
            row = connection.execute(
                """
                UPDATE long_term_memories
                SET status = %s,
                    updated_at = now()
                WHERE id = %s
                RETURNING *
                """,
                (status, memory_id),
            ).fetchone()
        return dict(row) if row else None

    def get_memory(self, memory_id: UUID, scope_id: str) -> dict[str, Any] | None:
        """Return memory."""
        with self.connection_factory() as connection:
            row = connection.execute(
                """
                SELECT *
                FROM long_term_memories
                WHERE id = %s
                  AND scope_id = %s
                  AND status <> 'deleted'
                """,
                (memory_id, scope_id),
            ).fetchone()
        return dict(row) if row else None

    def list_memories_by_status(
        self,
        scope_id: str,
        status: str,
        memory_type: str = "",
        limit: int = 30,
    ) -> list[dict[str, Any]]:
        """Return memories by status."""
        filters = [
            "scope_id = %(scope_id)s",
            "status = %(status)s",
            "(expires_at IS NULL OR expires_at > now())",
        ]
        params: dict[str, Any] = {
            "scope_id": scope_id,
            "status": status,
            "limit": max(1, min(100, limit)),
        }
        if memory_type:
            filters.append("memory_type = %(memory_type)s")
            params["memory_type"] = memory_type

        with self.connection_factory() as connection:
            rows = connection.execute(
                f"""
                SELECT *
                FROM long_term_memories
                WHERE {' AND '.join(filters)}
                ORDER BY updated_at DESC
                LIMIT %(limit)s
                """,
                params,
            ).fetchall()
        return [dict(row) for row in rows]

    def update_review_status(
        self,
        memory_id: UUID,
        scope_id: str,
        status: str,
    ) -> dict[str, Any] | None:
        """Update review status."""
        with self.connection_factory() as connection:
            row = connection.execute(
                """
                UPDATE long_term_memories
                SET status = %s,
                    updated_at = now()
                WHERE id = %s
                  AND scope_id = %s
                  AND status = 'pending_review'
                RETURNING *
                """,
                (status, memory_id, scope_id),
            ).fetchone()
        return dict(row) if row else None

    def list_memories(
        self,
        scope_id: str,
        memory_type: str = "",
        system_ids: list[str] | None = None,
        limit: int = 10,
        symptom_labels: list[str] | None = None,
        cause_labels: list[str] | None = None,
        resolution_labels: list[str] | None = None,
        incident_class: str = "",
        dependency_path_system_ids: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Return memories."""
        filters = [
            "scope_id = %(scope_id)s",
            "status = 'active'",
            "(expires_at IS NULL OR expires_at > now())",
        ]
        params: dict[str, Any] = {"scope_id": scope_id, "limit": max(1, limit)}
        if memory_type:
            filters.append("memory_type = %(memory_type)s")
            params["memory_type"] = memory_type
        if system_ids:
            filters.append("system_ids && %(system_ids)s")
            params["system_ids"] = system_ids
        self._append_metadata_filters(
            filters,
            params,
            symptom_labels,
            cause_labels,
            resolution_labels,
            incident_class,
            dependency_path_system_ids,
        )

        with self.connection_factory() as connection:
            rows = connection.execute(
                f"""
                SELECT *
                FROM long_term_memories
                WHERE {' AND '.join(filters)}
                ORDER BY updated_at DESC
                LIMIT %(limit)s
                """,
                params,
            ).fetchall()
        return [dict(row) for row in rows]

    def search_memories(
        self,
        scope_id: str,
        query_embedding: list[float],
        memory_type: str = "",
        system_ids: list[str] | None = None,
        limit: int = 5,
        symptom_labels: list[str] | None = None,
        cause_labels: list[str] | None = None,
        resolution_labels: list[str] | None = None,
        incident_class: str = "",
        dependency_path_system_ids: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Perform search memories."""
        filters = [
            "scope_id = %(scope_id)s",
            "status = 'active'",
            "embedding IS NOT NULL",
            "(expires_at IS NULL OR expires_at > now())",
        ]
        params: dict[str, Any] = {
            "scope_id": scope_id,
            "query_embedding": self._vector(query_embedding),
            "limit": max(1, limit),
        }
        if memory_type:
            filters.append("memory_type = %(memory_type)s")
            params["memory_type"] = memory_type
        if system_ids:
            filters.append("system_ids && %(system_ids)s")
            params["system_ids"] = system_ids
        self._append_metadata_filters(
            filters,
            params,
            symptom_labels,
            cause_labels,
            resolution_labels,
            incident_class,
            dependency_path_system_ids,
        )

        with self.connection_factory() as connection:
            self._set_hnsw_search_effort(connection)
            rows = connection.execute(
                f"""
                SELECT *,
                       1 - (embedding <=> %(query_embedding)s::halfvec) AS similarity
                FROM long_term_memories
                WHERE {' AND '.join(filters)}
                ORDER BY embedding <=> %(query_embedding)s::halfvec
                LIMIT %(limit)s
                """,
                params,
            ).fetchall()
        return [dict(row) for row in rows]

    def _append_metadata_filters(
        self,
        filters: list[str],
        params: dict[str, Any],
        symptom_labels: list[str] | None,
        cause_labels: list[str] | None,
        resolution_labels: list[str] | None,
        incident_class: str,
        dependency_path_system_ids: list[str] | None,
    ) -> None:
        """Append parameterized optional metadata filters."""
        array_filters = {
            "symptom_labels": symptom_labels,
            "cause_labels": cause_labels,
            "resolution_labels": resolution_labels,
            "dependency_path_system_ids": dependency_path_system_ids,
        }
        for column, values in array_filters.items():
            if values:
                filters.append(f"{column} && %({column})s")
                params[column] = values
        if incident_class:
            filters.append("incident_class = %(incident_class)s")
            params["incident_class"] = incident_class

    def _set_hnsw_search_effort(self, connection: Any) -> None:
        """Internal helper for set hnsw search effort."""
        ef_search = max(1, int(self.settings.vector_hnsw_ef_search or 40))
        connection.execute("SELECT set_config('hnsw.ef_search', %s, true)", (str(ef_search),))

    def _json(self, value: Any) -> Any:
        """Internal helper for json."""
        try:
            from psycopg.types.json import Jsonb
        except ImportError:
            return value
        return Jsonb(value)

    def _vector(self, value: Any) -> str | None:
        """Internal helper for vector."""
        if not value:
            return None
        return "[" + ",".join(str(float(item)) for item in value) + "]"

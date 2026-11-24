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

    def active_chunk_rows(self, *, memory_id: UUID | None = None, after_id: UUID | None = None,
                          limit: int = 200) -> list[dict[str, Any]]:
        """Read active, unexpired memory chunks for a rebuildable search projection."""
        with self.connection_factory() as connection:
            rows = connection.execute(
                """
                SELECT * FROM (
                    SELECT c.id, c.memory_id, c.scope_id, c.chunk_text, c.embedding::text AS embedding,
                           m.title, m.summary, m.system_ids, m.memory_type, m.expires_at
                    FROM long_term_memory_chunks c
                    JOIN long_term_memories m ON m.id = c.memory_id
                    WHERE m.status = 'active' AND m.details -> 'admission' -> 'review' ->> 'version' = 'reviewed-learning-v1' AND m.details -> 'admission' -> 'review' ->> 'approved' = 'true' AND (m.expires_at IS NULL OR m.expires_at > now())
                      AND c.embedding IS NOT NULL
                    UNION ALL
                    SELECT m.id, m.id, m.scope_id, m.embedding_text, m.embedding::text,
                           m.title, m.summary, m.system_ids, m.memory_type, m.expires_at
                    FROM long_term_memories m
                    WHERE m.status = 'active' AND m.details -> 'admission' -> 'review' ->> 'version' = 'reviewed-learning-v1' AND m.details -> 'admission' -> 'review' ->> 'approved' = 'true' AND (m.expires_at IS NULL OR m.expires_at > now())
                      AND m.embedding IS NOT NULL
                      AND NOT EXISTS (SELECT 1 FROM long_term_memory_chunks c WHERE c.memory_id = m.id)
                ) projected
                WHERE (%(memory_id)s::uuid IS NULL OR memory_id = %(memory_id)s::uuid)
                  AND (%(after_id)s::uuid IS NULL OR id > %(after_id)s::uuid)
                ORDER BY id LIMIT %(limit)s
                """,
                {"memory_id": memory_id, "after_id": after_id, "limit": limit},
            ).fetchall()
        return [dict(row) for row in rows]

    def active_chunks_by_ids(self, ids: list[UUID], scope_id: str,
                             system_ids: list[str] | None = None) -> list[dict[str, Any]]:
        """Validate OpenSearch candidates against current Postgres visibility and text."""
        if not ids:
            return []
        with self.connection_factory() as connection:
            rows = connection.execute(
                """
                SELECT projected.chunk_id, projected.chunk_text, m.*
                FROM (
                    SELECT c.id AS chunk_id, c.chunk_text, c.memory_id
                    FROM long_term_memory_chunks c
                    UNION ALL
                    SELECT m.id, m.embedding_text, m.id FROM long_term_memories m
                    WHERE NOT EXISTS (SELECT 1 FROM long_term_memory_chunks c WHERE c.memory_id = m.id)
                ) projected
                JOIN long_term_memories m ON m.id = projected.memory_id
                WHERE projected.chunk_id = ANY(%(ids)s) AND m.scope_id = %(scope_id)s
                  AND m.status = 'active' AND m.details -> 'admission' -> 'review' ->> 'version' = 'reviewed-learning-v1' AND m.details -> 'admission' -> 'review' ->> 'approved' = 'true' AND (m.expires_at IS NULL OR m.expires_at > now())
                  AND (cardinality(%(system_ids)s::text[]) = 0 OR m.system_ids && %(system_ids)s::text[])
                """,
                {"ids": ids, "scope_id": scope_id, "system_ids": system_ids or []},
            ).fetchall()
        return [dict(row) for row in rows]

    def active_chunk_ids(self, ids: list[UUID]) -> set[UUID]:
        """Identify currently valid projection rows across scopes for reconciliation."""
        if not ids:
            return set()
        with self.connection_factory() as connection:
            rows = connection.execute(
                """
                SELECT c.id FROM long_term_memory_chunks c
                JOIN long_term_memories m ON m.id = c.memory_id
                WHERE c.id = ANY(%s) AND m.status = 'active' AND m.details -> 'admission' -> 'review' ->> 'version' = 'reviewed-learning-v1' AND m.details -> 'admission' -> 'review' ->> 'approved' = 'true'
                  AND (m.expires_at IS NULL OR m.expires_at > now())
                UNION
                SELECT m.id FROM long_term_memories m
                WHERE m.id = ANY(%s) AND m.status = 'active' AND m.details -> 'admission' -> 'review' ->> 'version' = 'reviewed-learning-v1' AND m.details -> 'admission' -> 'review' ->> 'approved' = 'true'
                  AND (m.expires_at IS NULL OR m.expires_at > now())
                  AND NOT EXISTS (SELECT 1 FROM long_term_memory_chunks c WHERE c.memory_id = m.id)
                """,
                (ids, ids),
            ).fetchall()
        return {row["id"] for row in rows}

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

    def candidate_exists(self, scope_id: str, fingerprint: str, exclude_id=None) -> bool:
        with self.connection_factory() as connection:
            row = connection.execute("""SELECT id FROM long_term_memories
                WHERE scope_id = %s AND status IN ('active', 'pending_review', 'pending_evaluation')
                  AND details -> 'admission' ->> 'fingerprint' = %s
                  AND (%s::uuid IS NULL OR id <> %s::uuid)
                UNION ALL SELECT id FROM long_term_memory_ingestion_jobs
                WHERE scope_id = %s AND (status IN ('queued', 'processing') OR (status = 'failed' AND attempts < max_attempts))
                  AND proposal -> 'details' -> 'admission' ->> 'fingerprint' = %s LIMIT 1""",
                (scope_id, fingerprint, exclude_id, exclude_id, scope_id, fingerprint)).fetchone()
        return row is not None

    def list_review_candidates(self, scope_id: str, memory_type: str = "", limit: int = 30) -> list[dict]:
        with self.connection_factory() as connection:
            rows = connection.execute("""SELECT * FROM long_term_memories
                WHERE scope_id = %s AND (expires_at IS NULL OR expires_at > now())
                  AND (status = 'pending_review' OR (status = 'active' AND (
                    NOT COALESCE((details -> 'admission' -> 'review' ->> 'version' = 'reviewed-learning-v1' AND details -> 'admission' -> 'review' ->> 'approved' = 'true'), false)
                    OR details -> 'admission' ->> 'candidateKind' = 'undocumented_outcome')))
                  AND (%s = '' OR memory_type = %s)
                ORDER BY updated_at DESC LIMIT %s""", (scope_id, memory_type, memory_type, limit)).fetchall()
        return [dict(row) for row in rows]

    def approve_reviewed_memory(self, memory_id, scope_id, expected_updated_at, details):
        """An approval is atomic with its trusted policy marker and version check."""
        with self.connection_factory() as connection:
            row = connection.execute("""UPDATE long_term_memories SET status = 'active',
                details = %s::jsonb, updated_at = now()
                WHERE id = %s AND scope_id = %s AND updated_at IS NOT DISTINCT FROM %s
                  AND status IN ('pending_review', 'active') RETURNING *""",
                (self._json(details), memory_id, scope_id, expected_updated_at)).fetchone()
        return dict(row) if row else None

    def supersede_memory(self, memory_id, scope_id, source_id, expected_updated_at):
        with self.connection_factory() as connection:
            row = connection.execute("""UPDATE long_term_memories SET status = 'superseded',
                details = jsonb_set(details, '{documentedSourceId}', to_jsonb(%s::text)), updated_at = now()
                WHERE id = %s AND scope_id = %s AND status IN ('active', 'pending_review')
                  AND updated_at IS NOT DISTINCT FROM %s RETURNING *""",
                (str(source_id), memory_id, scope_id, expected_updated_at)).fetchone()
        return dict(row) if row else None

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
                  AND (status = 'pending_review' OR (status = 'active' AND NOT COALESCE((details -> 'admission' -> 'review' ->> 'version' = 'reviewed-learning-v1' AND details -> 'admission' -> 'review' ->> 'approved' = 'true'), false)))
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
            "details -> 'admission' -> 'review' ->> 'version' = 'reviewed-learning-v1' AND details -> 'admission' -> 'review' ->> 'approved' = 'true'",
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
            "details -> 'admission' -> 'review' ->> 'version' = 'reviewed-learning-v1' AND details -> 'admission' -> 'review' ->> 'approved' = 'true'",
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

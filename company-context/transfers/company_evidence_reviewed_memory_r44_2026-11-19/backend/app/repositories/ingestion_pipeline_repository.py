"""Repository logic for the ingestion pipeline repository."""

from typing import Any, Callable
from uuid import UUID

from ..core.config import get_settings
from ..core.postgres import postgres_connection


# Owns SQL for the durable long-term memory ingestion pipeline.
class IngestionPipelineRepository:
    """Encapsulates ingestion pipeline repository behavior."""
    def __init__(self, connection_factory: Callable[[], Any] = postgres_connection):
        """Internal helper for initialize the instance."""
        self.connection_factory = connection_factory
        self.settings = get_settings()

    def enqueue_job(self, job: dict[str, Any]) -> dict[str, Any]:
        """Perform enqueue job."""
        with self.connection_factory() as connection:
            row = connection.execute(
                """
                INSERT INTO long_term_memory_ingestion_jobs (
                    id,
                    user_id,
                    scope_id,
                    source_session_id,
                    source_event_ids,
                    max_attempts,
                    proposal,
                    config
                )
                VALUES (
                    %(id)s,
                    %(user_id)s,
                    %(scope_id)s,
                    %(source_session_id)s,
                    %(source_event_ids)s,
                    %(max_attempts)s,
                    %(proposal)s,
                    %(config)s
                )
                RETURNING *
                """,
                {
                    **job,
                    "proposal": self._json(job.get("proposal") or {}),
                    "config": self._json(job.get("config") or {}),
                },
            ).fetchone()
        return dict(row)

    def claim_next_jobs(self, limit: int) -> list[dict[str, Any]]:
        """Perform claim next jobs."""
        with self.connection_factory() as connection:
            rows = connection.execute(
                """
                UPDATE long_term_memory_ingestion_jobs AS job
                SET status = 'processing',
                    attempts = attempts + 1,
                    started_at = coalesce(started_at, now()),
                    updated_at = now(),
                    error_message = NULL
                WHERE job.id IN (
                    SELECT id
                    FROM long_term_memory_ingestion_jobs
                    WHERE status = 'queued'
                       OR (status = 'failed' AND attempts < max_attempts)
                    ORDER BY updated_at ASC
                    LIMIT %s
                    FOR UPDATE SKIP LOCKED
                )
                RETURNING *
                """,
                (max(1, int(limit)),),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_job_for_user(self, job_id: UUID, user_id: str) -> dict[str, Any] | None:
        """Return job for user."""
        with self.connection_factory() as connection:
            row = connection.execute(
                """
                SELECT *
                FROM long_term_memory_ingestion_jobs
                WHERE id = %s AND user_id = %s
                """,
                (job_id, user_id),
            ).fetchone()
        return dict(row) if row else None

    def update_job_stage(self, job_id: UUID, stage: str) -> None:
        """Update job stage."""
        with self.connection_factory() as connection:
            connection.execute(
                """
                UPDATE long_term_memory_ingestion_jobs
                SET stage = %s,
                    updated_at = now()
                WHERE id = %s
                """,
                (stage, job_id),
            )

    def complete_job(self, job_id: UUID, memory_id: UUID, status: str) -> None:
        """Perform complete job."""
        with self.connection_factory() as connection:
            connection.execute(
                """
                UPDATE long_term_memory_ingestion_jobs
                SET status = %s,
                    memory_id = %s,
                    completed_at = now(),
                    updated_at = now()
                WHERE id = %s
                """,
                (status, memory_id, job_id),
            )

    def fail_job(self, job_id: UUID, message: str) -> None:
        """Perform fail job."""
        with self.connection_factory() as connection:
            connection.execute(
                """
                UPDATE long_term_memory_ingestion_jobs
                SET status = 'failed',
                    error_message = %s,
                    updated_at = now()
                WHERE id = %s
                """,
                (message, job_id),
            )

    def insert_source(self, source: dict[str, Any]) -> dict[str, Any]:
        """Perform insert source."""
        with self.connection_factory() as connection:
            row = connection.execute(
                """
                INSERT INTO long_term_memory_sources (
                    id,
                    job_id,
                    user_id,
                    scope_id,
                    source_type,
                    source_text,
                    raw_payload,
                    source_session_id,
                    source_event_ids
                )
                VALUES (
                    %(id)s,
                    %(job_id)s,
                    %(user_id)s,
                    %(scope_id)s,
                    %(source_type)s,
                    %(source_text)s,
                    %(raw_payload)s,
                    %(source_session_id)s,
                    %(source_event_ids)s
                )
                RETURNING *
                """,
                {
                    **source,
                    "raw_payload": self._json(source.get("raw_payload") or {}),
                },
            ).fetchone()
        return dict(row)

    def insert_chunks(self, chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Perform insert chunks."""
        inserted = []
        with self.connection_factory() as connection:
            for chunk in chunks:
                row = connection.execute(
                    """
                    INSERT INTO long_term_memory_chunks (
                        id,
                        job_id,
                        source_id,
                        memory_id,
                        user_id,
                        scope_id,
                        chunk_index,
                        chunk_text,
                        token_count,
                        metadata,
                        embedding_provider,
                        embedding_model,
                        embedding,
                        embedding_updated_at
                    )
                    VALUES (
                        %(id)s,
                        %(job_id)s,
                        %(source_id)s,
                        %(memory_id)s,
                        %(user_id)s,
                        %(scope_id)s,
                        %(chunk_index)s,
                        %(chunk_text)s,
                        %(token_count)s,
                        %(metadata)s,
                        %(embedding_provider)s,
                        %(embedding_model)s,
                        %(embedding)s::halfvec,
                        CASE WHEN %(embedding)s IS NULL THEN NULL ELSE now() END
                    )
                    RETURNING *
                    """,
                    {
                        **chunk,
                        "metadata": self._json(chunk.get("metadata") or {}),
                        "embedding": self._vector(chunk.get("embedding")),
                    },
                ).fetchone()
                inserted.append(dict(row))
        return inserted

    def insert_evaluation(self, evaluation: dict[str, Any]) -> dict[str, Any]:
        """Perform insert evaluation."""
        with self.connection_factory() as connection:
            row = connection.execute(
                """
                INSERT INTO long_term_memory_pipeline_evaluations (
                    id,
                    job_id,
                    memory_id,
                    status,
                    metrics,
                    warnings
                )
                VALUES (
                    %(id)s,
                    %(job_id)s,
                    %(memory_id)s,
                    %(status)s,
                    %(metrics)s,
                    %(warnings)s
                )
                RETURNING *
                """,
                {
                    **evaluation,
                    "metrics": self._json(evaluation.get("metrics") or {}),
                    "warnings": self._json(evaluation.get("warnings") or []),
                },
            ).fetchone()
        return dict(row)

    def search_chunks(
        self,
        scope_id: str,
        query_embedding: list[float],
        memory_type: str = "",
        system_ids: list[str] | None = None,
        limit: int = 5,
        memory_statuses: list[str] | None = None,
        symptom_labels: list[str] | None = None,
        cause_labels: list[str] | None = None,
        resolution_labels: list[str] | None = None,
        incident_class: str = "",
        dependency_path_system_ids: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Perform search chunks."""
        statuses = memory_statuses or ["active"]
        reviewed_filter = "memory.details -> 'admission' -> 'review' ->> 'version' = 'reviewed-learning-v1' AND memory.details -> 'admission' -> 'review' ->> 'approved' = 'true'"
        filters = [
            "memory.scope_id = %(scope_id)s",
            "chunk.embedding IS NOT NULL",
            "memory.status = ANY(%(memory_statuses)s::text[])",
            "(memory.expires_at IS NULL OR memory.expires_at > now())",
        ]
        if memory_statuses is None:
            filters.append(reviewed_filter)
        params: dict[str, Any] = {
            "scope_id": scope_id,
            "query_embedding": self._vector(query_embedding),
            "limit": max(1, int(limit)),
            "memory_statuses": statuses,
        }
        if memory_type:
            filters.append("memory.memory_type = %(memory_type)s")
            params["memory_type"] = memory_type
        if system_ids:
            filters.append("memory.system_ids && %(system_ids)s")
            params["system_ids"] = system_ids
        self._append_memory_metadata_filters(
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
                WITH ranked_chunks AS (
                    SELECT
                        memory.*,
                        chunk.id AS chunk_id,
                        chunk.chunk_index,
                        chunk.chunk_text,
                        1 - (chunk.embedding <=> %(query_embedding)s::halfvec) AS similarity,
                        row_number() OVER (
                            PARTITION BY memory.id
                            ORDER BY chunk.embedding <=> %(query_embedding)s::halfvec
                        ) AS memory_rank
                    FROM long_term_memory_chunks AS chunk
                    JOIN long_term_memories AS memory ON memory.id = chunk.memory_id
                    WHERE {' AND '.join(filters)}
                )
                SELECT *
                FROM ranked_chunks
                WHERE memory_rank = 1
                ORDER BY similarity DESC
                LIMIT %(limit)s
                """,
                params,
            ).fetchall()
        return [dict(row) for row in rows]

    def _append_memory_metadata_filters(
        self,
        filters: list[str],
        params: dict[str, Any],
        symptom_labels: list[str] | None,
        cause_labels: list[str] | None,
        resolution_labels: list[str] | None,
        incident_class: str,
        dependency_path_system_ids: list[str] | None,
    ) -> None:
        """Append parameterized filters for fields owned by the memory row."""
        array_filters = {
            "symptom_labels": symptom_labels,
            "cause_labels": cause_labels,
            "resolution_labels": resolution_labels,
            "dependency_path_system_ids": dependency_path_system_ids,
        }
        for column, values in array_filters.items():
            if values:
                filters.append(f"memory.{column} && %({column})s")
                params[column] = values
        if incident_class:
            filters.append("memory.incident_class = %(incident_class)s")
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

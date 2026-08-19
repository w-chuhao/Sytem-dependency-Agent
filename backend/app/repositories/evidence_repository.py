"""Postgres access for uploaded evidence and promotion audit records."""

import json
from typing import Any, Callable
from uuid import UUID

from ..core.postgres import postgres_connection


class EvidenceRepository:
    """Own parameterized SQL for the evidence ingestion subsystem."""

    def __init__(self, connection_factory: Callable[[], Any] = postgres_connection):
        self.connection_factory = connection_factory

    def list_categories(self) -> list[dict[str, Any]]:
        return self._rows("SELECT id, slug, display_name, parent_id FROM evidence_categories WHERE is_active = TRUE ORDER BY slug")

    def category(self, slug: str) -> dict[str, Any] | None:
        return self._row("SELECT * FROM evidence_categories WHERE slug = %s AND is_active = TRUE", (slug,))

    def create_source(self, source: dict[str, Any]) -> dict[str, Any]:
        return self._row("""
            INSERT INTO evidence_sources (id, user_id, scope_id, category_id, title, original_filename, content_type, storage_path, checksum, metadata)
            VALUES (%(id)s, %(user_id)s, %(scope_id)s, %(category_id)s, %(title)s, %(original_filename)s, %(content_type)s, %(storage_path)s, %(checksum)s, %(metadata)s)
            RETURNING *
        """, {**source, "metadata": self._json(source.get("metadata", {}))})

    def source(self, source_id: UUID, scope_id: str) -> dict[str, Any] | None:
        return self._row("SELECT * FROM evidence_sources WHERE id = %s AND scope_id = %s AND status <> 'deleted'", (source_id, scope_id))

    def source_any(self, source_id: UUID) -> dict[str, Any] | None:
        return self._row("SELECT * FROM evidence_sources WHERE id = %s AND status <> 'deleted'", (source_id,))

    def source_systems(self, source_id: UUID) -> list[dict[str, Any]]:
        return self._rows("SELECT system_id AS \"systemId\", association_origin AS origin FROM evidence_source_systems WHERE source_id = %s ORDER BY system_id", (source_id,))

    def replace_systems(self, source_id: UUID, systems: list[dict[str, str]]) -> None:
        with self.connection_factory() as connection:
            connection.execute("DELETE FROM evidence_source_systems WHERE source_id = %s", (source_id,))
            for system in systems:
                connection.execute("INSERT INTO evidence_source_systems (source_id, system_id, association_origin) VALUES (%s, %s, %s)", (source_id, system["systemId"], system["origin"]))

    def create_job(self, job_id: UUID, source_id: UUID) -> dict[str, Any]:
        return self._row("INSERT INTO evidence_ingestion_jobs (id, source_id) VALUES (%s, %s) RETURNING *", (job_id, source_id))

    def claim_jobs(self, limit: int) -> list[dict[str, Any]]:
        return self._rows("""
            UPDATE evidence_ingestion_jobs SET status = 'processing', attempts = attempts + 1, updated_at = now(), error_message = NULL
            WHERE id IN (SELECT id FROM evidence_ingestion_jobs WHERE status = 'queued' OR (status = 'failed' AND attempts < max_attempts) ORDER BY updated_at LIMIT %s FOR UPDATE SKIP LOCKED)
            RETURNING *
        """, (limit,))

    def update_job(self, job_id: UUID, stage: str, **values: Any) -> None:
        columns = ["stage = %(stage)s", "updated_at = now()"]
        params = {"id": job_id, "stage": stage}
        for key in ("status", "record_count", "chunk_count", "error_count", "error_message"):
            if key in values:
                columns.append(f"{key} = %({key})s")
                params[key] = values[key]
        if values.get("status") in {"completed", "completed_with_warnings", "failed"}:
            columns.append("completed_at = now()")
        with self.connection_factory() as connection:
            connection.execute(f"UPDATE evidence_ingestion_jobs SET {', '.join(columns)} WHERE id = %(id)s", params)

    def set_source_status(self, source_id: UUID, status: str) -> None:
        with self.connection_factory() as connection:
            connection.execute("UPDATE evidence_sources SET status = %s, updated_at = now() WHERE id = %s", (status, source_id))

    def insert_chunks(self, chunks: list[dict[str, Any]]) -> None:
        self._insert_many("""INSERT INTO evidence_chunks (id, source_id, chunk_index, chunk_text, citation_label, token_count, metadata, embedding_provider, embedding_model, embedding)
            VALUES (%(id)s, %(source_id)s, %(chunk_index)s, %(chunk_text)s, %(citation_label)s, %(token_count)s, %(metadata)s, %(embedding_provider)s, %(embedding_model)s, %(embedding)s::vector)""", chunks, ("metadata",))

    def insert_events(self, rows: list[dict[str, Any]]) -> None:
        self._insert_many("""INSERT INTO evidence_events (id, source_id, source_row, occurred_at, event_type, message, system_id, metadata)
            VALUES (%(id)s, %(source_id)s, %(source_row)s, %(occurred_at)s, %(event_type)s, %(message)s, %(system_id)s, %(metadata)s""", rows, ("metadata",))

    def insert_metrics(self, rows: list[dict[str, Any]]) -> None:
        self._insert_many("""INSERT INTO evidence_metric_samples (id, source_id, source_row, observed_at, metric_name, metric_value, system_id, source_name, unit, tags)
            VALUES (%(id)s, %(source_id)s, %(source_row)s, %(observed_at)s, %(metric_name)s, %(metric_value)s, %(system_id)s, %(source_name)s, %(unit)s, %(tags)s""", rows, ("tags",))

    def create_promotion(self, promotion: dict[str, Any]) -> dict[str, Any]:
        return self._row("""INSERT INTO evidence_memory_promotions (id, source_id, user_id, scope_id, memory_job_id, memory_type, draft, selected_references)
            VALUES (%(id)s, %(source_id)s, %(user_id)s, %(scope_id)s, %(memory_job_id)s, %(memory_type)s, %(draft)s, %(selected_references)s) RETURNING *""", {**promotion, "draft": self._json(promotion["draft"]), "selected_references": self._json(promotion["selected_references"])})

    def promotion(self, promotion_id: UUID, scope_id: str) -> dict[str, Any] | None:
        return self._row("SELECT * FROM evidence_memory_promotions WHERE id = %s AND scope_id = %s", (promotion_id, scope_id))

    def _insert_many(self, sql: str, rows: list[dict[str, Any]], json_keys: tuple[str, ...]) -> None:
        if not rows:
            return
        with self.connection_factory() as connection:
            for row in rows:
                values = {**row, "embedding": self._vector(row.get("embedding"))}
                for key in json_keys:
                    values[key] = self._json(values.get(key, {}))
                connection.execute(sql, values)

    def _row(self, sql: str, params: Any = ()) -> dict[str, Any] | None:
        with self.connection_factory() as connection:
            row = connection.execute(sql, params).fetchone()
        return dict(row) if row else None

    def _rows(self, sql: str, params: Any = ()) -> list[dict[str, Any]]:
        with self.connection_factory() as connection:
            rows = connection.execute(sql, params).fetchall()
        return [dict(row) for row in rows]

    def _json(self, value: Any) -> Any:
        from psycopg.types.json import Jsonb
        return Jsonb(value)

    def _vector(self, value: list[float] | None) -> str | None:
        return "[" + ",".join(str(float(item)) for item in value) + "]" if value else None

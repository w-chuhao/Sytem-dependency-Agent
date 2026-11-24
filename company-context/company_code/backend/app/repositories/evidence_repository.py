"""Postgres access for uploaded evidence and promotion audit records."""

import json
from typing import Any, Callable
from uuid import UUID

from ..core.postgres import postgres_connection


class EvidenceRepository:
    """Own parameterized SQL for the evidence ingestion subsystem."""

    def __init__(self, connection_factory: Callable[[], Any] = postgres_connection):
        self.connection_factory = connection_factory

    def save_document_review(self, source_id, scope_id, key, review):
        """Atomically save a scoped review while preserving unrelated metadata."""
        row = self._row("""UPDATE evidence_sources SET metadata = jsonb_set(metadata, '{documentReviews}',
            COALESCE(metadata->'documentReviews', '{}'::jsonb) || jsonb_build_object(%s::text, %s::jsonb)), updated_at = now()
            WHERE id = %s AND scope_id = %s AND status IN ('draft', 'active') RETURNING id""",
            (key, self._json(review), source_id, scope_id))
        if not row:
            raise ValueError("Document changed status while saving. Reload its review.")

    def list_categories(self) -> list[dict[str, Any]]:
        return self._rows("SELECT id, slug, display_name, parent_id FROM evidence_categories WHERE is_active = TRUE ORDER BY slug")

    def category(self, slug: str) -> dict[str, Any] | None:
        return self._row("SELECT * FROM evidence_categories WHERE slug = %s AND is_active = TRUE", (slug,))

    def create_source(self, source: dict[str, Any]) -> dict[str, Any]:
        return self._row("""
            INSERT INTO evidence_sources (id, user_id, scope_id, category_id, title, original_filename, content_type, storage_path, checksum, parent_source_id, metadata)
            VALUES (%(id)s, %(user_id)s, %(scope_id)s, %(category_id)s, %(title)s, %(original_filename)s, %(content_type)s, %(storage_path)s, %(checksum)s, %(parent_source_id)s, %(metadata)s)
            RETURNING *
        """, {**source, "parent_source_id": source.get("parent_source_id"), "metadata": self._json(source.get("metadata", {}))})

    def reusable_source(self, scope_id: str, checksum: str) -> dict[str, Any] | None:
        """Find an existing upload that can safely be reused instead of ingested again."""
        return self._row("""
            SELECT * FROM evidence_sources
            WHERE scope_id = %s AND checksum = %s
              AND status IN ('draft', 'preparing', 'queued', 'processing', 'active')
            ORDER BY created_at ASC
            LIMIT 1
        """, (scope_id, checksum))

    def source(self, source_id: UUID, scope_id: str) -> dict[str, Any] | None:
        return self._row("SELECT * FROM evidence_sources WHERE id = %s AND scope_id = %s AND status <> 'deleted'", (source_id, scope_id))

    def source_any(self, source_id: UUID) -> dict[str, Any] | None:
        return self._row("SELECT * FROM evidence_sources WHERE id = %s AND status <> 'deleted'", (source_id,))

    def passage_context(self, chunk_id: UUID, scope_id: str, window: int) -> list[dict[str, Any]]:
        """Fetch a bounded neighboring window from the same active, scoped source."""
        return self._rows("""
            SELECT chunk.id, chunk.source_id, chunk.parent_id, chunk.chunk_index,
                   left(chunk.chunk_text, 8000) AS chunk_text,
                   length(chunk.chunk_text) > 8000 AS text_truncated,
                   chunk.citation_label, chunk.metadata, source.title, source.original_filename,
                   ARRAY(SELECT systems.system_id FROM evidence_source_systems systems
                         WHERE systems.source_id = source.id ORDER BY systems.system_id) AS system_ids
            FROM evidence_chunks anchor
            JOIN evidence_sources source ON source.id = anchor.source_id
            JOIN evidence_chunks chunk ON chunk.source_id = anchor.source_id
            WHERE anchor.id = %(chunk_id)s AND source.scope_id = %(scope_id)s
              AND source.status = 'active'
              AND chunk.chunk_index BETWEEN anchor.chunk_index - %(window)s AND anchor.chunk_index + %(window)s
              AND (anchor.parent_id IS NULL OR chunk.parent_id = anchor.parent_id)
            ORDER BY chunk.chunk_index LIMIT 5
        """, {"chunk_id": chunk_id, "scope_id": scope_id, "window": max(0, min(2, window))})

    def passage_parent(self, chunk_id: UUID, scope_id: str) -> dict[str, Any] | None:
        """Read a bounded parent only through an active, scoped child anchor."""
        return self._row("""
            SELECT parent.id, parent.source_id, left(parent.parent_text, 8000) AS parent_text,
                   length(parent.parent_text) > 8000 AS text_truncated, parent.metadata
            FROM evidence_chunks child
            JOIN evidence_sources source ON source.id = child.source_id
            JOIN evidence_chunk_parents parent ON parent.id = child.parent_id AND parent.source_id = source.id
            WHERE child.id = %s AND source.scope_id = %s AND source.status = 'active'
        """, (chunk_id, scope_id))

    def child_sources(self, parent_source_id: UUID, scope_id: str) -> list[dict[str, Any]]:
        """Return active child evidence sources for one mixed-document parent in scope."""
        return self._rows("""
            SELECT * FROM evidence_sources
            WHERE parent_source_id = %s AND scope_id = %s AND status <> 'deleted'
            ORDER BY created_at ASC
        """, (parent_source_id, scope_id))

    def source_systems(self, source_id: UUID) -> list[dict[str, Any]]:
        return self._rows("SELECT system_id AS \"systemId\", association_origin AS origin FROM evidence_source_systems WHERE source_id = %s ORDER BY system_id", (source_id,))

    def replace_systems(self, source_id: UUID, systems: list[dict[str, str]]) -> None:
        with self.connection_factory() as connection:
            connection.execute("DELETE FROM evidence_source_systems WHERE source_id = %s", (source_id,))
            for system in systems:
                connection.execute("INSERT INTO evidence_source_systems (source_id, system_id, association_origin) VALUES (%s, %s, %s)", (source_id, system["systemId"], system["origin"]))

    def create_job(self, job_id: UUID, source_id: UUID) -> dict[str, Any]:
        return self._row("INSERT INTO evidence_ingestion_jobs (id, source_id) VALUES (%s, %s) RETURNING *", (job_id, source_id))

    def create_preparation(self, source: dict[str, Any], job_id: UUID) -> None:
        """Persist the unclassified source and preparation job atomically."""
        with self.connection_factory() as connection:
            connection.execute("""
                INSERT INTO evidence_sources (id, user_id, scope_id, category_id, title, original_filename,
                    content_type, storage_path, checksum, status, metadata)
                VALUES (%(id)s, %(user_id)s, %(scope_id)s, %(category_id)s, %(title)s, %(original_filename)s,
                    %(content_type)s, %(storage_path)s, %(checksum)s, 'preparing', %(metadata)s)
            """, {**source, "metadata": self._json(source["metadata"])})
            connection.execute("INSERT INTO evidence_ingestion_jobs (id, source_id, purpose) VALUES (%s, %s, 'preparation')", (job_id, source["id"]))

    def finish_preparation(self, source_id: UUID, job_id: UUID, category_id: UUID, metadata: dict[str, Any]) -> None:
        """Make a preview reviewable without making its evidence searchable."""
        with self.connection_factory() as connection:
            connection.execute("UPDATE evidence_sources SET category_id = %s, metadata = %s, status = 'draft', updated_at = now() WHERE id = %s", (category_id, self._json(metadata), source_id))
            connection.execute("UPDATE evidence_ingestion_jobs SET status = 'completed', stage = 'normalization', completed_at = now(), updated_at = now(), error_message = NULL WHERE id = %s", (job_id,))

    def job(self, job_id: UUID, scope_id: str) -> dict[str, Any] | None:
        """Return one evidence job only when its source belongs to the requested scope."""
        return self._row("""
            SELECT job.*, source.original_filename
            FROM evidence_ingestion_jobs job
            JOIN evidence_sources source ON source.id = job.source_id
            WHERE job.id = %s AND source.scope_id = %s
        """, (job_id, scope_id))

    def claim_jobs(self, limit: int) -> list[dict[str, Any]]:
        return self._rows("""
            UPDATE evidence_ingestion_jobs SET status = 'processing', attempts = attempts + 1, updated_at = now(), error_message = NULL
            WHERE id IN (SELECT id FROM evidence_ingestion_jobs WHERE status = 'queued' ORDER BY updated_at LIMIT %s FOR UPDATE SKIP LOCKED)
            RETURNING *
        """, (limit,))

    def recover_stalled_jobs(self) -> None:
        """Requeue abandoned work after an hour; conversion requests are bounded to 30 minutes."""
        with self.connection_factory() as connection:
            connection.execute("""UPDATE evidence_ingestion_jobs
                SET status = CASE WHEN attempts < max_attempts THEN 'queued' ELSE 'failed' END,
                    error_message = 'Worker stopped before completing this job.', updated_at = now()
                WHERE status = 'processing' AND updated_at < now() - interval '1 hour'""")
            connection.execute("""UPDATE evidence_sources SET status = 'failed', updated_at = now()
                WHERE status IN ('preparing', 'processing', 'queued') AND id IN
                    (SELECT source_id FROM evidence_ingestion_jobs WHERE status = 'failed' AND attempts >= max_attempts)""")

    def touch_job(self, job_id: UUID) -> None:
        with self.connection_factory() as connection:
            connection.execute("UPDATE evidence_ingestion_jobs SET updated_at = now() WHERE id = %s AND status = 'processing'", (job_id,))

    def fail_job(self, job: dict[str, Any], stage: str, message: str) -> str:
        """Only expose a terminal failure after bounded retries are exhausted."""
        status = "queued" if job.get("attempts", 1) < job.get("max_attempts", 3) else "failed"
        self.update_job(job["id"], stage, status=status, error_count=1, error_message=message)
        if status == "failed":
            self.set_source_status(job["source_id"], "failed")
        return status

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

    def finish_indexing(self, source_id: UUID, job_id: UUID, record_count: int, chunk_count: int) -> None:
        """Publish evidence and its completed job together after all writes succeed."""
        with self.connection_factory() as connection:
            connection.execute("UPDATE evidence_sources SET status = 'active', updated_at = now() WHERE id = %s", (source_id,))
            connection.execute("""UPDATE evidence_ingestion_jobs SET status = 'completed', stage = 'indexing',
                record_count = %s, chunk_count = %s, error_count = 0, error_message = NULL,
                updated_at = now(), completed_at = now() WHERE id = %s""", (record_count, chunk_count, job_id))

    def insert_chunks(self, chunks: list[dict[str, Any]]) -> None:
        self._insert_many("""INSERT INTO evidence_chunks (id, source_id, parent_id, chunk_index, chunk_text, citation_label, token_count, metadata, embedding_provider, embedding_model, embedding)
            VALUES (%(id)s, %(source_id)s, %(parent_id)s, %(chunk_index)s, %(chunk_text)s, %(citation_label)s, %(token_count)s, %(metadata)s, %(embedding_provider)s, %(embedding_model)s, %(embedding)s::halfvec)
            ON CONFLICT (source_id, chunk_index) DO NOTHING""", [{**chunk, "parent_id": chunk.get("parent_id")} for chunk in chunks], ("metadata",))

    def insert_chunk_parents(self, parents: list[dict[str, Any]]) -> None:
        self._insert_many("""INSERT INTO evidence_chunk_parents (id, source_id, parent_index, parent_text, metadata)
            VALUES (%(id)s, %(source_id)s, %(parent_index)s, %(parent_text)s, %(metadata)s)
            ON CONFLICT (source_id, parent_index) DO NOTHING""", parents, ("metadata",))

    def sources_missing_chunk_parents(self, *, after_id: UUID | None = None, limit: int = 100) -> list[dict[str, Any]]:
        """Page active sources with legacy content chunks that need hierarchy links."""
        return self._rows("""
            SELECT source.id FROM evidence_sources source
            WHERE source.status = 'active' AND (%(after_id)s::uuid IS NULL OR source.id > %(after_id)s::uuid)
              AND EXISTS (SELECT 1 FROM evidence_chunks chunk WHERE chunk.source_id = source.id
                  AND chunk.parent_id IS NULL AND COALESCE(chunk.metadata->>'chunkType', '') <> 'document_profile')
            ORDER BY source.id LIMIT %(limit)s
        """, {"after_id": after_id, "limit": max(1, min(500, int(limit)))})

    def chunks_for_hierarchy(self, source_id: UUID) -> list[dict[str, Any]]:
        """Read one active source in document order for a deterministic rebuild."""
        return self._rows("""
            SELECT chunk.id, chunk.source_id, chunk.chunk_index, chunk.chunk_text, chunk.metadata
            FROM evidence_chunks chunk JOIN evidence_sources source ON source.id = chunk.source_id
            WHERE source.id = %s AND source.status = 'active' ORDER BY chunk.chunk_index
        """, (source_id,))

    def assign_chunk_parents(self, chunks: list[dict[str, Any]]) -> None:
        with self.connection_factory() as connection:
            for chunk in chunks:
                if chunk.get("parent_id"):
                    connection.execute("UPDATE evidence_chunks SET parent_id = %s WHERE id = %s AND source_id = %s",
                                       (chunk["parent_id"], chunk["id"], chunk["source_id"]))

    def active_chunk_batch(self, *, after_id: UUID | None = None, limit: int = 100,
                           source_id: UUID | None = None) -> list[dict[str, Any]]:
        """Read durable, active chunks for a rebuildable search projection."""
        return self._rows("""
            SELECT chunk.id, chunk.source_id, chunk.chunk_text, chunk.embedding::text AS embedding,
                   source.scope_id, source.original_filename,
                   COALESCE(NULLIF(source.metadata->>'documentType', ''), category.slug) AS document_type,
                   COALESCE(NULLIF(source.metadata->>'lifecycleStatus', ''), source.status) AS lifecycle_status,
                   COALESCE(source.metadata->>'sourceDate', '') AS source_date,
                   ARRAY(SELECT systems.system_id FROM evidence_source_systems systems
                         WHERE systems.source_id = source.id ORDER BY systems.system_id) AS system_ids
            FROM evidence_chunks chunk
            JOIN evidence_sources source ON source.id = chunk.source_id
            JOIN evidence_categories category ON category.id = source.category_id
            WHERE source.status = 'active' AND chunk.embedding IS NOT NULL
              AND (%(after_id)s::uuid IS NULL OR chunk.id > %(after_id)s::uuid)
              AND (%(source_id)s::uuid IS NULL OR source.id = %(source_id)s::uuid)
            ORDER BY chunk.id LIMIT %(limit)s
        """, {"after_id": after_id, "source_id": source_id, "limit": max(1, min(500, int(limit)))})

    def active_chunks_for_source(self, source_id: UUID):
        """Return bounded batches for a newly published source."""
        after_id = None
        while rows := self.active_chunk_batch(after_id=after_id, source_id=source_id):
            yield rows
            after_id = rows[-1]["id"]

    def active_sources_by_ids(self, ids: list[UUID], scope_id: str) -> list[dict[str, Any]]:
        """Validate source-level memory references against current document visibility."""
        if not ids:
            return []
        return self._rows("""
            SELECT id, original_filename FROM evidence_sources
            WHERE id = ANY(%(ids)s::uuid[]) AND scope_id = %(scope_id)s AND status = 'active'
        """, {"ids": ids, "scope_id": scope_id})

    def active_chunks_by_ids(self, *, ids: list[UUID], scope_id: str, system_ids: list[str],
                             source_id: str | None, filters: dict[str, str]) -> list[dict[str, Any]]:
        """Recheck OpenSearch hits against current Postgres visibility and metadata."""
        if not ids:
            return []
        return self._rows("""
            SELECT chunk.id, chunk.source_id, chunk.parent_id, chunk.chunk_text, chunk.citation_label, chunk.metadata,
                   source.checksum AS source_checksum,
                   source.original_filename,
                   COALESCE(NULLIF(source.metadata->>'documentType', ''), category.slug) AS document_type,
                   COALESCE(NULLIF(source.metadata->>'lifecycleStatus', ''), source.status) AS lifecycle_status,
                   COALESCE(source.metadata->>'sourceDate', '') AS source_date,
                   ARRAY(SELECT systems.system_id FROM evidence_source_systems systems
                         WHERE systems.source_id = source.id ORDER BY systems.system_id) AS system_ids
            FROM evidence_chunks chunk
            JOIN evidence_sources source ON source.id = chunk.source_id
            JOIN evidence_categories category ON category.id = source.category_id
            WHERE chunk.id = ANY(%(ids)s::uuid[]) AND source.scope_id = %(scope_id)s
              AND source.status = 'active'
              AND (%(source_id)s::uuid IS NULL OR source.id = %(source_id)s::uuid)
              AND (%(document_type)s = '' OR category.slug = %(document_type)s OR source.metadata->>'documentType' = %(document_type)s)
              AND (%(lifecycle_status)s = '' OR COALESCE(NULLIF(source.metadata->>'lifecycleStatus', ''), source.status) = %(lifecycle_status)s)
              AND (%(source_date)s = '' OR source.metadata->>'sourceDate' = %(source_date)s)
              AND (cardinality(%(system_ids)s::text[]) = 0 OR EXISTS (
                  SELECT 1 FROM evidence_source_systems systems WHERE systems.source_id = source.id
                  AND systems.system_id = ANY(%(system_ids)s::text[])
              ))
        """, {"ids": ids, "scope_id": scope_id, "source_id": source_id,
              "document_type": filters.get("documentType", ""),
              "lifecycle_status": filters.get("lifecycleStatus", ""),
              "source_date": filters.get("sourceDate", ""), "system_ids": system_ids})

    def top_chunks_for_memory_link(
        self,
        scope_id: str,
        source_id: UUID,
        embedding: list[float],
        limit: int = 3,
    ) -> list[dict[str, Any]]:
        """Return the most relevant active chunks from one confirmed evidence source."""
        return self._rows("""
            SELECT chunk.id, chunk.source_id, chunk.citation_label
            FROM evidence_chunks chunk
            JOIN evidence_sources source ON source.id = chunk.source_id
            WHERE source.scope_id = %(scope_id)s
              AND source.id = %(source_id)s
              AND source.status = 'active'
              AND chunk.embedding IS NOT NULL
            ORDER BY chunk.embedding <=> %(embedding)s::halfvec
            LIMIT %(limit)s
        """, {
            "scope_id": scope_id,
            "source_id": source_id,
            "embedding": self._vector(embedding),
            "limit": max(1, int(limit)),
        })

    def search_hybrid_chunks(self, *, scope_id: str, query: str, embedding: list[float], system_ids: list[str], source_id: str | None, filters: dict[str, str], candidate_limit: int) -> list[dict[str, Any]]:
        """Fetch semantic and lexical candidates through one scoped SQL query."""
        return self._rows("""
            WITH scoped AS (
                SELECT chunk.id, chunk.source_id, chunk.parent_id, chunk.chunk_text, chunk.citation_label, chunk.metadata, source.original_filename, chunk.embedding, chunk.search_vector,
                    COALESCE(NULLIF(source.metadata->>'documentType', ''), category.slug) AS document_type,
                    COALESCE(NULLIF(source.metadata->>'lifecycleStatus', ''), source.status) AS lifecycle_status,
                    COALESCE(source.metadata->>'sourceDate', '') AS source_date,
                    ARRAY(SELECT systems.system_id FROM evidence_source_systems systems WHERE systems.source_id = source.id ORDER BY systems.system_id) AS system_ids
                FROM evidence_chunks chunk
                JOIN evidence_sources source ON source.id = chunk.source_id
                JOIN evidence_categories category ON category.id = source.category_id
                WHERE source.scope_id = %(scope_id)s AND source.status = 'active'
                  AND (%(source_id)s::uuid IS NULL OR source.id = %(source_id)s::uuid)
                  AND (%(document_type)s = '' OR category.slug = %(document_type)s OR source.metadata->>'documentType' = %(document_type)s)
                  AND (%(lifecycle_status)s = '' OR COALESCE(NULLIF(source.metadata->>'lifecycleStatus', ''), source.status) = %(lifecycle_status)s)
                  AND (%(source_date)s = '' OR source.metadata->>'sourceDate' = %(source_date)s)
                  AND (cardinality(%(system_ids)s::text[]) = 0 OR EXISTS (
                      SELECT 1 FROM evidence_source_systems systems
                      WHERE systems.source_id = source.id AND systems.system_id = ANY(%(system_ids)s::text[])
                  ))
            ), semantic AS (
                SELECT id, 1 - (embedding <=> %(embedding)s::halfvec) AS semantic_score
                FROM scoped WHERE embedding IS NOT NULL ORDER BY embedding <=> %(embedding)s::halfvec LIMIT %(candidate_limit)s
            ), lexical AS (
                SELECT id, ts_rank_cd(search_vector, websearch_to_tsquery('english', %(query)s)) AS lexical_score
                FROM scoped WHERE search_vector @@ websearch_to_tsquery('english', %(query)s)
                ORDER BY lexical_score DESC LIMIT %(candidate_limit)s
            )
            SELECT scoped.*, COALESCE(semantic.semantic_score, 0) AS semantic_score, COALESCE(lexical.lexical_score, 0) AS lexical_score
            FROM scoped JOIN (SELECT id FROM semantic UNION SELECT id FROM lexical) candidate ON candidate.id = scoped.id
            LEFT JOIN semantic ON semantic.id = scoped.id LEFT JOIN lexical ON lexical.id = scoped.id
        """, {
            "scope_id": scope_id,
            "source_id": source_id or None,
            "system_ids": system_ids,
            "document_type": filters.get("documentType", ""),
            "lifecycle_status": filters.get("lifecycleStatus", ""),
            "source_date": filters.get("sourceDate", ""),
            "embedding": self._vector(embedding),
            "query": query,
            "candidate_limit": candidate_limit,
        })

    def read_operational_data(
        self,
        *,
        dataset: str,
        scope_id: str,
        filters: list[dict[str, str]],
        limit: int,
    ) -> list[dict[str, Any]]:
        """Read a safe reporting projection through fixed SQL templates only."""
        filter_values = {str(item.get("field")): str(item.get("value")) for item in filters}
        templates = {
            "evidence_sources": ("""
                SELECT source.id, source.title, source.original_filename, source.status, source.created_at, source.updated_at
                FROM evidence_sources source
                WHERE source.scope_id = %(scope_id)s
                  AND (%(status)s = '' OR source.status = %(status)s)
                  AND (%(system_id)s = '' OR EXISTS (
                      SELECT 1 FROM evidence_source_systems systems
                      WHERE systems.source_id = source.id AND systems.system_id = %(system_id)s
                  ))
                ORDER BY source.updated_at DESC LIMIT %(limit)s
            """, {"status", "systemId"}),
            "ingestion_jobs": ("""
                SELECT job.id, job.source_id, source.original_filename, job.status, job.stage, job.attempts,
                       job.record_count, job.chunk_count, job.error_count, job.error_message, job.updated_at, job.completed_at
                FROM evidence_ingestion_jobs job
                JOIN evidence_sources source ON source.id = job.source_id
                WHERE source.scope_id = %(scope_id)s
                  AND (%(source_id)s = '' OR job.source_id::text = %(source_id)s)
                  AND (%(status)s = '' OR job.status = %(status)s)
                ORDER BY job.updated_at DESC LIMIT %(limit)s
            """, {"sourceId", "status"}),
            "events": ("""
                SELECT event.occurred_at, event.event_type, event.message, event.system_id, source.original_filename
                FROM evidence_events event
                JOIN evidence_sources source ON source.id = event.source_id
                WHERE source.scope_id = %(scope_id)s
                  AND (%(source_id)s = '' OR event.source_id::text = %(source_id)s)
                  AND (%(system_id)s = '' OR event.system_id = %(system_id)s)
                  AND (%(event_type)s = '' OR event.event_type = %(event_type)s)
                ORDER BY event.occurred_at DESC LIMIT %(limit)s
            """, {"sourceId", "systemId", "eventType"}),
            "metrics": ("""
                SELECT metric.observed_at, metric.metric_name, metric.metric_value, metric.system_id,
                       metric.source_name, metric.unit, source.original_filename
                FROM evidence_metric_samples metric
                JOIN evidence_sources source ON source.id = metric.source_id
                WHERE source.scope_id = %(scope_id)s
                  AND (%(source_id)s = '' OR metric.source_id::text = %(source_id)s)
                  AND (%(system_id)s = '' OR metric.system_id = %(system_id)s)
                  AND (%(metric_name)s = '' OR metric.metric_name = %(metric_name)s)
                ORDER BY metric.observed_at DESC LIMIT %(limit)s
            """, {"sourceId", "systemId", "metricName"}),
        }
        template = templates.get(dataset)
        if template is None:
            raise ValueError("Unsupported operational data dataset.")
        sql, allowed_filters = template
        unsupported = set(filter_values) - allowed_filters
        if unsupported:
            raise ValueError(f"Unsupported filters for {dataset}: {', '.join(sorted(unsupported))}.")
        return self._rows(sql, {
            "scope_id": scope_id,
            "source_id": filter_values.get("sourceId", ""),
            "system_id": filter_values.get("systemId", ""),
            "status": filter_values.get("status", ""),
            "event_type": filter_values.get("eventType", ""),
            "metric_name": filter_values.get("metricName", ""),
            "limit": max(1, min(100, int(limit))),
        })

    def insert_events(self, rows: list[dict[str, Any]]) -> None:
        self._insert_many("""INSERT INTO evidence_events (id, source_id, source_row, occurred_at, event_type, message, system_id, metadata)
            VALUES (%(id)s, %(source_id)s, %(source_row)s, %(occurred_at)s, %(event_type)s, %(message)s, %(system_id)s, %(metadata)s)
            ON CONFLICT (source_id, source_row) DO NOTHING""", rows, ("metadata",))

    def insert_metrics(self, rows: list[dict[str, Any]]) -> None:
        self._insert_many("""INSERT INTO evidence_metric_samples (id, source_id, source_row, observed_at, metric_name, metric_value, system_id, source_name, unit, tags)
            VALUES (%(id)s, %(source_id)s, %(source_row)s, %(observed_at)s, %(metric_name)s, %(metric_value)s, %(system_id)s, %(source_name)s, %(unit)s, %(tags)s)
            ON CONFLICT (source_id, source_row) DO NOTHING""", rows, ("tags",))

    def create_promotion(self, promotion: dict[str, Any]) -> dict[str, Any]:
        return self._row("""INSERT INTO evidence_memory_promotions (id, source_id, user_id, scope_id, memory_job_id, memory_type, draft, selected_references)
            VALUES (%(id)s, %(source_id)s, %(user_id)s, %(scope_id)s, %(memory_job_id)s, %(memory_type)s, %(draft)s, %(selected_references)s) RETURNING *""", {**promotion, "draft": self._json(promotion["draft"]), "selected_references": self._json(promotion["selected_references"])})

    def promotion(self, promotion_id: UUID, scope_id: str) -> dict[str, Any] | None:
        return self._row("SELECT * FROM evidence_memory_promotions WHERE id = %s AND scope_id = %s", (promotion_id, scope_id))

    def promotion_for_memory_job(self, memory_job_id: UUID, scope_id: str) -> dict[str, Any] | None:
        """Return the promotion audit row that queued a memory pipeline job."""
        return self._row("""
            SELECT * FROM evidence_memory_promotions
            WHERE memory_job_id = %s AND scope_id = %s
            ORDER BY created_at DESC
            LIMIT 1
        """, (memory_job_id, scope_id))

    def insert_memory_evidence_links(self, links: list[dict[str, Any]]) -> None:
        """Persist exact original passage provenance for reusable learning."""
        self._insert_many("""
            INSERT INTO long_term_memory_evidence_links
                (memory_id, source_id, chunk_id, promotion_id, citation_label)
            VALUES
                (%(memory_id)s, %(source_id)s, %(chunk_id)s, %(promotion_id)s, %(citation_label)s)
            ON CONFLICT (memory_id, source_id, citation_label) DO NOTHING
        """, links, ())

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

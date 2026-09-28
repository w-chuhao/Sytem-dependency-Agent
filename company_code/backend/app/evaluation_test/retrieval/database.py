"""Scope-safe Postgres setup and teardown for the retrieval benchmark."""

from typing import Any, Callable
from uuid import UUID, uuid5

from ...core.postgres import postgres_connection


EVALUATION_DB_NAMESPACE = UUID("0d1cfd6e-cfa1-45f3-bd4a-3490583708a3")
REQUIRED_TABLES = (
    "long_term_memories",
    "long_term_memory_ingestion_jobs",
    "long_term_memory_sources",
    "long_term_memory_chunks",
    "long_term_memory_pipeline_evaluations",
)


class RetrievalEvaluationDatabase:
    """Own benchmark SQL and refuse operations outside evaluation scopes."""

    def __init__(self, connection_factory: Callable[[], Any] = postgres_connection):
        self.connection_factory = connection_factory

    def validate_schema(self, expected_dimensions: int) -> dict[str, Any]:
        """Validate required tables, pgvector, and configured vector width."""
        with self.connection_factory() as connection:
            extension = connection.execute("SELECT extversion FROM pg_extension WHERE extname = 'vector'").fetchone()
            rows = connection.execute(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public' AND table_name = ANY(%s)
                """,
                (list(REQUIRED_TABLES),),
            ).fetchall()
            dimension_row = connection.execute(
                """
                SELECT format_type(attribute.atttypid, attribute.atttypmod) AS vector_type
                FROM pg_attribute AS attribute
                JOIN pg_class AS relation ON relation.oid = attribute.attrelid
                WHERE relation.relname = 'long_term_memories'
                  AND attribute.attname = 'embedding'
                  AND NOT attribute.attisdropped
                """
            ).fetchone()

        found_tables = {
            str(row.get("table_name") if isinstance(row, dict) else row[0])
            for row in rows
        }
        missing = sorted(set(REQUIRED_TABLES) - found_tables)
        if not extension:
            raise RuntimeError("Postgres extension 'vector' is not installed.")
        if missing:
            raise RuntimeError(f"Postgres retrieval schema is missing tables: {', '.join(missing)}")
        vector_type = str(
            dimension_row.get("vector_type") if isinstance(dimension_row, dict) else dimension_row[0]
        )
        expected_type = f"halfvec({int(expected_dimensions)})" if expected_dimensions > 2000 else f"vector({int(expected_dimensions)})"
        if vector_type != expected_type:
            raise RuntimeError(f"Database embedding column is {vector_type}; expected {expected_type}.")
        return {"pgvector": True, "tables": sorted(found_tables), "vectorType": vector_type}

    def seed(self, scope_id: str, memories: list[dict[str, Any]]) -> None:
        """Insert active memories and one searchable chunk per memory."""
        scope_id = self._required_scope(scope_id)
        with self.connection_factory() as connection:
            for memory in memories:
                memory_id = UUID(str(memory["memoryId"]))
                job_id = uuid5(EVALUATION_DB_NAMESPACE, f"job:{memory_id}")
                source_id = uuid5(EVALUATION_DB_NAMESPACE, f"source:{memory_id}")
                chunk_id = uuid5(EVALUATION_DB_NAMESPACE, f"chunk:{memory_id}")
                embedding = self._vector(memory.get("embedding") or [])
                details = memory.get("details") or {}
                evidence = [{"type": "retrieval_evaluation", "scopeId": scope_id}]
                embedding_text = self._embedding_text(memory)

                connection.execute(
                    """
                    INSERT INTO long_term_memories (
                        id, user_id, scope_id, memory_type, title, summary, details,
                        system_ids, source_event_ids, evidence_references, confidence,
                        status, embedding_text, embedding_provider, embedding_model,
                        embedding, embedding_updated_at
                    ) VALUES (
                        %(id)s, %(user_id)s, %(scope_id)s, %(memory_type)s, %(title)s,
                        %(summary)s, %(details)s, %(system_ids)s, ARRAY[]::uuid[],
                        %(evidence)s, 0.90, 'active', %(embedding_text)s, 'ai',
                        %(embedding_model)s, %(embedding)s::halfvec, now()
                    )
                    """,
                    {
                        "id": memory_id,
                        "user_id": "retrieval-evaluation",
                        "scope_id": scope_id,
                        "memory_type": memory["memoryType"],
                        "title": memory["title"],
                        "summary": memory["summary"],
                        "details": self._json(details),
                        "system_ids": memory.get("systemIds") or [],
                        "evidence": self._json(evidence),
                        "embedding_text": embedding_text,
                        "embedding_model": memory.get("embeddingModel") or "",
                        "embedding": embedding,
                    },
                )
                connection.execute(
                    """
                    INSERT INTO long_term_memory_ingestion_jobs (
                        id, user_id, scope_id, memory_id, status, stage, attempts,
                        max_attempts, proposal, config, completed_at
                    ) VALUES (
                        %(id)s, 'retrieval-evaluation', %(scope_id)s, %(memory_id)s,
                        'completed', 'evaluation', 1, 1, %(proposal)s, %(config)s, now()
                    )
                    """,
                    {
                        "id": job_id,
                        "scope_id": scope_id,
                        "memory_id": memory_id,
                        "proposal": self._json({"fixtureMemoryId": str(memory_id)}),
                        "config": self._json({"evaluation": True}),
                    },
                )
                connection.execute(
                    """
                    INSERT INTO long_term_memory_sources (
                        id, job_id, user_id, scope_id, source_type, source_text,
                        raw_payload, source_event_ids
                    ) VALUES (
                        %(id)s, %(job_id)s, 'retrieval-evaluation', %(scope_id)s,
                        'retrieval_evaluation', %(source_text)s, %(raw_payload)s,
                        ARRAY[]::uuid[]
                    )
                    """,
                    {
                        "id": source_id,
                        "job_id": job_id,
                        "scope_id": scope_id,
                        "source_text": memory["chunkText"],
                        "raw_payload": self._json({"fixtureMemoryId": str(memory_id)}),
                    },
                )
                connection.execute(
                    """
                    INSERT INTO long_term_memory_chunks (
                        id, job_id, source_id, memory_id, user_id, scope_id,
                        chunk_index, chunk_text, token_count, metadata,
                        embedding_provider, embedding_model, embedding,
                        embedding_updated_at
                    ) VALUES (
                        %(id)s, %(job_id)s, %(source_id)s, %(memory_id)s,
                        'retrieval-evaluation', %(scope_id)s, 0, %(chunk_text)s,
                        %(token_count)s, %(metadata)s, 'ai', %(embedding_model)s,
                        %(embedding)s::halfvec, now()
                    )
                    """,
                    {
                        "id": chunk_id,
                        "job_id": job_id,
                        "source_id": source_id,
                        "memory_id": memory_id,
                        "scope_id": scope_id,
                        "chunk_text": memory["chunkText"],
                        "token_count": len(str(memory["chunkText"]).split()),
                        "metadata": self._json({"evaluation": True}),
                        "embedding_model": memory.get("embeddingModel") or "",
                        "embedding": embedding,
                    },
                )

    def cleanup(self, scope_id: str) -> None:
        """Delete only rows owned by the requested evaluation scope."""
        scope_id = self._required_scope(scope_id)
        with self.connection_factory() as connection:
            connection.execute("DELETE FROM long_term_memory_pipeline_evaluations WHERE job_id IN (SELECT id FROM long_term_memory_ingestion_jobs WHERE scope_id = %s)", (scope_id,))
            connection.execute("DELETE FROM long_term_memory_chunks WHERE scope_id = %s", (scope_id,))
            connection.execute("DELETE FROM long_term_memory_sources WHERE scope_id = %s", (scope_id,))
            connection.execute("DELETE FROM long_term_memory_ingestion_jobs WHERE scope_id = %s", (scope_id,))
            connection.execute("DELETE FROM long_term_memories WHERE scope_id = %s", (scope_id,))

    def _required_scope(self, scope_id: str) -> str:
        normalized = str(scope_id or "").strip()
        if not normalized.startswith("retrieval-eval-"):
            raise ValueError("Refusing database operation outside a retrieval-eval-* scope.")
        return normalized

    def _embedding_text(self, memory: dict[str, Any]) -> str:
        return "\n".join(
            [
                f"type: {memory['memoryType']}",
                f"title: {memory['title']}",
                f"summary: {memory['summary']}",
                f"chunk: {memory['chunkText']}",
            ]
        )

    def _json(self, value: Any) -> Any:
        try:
            from psycopg.types.json import Jsonb
        except ImportError:
            return value
        return Jsonb(value)

    def _vector(self, values: list[float]) -> str:
        if not values:
            raise ValueError("Evaluation memories require embeddings before seeding.")
        return "[" + ",".join(str(float(value)) for value in values) + "]"

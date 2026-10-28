"""Transactional replacement and resumable checkpoints for operator RAG refresh."""

from contextlib import contextmanager
import json

from ..core.postgres import postgres_connection


class EvidenceRefreshRepository:
    def __init__(self, connection_factory=postgres_connection):
        self.connection_factory = connection_factory

    def sources(self, scope_id, source_id=None):
        with self.connection_factory() as connection:
            connection.execute("SET TRANSACTION READ ONLY")
            return connection.execute("""
                SELECT s.*, c.slug AS category_slug FROM evidence_sources s
                JOIN evidence_categories c ON c.id = s.category_id
                WHERE s.scope_id = %s AND s.status = 'active'
                  AND (%s::uuid IS NULL OR s.id = %s::uuid)
                  AND c.slug IN ('incident_report', 'system_profile', 'general_document')
                ORDER BY s.id
            """, (scope_id, source_id, source_id)).fetchall()

    @contextmanager
    def locked(self, source_id, scope_id):
        """Serialize refreshes; source lock blocks status changes during preparation."""
        with self.connection_factory() as connection:
            connection.execute("SET LOCAL lock_timeout = '5s'")
            locked = connection.execute("SELECT pg_try_advisory_lock(hashtextextended(%s, 0)) AS acquired",
                                        ("rag-refresh:" + str(source_id),)).fetchone()["acquired"]
            if not locked:
                raise ValueError("Another refresh is already running for this source.")
            source = connection.execute("SELECT * FROM evidence_sources WHERE id = %s AND scope_id = %s FOR UPDATE",
                                        (source_id, scope_id)).fetchone()
            if not source or source["status"] != "active":
                raise ValueError("Source is no longer active in the selected scope.")
            busy = connection.execute("SELECT 1 FROM evidence_ingestion_jobs WHERE source_id = %s AND status IN ('queued', 'processing') LIMIT 1",
                                      (source_id,)).fetchone()
            if busy:
                raise ValueError("Source has unfinished ingestion; finish it before refresh.")
            # Closing this dedicated connection releases its session advisory lock.
            yield connection, source

    @staticmethod
    def chunks(connection, source_id):
        return connection.execute("SELECT *, embedding::text AS embedding FROM evidence_chunks WHERE source_id = %s ORDER BY chunk_index",
                                  (source_id,)).fetchall()

    @staticmethod
    def parents(connection, source_id):
        return connection.execute("SELECT * FROM evidence_chunk_parents WHERE source_id = %s ORDER BY parent_index",
                                  (source_id,)).fetchall()

    @staticmethod
    def assert_replaceable(connection, source, removed, *, lock=True):
        if not removed:
            return
        # References embedded in JSON have no FK. Freeze their writers until the
        # source swap commits, including mixed-source promotions and queued jobs.
        if lock:
            connection.execute("LOCK TABLE evidence_memory_promotions, long_term_memory_ingestion_jobs IN SHARE ROW EXCLUSIVE MODE")
        # Lock referenced rows before checking, so a concurrent FK insertion cannot
        # race the check and be silently nulled by ON DELETE SET NULL.
        if lock:
            connection.execute("SELECT id FROM evidence_chunks WHERE id = ANY(%s::uuid[]) FOR UPDATE", (removed,)).fetchall()
        links = connection.execute("SELECT 1 FROM long_term_memory_evidence_links WHERE chunk_id = ANY(%s::uuid[]) LIMIT 1",
                                   (removed,)).fetchone()
        promotions = connection.execute("""SELECT 1 FROM evidence_memory_promotions
            WHERE source_id = %s OR selected_references::text LIKE %s LIMIT 1""",
                                        (source["id"], "%" + str(source["id"]) + "%")).fetchone()
        jobs = connection.execute("""SELECT 1 FROM long_term_memory_ingestion_jobs
            WHERE scope_id = %s AND proposal::text LIKE %s LIMIT 1""",
                                  (source["scope_id"], "%" + str(source["id"]) + "%")).fetchone()
        if links or promotions or jobs:
            raise ValueError("Changed chunks have memory/promotion references. Source left unchanged; citation review is required.")

    @staticmethod
    def assert_dimensions(connection, dimensions):
        row = connection.execute("""SELECT format_type(atttypid, atttypmod) AS kind FROM pg_attribute
            WHERE attrelid = 'evidence_chunks'::regclass AND attname = 'embedding' AND NOT attisdropped""").fetchone()
        if not row or row["kind"] != f"halfvec({dimensions})":
            raise ValueError("Embedding dimensions differ from the Postgres schema; a separate vector migration is required.")

    @staticmethod
    def replace(connection, source, chunks, parents, state):
        source_id = source["id"]
        ids = [c["id"] for c in chunks]
        connection.execute("DELETE FROM evidence_chunks WHERE source_id = %s AND NOT (id = ANY(%s::uuid[]))", (source_id, ids))
        # Move retained indices out of the way before assigning their new order.
        connection.execute("UPDATE evidence_chunks SET chunk_index = -chunk_index - 1, parent_id = NULL WHERE source_id = %s", (source_id,))
        connection.execute("DELETE FROM evidence_chunk_parents WHERE source_id = %s", (source_id,))
        for parent in parents:
            connection.execute("""INSERT INTO evidence_chunk_parents (id, source_id, parent_index, parent_text, metadata)
                VALUES (%(id)s, %(source_id)s, %(parent_index)s, %(parent_text)s, %(metadata)s::jsonb)""",
                               {**parent, "metadata": json.dumps(parent["metadata"])})
        for chunk in chunks:
            connection.execute("""INSERT INTO evidence_chunks
                (id, source_id, chunk_index, chunk_text, citation_label, token_count, metadata, embedding_provider, embedding_model, embedding, parent_id)
                VALUES (%(id)s, %(source_id)s, %(chunk_index)s, %(chunk_text)s, %(citation_label)s, %(token_count)s,
                    %(metadata)s::jsonb, %(embedding_provider)s, %(embedding_model)s, %(embedding)s::halfvec, %(parent_id)s)
                ON CONFLICT (id) DO UPDATE SET chunk_index = EXCLUDED.chunk_index, metadata = EXCLUDED.metadata,
                    token_count = EXCLUDED.token_count,
                    embedding_provider = EXCLUDED.embedding_provider, embedding_model = EXCLUDED.embedding_model,
                    embedding = EXCLUDED.embedding, parent_id = EXCLUDED.parent_id
            """, {**chunk, "parent_id": chunk.get("parent_id"), "metadata": json.dumps(chunk["metadata"]),
                   "embedding": json.dumps(chunk["embedding"])})
        EvidenceRefreshRepository.checkpoint(connection, source_id, state)

    @staticmethod
    def checkpoint(connection, source_id, state):
        connection.execute("""UPDATE evidence_sources SET metadata = jsonb_set(metadata, '{ragRefresh}', %s::jsonb), updated_at = now()
            WHERE id = %s""", (json.dumps(state), source_id))

    @staticmethod
    def projection_rows(connection, source_id):
        return connection.execute("""
            SELECT ch.id, ch.source_id, ch.chunk_text, ch.embedding::text AS embedding,
                s.scope_id, s.original_filename,
                COALESCE(NULLIF(s.metadata->>'documentType', ''), c.slug) AS document_type,
                COALESCE(NULLIF(s.metadata->>'lifecycleStatus', ''), s.status) AS lifecycle_status,
                COALESCE(s.metadata->>'sourceDate', '') AS source_date,
                ARRAY(SELECT system_id FROM evidence_source_systems WHERE source_id = s.id ORDER BY system_id) AS system_ids
            FROM evidence_chunks ch JOIN evidence_sources s ON s.id = ch.source_id
            JOIN evidence_categories c ON c.id = s.category_id
            WHERE s.id = %s AND s.status = 'active' ORDER BY ch.chunk_index
        """, (source_id,)).fetchall()

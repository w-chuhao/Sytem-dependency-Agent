"""Refresh each document transactionally, then reconcile its search projection."""

from collections import defaultdict, deque
from datetime import datetime, timezone
import json
import math
from uuid import UUID, uuid4

from ....repositories.evidence_refresh_repository import EvidenceRefreshRepository
from ..chunk_hierarchy import EvidenceChunkHierarchy
from ..document_review import typed_chunks, review_digest
from .policy import action_for, chunk_identity, digest, versions
from .preparation import StoredDocumentPreparation, atomic_json
from .projection import RefreshProjection


def vector(value, dimensions):
    values = json.loads(value) if isinstance(value, str) else value
    if not isinstance(values, list) or len(values) != dimensions or any(not math.isfinite(float(v)) for v in values):
        raise ValueError("Embedding is missing, non-finite, or has the wrong dimensions.")
    return [float(v) for v in values]


def citation(filename, index, metadata):
    details = [filename]
    for key, label in (("pageNumbers", "p."), ("slideNumbers", "slide"), ("tableNumbers", "table")):
        if metadata.get(key):
            details.append(label + " " + ", ".join(map(str, metadata[key])))
    if metadata.get("headings"):
        details.append(" > ".join(map(str, metadata["headings"])))
    if len(details) == 1:
        details.append(f"item {index + 1}")
    return " 路 ".join(details)


class RagRefreshService:
    def __init__(self, settings, repository=None, preparation=None, projection=None, embedding_factory=None):
        self.settings = settings
        self.repository = repository or EvidenceRefreshRepository()
        self.preparation = preparation or StoredDocumentPreparation(settings)
        self.projection = projection or RefreshProjection(settings)
        self.embedding_factory = embedding_factory
        self.embedding_client = None
        self.versions = versions(settings)

    def _embed(self, text):
        if self.embedding_client is None:
            if self.embedding_factory is None:
                from ...ai_model import AIEmbeddingClient
                self.embedding_client = AIEmbeddingClient()
            else:
                self.embedding_client = self.embedding_factory()
        try:
            result = self.embedding_client.embed_text(text, "RAG refresh embedding")
        except Exception as error:
            raise RuntimeError("Embedding request failed; completed vectors are cached. Check provider availability and retry.") from error
        return vector(result, self.settings.ai_embedding_dimensions)

    def plan(self, source, *, reindex=False):
        action = action_for(source, self.versions, reindex=reindex)
        count = self.projection.inspect(source)
        state = (source.get("metadata") or {}).get("ragRefresh") or {}
        if action == "unchanged" and count != state.get("chunkCount"):
            action = "reindex"
        if action == "rechunk":
            self.preparation.source_path(source)
        return action

    def _records(self, source, old_chunks, action):
        if action == "reembed":
            return [{"text": c["chunk_text"], "token_count": c["token_count"], "metadata": c["metadata"]} for c in old_chunks]
        return typed_chunks(self.preparation.prepare(source, self.versions), source)

    def _make_chunks(self, source, old_chunks, records):
        old_by_key = defaultdict(deque)
        for old in old_chunks:
            old_by_key[chunk_identity(old["chunk_text"], old["metadata"])].append(old)
        previous = (source.get("metadata") or {}).get("ragRefresh") or {}
        same_embeddings = (previous.get("versions") or {}).get("embedding") == self.versions["embedding"]
        chunks = []
        for index, record in enumerate(records):
            text, metadata = record["text"], record["metadata"]
            if not text.strip():
                raise ValueError("Prepared chunk is empty; source left unchanged.")
            candidates = old_by_key[chunk_identity(text, metadata)]
            old = candidates.popleft() if candidates else None
            # Text-identical/location-identical chunks keep IDs and citation labels.
            chunks.append({"id": old["id"] if old else uuid4(), "source_id": source["id"],
                           "chunk_index": index, "chunk_text": text, "metadata": metadata,
                           "citation_label": old["citation_label"] if old else citation(source["original_filename"], index, metadata),
                           "token_count": record["token_count"], "embedding_provider": "configured",
                           "embedding_model": self.settings.ai_embedding_model,
                           "embedding": vector(old["embedding"], self.settings.ai_embedding_dimensions) if old and same_embeddings else None})
        if not chunks:
            raise ValueError("Preparation returned no chunks; source left unchanged.")
        return chunks

    def _fill_embeddings(self, source, chunks):
        # Per-chunk cache makes interruption during a large document resumable.
        directory = self.preparation.directory(source) / "embeddings"
        for chunk in chunks:
            if chunk["embedding"] is not None:
                continue
            key = digest({"text": chunk["metadata"].get("embeddingText", chunk["chunk_text"]), "embedding": self.versions["embedding"]})
            path = directory / (key + ".json")
            if path.exists():
                chunk["embedding"] = vector(json.loads(path.read_text(encoding="utf-8")), self.settings.ai_embedding_dimensions)
            else:
                chunk["embedding"] = self._embed(chunk["metadata"].get("embeddingText", chunk["chunk_text"]))
                atomic_json(path, chunk["embedding"])

    def apply_source(self, source, *, reindex=False):
        with self.repository.locked(source["id"], source["scope_id"]) as (connection, source):
            action = self.plan(source, reindex=reindex)
            if action == "unchanged":
                return {"sourceId": str(source["id"]), "action": action, "status": "skipped"}
            self.repository.assert_dimensions(connection, self.settings.ai_embedding_dimensions)
            old_chunks = self.repository.chunks(connection, source["id"])
            state = dict((source.get("metadata") or {}).get("ragRefresh") or {})
            if action in {"rechunk", "reembed"}:
                records = self._records(source, old_chunks, action)
                chunks = self._make_chunks(source, old_chunks, records)
                new_ids = {str(c["id"]) for c in chunks}
                removed = [c["id"] for c in old_chunks if str(c["id"]) not in new_ids]
                self.repository.assert_replaceable(connection, source, removed, lock=False)
                backup = self.preparation.backup(source, old_chunks, self.repository.parents(connection, source["id"]))
                self._fill_embeddings(source, chunks)
                self.repository.assert_replaceable(connection, source, removed)
                parents = EvidenceChunkHierarchy().build(UUID(str(source["id"])), chunks)
                state.update({"versions": self.versions, "documentReviewDigest": review_digest(source), "chunkCount": len(chunks), "backupPath": backup,
                              "changedChunkIds": [str(value) for value in removed], "projectionPending": True,
                              "updatedAt": datetime.now(timezone.utc).isoformat()})
                self.repository.replace(connection, source, chunks, parents, state)
            else:
                state.update({"projectionPending": True, "chunkCount": len(old_chunks)})
                self.repository.checkpoint(connection, source["id"], state)
            # A failed projection must remain visibly pending and retryable after
            # the authoritative transaction has committed. Never claim rollback.
            connection.commit()
            try:
                rows = self.repository.projection_rows(connection, source["id"])
                for row in rows:
                    vector(row["embedding"], self.settings.ai_embedding_dimensions)
                self.projection.replace(source, rows)
                state.update({"projectionPending": False, "projectedAt": datetime.now(timezone.utc).isoformat()})
                self.repository.checkpoint(connection, source["id"], state)
                connection.commit()
            except Exception as error:
                raise RuntimeError("Postgres checkpoint is saved; search projection remains pending. Rerun the same command to retry.") from error
            return {"sourceId": str(source["id"]), "action": action, "status": "completed", "chunks": len(rows)}

    def run(self, *, scope_id, source_id=None, apply=False, reindex=False, emit=print):
        sources = self.repository.sources(scope_id, source_id)
        if source_id and not sources:
            raise ValueError("No active document source found for that source ID and scope.")
        failures = 0
        for source in sources:
            try:
                if apply:
                    emit(json.dumps({"sourceId": str(source["id"]), "status": "processing"}))
                result = self.apply_source(source, reindex=reindex) if apply else {
                    "sourceId": str(source["id"]), "action": self.plan(source, reindex=reindex), "status": "dry-run"}
                emit(json.dumps(result))
            except Exception as error:
                failures += 1
                # Do not print provider bodies, document text or connection strings.
                message = str(error) if type(error) in {ValueError, RuntimeError} else type(error).__name__
                emit(json.dumps({"sourceId": str(source["id"]), "status": "failed", "error": message}))
        emit(json.dumps({"sources": len(sources), "failed": failures, "apply": apply}))
        return 1 if failures else 0

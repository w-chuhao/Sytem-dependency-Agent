"""Rebuildable OpenSearch projection of active Postgres long-term memories."""

from __future__ import annotations

import json
import logging
from typing import Any
from urllib.error import HTTPError
from urllib.parse import quote
from uuid import UUID

from ....core.config import get_settings
from ....repositories.long_term_memory_repository import LongTermMemoryRepository
from ...evidence.opensearch_trial import OpenSearchEvidenceIndex


logger = logging.getLogger(__name__)


class OpenSearchMemoryIndex(OpenSearchEvidenceIndex):
    """Use the evidence index's verified HTTP/TLS transport with a separate mapping."""

    def __init__(self, settings: Any):
        super().__init__(settings)
        self.index = str(settings.opensearch_memory_index)
        if not self.index or any(char not in "abcdefghijklmnopqrstuvwxyz0123456789_-" for char in self.index):
            raise ValueError("OPENSEARCH_MEMORY_INDEX must use lowercase letters, digits, '_' or '-'.")

    def ensure_index(self) -> None:
        path = "/" + quote(self.index, safe="")
        try:
            self._request("HEAD", path)
            return
        except HTTPError as error:
            if error.code != 404:
                raise
        mapping = {"settings": {"index": {"knn": True}}, "mappings": {"dynamic": "strict", "properties": {
            "scopeId": {"type": "keyword"}, "memoryId": {"type": "keyword"},
            "chunkId": {"type": "keyword"}, "systemIds": {"type": "keyword"},
            "memoryType": {"type": "keyword"}, "chunkText": {"type": "text"},
            "embedding": {"type": "knn_vector", "dimension": self.dimensions,
                          "method": {"name": "hnsw", "engine": "faiss", "space_type": "cosinesimil"}},
        }}}
        try:
            self._request("PUT", path, mapping)
        except HTTPError as error:
            if error.code != 400 or b"resource_already_exists_exception" not in error.read():
                raise

    def index_chunks(self, rows: list[dict[str, Any]]) -> int:
        if not rows:
            return 0
        lines = []
        for row in rows:
            embedding = json.loads(row["embedding"]) if isinstance(row["embedding"], str) else row["embedding"]
            if len(embedding) != self.dimensions:
                raise ValueError("Memory chunk embedding dimensions do not match the OpenSearch index.")
            lines.append(json.dumps({"index": {"_id": str(row["id"])}}))
            lines.append(json.dumps({
                "scopeId": row["scope_id"], "memoryId": str(row["memory_id"]),
                "chunkId": str(row["id"]), "systemIds": row.get("system_ids") or [],
                "memoryType": row.get("memory_type") or "", "chunkText": row["chunk_text"],
                "embedding": embedding,
            }))
        response = self._request("POST", f"/{quote(self.index, safe='')}/_bulk", "\n".join(lines) + "\n", ndjson=True)
        if response.get("errors"):
            raise RuntimeError("OpenSearch memory bulk indexing reported item failures.")
        return len(rows)

    def delete_memory(self, memory_id: UUID) -> None:
        """Delete all projected chunks when a memory leaves the active state."""
        try:
            self._request("POST", f"/{quote(self.index, safe='')}/_delete_by_query?refresh=true", {
                "query": {"term": {"memoryId": str(memory_id)}}
            })
        except HTTPError as error:
            if error.code != 404:
                raise

    def reconcile_inactive(self, repository: LongTermMemoryRepository) -> int:
        """Remove stale projected chunks after missed status updates or expiry."""
        removed = 0
        after = None
        path = f"/{quote(self.index, safe='')}/_search"
        while True:
            body: dict[str, Any] = {"size": 200, "_source": ["chunkId"],
                                    "sort": [{"chunkId": "asc"}], "query": {"match_all": {}}}
            if after:
                body["search_after"] = [after]
            hits = self._request("POST", path, body).get("hits", {}).get("hits", [])
            if not hits:
                return removed
            ids = [UUID(hit["_source"]["chunkId"]) for hit in hits]
            valid = repository.active_chunk_ids(ids)
            stale = [hit["_id"] for hit, chunk_id in zip(hits, ids) if chunk_id not in valid]
            if stale:
                lines = []
                for chunk_id in stale:
                    lines.append(json.dumps({"delete": {"_id": chunk_id}}))
                response = self._request("POST", f"/{quote(self.index, safe='')}/_bulk",
                                         "\n".join(lines) + "\n", ndjson=True)
                if response.get("errors"):
                    raise RuntimeError("OpenSearch memory reconciliation reported delete failures.")
                removed += len(stale)
            after = hits[-1]["sort"][0]

    def search_candidates(self, *, query: str, embedding: list[float], scope_id: str,
                          system_ids: list[str], limit: int) -> list[dict[str, Any]]:
        clauses: list[dict[str, Any]] = [{"term": {"scopeId": scope_id}}]
        if system_ids:
            clauses.append({"terms": {"systemIds": system_ids}})
        size = max(1, min(100, limit))
        path = f"/{quote(self.index, safe='')}/_search"
        lexical = self._request("POST", path, {"size": size, "_source": False,
            "query": {"bool": {"must": [{"match": {"chunkText": query}}], "filter": clauses}}})
        semantic = self._request("POST", path, {"size": size, "_source": False,
            "query": {"knn": {"embedding": {"vector": embedding, "k": size,
                                     "filter": {"bool": {"filter": clauses}}}}}})
        candidates: dict[str, dict[str, Any]] = {}
        for kind, response in (("lexical", lexical), ("semantic", semantic)):
            for rank, hit in enumerate(response.get("hits", {}).get("hits", []), 1):
                item = candidates.setdefault(str(hit["_id"]), {"id": str(hit["_id"]),
                    "lexical_score": 0.0, "semantic_score": 0.0, "fusion_score": 0.0})
                item[f"{kind}_score"] = float(hit.get("_score") or 0.0)
                item["fusion_score"] += 1 / (60 + rank)
        return sorted(candidates.values(), key=lambda item: (-item["fusion_score"], item["id"]))


def project_memory(repository: LongTermMemoryRepository, memory_id: UUID, status: str) -> None:
    """Best-effort projection; a failed write is repaired by backfill."""
    settings = get_settings()
    if not settings.opensearch_url:
        return
    try:
        index = OpenSearchMemoryIndex(settings)
        if status == "active":
            rows = repository.active_chunk_rows(memory_id=memory_id)
            if rows:
                index.ensure_index()
                index.index_chunks(rows)
            else:
                index.delete_memory(memory_id)
        else:
            index.delete_memory(memory_id)
    except Exception:
        logger.exception("OpenSearch memory projection failed for %s; run memory backfill to repair it", memory_id)


def backfill_memories(repository: LongTermMemoryRepository | None = None,
                      index: OpenSearchMemoryIndex | None = None, *, apply: bool = False) -> int:
    """Page through active Postgres chunks without changing source records."""
    repository = repository or LongTermMemoryRepository()
    count = 0
    after_id = None
    if apply:
        index = index or OpenSearchMemoryIndex(get_settings())
        index.ensure_index()
    while rows := repository.active_chunk_rows(after_id=after_id):
        if apply:
            index.index_chunks(rows)
        count += len(rows)
        after_id = rows[-1]["id"]
    if apply:
        index.reconcile_inactive(repository)
    return count

"""Optional OpenSearch projection of Postgres-owned evidence chunks."""

from __future__ import annotations

import base64
import json
import logging
import ssl
from typing import Any
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen


logger = logging.getLogger(__name__)


class OpenSearchEvidenceIndex:
    """Index and search evidence without making OpenSearch authoritative."""

    def __init__(self, settings: Any):
        self.url = str(settings.opensearch_url or "").rstrip("/")
        self.index = str(settings.opensearch_evidence_index)
        self.dimensions = int(settings.ai_embedding_dimensions)
        self.username = str(settings.opensearch_username or "")
        self.password = str(settings.opensearch_password or "")
        self.timeout = float(settings.opensearch_timeout_seconds)
        self.ca_cert = str(settings.opensearch_ca_cert or "")
        if not self.url.startswith(("http://", "https://")):
            raise ValueError("OPENSEARCH_URL must be an HTTP(S) URL.")
        if (self.username or self.password) and not self.url.startswith("https://"):
            raise ValueError("OpenSearch credentials require HTTPS.")
        if not self.index or any(char not in "abcdefghijklmnopqrstuvwxyz0123456789_-" for char in self.index):
            raise ValueError("OPENSEARCH_EVIDENCE_INDEX must use lowercase letters, digits, '_' or '-'.")

    def _request(self, method: str, path: str, body: Any = None, *, ndjson: bool = False) -> Any:
        data = None
        headers = {"Accept": "application/json"}
        if body is not None:
            data = body.encode("utf-8") if ndjson else json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/x-ndjson" if ndjson else "application/json"
        if self.username:
            credentials = base64.b64encode(f"{self.username}:{self.password}".encode("utf-8")).decode("ascii")
            headers["Authorization"] = f"Basic {credentials}"
        context = ssl.create_default_context(cafile=self.ca_cert or None) if self.url.startswith("https://") else None
        request = Request(self.url + path, data=data, headers=headers, method=method)
        with urlopen(request, timeout=self.timeout, context=context) as response:
            payload = response.read()
        return json.loads(payload) if payload else {}

    def ensure_index(self) -> None:
        """Create the evidence index once; never replace an existing index implicitly."""
        path = "/" + quote(self.index, safe="")
        try:
            self._request("HEAD", path)
            return
        except HTTPError as error:
            if error.code != 404:
                raise
        mapping = {
            "settings": {"index": {"knn": True}},
            "mappings": {"dynamic": "strict", "properties": {
                "scopeId": {"type": "keyword"}, "sourceId": {"type": "keyword"},
                "chunkId": {"type": "keyword"}, "systemIds": {"type": "keyword"},
                "documentType": {"type": "keyword"}, "lifecycleStatus": {"type": "keyword"},
                "sourceDate": {"type": "keyword"}, "filename": {"type": "text"},
                "chunkText": {"type": "text"},
                "embedding": {"type": "knn_vector", "dimension": self.dimensions,
                              "method": {"name": "hnsw", "engine": "faiss", "space_type": "cosinesimil"}},
            }},
        }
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
                raise ValueError("Evidence chunk embedding dimensions do not match the OpenSearch index.")
            lines.append(json.dumps({"index": {"_id": str(row["id"])}}))
            lines.append(json.dumps({
                "scopeId": row["scope_id"], "sourceId": str(row["source_id"]),
                "chunkId": str(row["id"]), "systemIds": row.get("system_ids") or [],
                "documentType": row.get("document_type") or "",
                "lifecycleStatus": row.get("lifecycle_status") or "active",
                "sourceDate": str(row.get("source_date") or ""),
                "filename": row.get("original_filename") or "",
                "chunkText": row["chunk_text"], "embedding": embedding,
            }))
        response = self._request("POST", f"/{quote(self.index, safe='')}/_bulk", "\n".join(lines) + "\n", ndjson=True)
        if response.get("errors"):
            raise RuntimeError("OpenSearch bulk indexing reported item failures.")
        return len(rows)

    def search_candidates(self, *, query: str, embedding: list[float], scope_id: str,
                          system_ids: list[str], source_id: str | None,
                          filters: dict[str, str], limit: int) -> list[dict[str, Any]]:
        """Union independently ranked BM25 and vector candidates."""
        clauses: list[dict[str, Any]] = [{"term": {"scopeId": scope_id}}]
        if source_id:
            clauses.append({"term": {"sourceId": source_id}})
        if system_ids:
            clauses.append({"terms": {"systemIds": system_ids}})
        for name, field in (("documentType", "documentType"), ("lifecycleStatus", "lifecycleStatus"), ("sourceDate", "sourceDate")):
            if filters.get(name):
                clauses.append({"term": {field: filters[name]}})
        size = max(1, min(100, int(limit)))
        lexical = self._request("POST", f"/{quote(self.index, safe='')}/_search", {
            "size": size, "_source": False,
            "query": {"bool": {"must": [{"match": {"chunkText": query}}], "filter": clauses}},
        })
        semantic = self._request("POST", f"/{quote(self.index, safe='')}/_search", {
            "size": size, "_source": False,
            "query": {"knn": {"embedding": {"vector": embedding, "k": size, "filter": {"bool": {"filter": clauses}}}}},
        })
        candidates: dict[str, dict[str, Any]] = {}
        for kind, response in (("lexical", lexical), ("semantic", semantic)):
            for rank, hit in enumerate(response.get("hits", {}).get("hits", []), 1):
                item = candidates.setdefault(str(hit["_id"]), {"id": str(hit["_id"]), "lexical_score": 0.0, "semantic_score": 0.0, "fusion_score": 0.0})
                item[f"{kind}_score"] = float(hit.get("_score") or 0.0)
                item["fusion_score"] += 1 / (60 + rank)
        return sorted(candidates.values(), key=lambda item: (-item["fusion_score"], item["id"]))


def try_index_completed_source(repository: Any, settings: Any, source_id: Any) -> None:
    """A projection failure must not roll back an already completed Postgres job."""
    if not getattr(settings, "opensearch_url", ""):
        return
    try:
        index = OpenSearchEvidenceIndex(settings)
        index.ensure_index()
        for rows in repository.active_chunks_for_source(source_id):
            index.index_chunks(rows)
    except Exception:
        logger.exception("OpenSearch evidence projection failed for source %s; run backfill to repair it", source_id)

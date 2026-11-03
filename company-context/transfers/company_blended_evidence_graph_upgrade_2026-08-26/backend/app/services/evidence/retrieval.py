"""Hybrid Postgres retrieval for citeable uploaded evidence."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from ...core.config import get_settings
from ...repositories.evidence_repository import EvidenceRepository


class EvidenceRetrievalService:
    """Combines semantic and full-text evidence candidates deterministically."""

    def __init__(self, repository: EvidenceRepository, embedding_client: Any, default_limit: int = 5, embedding_dimensions: int | None = None):
        self.repository = repository
        self.embedding_client = embedding_client
        self.default_limit = max(1, int(default_limit))
        self.embedding_dimensions = int(embedding_dimensions or get_settings().ai_embedding_dimensions)

    def search(self, *, query: str, scope_id: str, system_ids: list[str] | None = None, source_id: str | None = None, limit: int | None = None) -> list[dict[str, Any]]:
        normalized_query = " ".join(str(query or "").split())
        if not normalized_query:
            raise ValueError("query is required.")
        if source_id:
            try:
                UUID(str(source_id))
            except ValueError as error:
                raise ValueError("sourceId must be a valid UUID.") from error
        bounded_limit = max(1, min(20, int(limit or self.default_limit)))
        embedding = self.embedding_client.embed_text(normalized_query, "evidence retrieval query")
        if len(embedding) != self.embedding_dimensions:
            raise RuntimeError(f"Evidence retrieval requires {self.embedding_dimensions}-dimension embeddings; received {len(embedding)}.")
        candidates = self.repository.search_hybrid_chunks(
            scope_id=scope_id,
            query=normalized_query,
            embedding=embedding,
            system_ids=[item.strip() for item in (system_ids or []) if str(item).strip()],
            source_id=source_id,
            candidate_limit=max(bounded_limit * 4, 20),
        )
        return self._rank(candidates)[:bounded_limit]

    def _rank(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        semantic_max = max((float(row.get("semantic_score") or 0) for row in rows), default=0.0)
        lexical_max = max((float(row.get("lexical_score") or 0) for row in rows), default=0.0)
        results = []
        for row in rows:
            semantic = float(row.get("semantic_score") or 0)
            lexical = float(row.get("lexical_score") or 0)
            semantic_normalized = semantic / semantic_max if semantic_max > 0 else 0.0
            lexical_normalized = lexical / lexical_max if lexical_max > 0 else 0.0
            metadata = row.get("metadata") if isinstance(row.get("metadata"), dict) else {}
            pages = metadata.get("pageNumbers") or []
            headings = metadata.get("headings") or []
            results.append({
                "chunkId": str(row["id"]), "sourceId": str(row["source_id"]), "text": row["chunk_text"],
                "citation": row["citation_label"], "filename": metadata.get("filename") or row.get("original_filename"),
                "pageNumbers": pages, "section": " > ".join(headings),
                "tableNumbers": metadata.get("tableNumbers") or [],
                "systemIds": [str(item) for item in row.get("system_ids") or []],
                "semanticScore": semantic, "lexicalScore": lexical,
                "hybridScore": 0.6 * semantic_normalized + 0.4 * lexical_normalized,
            })
        return sorted(results, key=lambda item: item["hybridScore"], reverse=True)

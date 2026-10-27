"""OpenSearch-first hybrid retrieval with scoped Postgres citation checks."""

from __future__ import annotations

import re
import logging
from datetime import date
from typing import Any
from uuid import UUID

from ...core.config import get_settings
from ...repositories.evidence_repository import EvidenceRepository
from .opensearch_trial import OpenSearchEvidenceIndex
from .content_quality import EvidenceContentQuality


logger = logging.getLogger(__name__)


class EvidenceRetrievalService:
    """Combines semantic and full-text evidence candidates deterministically."""

    MINIMUM_SEMANTIC_SCORE = 0.30
    FILTER_FIELDS = {"documentType", "lifecycleStatus", "sourceDate"}

    def __init__(self, repository: EvidenceRepository, embedding_client: Any, default_limit: int = 5, embedding_dimensions: int | None = None):
        self.repository = repository
        self.embedding_client = embedding_client
        self.default_limit = max(1, int(default_limit))
        self.embedding_dimensions = int(embedding_dimensions or get_settings().ai_embedding_dimensions)
        self.last_search_backend = "postgres"

    def search(
        self,
        *,
        query: str,
        scope_id: str,
        system_ids: list[str] | None = None,
        source_id: str | None = None,
        filters: dict[str, str] | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        normalized_query = " ".join(str(query or "").split())
        if not normalized_query:
            raise ValueError("query is required.")
        if source_id:
            try:
                UUID(str(source_id))
            except ValueError as error:
                raise ValueError("sourceId must be a valid UUID.") from error
        normalized_filters = self._normalize_filters(filters)
        bounded_limit = max(1, min(20, int(limit or self.default_limit)))
        embedding = self.embedding_client.embed_text(normalized_query, "evidence retrieval query")
        if len(embedding) != self.embedding_dimensions:
            raise RuntimeError(f"Evidence retrieval requires {self.embedding_dimensions}-dimension embeddings; received {len(embedding)}.")
        settings = get_settings()
        use_opensearch = settings.evidence_search_backend == "opensearch" or (
            settings.evidence_search_backend == "auto" and bool(settings.opensearch_url)
        )
        if use_opensearch:
            try:
                results = self._search_opensearch(
                    normalized_query, embedding, scope_id, system_ids or [], source_id,
                    normalized_filters, bounded_limit,
                )
                self.last_search_backend = "opensearch"
                return results
            except Exception:
                logger.exception("OpenSearch evidence search failed; using Postgres fallback")
        self.last_search_backend = "postgres"
        candidates = self.repository.search_hybrid_chunks(
            scope_id=scope_id,
            query=normalized_query,
            embedding=embedding,
            system_ids=[item.strip() for item in (system_ids or []) if str(item).strip()],
            source_id=source_id,
            filters=normalized_filters,
            candidate_limit=max(bounded_limit * 4, 20),
        )
        return self._rank(candidates, normalized_query)[:bounded_limit]

    def _search_opensearch(self, query: str, embedding: list[float], scope_id: str,
                           system_ids: list[str], source_id: str | None,
                           filters: dict[str, str], limit: int) -> list[dict[str, Any]]:
        index = OpenSearchEvidenceIndex(get_settings())
        candidates = index.search_candidates(
            query=query, embedding=embedding, scope_id=scope_id,
            system_ids=system_ids, source_id=source_id, filters=filters,
            limit=max(20, limit * 4),
        )
        by_id = {item["id"]: item for item in candidates}
        rows = self.repository.active_chunks_by_ids(
            ids=[UUID(item["id"]) for item in candidates], scope_id=scope_id,
            system_ids=system_ids, source_id=source_id, filters=filters,
        )
        for row in rows:
            row.update(by_id[str(row["id"])])
        return self._rank(rows, query, fusion=True)[:limit]

    def _normalize_filters(self, filters: dict[str, str] | None) -> dict[str, str]:
        """Validate the small, backend-owned evidence filter contract."""
        if filters is None:
            return {}
        if not isinstance(filters, dict):
            raise ValueError("filters must be an object.")
        unsupported = set(filters) - self.FILTER_FIELDS
        if unsupported:
            raise ValueError(f"Unsupported evidence filters: {', '.join(sorted(unsupported))}.")
        normalized = {
            key: " ".join(str(value or "").split())
            for key, value in filters.items()
            if str(value or "").strip()
        }
        if any(len(value) > 100 for value in normalized.values()):
            raise ValueError("Evidence filter values must not exceed 100 characters.")
        source_date = normalized.get("sourceDate")
        if source_date:
            try:
                date.fromisoformat(source_date)
            except ValueError as error:
                raise ValueError("sourceDate must use YYYY-MM-DD format.") from error
        return normalized

    def _rank(self, rows: list[dict[str, Any]], query: str, *, fusion: bool = False) -> list[dict[str, Any]]:
        semantic_max = max((float(row.get("semantic_score") or 0) for row in rows), default=0.0)
        lexical_max = max((float(row.get("lexical_score") or 0) for row in rows), default=0.0)
        fusion_max = max((float(row.get("fusion_score") or 0) for row in rows), default=0.0)
        results = []
        body_keys = {}
        for row in rows:
            semantic = float(row.get("semantic_score") or 0)
            lexical = float(row.get("lexical_score") or 0)
            semantic_normalized = semantic / semantic_max if semantic_max > 0 else 0.0
            lexical_normalized = lexical / lexical_max if lexical_max > 0 else 0.0
            metadata = row.get("metadata") if isinstance(row.get("metadata"), dict) else {}
            pages = metadata.get("pageNumbers") or []
            headings = metadata.get("headings") or []
            chunk_text = str(row.get("chunk_text") or "")
            is_profile = metadata.get("chunkType") == "document_profile"
            if is_profile and not self._is_document_profile_question(query):
                continue
            if EvidenceContentQuality.is_structural_only(chunk_text, metadata):
                continue
            if EvidenceContentQuality.is_context_only(chunk_text, metadata):
                temporal = EvidenceContentQuality.DATE_OR_TIME.fullmatch(EvidenceContentQuality.body(chunk_text, metadata))
                if not temporal or not re.search(r"\b(when|date|dated|time|timestamp)\b", query, re.IGNORECASE):
                    continue
            if not fusion and not self._has_minimum_relevance(semantic, lexical):
                continue
            body_keys[str(row["id"])] = (
                metadata.get("sectionId"), tuple(headings),
                tuple(pages), tuple(metadata.get("slideNumbers") or []),
                EvidenceContentQuality.body(chunk_text, metadata).casefold(),
            )
            profile_bonus = (0.25 * fusion_max if fusion else 0.25) if is_profile and self._is_document_profile_question(query) else 0.0
            candidate_sources = []
            if semantic > 0:
                candidate_sources.append("semantic")
            if lexical > 0:
                candidate_sources.append("lexical")
            results.append({
                "chunkId": str(row["id"]), "sourceId": str(row["source_id"]), "text": chunk_text,
                "parentId": str(row["parent_id"]) if row.get("parent_id") else None,
                "citation": row["citation_label"], "filename": metadata.get("filename") or row.get("original_filename"),
                "pageNumbers": pages, "section": " > ".join(headings),
                "slideNumbers": metadata.get("slideNumbers") or [],
                "provenance": metadata.get("provenance") or [],
                "tableNumbers": metadata.get("tableNumbers") or [],
                "chunkType": metadata.get("chunkType") or "content",
                "documentProfile": metadata.get("documentProfile") or {},
                "profileProvenance": metadata.get("profileProvenance") or {},
                "documentType": row.get("document_type") or "",
                "lifecycleStatus": row.get("lifecycle_status") or "",
                "sourceDate": row.get("source_date") or "",
                "systemIds": [str(item) for item in row.get("system_ids") or []],
                "semanticScore": semantic, "lexicalScore": lexical,
                "hybridScore": (float(row.get("fusion_score") or 0) if fusion else 0.6 * semantic_normalized + 0.4 * lexical_normalized) + profile_bonus,
                "retrievalDiagnostics": {
                    "candidateSources": candidate_sources,
                    **({"searchBackend": "opensearch", "rankingMethod": "rrf"} if fusion else {"passedMinimumRelevance": True}),
                },
            })
        ranked = []
        seen = set()
        for item in sorted(results, key=lambda item: item["hybridScore"], reverse=True):
            # Deduplicate only exact bodies within the same source and section /
            # location. Identical actions in different incidents remain distinct.
            key = (item["sourceId"], body_keys[item["chunkId"]])
            if key in seen:
                continue
            seen.add(key)
            ranked.append(item)
        for index, item in enumerate(ranked):
            next_score = ranked[index + 1]["hybridScore"] if index + 1 < len(ranked) else None
            item["retrievalDiagnostics"]["scoreMarginToNext"] = (
                item["hybridScore"] - next_score if next_score is not None else None
            )
        return ranked

    def _is_document_profile_question(self, query: str) -> bool:
        """Prefer profile chunks only for questions that explicitly request profile facts."""
        return bool(re.search(r"\b(owner|author|preparer|prepared by|version|effective date)\b", query, re.IGNORECASE))

    def _has_minimum_relevance(self, semantic: float, lexical: float) -> bool:
        """Reject candidates with neither an exact-term match nor a usable semantic match."""
        return lexical > 0 or semantic >= self.MINIMUM_SEMANTIC_SCORE

    def _is_structural_only(self, text: str) -> bool:
        """Filter legacy heading-only chunks that were indexed before ingestion filtering."""
        return EvidenceContentQuality.is_structural_only(text)

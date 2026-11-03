"""OpenSearch-first hybrid retrieval with scoped Postgres citation checks."""

from __future__ import annotations

import re
import logging
from time import monotonic
from datetime import date
from typing import Any
from uuid import UUID

from ...core.config import get_settings
from ...repositories.evidence_repository import EvidenceRepository
from .opensearch_trial import OpenSearchEvidenceIndex
from .content_quality import EvidenceContentQuality
from .retrieval_intent import EvidenceRetrievalIntent
from .reranking import EvidenceReranker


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
        intent = EvidenceRetrievalIntent.build(normalized_query, system_ids or [], normalized_filters, source_id)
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
                    normalized_query, embedding, scope_id, list(intent.system_ids), source_id,
                    normalized_filters, bounded_limit,
                )
                self.last_search_backend = "opensearch"
                return self._finish_ranking(results, intent, bounded_limit)
            except Exception:
                logger.exception("OpenSearch evidence search failed; using Postgres fallback")
        self.last_search_backend = "postgres"
        candidates = self.repository.search_hybrid_chunks(
            scope_id=scope_id,
            query=normalized_query,
            embedding=embedding,
            system_ids=list(intent.system_ids),
            source_id=source_id,
            filters=normalized_filters,
            candidate_limit=self._candidate_limit(bounded_limit),
        )
        use_rrf = getattr(settings, "evidence_ranking_method", "legacy") == "rrf"
        if use_rrf:
            candidates = self._fuse_candidates(candidates)
        ranked = self._rank(candidates, normalized_query, fusion=use_rrf, minimum_relevance=True)
        return self._finish_ranking(ranked, intent, bounded_limit)

    def _search_opensearch(self, query: str, embedding: list[float], scope_id: str,
                           system_ids: list[str], source_id: str | None,
                           filters: dict[str, str], limit: int) -> list[dict[str, Any]]:
        index = OpenSearchEvidenceIndex(get_settings())
        candidates = index.search_candidates(
            query=query, embedding=embedding, scope_id=scope_id,
            system_ids=system_ids, source_id=source_id, filters=filters,
            limit=self._candidate_limit(limit),
        )
        by_id = {item["id"]: item for item in candidates}
        rows = self.repository.active_chunks_by_ids(
            ids=[UUID(item["id"]) for item in candidates], scope_id=scope_id,
            system_ids=system_ids, source_id=source_id, filters=filters,
        )
        for row in rows:
            row.update(by_id[str(row["id"])])
        return self._rank(rows, query, fusion=True)

    @staticmethod
    def _candidate_limit(limit: int) -> int:
        settings = get_settings()
        reranker_limit = settings.evidence_reranker_candidate_limit if getattr(settings, "evidence_reranker_enabled", False) else 0
        return max(20, limit * 4, reranker_limit)

    @staticmethod
    def _fuse_candidates(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Fuse the independent Postgres candidate scores without max normalization."""
        candidates = [{**row, "fusion_score": 0.0} for row in rows]
        for field in ("semantic_score", "lexical_score"):
            ordered = sorted(
                (row for row in candidates if float(row.get(field) or 0) > 0),
                key=lambda row: (-float(row[field]), str(row["id"])),
            )
            for rank, row in enumerate(ordered, 1):
                row["fusion_score"] += 1 / (60 + rank)
        return candidates

    def _finish_ranking(self, ranked: list[dict[str, Any]], intent: EvidenceRetrievalIntent,
                        limit: int) -> list[dict[str, Any]]:
        """Boost and optionally rerank only hydrated, filtered, deduplicated evidence."""
        settings = get_settings()
        scale = max((item["hybridScore"] for item in ranked), default=0.0)
        for item in ranked:
            diagnostics = item["retrievalDiagnostics"]
            # Ignore inherited heading prefixes when looking for answer-bearing identifiers.
            body = EvidenceContentQuality.body(item["text"], {"headings": item["section"].split(" > ")})
            matches = intent.matched_terms(body)
            boost = (0.25 * scale * len(matches) / len(intent.exact_terms)
                     if intent.exact_terms and getattr(settings, "evidence_exact_match_boost_enabled", False) else 0.0)
            diagnostics.update({"retrievalIntent": intent.diagnostics(), "baseScore": item["hybridScore"],
                                "exactMatches": matches, "exactMatchBoost": boost, "reranker": "disabled"})
            item["hybridScore"] += boost
        ranked.sort(key=lambda item: -item["hybridScore"])
        if ranked and getattr(settings, "evidence_reranker_enabled", False):
            count = settings.evidence_reranker_candidate_limit
            candidates = ranked[:count]
            started = monotonic()
            try:
                scores = EvidenceReranker(settings).score(intent.query, candidates)
            except Exception:
                # Do not turn a reranker outage into a search outage or change backend.
                logger.warning("Evidence reranking failed; retaining deterministic ranking")
                for item in candidates:
                    item["retrievalDiagnostics"]["reranker"] = "fallback"
            else:
                for item, score in zip(candidates, scores):
                    item["retrievalDiagnostics"].update({"reranker": "applied", "rerankerScore": score})
                candidates.sort(key=lambda item: -item["retrievalDiagnostics"]["rerankerScore"])
                ranked = candidates + ranked[count:]
            elapsed = round((monotonic() - started) * 1000, 3)
            for item in candidates:
                item["retrievalDiagnostics"]["rerankerLatencyMs"] = elapsed
        for index, item in enumerate(ranked):
            next_item = ranked[index + 1] if index + 1 < len(ranked) else None
            reranked = item["retrievalDiagnostics"]["reranker"] == "applied"
            current_score = item["retrievalDiagnostics"].get("rerankerScore") if reranked else item["hybridScore"]
            next_score = (next_item["retrievalDiagnostics"].get("rerankerScore") if reranked
                          else next_item["hybridScore"]) if next_item else None
            item["retrievalDiagnostics"]["scoreMarginToNext"] = current_score - next_score if next_score is not None else None
        return ranked[:limit]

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

    def _rank(self, rows: list[dict[str, Any]], query: str, *, fusion: bool = False,
              minimum_relevance: bool = False) -> list[dict[str, Any]]:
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
            if (not fusion or minimum_relevance) and not self._has_minimum_relevance(semantic, lexical):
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
                    "searchBackend": "postgres" if minimum_relevance or not fusion else "opensearch",
                    "rankingMethod": "rrf" if fusion else "legacy",
                    **({"passedMinimumRelevance": True} if minimum_relevance or not fusion else {}),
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

"""Search documents and active memories while keeping Postgres authoritative."""

from __future__ import annotations

import logging
from typing import Any
from uuid import UUID

from ...core.config import get_settings
from ...repositories.long_term_memory_repository import LongTermMemoryRepository
from ...repositories.evidence_repository import EvidenceRepository
from ..ai_model import AIEmbeddingClient
from ..evidence import EvidenceService
from ..memory.long_term.admission import eligible
from ..memory.long_term.metadata import map_memory_row
from ..memory.long_term.search_projection import OpenSearchMemoryIndex


logger = logging.getLogger(__name__)


class KnowledgeSearchService:
    """Merge independently ranked source results without trusting search-index records."""

    def __init__(self, evidence_service: EvidenceService | None = None,
                 memory_repository: LongTermMemoryRepository | None = None,
                 embedding_client: AIEmbeddingClient | None = None,
                 evidence_repository: EvidenceRepository | None = None):
        self.evidence_service = evidence_service or EvidenceService()
        self.memory_repository = memory_repository or LongTermMemoryRepository()
        self.embedding_client = embedding_client or AIEmbeddingClient()
        self.evidence_repository = evidence_repository or EvidenceRepository()
        self.settings = get_settings()

    def search(self, *, query: str, scope_id: str, system_ids: list[str] | None = None,
               limit: int = 5) -> dict[str, Any]:
        query = " ".join(str(query or "").split())
        if not query:
            raise ValueError("query is required.")
        if not str(scope_id or "").strip():
            raise ValueError("scopeId is required.")
        limit = max(1, min(20, int(limit)))
        system_ids = [str(item).strip() for item in (system_ids or []) if str(item).strip()]
        diagnostics: dict[str, Any] = {"documentBackend": "opensearch", "memoryBackend": "opensearch"}
        try:
            documents, diagnostics["documentBackend"] = self.evidence_service.search_with_backend(
                query=query, scope_id=scope_id, system_ids=system_ids, limit=limit)
            diagnostics["documentStatus"] = "success" if documents else "empty"
        except Exception:
            logger.exception("Document retrieval failed during shared knowledge search")
            documents = []
            diagnostics["documentStatus"] = "failed"
        try:
            memories = self._search_memories(query, scope_id, system_ids, min(2, max(0, limit - 1)), diagnostics)
            diagnostics["memoryStatus"] = "success" if memories else "empty"
        except Exception:
            logger.exception("Memory retrieval failed during shared knowledge search")
            memories = []
            diagnostics["memoryStatus"] = "failed"
        try:
            self._check_memory_references(memories, scope_id)
        except Exception:
            logger.exception("Memory citation validation failed; retaining independent document results")
            memories = []
            diagnostics["memoryStatus"] = "failed_source_validation"
        merged = []
        for rank, item in enumerate(documents, 1):
            merged.append({**item, "type": "evidence_chunk", "rankScore": 1 / (60 + rank)})
        for rank, item in enumerate(memories, 1):
            merged.append({**item, "type": "long_term_memory", "rankScore": 1 / (60 + rank)})
        # Equal source ranks prefer the original document over derived memory.
        merged.sort(key=lambda item: (-item["rankScore"], item["type"] != "evidence_chunk"))
        return {"results": merged[:limit], "retrievalDiagnostics": diagnostics,
                "coverage": "Search results are bounded; absence here does not prove absence from the knowledge base."}

    def _search_memories(self, query: str, scope_id: str, system_ids: list[str],
                         limit: int, diagnostics: dict[str, Any]) -> list[dict[str, Any]]:
        if limit < 1:
            return []
        if self.settings.opensearch_url and self.settings.evidence_search_backend != "postgres":
            try:
                embedding = self.embedding_client.embed_text(query, "knowledge memory retrieval query")
                if len(embedding) != self.settings.ai_embedding_dimensions:
                    raise RuntimeError("Memory query embedding dimensions do not match the search index.")
                candidates = OpenSearchMemoryIndex(self.settings).search_candidates(
                    query=query, embedding=embedding, scope_id=scope_id,
                    system_ids=system_ids, limit=max(20, limit * 4))
                rows = self.memory_repository.active_chunks_by_ids(
                    [UUID(item["id"]) for item in candidates], scope_id, system_ids)
                by_id = {str(row["chunk_id"]): row for row in rows}
                results = []
                seen_memories = set()
                for item in candidates:
                    row = by_id.get(item["id"])
                    if not row or not eligible(row) or row["id"] in seen_memories:
                        continue
                    results.append(self._memory_result(row))
                    seen_memories.add(row["id"])
                    if len(results) >= limit:
                        break
                return results
            except Exception:
                logger.exception("OpenSearch memory search failed; using Postgres fallback")
                diagnostics["memoryFallbackReason"] = "opensearch_error"
        diagnostics["memoryBackend"] = "postgres"
        embedding = self.embedding_client.embed_text(query, "knowledge memory fallback query")
        rows = self.memory_repository.search_memories(scope_id, embedding, system_ids=system_ids,
                                                       limit=limit)
        return [{**map_memory_row(row), "text": row.get("summary") or ""} for row in rows if eligible(row)][:limit]

    @staticmethod
    def _memory_result(row: dict[str, Any]) -> dict[str, Any]:
        result = map_memory_row(row)
        return {**result, "text": row["chunk_text"], "chunkId": str(row["chunk_id"])}

    def _check_memory_references(self, memories: list[dict[str, Any]], scope_id: str) -> None:
        """Keep only citations whose original document chunk is still active and scoped."""
        chunk_ids = []
        source_ids = []
        for memory in memories:
            for reference in memory.get("evidenceReferences") or []:
                if isinstance(reference, dict) and reference.get("chunkId"):
                    try:
                        chunk_ids.append(UUID(str(reference["chunkId"])))
                    except ValueError:
                        continue
                elif isinstance(reference, dict) and reference.get("type") == "evidence_source":
                    try:
                        source_ids.append(UUID(str(reference["sourceId"])))
                    except (KeyError, ValueError):
                        continue
        rows = self.evidence_repository.active_chunks_by_ids(
            ids=chunk_ids, scope_id=scope_id, system_ids=[], source_id=None, filters={}) if chunk_ids else []
        sources = self.evidence_repository.active_sources_by_ids(source_ids, scope_id) if source_ids else []
        valid = {str(row["id"]): row for row in rows}
        valid_sources = {str(row["id"]): row for row in sources}
        for memory in memories:
            checked = []
            for reference in memory.get("evidenceReferences") or []:
                if not isinstance(reference, dict):
                    continue
                chunk = valid.get(str(reference.get("chunkId")))
                source = valid_sources.get(str(reference.get("sourceId"))) if reference.get("type") == "evidence_source" else None
                if chunk:
                    checked.append({"type": "evidence_chunk", "chunkId": str(chunk["id"]),
                                    "sourceId": str(chunk["source_id"]), "citation": chunk["citation_label"]})
                elif source:
                    checked.append({"type": "evidence_source", "sourceId": str(source["id"]),
                                    "citation": source["original_filename"]})
            memory["evidenceReferences"] = checked

"""Read-only LangChain tool for uploaded evidence retrieval."""

from typing import Any, override
from uuid import UUID

from pydantic import BaseModel, Field

from ...evidence import EvidenceService
from ...evidence.context import EvidenceContextService
from ...memory.long_term.source_evidence import MemorySourceEvidenceService
from ..run_context import AgentRunContext
from .tool_provider_base import ToolProvider, make_structured_tool, require_run_context


class SearchEvidenceArgs(BaseModel):
    """Bounded, backend-owned arguments for hybrid evidence retrieval."""

    query: str = Field(min_length=1, max_length=2000)
    systemIds: list[str] = Field(default_factory=list)
    sourceId: str | None = None
    filters: dict[str, str] = Field(default_factory=dict)
    limit: int = Field(default=5, ge=1, le=10)


class EvidenceContextArgs(BaseModel):
    model_config = {"extra": "forbid"}
    chunkId: UUID
    window: int = Field(default=1, ge=0, le=2)


class MemorySourceArgs(BaseModel):
    model_config = {"extra": "forbid"}
    memoryIds: list[UUID] = Field(min_length=1, max_length=2)


class EvidenceSearchToolProvider(ToolProvider):
    """Expose citeable evidence search without exposing SQL or write operations."""

    @override
    def build_tools(self, context: AgentRunContext | None = None) -> list[Any]:
        def search_uploaded_evidence(query: str, systemIds: list[str] | None = None, sourceId: str | None = None, filters: dict[str, str] | None = None, limit: int = 5) -> dict[str, Any]:
            run_context = require_run_context(context)
            results = EvidenceService().search(
                query=query,
                scope_id=str(run_context.session_state.get("scopeId") or "default-team"),
                system_ids=systemIds or [], source_id=sourceId, filters=filters or {}, limit=limit,
            )
            run_context.evidence_system_ids = list(dict.fromkeys(
                str(system_id).strip()
                for item in results
                if isinstance(item, dict)
                for system_id in item.get("systemIds") or []
                if str(system_id).strip()
            ))[:3]
            run_context.references.extend(
                {"type": "evidence_chunk", "chunkId": item["chunkId"], "sourceId": item["sourceId"], "citation": item["citation"]}
                for item in results
            )
            return {"results": results, "count": len(results), "source": "uploaded_documents",
                    "appliedQuery": {"query": query, "systemIds": systemIds or [], "sourceId": sourceId,
                                     "filters": filters or {}, "limit": limit},
                    "scopeId": str(run_context.session_state.get("scopeId") or "default-team"),
                    "coverage": "Ranked passages; absence from these results does not prove absence from the knowledge base."}

        def get_evidence_context(chunkId: UUID, window: int = 1) -> dict[str, Any]:
            current = require_run_context(context)
            chunk_id = str(chunkId)
            if not any(ref.get("chunkId") == chunk_id for ref in current.references):
                raise ValueError("Use a chunkId returned by evidence retrieval in this run.")
            result = EvidenceContextService().get_context(
                chunk_id=chunk_id, scope_id=str(current.session_state.get("scopeId") or "default-team"), window=window,
            )
            current.references.extend(
                {"type": "evidence_chunk", "chunkId": item["chunkId"], "sourceId": item["sourceId"], "citation": item["citation"]}
                for item in result["results"] if not any(ref.get("chunkId") == item["chunkId"] for ref in current.references)
            )
            return result

        def get_memory_source_evidence(memoryIds: list[UUID]) -> dict[str, Any]:
            current = require_run_context(context)
            if current.memory_source_calls >= 2:
                raise ValueError("The two-call original memory source budget is exhausted.")
            current.memory_source_calls += 1
            allowed = {str(item.get("memoryId")) for item in current.long_term_memory_references}
            result = MemorySourceEvidenceService().resolve(
                memory_ids=[str(value) for value in memoryIds], allowed_ids=allowed,
                scope_id=str(current.session_state.get("scopeId") or "default-team"),
                cache=current.memory_source_cache, used_anchors=current.memory_source_anchors)
            for item in result["results"]:
                if not any(ref.get("chunkId") == item["chunkId"] for ref in current.references):
                    current.references.append({"type": "evidence_chunk", "chunkId": item["chunkId"],
                                               "sourceId": item["sourceId"], "citation": item["citation"]})
            return result

        return [make_structured_tool(
            search_uploaded_evidence,
            name="searchUploadedEvidence",
            description="Search documented facts, responsibilities, procedures, explanations and historical reports using semantic and exact-term retrieval. The user need not mention a document. Returns cited passages and stable chunk/source IDs. Use getEvidenceContext when an excerpt needs neighboring context. Documents do not establish current dependency topology or live health.",
            args_schema=SearchEvidenceArgs,
        ), make_structured_tool(
            get_evidence_context, name="getEvidenceContext",
            description="Expand a retrieved chunk within its bounded parent passage and up to two neighboring cited children in the same active document and team scope. Cite child passages, not the parent text alone.",
            args_schema=EvidenceContextArgs,
        ), make_structured_tool(
            get_memory_source_evidence, name="getMemorySourceEvidence",
            description="Resolve original quoted passages for up to two memoryIds recalled this run when details or actions need original support. Backend resolves scoped active source IDs; two calls and six unique anchors per run. Reuse available originals. Missing support allows attributed summary-level history only.",
            args_schema=MemorySourceArgs,
        )]

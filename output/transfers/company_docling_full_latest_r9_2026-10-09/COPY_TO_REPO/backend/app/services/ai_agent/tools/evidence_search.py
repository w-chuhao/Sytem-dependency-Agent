"""Read-only LangChain tool for uploaded evidence retrieval."""

from typing import Any, override

from pydantic import BaseModel, Field

from ...evidence import EvidenceService
from ..run_context import AgentRunContext
from .tool_provider_base import ToolProvider, make_structured_tool, require_run_context


class SearchEvidenceArgs(BaseModel):
    """Bounded, backend-owned arguments for hybrid evidence retrieval."""

    query: str = Field(min_length=1, max_length=2000)
    systemIds: list[str] = Field(default_factory=list)
    sourceId: str | None = None
    filters: dict[str, str] = Field(default_factory=dict)
    limit: int = Field(default=5, ge=1, le=10)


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
            return {"results": results, "count": len(results)}

        return [make_structured_tool(
            search_uploaded_evidence,
            name="searchUploadedEvidence",
            description="Search active uploaded document evidence, including converted PDFs, Office documents, HTML, Markdown, and scanned images, with hybrid semantic and exact-term retrieval. Returns citeable chunks only; it never changes evidence.",
            args_schema=SearchEvidenceArgs,
        )]

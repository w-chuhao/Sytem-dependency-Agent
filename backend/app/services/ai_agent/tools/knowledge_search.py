"""Read-only tool for combined document and long-term-memory retrieval."""

from typing import Any, override

from pydantic import BaseModel, Field

from ...knowledge import KnowledgeSearchService
from ..run_context import AgentRunContext
from .tool_provider_base import ToolProvider, make_structured_tool, require_run_context


class SearchKnowledgeArgs(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    systemIds: list[str] = Field(default_factory=list)
    limit: int = Field(default=5, ge=1, le=10)


class KnowledgeSearchToolProvider(ToolProvider):
    @override
    def build_tools(self, context: AgentRunContext | None = None) -> list[Any]:
        def search_knowledge(query: str, systemIds: list[str] | None = None,
                             limit: int = 5) -> dict[str, Any]:
            current = require_run_context(context)
            response = KnowledgeSearchService().search(
                query=query, scope_id=str(current.session_state.get("scopeId") or "default-team"),
                system_ids=systemIds or [], limit=limit)
            current.evidence_system_ids = list(dict.fromkeys(
                str(system_id) for item in response["results"]
                for system_id in item.get("systemIds") or [] if str(system_id).strip()
            ))[:3]
            retained = current.retain_memories([item for item in response["results"] if item["type"] == "long_term_memory"])
            response["results"] = [item for item in response["results"] if item["type"] != "long_term_memory" or item in retained]
            for item in response["results"]:
                if item["type"] == "evidence_chunk":
                    current.references.append({"type": "evidence_chunk", "chunkId": item["chunkId"],
                                               "sourceId": item["sourceId"], "citation": item["citation"]})
            return response

        return [make_structured_tool(
            search_knowledge, name="searchKnowledge",
            description="Search uploaded documents and active historical memories together. Returns cited passages and memory IDs; memories are advisory history, not live health or topology.",
            args_schema=SearchKnowledgeArgs,
        )]

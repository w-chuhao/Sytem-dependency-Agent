"""Service-layer logic for long term memory."""

from typing import Any, override

from ..run_context import AgentRunContext
from .tool_provider_base import ToolProvider, make_structured_tool, require_run_context
from .memory_schemas import ProposeLongTermMemoryArgs, RecallLongTermMemoryArgs


# Exposes long-term memory recall and advisory proposal tools.
class LongTermMemoryToolProvider(ToolProvider):
    """Encapsulates long term memory tool provider behavior."""
    @override
    def build_tools(self, context: AgentRunContext | None = None) -> list[Any]:
        """Build tools."""
        def make_tool(function: Any, name: str, description: str, args_schema: Any = None) -> Any:
            """Perform make tool."""
            return make_structured_tool(function, name, description, args_schema)

        def get_context() -> AgentRunContext:
            """Return context."""
            current = require_run_context(context)
            if not current.long_term_memory_service:
                raise RuntimeError("Long-term memory service is not available.")
            if not current.user_id:
                raise RuntimeError("userId is required for long-term memory.")
            return current

        def propose_long_term_memory(
            memoryType: str,
            title: str,
            summary: str,
            confidence: float,
            systemIds: list[str] | None = None,
            symptomLabels: list[str] | None = None,
            causeLabels: list[str] | None = None,
            resolutionLabels: list[str] | None = None,
            incidentClass: str = "",
            dependencyPathSystemIds: list[str] | None = None,
            sourceTimestamp: str = "",
            details: dict[str, Any] | None = None,
            evidenceReferences: list[dict[str, Any]] | None = None,
            sourceText: str = "",
            embeddingText: str = "",
            expiresAt: str = "",
            reason: str = "",
        ) -> dict[str, Any]:
            """Perform propose long term memory."""
            current = get_context()
            proposal = {
                "memoryType": str(memoryType or "").strip(),
                "title": str(title or "").strip(),
                "summary": str(summary or "").strip(),
                "confidence": float(confidence),
                "systemIds": systemIds or [],
                "symptomLabels": symptomLabels or [],
                "causeLabels": causeLabels or [],
                "resolutionLabels": resolutionLabels or [],
                "incidentClass": str(incidentClass or "").strip(),
                "dependencyPathSystemIds": dependencyPathSystemIds or [],
                "sourceTimestamp": str(sourceTimestamp or "").strip(),
                "details": details or {},
                "evidenceReferences": evidenceReferences or [],
                "sourceText": str(sourceText or "").strip(),
                "embeddingText": str(embeddingText or "").strip(),
                "expiresAt": str(expiresAt or "").strip(),
                "reason": str(reason or "").strip(),
            }
            current.long_term_memory_proposals.append(proposal)
            return {"status": "proposed", "proposal": proposal}

        def recall_long_term_memory(
            query: str,
            memoryType: str = "",
            systemIds: list[str] | None = None,
            symptomLabels: list[str] | None = None,
            causeLabels: list[str] | None = None,
            resolutionLabels: list[str] | None = None,
            incidentClass: str = "",
            dependencyPathSystemIds: list[str] | None = None,
            limit: int = 5,
        ) -> list[dict[str, Any]]:
            """Perform recall long term memory."""
            current = get_context()
            optional_filters = {
                key: value
                for key, value in {
                    "symptom_labels": symptomLabels or [],
                    "cause_labels": causeLabels or [],
                    "resolution_labels": resolutionLabels or [],
                    "incident_class": str(incidentClass or "").strip(),
                    "dependency_path_system_ids": dependencyPathSystemIds or [],
                }.items()
                if value
            }
            memories = current.long_term_memory_service.recall_memories(
                current.user_id,
                query,
                memory_type=memoryType,
                system_ids=systemIds or [],
                limit=min(2, limit),
                scope_id=str(current.session_state.get("scopeId") or "default-team"),
                **optional_filters,
            )
            return current.retain_memories(memories)

        return [
            make_tool(
                propose_long_term_memory,
                name="proposeLongTermMemory",
                description=(
                    "Propose a reusable learning with details.admission including candidateKind, cases and added value. Advisory only: it does not write "
                    "an active memory. Backend admission and human approval are required. Requires at least one "
                    "subject systemId in systemIds."
                ),
                args_schema=ProposeLongTermMemoryArgs,
            ),
            make_tool(
                recall_long_term_memory,
                name="recallLongTermMemory",
                description=(
                    "Recall active long-term memories for the current user by query, optional "
                    "memory type, system IDs, structured incident metadata, and limit. "
                    "Use when prior incidents, observations or resolutions help answer the question; "
                    "these records do not establish current topology, live health or current cause."
                ),
                args_schema=RecallLongTermMemoryArgs,
            ),
        ]

"""Service-layer logic for run context."""

from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any

from ..graph import GraphService, GraphToolResultSummarizer, SystemReferenceResolver
from .tools.result_policy import is_primary_graph_result


# Per-run state shared by registered tool functions without storing request data globally.
@dataclass
class AgentRunContext:
    """Encapsulates agent run context behavior."""
    graph_service: GraphService
    resolver: SystemReferenceResolver
    question: str
    user_id: str = ""
    session_id: str = ""
    long_term_memory_service: Any = None
    session_state: dict[str, Any] = field(default_factory=dict)
    incident_frame: dict[str, Any] = field(default_factory=dict)
    tool_trace: list[dict[str, Any]] = field(default_factory=list)
    evidence: list[dict[str, Any]] = field(default_factory=list)
    references: list[dict[str, Any]] = field(default_factory=list)
    evidence_system_ids: list[str] = field(default_factory=list)
    last_tool_data: Any = None
    primary_tool_data: Any = None
    memory_proposals: list[dict[str, Any]] = field(default_factory=list)
    long_term_memory_proposals: list[dict[str, Any]] = field(default_factory=list)
    long_term_memory_references: list[dict[str, Any]] = field(default_factory=list)
    memory_source_calls: int = 0
    memory_source_cache: dict[str, Any] = field(default_factory=dict)
    memory_source_anchors: set[str] = field(default_factory=set)

    def retain_memories(self, memories: list[dict]) -> list[dict]:
        """Keep at most two unique learnings across all retrievals in one question."""
        selected = []
        for memory in memories:
            existing = next((item for item in self.long_term_memory_references
                             if (memory.get("memoryId") and item.get("memoryId") == memory["memoryId"])
                             or item == memory), None)
            if existing is None:
                if len(self.long_term_memory_references) >= 2:
                    continue
                self.long_term_memory_references.append(memory)
            selected.append(existing if existing is not None else memory)
        return selected


_CURRENT_RUN_CONTEXT: ContextVar[AgentRunContext | None] = ContextVar(
    "ai_agent_run_context",
    default=None,
)


# Gets the request-local context used by LangChain tool functions.
def get_current_run_context() -> AgentRunContext | None:
    """Return current run context."""
    return _CURRENT_RUN_CONTEXT.get()


# Sets the request-local context before a LangGraph run starts.
def set_current_run_context(context: AgentRunContext):
    """Perform set current run context."""
    return _CURRENT_RUN_CONTEXT.set(context)


# Restores the previous request-local context after a LangGraph run ends.
def reset_current_run_context(token: Any) -> None:
    """Perform reset current run context."""
    _CURRENT_RUN_CONTEXT.reset(token)


# Records one tool call in the frontend trace and evidence lists.
def record_tool_result(
    context: AgentRunContext,
    summarizer: GraphToolResultSummarizer,
    tool: str,
    args: dict[str, Any],
    result: Any,
    reason: str,
    status: str = "ok",
    error_type: str | None = None,
    duration_ms: int | None = None,
    source: str = "dependency_graph",
) -> Any:
    # Preserve the existing frontend contract while LangGraph controls selection.
    """Perform record tool result."""
    step = len(context.tool_trace) + 1
    summarized = summarizer.summarize(result)
    if tool != "describeDataCapabilities":
        context.last_tool_data = result
    if is_primary_graph_result(tool, result, context.primary_tool_data):
        context.primary_tool_data = result
    trace_item = {
        "step": step,
        "tool": tool,
        "args": args,
        "reason": reason,
        "status": status,
        "errorType": error_type,
        "result": summarized,
    }
    if duration_ms is not None:
        trace_item["durationMs"] = duration_ms
    context.tool_trace.append(trace_item)

    evidence_item = {
        "step": step,
        "source": source,
        "tool": tool,
        "status": status,
        "errorType": error_type,
        "summary": summarized,
    }
    if duration_ms is not None:
        evidence_item["durationMs"] = duration_ms
    if tool != "describeDataCapabilities":
        context.evidence.append(evidence_item)
    print(
        "[AI] investigation tool response:",
        {"step": step, "tool": tool, "args": args, "status": status, "errorType": error_type, "result": summarized},
    )
    return result

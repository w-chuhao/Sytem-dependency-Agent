from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any

from ..graph import GraphService, GraphToolResultSummarizer, SystemReferenceResolver


# Per-run state shared by registered tool functions without storing request data globally.
@dataclass
class AgentRunContext:
    graph_service: GraphService
    resolver: SystemReferenceResolver
    question: str
    user_id: str = ""
    session_id: str = ""
    preference_service: Any = None
    profile_preferences: list[dict[str, Any]] = field(default_factory=list)
    session_state: dict[str, Any] = field(default_factory=dict)
    tool_trace: list[dict[str, Any]] = field(default_factory=list)
    evidence: list[dict[str, Any]] = field(default_factory=list)
    references: list[dict[str, Any]] = field(default_factory=list)
    last_tool_data: Any = None
    primary_tool_data: Any = None
    memory_proposals: list[dict[str, Any]] = field(default_factory=list)


_CURRENT_RUN_CONTEXT: ContextVar[AgentRunContext | None] = ContextVar(
    "ai_agent_run_context",
    default=None,
)


# Gets the request-local context used by LangChain tool functions.
def get_current_run_context() -> AgentRunContext | None:
    return _CURRENT_RUN_CONTEXT.get()


# Sets the request-local context before a LangGraph run starts.
def set_current_run_context(context: AgentRunContext):
    return _CURRENT_RUN_CONTEXT.set(context)


# Restores the previous request-local context after a LangGraph run ends.
def reset_current_run_context(token: Any) -> None:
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
    step = len(context.tool_trace) + 1
    summarized = summarizer.summarize(result)
    context.last_tool_data = result
    if _is_primary_graph_result(tool, result, context.primary_tool_data):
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
    context.evidence.append(evidence_item)
    print(
        "[Gemini] investigation tool response:",
        {"step": step, "tool": tool, "args": args, "status": status, "errorType": error_type, "result": summarized},
    )
    return result


def _is_primary_graph_result(tool: str, result: Any, current_primary: Any = None) -> bool:
    if tool in {
        "listAffectedSystems",
        "listRootCauses",
        "getDownstreamGraph",
        "getFullGraph",
        "listSystems",
        "countSystems",
        "listProtocols",
        "listSystemTypes",
        "getEdgesByProtocol",
        "getSystemsByType",
        "groupSystemsByType",
        "groupSystemsByTier",
        "groupSystemsByComponentKind",
        "groupSystemsByOwnerDomain",
    }:
        return True
    if tool == "getSystemById":
        return current_primary is None and result is not None
    return False

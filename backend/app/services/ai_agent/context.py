from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any

from ..graph_agent_support import GraphToolResultSummarizer
from ..graph_service import GraphService
from ..system_reference_resolver import SystemReferenceResolver


# Per-run state shared by registered tool functions without storing request data globally.
@dataclass
class AgentRunContext:
    graph_service: GraphService
    resolver: SystemReferenceResolver
    question: str
    tool_trace: list[dict[str, Any]] = field(default_factory=list)
    evidence: list[dict[str, Any]] = field(default_factory=list)
    references: list[dict[str, Any]] = field(default_factory=list)
    last_tool_data: Any = None


_CURRENT_RUN_CONTEXT: ContextVar[AgentRunContext | None] = ContextVar(
    "ai_agent_run_context",
    default=None,
)


def get_current_run_context() -> AgentRunContext | None:
    return _CURRENT_RUN_CONTEXT.get()


def set_current_run_context(context: AgentRunContext):
    return _CURRENT_RUN_CONTEXT.set(context)


def reset_current_run_context(token: Any) -> None:
    _CURRENT_RUN_CONTEXT.reset(token)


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

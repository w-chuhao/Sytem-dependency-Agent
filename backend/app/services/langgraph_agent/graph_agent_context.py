from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any

from ..graph_agent_support import GraphToolResultSummarizer
from ..graph_service import GraphService
from ..system_reference_resolver import SystemReferenceResolver


# Per-run state shared by tool functions without storing request data globally.
@dataclass
class GraphAgentRunContext:
    graph_service: GraphService
    resolver: SystemReferenceResolver
    question: str
    tool_trace: list[dict[str, Any]] = field(default_factory=list)
    last_tool_data: Any = None


_CURRENT_RUN_CONTEXT: ContextVar[GraphAgentRunContext | None] = ContextVar(
    "graph_agent_run_context",
    default=None,
)


def get_current_run_context() -> GraphAgentRunContext | None:
    return _CURRENT_RUN_CONTEXT.get()


def set_current_run_context(context: GraphAgentRunContext):
    return _CURRENT_RUN_CONTEXT.set(context)


def reset_current_run_context(token: Any) -> None:
    _CURRENT_RUN_CONTEXT.reset(token)


def record_tool_result(
    context: GraphAgentRunContext,
    summarizer: GraphToolResultSummarizer,
    tool: str,
    args: dict[str, Any],
    result: Any,
    reason: str,
) -> Any:
    # Preserve the existing frontend contract while LangGraph controls selection.
    step = len(context.tool_trace) + 1
    summarized = summarizer.summarize(result)
    context.last_tool_data = result
    context.tool_trace.append(
        {
            "step": step,
            "tool": tool,
            "args": args,
            "reason": reason,
            "result": summarized,
        }
    )
    print(
        "[Gemini] graph tool response:",
        {"step": step, "tool": tool, "args": args, "result": summarized},
    )
    return result

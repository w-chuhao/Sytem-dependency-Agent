"""Service-layer logic for tool provider base."""

from typing import Any, Protocol

from ..run_context import AgentRunContext, get_current_run_context


# Defines the interface for data-source-specific LangChain tool providers.
class ToolProvider(Protocol):
    # Builds LangChain-compatible tools for one backend data source.
    """Encapsulates tool provider behavior."""
    def build_tools(self, context: AgentRunContext | None = None) -> list[Any]:
        """Build LangChain-compatible tools for one backend data source."""


def make_structured_tool(function: Any, name: str, description: str, args_schema: Any = None) -> Any:
    """Perform make structured tool."""
    try:
        from langchain_core.tools import StructuredTool
    except ImportError as error:
        raise RuntimeError("langchain is not installed.") from error

    kwargs = {"name": name, "description": description}
    if args_schema is not None:
        kwargs["args_schema"] = args_schema
    return StructuredTool.from_function(function, **kwargs)


def require_run_context(context: AgentRunContext | None = None) -> AgentRunContext:
    """Perform require run context."""
    current = context or get_current_run_context()
    if current is None:
        raise RuntimeError("Investigation agent tool context is not available.")
    return current
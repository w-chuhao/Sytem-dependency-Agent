"""Service-layer logic for tool execution guard."""

from dataclasses import dataclass
from typing import Any

from .tools.tool_metadata import GRAPH_TOOL_METADATA, ToolMetadata


# Captures the validation result for one proposed model-selected tool call.
@dataclass(frozen=True)
class ToolExecutionDecision:
    """Encapsulates tool execution decision behavior."""
    allowed: bool
    status: str = "ok"
    error_type: str | None = None
    message: str = ""
    metadata: ToolMetadata | None = None

GRAPH_QUERY_SYSTEM_FIELDS = {"systemId", "name", "systemType"}
GRAPH_QUERY_DEPENDENCY_FIELDS = {"propagate"}
GRAPH_QUERY_OPERATORS = {"equals", "in", "contains", "exists"}
GRAPH_QUERY_SCOPES = {"source", "target", "any"}


# Applies deterministic safety checks before any model-selected tool executes.
class ToolExecutionGuard:
    """Encapsulates tool execution guard behavior."""
    def __init__(self, metadata_by_tool: dict[str, ToolMetadata] | None = None):
        """Internal helper for initialize the instance."""
        self.metadata_by_tool = metadata_by_tool or GRAPH_TOOL_METADATA

    # Validates tool name, metadata, mode, arguments, and resolved system IDs.
    def validate(self, tool_name: str, tool: Any, args: Any) -> ToolExecutionDecision:
        """Perform validate."""
        if not tool_name or tool is None:
            return self._reject("invalid_tool_name", f"Unsupported graph agent tool: {tool_name}")

        metadata = self.metadata_by_tool.get(tool_name)
        if metadata is None:
            return self._reject("unsupported_domain", f"No execution metadata is registered for tool: {tool_name}")

        if metadata.mode not in {"read_only", "write_profile", "memory_proposal"}:
            return self._reject("unsupported_domain", f"Tool mode is not supported: {tool_name}", metadata)

        if not isinstance(args, dict):
            return self._reject("invalid_tool_args", f"Tool arguments must be an object for {tool_name}.", metadata)

        if metadata.requires_resolved_system and "systemId" in args and not str(args.get("systemId") or "").strip():
            return self._reject("missing_required_resolution", f"{tool_name} requires a non-empty resolved systemId.", metadata)

        if tool_name == "queryDependencyGraph":
            query_decision = self._validate_dependency_graph_query_args(args, metadata)
            if not query_decision.allowed:
                return query_decision

        if tool_name == "queryOperationalData":
            from ..operational_data.catalog import validate_query
            from ..operational_data.schemas import OperationalDataQueryArgs

            try:
                validate_query(OperationalDataQueryArgs.model_validate(args))
            except ValueError as error:
                return self._reject("invalid_tool_args", str(error), metadata)

        return ToolExecutionDecision(allowed=True, metadata=metadata)

    def _validate_dependency_graph_query_args(
        self,
        args: dict[str, Any],
        metadata: ToolMetadata,
    ) -> ToolExecutionDecision:
        """Internal helper for validate dependency graph query args."""
        for key, allowed_fields in (
            ("systemFilters", GRAPH_QUERY_SYSTEM_FIELDS),
            ("dependencyFilters", GRAPH_QUERY_DEPENDENCY_FIELDS),
        ):
            filters = args.get(key, [])
            if filters in (None, ""):
                continue
            if not isinstance(filters, list):
                return self._reject("invalid_tool_args", f"{key} must be a list.", metadata)
            for filter_item in filters:
                if not isinstance(filter_item, dict):
                    return self._reject("invalid_tool_args", f"{key} entries must be objects.", metadata)
                field = str(filter_item.get("field") or "").strip()
                operator = str(filter_item.get("operator") or "equals").strip()
                scope = str(filter_item.get("scope") or "any").strip()
                if field not in allowed_fields:
                    return self._reject("invalid_tool_args", f"Unsupported query filter field: {field}", metadata)
                if operator not in GRAPH_QUERY_OPERATORS:
                    return self._reject("invalid_tool_args", f"Unsupported query filter operator: {operator}", metadata)
                if scope not in GRAPH_QUERY_SCOPES:
                    return self._reject("invalid_tool_args", f"Unsupported query filter scope: {scope}", metadata)
        return ToolExecutionDecision(allowed=True, metadata=metadata)

    # Builds a stable rejected decision for frontend trace and evidence output.
    def _reject(
        self,
        error_type: str,
        message: str,
        metadata: ToolMetadata | None = None,
    ) -> ToolExecutionDecision:
        """Internal helper for reject."""
        return ToolExecutionDecision(
            allowed=False,
            status="error",
            error_type=error_type,
            message=message,
            metadata=metadata,
        )


# Converts a rejected tool decision into the same shape as runtime tool errors.
def build_tool_error_result(tool_name: str, decision: ToolExecutionDecision) -> dict[str, Any]:
    """Build tool error result."""
    return {
        "status": decision.error_type or "tool_execution_error",
        "tool": tool_name,
        "message": decision.message,
        "issues": [decision.message] if decision.message else [],
    }

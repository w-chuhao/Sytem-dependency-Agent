"""Memory-aware tool-trace helpers for graph-chat answer verification."""

from typing import Any


MEMORY_PROPOSAL_TOOLS = {
    "recallLongTermMemory",
    "proposeLongTermMemory",
    "proposeSessionMemoryUpdate",
}


def uses_only_memory_or_resolution_tools(agent_result: dict[str, Any]) -> bool:
    """Detect responses grounded only in memory or resolution helpers."""
    tool_names = tool_names_from_result(agent_result)
    if "recallLongTermMemory" not in tool_names:
        return False
    non_authoritative_tools = {
        *MEMORY_PROPOSAL_TOOLS,
        "resolveSystemReference",
    }
    return all(tool_name in non_authoritative_tools for tool_name in tool_names)


def authoritative_verification_tool_trace(agent_result: dict[str, Any]) -> list[dict[str, Any]]:
    """Remove non-authoritative memory proposal tools from the verifier payload."""
    return [
        item
        for item in (agent_result.get("toolTrace") or [])
        if (
            isinstance(item, dict)
            and item.get("status") != "error"
            and str(item.get("tool") or "").strip() not in MEMORY_PROPOSAL_TOOLS | {"describeDataCapabilities"}
        )
    ]


def tool_names_from_result(agent_result: dict[str, Any]) -> list[str]:
    """Extract stable tool names from an agent result."""
    return [
        str(item.get("tool") or "").strip()
        for item in (agent_result.get("toolTrace") or [])
        if isinstance(item, dict) and str(item.get("tool") or "").strip()
    ]

"""Helpers for graph answer verification decisions."""

from typing import Any


def verify_graph_agent_result(
    verifier: Any,
    verification_policy: Any,
    question: str,
    agent_result: dict[str, Any],
) -> dict[str, Any]:
    """Run answer verification only for graph answers with higher hallucination risk."""
    if not agent_result.get("answer") or not isinstance(agent_result.get("toolTrace"), list):
        return agent_result
    if uses_only_memory_or_resolution_tools(agent_result):
        return agent_result
    if not verification_policy.should_verify(question, agent_result):
        return agent_result

    verification_tool_trace = authoritative_verification_tool_trace(agent_result)
    if not verification_tool_trace:
        return agent_result
    verification = verifier.verify(
        {
            "question": question,
            "answer": agent_result.get("answer"),
            "graphData": agent_result.get("data"),
            "toolTrace": verification_tool_trace,
            "aiExplanation": agent_result.get("aiExplanation"),
        }
    )
    return verifier.apply_to_result(agent_result, verification)


def uses_only_memory_or_resolution_tools(agent_result: dict[str, Any]) -> bool:
    """Detect responses grounded only in memory or resolution helpers."""
    tool_trace = agent_result.get("toolTrace") or []
    tool_names = [
        str(item.get("tool") or "").strip()
        for item in tool_trace
        if isinstance(item, dict) and str(item.get("tool") or "").strip()
    ]
    if "recallLongTermMemory" not in tool_names:
        return False
    non_authoritative_tools = {
        "recallLongTermMemory",
        "resolveSystemReference",
        "proposeLongTermMemory",
        "proposeSessionMemoryUpdate",
    }
    return all(tool_name in non_authoritative_tools for tool_name in tool_names)


def authoritative_verification_tool_trace(agent_result: dict[str, Any]) -> list[dict[str, Any]]:
    """Remove non-authoritative memory proposal tools from the verifier payload."""
    non_authoritative_tools = {
        "recallLongTermMemory",
        "proposeLongTermMemory",
        "proposeSessionMemoryUpdate",
    }
    return [
        item
        for item in (agent_result.get("toolTrace") or [])
        if isinstance(item, dict) and str(item.get("tool") or "").strip() not in non_authoritative_tools
    ]

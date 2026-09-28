"""Helpers for graph answer verification decisions."""

from typing import Any

from ...memory.tool_trace import authoritative_verification_tool_trace, uses_only_memory_or_resolution_tools


def verify_graph_agent_result(
    verifier: Any,
    verification_policy: Any,
    question: str,
    agent_result: dict[str, Any],
) -> dict[str, Any]:
    """Run answer verification only for graph answers with higher hallucination risk."""
    if agent_result.get("verification"):
        return agent_result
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
            "memoryReferences": agent_result.get("memoryReferences") or [],
        }
    )
    return verifier.apply_to_result(agent_result, verification)

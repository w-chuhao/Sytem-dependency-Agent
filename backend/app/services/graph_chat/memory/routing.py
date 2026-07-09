"""Memory-specific graph-chat routing helpers."""

from typing import Any


def memory_route_override(routing_policy: Any, question: str, route_decision: dict[str, Any]) -> dict[str, Any] | None:
    """Return a deterministic memory route override when the question asks about memory."""
    if routing_policy.has_memory_retrieval_intent(question):
        return {
            **route_decision,
            "route": "graph_query",
            "confidence": max(route_confidence(route_decision), 1),
            "reason": append_route_reason(
                route_decision,
                "Backend override: matched deterministic long-term memory retrieval pattern.",
            ),
            "possibleGraphIntent": "memory_retrieval",
        }

    if routing_policy.has_memory_curation_intent(question):
        return {
            **route_decision,
            "route": "memory_curation",
            "confidence": max(route_confidence(route_decision), 1),
            "reason": append_route_reason(
                route_decision,
                "Backend override: matched deterministic long-term memory curation pattern.",
            ),
            "possibleGraphIntent": route_decision.get("possibleGraphIntent") or "memory_curation",
        }

    return None


def append_route_reason(route_decision: dict[str, Any], reason: str) -> str:
    """Append a backend override reason without losing the original context."""
    existing_reason = str(route_decision.get("reason") or "").strip()
    return f"{existing_reason} {reason}".strip() if existing_reason else reason


def route_confidence(route_decision: dict[str, Any]) -> float:
    """Clamp route confidence into a valid range."""
    try:
        return max(0, min(1, float(route_decision.get("confidence") or 0)))
    except (TypeError, ValueError):
        return 0

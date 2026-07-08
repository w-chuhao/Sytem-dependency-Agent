"""Helpers for backend-owned graph chat route overrides."""

import re
from typing import Any


def classify_route(intent_classifier: Any, routing_policy: Any, question: str, history: list[dict[str, Any]], session_state: dict[str, Any] | None = None) -> dict[str, Any]:
    """Classify the route, then apply deterministic backend safety overrides."""
    route_decision = intent_classifier.classify(question, history, session_state or {})
    return apply_route_safety_overrides(routing_policy, question, route_decision, session_state or {})


def apply_route_safety_overrides(
    routing_policy: Any,
    question: str,
    route_decision: dict[str, Any],
    session_state: dict[str, Any],
) -> dict[str, Any]:
    """Keep backend-owned routing safety after first-pass model classification."""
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

    if routing_policy.has_graph_intent(question):
        return {
            **route_decision,
            "route": "graph_query",
            "confidence": max(route_confidence(route_decision), 1),
            "reason": append_route_reason(
                route_decision,
                "Backend override: matched deterministic graph intent pattern.",
            ),
        }

    if (
        route_decision.get("route") == "generic_chat"
        and looks_like_resolution_update(question)
        and current_session_system_ids(session_state)
    ):
        return {
            **route_decision,
            "route": "graph_query",
            "confidence": max(route_confidence(route_decision), 0.95),
            "reason": append_route_reason(
                route_decision,
                "Backend override: resolution/root-cause follow-up for the current session system.",
            ),
            "possibleGraphIntent": "resolution_update",
        }

    if routing_policy.has_generic_intent(question):
        return {
            **route_decision,
            "route": "generic_chat",
            "confidence": max(route_confidence(route_decision), 1),
            "reason": append_route_reason(
                route_decision,
                "Backend override: matched deterministic generic chat pattern.",
            ),
            "possibleGraphIntent": route_decision.get("possibleGraphIntent") or "unknown",
        }

    return route_decision


def looks_like_resolution_update(question: str) -> bool:
    """Detect resolution follow-up phrasing that should stay in graph mode."""
    normalized = str(question or "").lower()
    return bool(
        re.search(
            r"\b(fixed|resolved|recovered|restored|restarted|restart|rolled back|rollback|"
            r"mitigated|root cause|because of|caused by|was down because|runtime errors?)\b",
            normalized,
        )
    )


def current_session_system_ids(session_state: dict[str, Any]) -> list[str]:
    """Read the currently grounded system ids from the session state."""
    for key in ("selectedSystems", "resolvedSystems", "visitedSystemIds"):
        values = session_state.get(key)
        if isinstance(values, list):
            system_ids = [str(value).strip() for value in values if str(value).strip()]
            if system_ids:
                return system_ids

    last_result_set = session_state.get("lastResultSet")
    if isinstance(last_result_set, dict):
        values = last_result_set.get("systemIds")
        if isinstance(values, list):
            return [str(value).strip() for value in values if str(value).strip()]
    return []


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

"""Helpers for backend-owned graph chat route overrides."""

import re
from typing import Any

from ...memory.routing import append_route_reason, memory_route_override, route_confidence
from ...memory.short_term import current_session_system_ids


MODEL_ROUTE_CONFIDENCE_THRESHOLD = 0.7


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
    memory_override = memory_route_override(routing_policy, question, route_decision)
    if memory_override:
        return memory_override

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

    # A valid, confident model decision owns normal routing. Deterministic
    # patterns below recover only low-confidence or failed classifications.
    if route_confidence(route_decision) >= MODEL_ROUTE_CONFIDENCE_THRESHOLD:
        return route_decision

    if routing_policy.has_evidence_intent(question):
        return {
            **route_decision,
            "route": "graph_query",
            "confidence": max(route_confidence(route_decision), 1),
            "reason": append_route_reason(
                route_decision,
                "Backend fallback: matched deterministic operational-evidence intent.",
            ),
            "possibleGraphIntent": "operational_evidence",
            "evidenceFirst": True,
        }

    if routing_policy.has_graph_intent(question):
        return {
            **route_decision,
            "route": "graph_query",
            "confidence": max(route_confidence(route_decision), 1),
            "reason": append_route_reason(
                route_decision,
                "Backend fallback: matched deterministic graph intent pattern.",
            ),
        }

    if routing_policy.has_generic_intent(question):
        return {
            **route_decision,
            "route": "generic_chat",
            "confidence": max(route_confidence(route_decision), 1),
            "reason": append_route_reason(
                route_decision,
                "Backend fallback: matched deterministic generic chat pattern.",
            ),
            "possibleGraphIntent": route_decision.get("possibleGraphIntent") or "unknown",
        }

    if (
        route_decision.get("route") in {"generic_chat", "unsupported"}
        and routing_policy.has_read_only_information_request(question)
    ):
        return {
            **route_decision,
            "route": "graph_query",
            "confidence": max(route_confidence(route_decision), 0.8),
            "reason": append_route_reason(
                route_decision,
                "Backend fallback: search internal knowledge before rejecting a read-only information request.",
            ),
            "possibleGraphIntent": "knowledge_lookup",
            "evidenceFirst": True,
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

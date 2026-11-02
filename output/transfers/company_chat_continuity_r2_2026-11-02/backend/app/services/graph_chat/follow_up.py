"""Keep short next-step questions attached to a recent grounded investigation."""

import re
from typing import Any

from ..memory.short_term import current_session_system_ids
from ..memory.routing import append_route_reason


_NEXT_STEP_QUESTION = re.compile(
    r"(?:what\s+(?:to\s+do\s+next|(?:should|can|do)\s+(?:i|we)\s+do(?:\s+next)?|"
    r"(?:are\s+)?(?:the\s+)?next\s+steps?|next|now)|"
    r"how\s+(?:should|can|do)\s+(?:i|we)\s+proceed)"
    r"[\s?!.]*",
    re.IGNORECASE,
)


def preserve_investigation_follow_up(
    question: str,
    history: list[dict[str, Any]],
    session_state: dict[str, Any],
    route: dict[str, Any],
) -> dict[str, Any]:
    """Recover a misrouted continuation only with a recent answer and grounded IDs.

    Stale selected systems alone do not establish conversational continuity.
    Exact next-step phrasing keeps independent questions and topic changes out
    of this exception; routing failures and clarification remain explicit.
    """
    if route.get("route") not in {"generic_chat", "unsupported"} or route.get("routingFailure"):
        return route
    if not _NEXT_STEP_QUESTION.fullmatch(question.strip()):
        return route
    if not current_session_system_ids(session_state):
        return route
    previous_answer = next((turn for turn in reversed(history) if turn.get("role") == "assistant"), {})
    if previous_answer.get("intent") != "graphToolAgent":
        return route
    return {
        **route,
        "route": "graph_query",
        "possibleGraphIntent": "investigation_followup",
        "contextualFollowUp": True,
        "reason": append_route_reason(route, "Backend override: next-step follow-up to the recent grounded investigation."),
    }

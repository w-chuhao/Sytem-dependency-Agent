"""Bounded retrieval context for explicit follow-ups, without changing user intent."""

import re
from typing import Any


FOLLOW_UP = re.compile(
    r"\b(it|its|them|their|those|these|that|same|previous|above|earlier)\b",
    re.IGNORECASE,
)
TOPIC_CHANGE = re.compile(r"\b(new topic|different topic|instead|forget that|switch to)\b", re.IGNORECASE)


def prepare_retrieval_context(
    question: str, history: list[dict[str, Any]], session_state: dict[str, Any],
) -> dict[str, Any]:
    """Use only the nearest user turn; assistant assertions are not retrieval facts.

    This is a conservative fallback query. The agent may choose a more precise
    standalone query, but previous scope/filters are never inherited implicitly.
    """
    original = question.strip()
    result = {"originalQuestion": question, "query": original[:2000], "contextQuestion": "", "systemIds": []}
    if not FOLLOW_UP.search(original) or TOPIC_CHANGE.search(original):
        return result
    previous = next((
        str(turn.get("message") or turn.get("content") or "").strip()
        for turn in reversed(history[-6:])
        if turn.get("role") == "user" and str(turn.get("message") or turn.get("content") or "").strip()
        and str(turn.get("message") or turn.get("content") or "").strip() != original
    ), "")[:900]
    if not previous:
        return result
    selected = session_state.get("lastResultSet") or {}
    ids = selected.get("systemIds") if isinstance(selected, dict) else []
    ids = [value[:100] for value in (ids or []) if isinstance(value, str) and value.strip()][:5]
    # Reserve space for the current request even when history is long.
    query = f"{original[:1000]}\nPrevious user question: {previous}"
    if ids:
        query += f"\nReferenced systems: {', '.join(ids)}"
    return {**result, "query": query[:2000], "contextQuestion": previous, "systemIds": ids}


def retrieval_tool_args(
    tool_name: str, args: dict[str, Any], question: str, context: dict[str, Any],
) -> dict[str, Any]:
    """Apply the same query substitution before execution and duplicate checks."""
    if tool_name in {"searchKnowledge", "searchUploadedEvidence"} and args.get("query") == question:
        return {**args, "query": context.get("query") or args["query"]}
    return args

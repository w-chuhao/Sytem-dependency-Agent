"""AI-led graph-chat route classification helpers."""

from typing import Any

def classify_route(
    intent_classifier: Any,
    question: str,
    history: list[dict[str, Any]],
    session_state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return the model-selected route without keyword-based overrides."""
    return intent_classifier.classify(question, history, session_state or {})

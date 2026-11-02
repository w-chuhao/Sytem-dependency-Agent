"""Model-selected retrieval of short-term context from the current chat."""

import json
from typing import Any

from ..graph import extract_json


class ShortTermContextSelector:
    """Decide whether a message needs session context before reading that context."""

    def __init__(self, model_client: Any):
        self.model_client = model_client

    def select(self, question: str, context_available: bool) -> dict[str, Any]:
        if not context_available:
            return {"required": False, "status": "unavailable"}
        prompt = "\n".join([
            "Decide whether answering this message requires earlier context from the current chat.",
            "Use meaning, not a fixed list of phrases or words. Consider any language or paraphrase.",
            "Request context for implicit subjects, continuations, comparisons, corrections, prior answers, unresolved references, or requests to save earlier discussion.",
            "An explicit standalone question or an explicit topic change can be answered without earlier context. A new subject overrides old subjects.",
            "You have not retrieved the conversation yet. Do not guess its systems, facts, or route. If context is needed to disambiguate the message, request it.",
            "This decision only requests bounded read-only short-term memory for the current session. It does not request long-term memory or authorize actions.",
            'Return JSON only: {"requiresContext": true or false}.',
            f"Current message: {json.dumps(question, ensure_ascii=False)}",
        ])
        try:
            result = extract_json(self.model_client.generate_text(prompt, "session context selection"))
            if not isinstance(result, dict) or type(result.get("requiresContext")) is not bool:
                raise ValueError("Invalid session-context decision")
            return {"required": result["requiresContext"], "status": "model"}
        except Exception:
            # On a failed selection, retain bounded context rather than silently
            # answering an unresolved follow-up without its session. No route is forced.
            return {"required": True, "status": "fallback"}

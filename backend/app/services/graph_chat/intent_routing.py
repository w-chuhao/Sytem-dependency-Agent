import json
import re
from typing import Any

from ..ai_model import GeminiTextClient
from ..graph import GraphChatPromptBuilder, extract_json
from .constants import GRAPH_INTENT_CLASSIFIER_INSTRUCTIONS


# Decides whether a prompt should use graph tools before model-only fallback.
class GraphToolRoutingPolicy:
    GRAPH_TERMS = (
        "system",
        "systems",
        "service",
        "services",
        "node",
        "nodes",
        "graph",
        "dependency",
        "dependencies",
        "dependent",
        "depends",
        "downstream",
        "upstream",
        "affected",
        "impact",
        "root cause",
        "root-cause",
        "root causes",
        "protocol",
        "protocols",
        "edge",
        "edges",
        "relationship",
        "relationships",
        "inventory",
    )

    GENERIC_PATTERNS = (
        r"^(hi|hello|hey|thanks|thank you)\b",
        r"\b(what can you do|help|how do i use|capabilities)\b",
    )

    GRAPH_INTENT_PATTERNS = (
        r"\b(how many|count|total number|number of)\b.*\b(system|systems|service|services|node|nodes|dependencies|edges|protocols)\b",
        r"\b(system|systems|service|services|node|nodes|dependencies|edges|protocols)\b.*\b(how many|count|total|number of)\b",
        r"\b(list|show|find|search|get|which|what are|what is)\b.*\b(system|systems|service|services|node|nodes|graph|protocol|protocols|edge|edges|dependency|dependencies)\b",
        r"\b(system|systems|service|services|node|nodes|graph|protocol|protocols|edge|edges|dependency|dependencies)\b.*\b(list|show|find|search|get|which|what are|what is)\b",
        r"\b(dependency|dependencies|dependent|depends|downstream|upstream|affected|impact)\b",
        r"\b(root cause|root-cause|root causes|caused by|cause of)\b",
        r"\b(protocol|protocols|edge|edges|relationship|relationships)\b",
        r"\b(what happens|what will happen|happen|happens|impact)\b.*\b(down|fails|failed|failure|breaks|outage|disruption)\b",
        r"\b(down|fails|failed|failure|breaks|outage|disruption)\b.*\b(what happens|what will happen|happen|happens|impact|affected)\b",
    )

    # Returns True for high-confidence graph questions and False when routing is inconclusive.
    def has_graph_intent(self, question: str) -> bool:
        normalized = str(question or "").lower().strip()
        if not normalized:
            return False
        if any(re.search(pattern, normalized) for pattern in self.GRAPH_INTENT_PATTERNS):
            return True
        return any(term in normalized for term in self.GRAPH_TERMS)

    # Returns True for high-confidence generic chat that should not spend model calls on routing.
    def has_generic_intent(self, question: str) -> bool:
        normalized = str(question or "").lower().strip()
        if not normalized:
            return False
        return any(re.search(pattern, normalized) for pattern in self.GENERIC_PATTERNS)

    # Returns a deterministic direct tool operation for simple graph inventory prompts.
    def select_direct_tool(self, question: str) -> str | None:
        normalized = str(question or "").lower().strip()
        if re.search(r"\b(list|show|which|what|what are|get)\b", normalized) and re.search(
            r"\b(system types|service types|types)\b",
            normalized,
        ):
            return "listSystemTypes"
        if re.search(r"\b(how many|count|total number|number of)\b", normalized) and re.search(
            r"\b(system|systems|service|services|node|nodes)\b",
            normalized,
        ):
            return "countSystems"
        if re.search(r"\b(list|show|which|what are|get)\b", normalized) and re.search(
            r"\b(system|systems|service|services|node|nodes)\b",
            normalized,
        ):
            return "listSystems"
        if re.search(r"\b(list|show|which|what are|get)\b", normalized) and re.search(
            r"\b(protocol|protocols|interfaces|channels)\b",
            normalized,
        ):
            return "listProtocols"
        return None


# Uses the configured text model to classify prompts that deterministic rules cannot route.
class GraphIntentClassifier:
    ROUTES = {"graph_query", "generic_chat", "needs_clarification", "unsupported"}

    def __init__(self, model_client: GeminiTextClient | None = None):
        self.model_client = model_client or GeminiTextClient()

    # Returns a structured routing decision, falling back to generic chat when classification fails.
    def classify(
        self,
        question: str,
        history: list[dict[str, Any]],
        session_state: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        try:
            parsed = extract_json(
                self.model_client.generate_text(
                    self._build_prompt(question, history, session_state or {}),
                    "graph intent classification",
                )
            )
        except Exception as error:
            return {
                "route": "generic_chat",
                "confidence": 0,
                "reason": str(error) or "Intent classifier failed.",
                "possibleGraphIntent": "unknown",
            }

        if not isinstance(parsed, dict):
            return {
                "route": "generic_chat",
                "confidence": 0,
                "reason": "Intent classifier returned a non-object response.",
                "possibleGraphIntent": "unknown",
            }

        route = str(parsed.get("route") or "").strip()
        if route not in self.ROUTES:
            route = "generic_chat"

        try:
            confidence = float(parsed.get("confidence", 0))
        except (TypeError, ValueError):
            confidence = 0

        return {
            "route": route,
            "confidence": max(0, min(1, confidence)),
            "reason": str(parsed.get("reason") or "").strip(),
            "possibleGraphIntent": str(parsed.get("possibleGraphIntent") or "unknown").strip() or "unknown",
        }

    # Builds a bounded JSON-only classifier prompt.
    def _build_prompt(
        self,
        question: str,
        history: list[dict[str, Any]],
        session_state: dict[str, Any] | None = None,
    ) -> str:
        return "\n".join(
            [
                *GRAPH_INTENT_CLASSIFIER_INSTRUCTIONS,
                "",
                f"Recent conversation: {self._serialize_history(history)}",
                f"Session state: {self._serialize_session_state(session_state or {})}",
                f"Current user message: {question}",
            ]
        )

    # Serializes recent history compactly for route classification.
    def _serialize_history(self, history: list[dict[str, Any]]) -> str:
        return GraphChatPromptBuilder().serialize_history(history)

    def _serialize_session_state(self, session_state: dict[str, Any]) -> str:
        return json.dumps(session_state, ensure_ascii=True, sort_keys=True, default=str)

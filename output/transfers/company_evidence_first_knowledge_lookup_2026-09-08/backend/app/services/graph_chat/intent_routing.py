"""Service-layer logic for intent routing."""

import json
import re
from typing import Any

from ..ai_model import AITextClient
from ..graph import GraphChatPromptBuilder, extract_json
from .constants import GRAPH_INTENT_CLASSIFIER_INSTRUCTIONS


# Retains legacy phrase helpers for non-chat integrations. GraphChatService itself
# delegates route selection exclusively to GraphIntentClassifier.
class GraphToolRoutingPolicy:
    """Encapsulates graph tool routing policy behavior."""
    QUESTION_STARTERS = (
        "am",
        "are",
        "can",
        "could",
        "did",
        "do",
        "does",
        "has",
        "have",
        "how",
        "is",
        "should",
        "was",
        "were",
        "what",
        "when",
        "where",
        "which",
        "who",
        "why",
        "would",
    )

    MEMORY_READ_TERMS = (
        "find",
        "get",
        "lookup",
        "look up",
        "recall",
        "retrieve",
        "search",
        "show",
        "check",
        "tell me",
    )
    MEMORY_SUBJECT_TERMS = (
        "memory",
        "memories",
        "stored memory",
        "long-term memory",
        "prior",
        "previous",
        "past",
        "seen",
        "remember",
    )
    MEMORY_WRITE_VERBS = (
        "add",
        "capture",
        "remember",
        "record",
        "save",
        "store",
    )
    MEMORY_SUBMISSION_MARKERS = (
        "this",
        "incident",
        "outage",
        "postmortem",
        "post-mortem",
        "report",
        "historical",
        "historic",
        "root cause",
        "resolution",
        "failure pattern",
        "fixed",
        "resolved",
        "recovered",
        "caused by",
        "because",
    )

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

    EVIDENCE_TERMS = (
        "action item",
        "action items",
        "maintenance",
        "mitigation",
        "mitigations",
        "recommendation",
        "recommendations",
        "report",
        "runbook",
        "procedure",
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
        """Perform has graph intent."""
        normalized = str(question or "").lower().strip()
        if not normalized:
            return False
        if any(re.search(pattern, normalized) for pattern in self.GRAPH_INTENT_PATTERNS):
            return True
        return any(term in normalized for term in self.GRAPH_TERMS)

    def has_evidence_intent(self, question: str) -> bool:
        """Return True when the user asks for operational-document knowledge."""
        normalized = str(question or "").lower().strip()
        return bool(normalized and self._has_any_term(normalized, self.EVIDENCE_TERMS))

    # Returns True when the user is submitting operational knowledge to curate
    # into long-term memory rather than asking a live graph question.
    def has_memory_curation_intent(self, question: str) -> bool:
        """Perform has memory curation intent."""
        normalized = str(question or "").lower().strip()
        if not normalized:
            return False
        if self.has_memory_retrieval_intent(normalized):
            return False
        return self._has_any_term(normalized, self.MEMORY_WRITE_VERBS) and self._has_any_term(
            normalized,
            self.MEMORY_SUBMISSION_MARKERS,
        )

    # Returns True when the user is asking to read existing long-term memory,
    # not submitting new operational knowledge for curation.
    def has_memory_retrieval_intent(self, question: str) -> bool:
        """Perform has memory retrieval intent."""
        normalized = str(question or "").lower().strip()
        if not normalized:
            return False
        if self._is_question(normalized) and self._has_any_term(normalized, self.MEMORY_SUBJECT_TERMS):
            return True
        return self._has_any_term(normalized, self.MEMORY_READ_TERMS) and self._has_any_term(
            normalized,
            self.MEMORY_SUBJECT_TERMS,
        )

    def _is_question(self, text: str) -> bool:
        """Internal helper for is question."""
        if text.endswith("?"):
            return True
        first_word = text.split(maxsplit=1)[0] if text else ""
        return first_word in self.QUESTION_STARTERS

    def _has_any_term(self, text: str, terms: tuple[str, ...]) -> bool:
        """Internal helper for has any term."""
        return any(self._has_term(text, term) for term in terms)

    def _has_term(self, text: str, term: str) -> bool:
        """Internal helper for has term."""
        escaped = re.escape(term)
        pattern = escaped.replace(r"\ ", r"\s+")
        return bool(re.search(rf"\b{pattern}\b", text))

    # Returns True for high-confidence generic chat that should not spend model calls on routing.
    def has_generic_intent(self, question: str) -> bool:
        """Perform has generic intent."""
        normalized = str(question or "").lower().strip()
        if not normalized:
            return False
        return any(re.search(pattern, normalized) for pattern in self.GENERIC_PATTERNS)

    # Returns a deterministic direct tool operation for simple graph inventory prompts.
    def select_direct_tool(self, question: str) -> str | None:
        """Perform select direct tool."""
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
        return None


# Uses the configured text model as the sole GraphChatService route selector.
class GraphIntentClassifier:
    """Encapsulates graph intent classifier behavior."""
    ROUTES = {"graph_query", "generic_chat", "memory_curation", "needs_clarification", "unsupported"}
    INVESTIGATION_TYPES = {"impact", "root_cause", "prior_resolution", "status"}
    MAX_ATTEMPTS = 4

    def __init__(self, model_client: AITextClient | None = None):
        """Internal helper for initialize the instance."""
        self.model_client = model_client or AITextClient()
        self.routing_policy = GraphToolRoutingPolicy()

    # Returns a structured routing decision, retrying malformed or transient model output.
    def classify(
        self,
        question: str,
        history: list[dict[str, Any]],
        session_state: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Perform classify."""
        retry_reasons: list[str] = []
        for attempt in range(1, self.MAX_ATTEMPTS + 1):
            try:
                parsed = extract_json(
                    self.model_client.generate_text(
                        self._build_prompt(question, history, session_state or {}),
                        "graph intent classification",
                    )
                )
            except Exception as error:
                retry_reasons.append(self._safe_retry_reason(error, "The routing model request failed."))
                continue

            if not isinstance(parsed, dict):
                retry_reasons.append("The routing model did not return a JSON object.")
                continue

            route = str(parsed.get("route") or "").strip()
            if route not in self.ROUTES:
                retry_reasons.append("The routing model returned an unsupported route.")
                continue

            try:
                confidence = float(parsed.get("confidence", 0))
            except (TypeError, ValueError):
                confidence = 0

            return self._knowledge_lookup_route(
                route,
                question,
                {
                "confidence": max(0, min(1, confidence)),
                "reason": str(parsed.get("reason") or "").strip(),
                "possibleGraphIntent": str(parsed.get("possibleGraphIntent") or "unknown").strip() or "unknown",
                "incidentFrame": self._normalize_incident_frame(parsed.get("incidentFrame")),
                "routingAttempts": attempt,
                "routingRetryReasons": retry_reasons,
                },
            )

        return {
            "route": "unsupported",
            "confidence": 0,
            "reason": "The AI routing service could not classify this request after 4 attempts.",
            "possibleGraphIntent": "unknown",
            "incidentFrame": {},
            "routingAttempts": self.MAX_ATTEMPTS,
            "routingRetryReasons": retry_reasons,
            "routingFailure": True,
        }

    def _knowledge_lookup_route(
        self,
        route: str,
        question: str,
        decision: dict[str, Any],
    ) -> dict[str, Any]:
        """Search internal evidence before rejecting a normal information question.

        This is intentionally based on question shape, not a fixed vocabulary of
        document subjects, so newly indexed knowledge is discoverable without
        changing routing rules.
        """
        if (
            route in {"generic_chat", "unsupported"}
            and self._is_read_only_information_request(question)
            and not self.routing_policy.has_generic_intent(question)
        ):
            return {
                **decision,
                "route": "graph_query",
                "confidence": max(float(decision["confidence"]), 0.8),
                "reason": (
                    f"{decision['reason']} Search internal knowledge before rejecting a "
                    "read-only information request."
                ).strip(),
                "possibleGraphIntent": "knowledge_lookup",
                "evidenceFirst": True,
            }
        return {"route": route, **decision}

    def _is_read_only_information_request(self, question: str) -> bool:
        """Recognize an information question after write handling has already run."""
        normalized = str(question or "").strip().lower()
        if normalized.endswith("?"):
            return True
        return normalized.split(maxsplit=1)[0] in GraphToolRoutingPolicy.QUESTION_STARTERS if normalized else False

    def _safe_retry_reason(self, error: Exception, fallback: str) -> str:
        """Keep response diagnostics useful without exposing provider internals."""
        if isinstance(error, json.JSONDecodeError):
            return "The routing model response did not contain a valid JSON object."
        return f"{fallback} ({type(error).__name__})"

    def _normalize_incident_frame(self, value: Any) -> dict[str, Any]:
        """Normalize optional model output into a bounded incident frame."""
        if not isinstance(value, dict):
            return {}

        investigation_type = str(value.get("requestedInvestigation") or "status").strip()
        if investigation_type not in self.INVESTIGATION_TYPES:
            investigation_type = "status"
        try:
            confidence = float(value.get("confidence", 0))
        except (TypeError, ValueError):
            confidence = 0

        return {
            "affectedSystemReference": self._optional_text(value.get("affectedSystemReference")),
            "affectedCapability": self._optional_text(value.get("affectedCapability")),
            "symptoms": [
                text
                for item in value.get("symptoms", [])
                if (text := self._optional_text(item))
            ][:5] if isinstance(value.get("symptoms"), list) else [],
            "requestedInvestigation": investigation_type,
            "confidence": max(0, min(1, confidence)),
        }

    def _optional_text(self, value: Any) -> str:
        """Return compact classifier text without accepting nested values."""
        if value is None or isinstance(value, (dict, list)):
            return ""
        return " ".join(str(value).split())[:200]

    # Builds a bounded JSON-only classifier prompt.
    def _build_prompt(
        self,
        question: str,
        history: list[dict[str, Any]],
        session_state: dict[str, Any] | None = None,
    ) -> str:
        """Internal helper for build prompt."""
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
        """Internal helper for serialize history."""
        return GraphChatPromptBuilder().serialize_history(history)

    def _serialize_session_state(self, session_state: dict[str, Any]) -> str:
        """Internal helper for serialize session state."""
        return json.dumps(session_state, ensure_ascii=True, sort_keys=True, default=str)

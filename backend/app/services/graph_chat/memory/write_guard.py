"""Service-layer logic for graph chat short-term memory write validation."""

import re
from dataclasses import dataclass, field
from typing import Any


MIN_PROPOSAL_CONFIDENCE = 0.7
MAX_MEMORY_TEXT_LENGTH = 300

ALLOWED_CONVERSATION_TYPES = {
    "small_talk",
    "graph_task",
    "graph_followup",
    "session_preference",
    "clarification_reply",
    "unsupported",
}


@dataclass(frozen=True)
class MemoryWriteDecision:
    """Encapsulates memory write decision behavior."""

    allowed: bool
    proposal: dict[str, Any] | None = None
    reason: str = ""


@dataclass
class MemoryWriteGuard:
    """Encapsulates memory write guard behavior."""

    _SECRET_PATTERNS: list[re.Pattern[str]] = field(
        default_factory=lambda: [
            re.compile(r"(?i)\b(api[_ -]?key|token|password|secret|credential)\s*[:=]\s*\S+"),
            re.compile(r"(?i)\b(postgresql|postgres|neo4j|mysql|mongodb)://\S+"),
            re.compile(r"(?i)\bsk-[A-Za-z0-9_-]+"),
        ]
    )
    _GOAL_TERMS: set[str] = field(
        default_factory=lambda: {
            "affected",
            "affects",
            "api",
            "blast radius",
            "database",
            "dependencies",
            "dependency",
            "depends",
            "downstream",
            "external",
            "impact",
            "internal",
            "protocol",
            "queue",
            "root cause",
            "root-cause",
            "service",
            "system",
            "upstream",
        }
    )
    _ALLOWED_FILTER_KEYS: set[str] = field(
        default_factory=lambda: {"direction", "relationship", "protocol", "propagate", "systemType", "maxDepth"}
    )
    _ALLOWED_PREFERENCE_KEYS: set[str] = field(
        default_factory=lambda: {"answerStyle", "detailLevel", "includeCypher"}
    )

    def validate_many(self, proposals: list[Any]) -> list[dict[str, Any]]:
        """Perform validate many."""
        validated = []
        for proposal in proposals:
            decision = self.validate(proposal)
            if decision.allowed and decision.proposal:
                validated.append(decision.proposal)
        return validated

    def validate(self, proposal: Any) -> MemoryWriteDecision:
        """Perform validate."""
        if not isinstance(proposal, dict):
            return self._reject("Proposal must be an object.")

        conversation_type = str(proposal.get("conversationType") or "unsupported").strip()
        if conversation_type not in ALLOWED_CONVERSATION_TYPES:
            return self._reject("Unsupported conversation type.")
        if conversation_type in {"small_talk", "unsupported"}:
            return self._reject("Conversation type is not stored in working memory.")

        memory_type = str(proposal.get("memoryType") or "none").strip()
        if memory_type == "none":
            return self._reject("No memory update requested.")
        if memory_type not in {"session_goal", "temporary_filter", "session_preference", "clarification"}:
            return self._reject("Unsupported memory proposal type.")

        confidence = self._bounded_confidence(proposal.get("confidence"))
        if confidence < MIN_PROPOSAL_CONFIDENCE:
            return self._reject("Memory proposal confidence is too low.")

        text = " ".join(str(proposal.get("text") or "").split())
        if len(text) > MAX_MEMORY_TEXT_LENGTH:
            return self._reject("Memory proposal text is too long.")
        if self._contains_secret(text):
            return self._reject("Memory proposal text contains a secret-like value.")

        entities = proposal.get("entities") if isinstance(proposal.get("entities"), dict) else {}
        if memory_type == "session_goal":
            if conversation_type != "graph_task":
                return self._reject("Session goals require graph_task conversation type.")
            return self._with_conversation_type(
                self._validate_session_goal(text, confidence, entities),
                conversation_type,
            )
        if memory_type == "temporary_filter":
            if conversation_type != "graph_followup":
                return self._reject("Temporary filters require graph_followup conversation type.")
            return self._with_conversation_type(
                self._validate_temporary_filter(confidence, entities),
                conversation_type,
            )
        if memory_type == "session_preference":
            if conversation_type != "session_preference":
                return self._reject("Session preferences require session_preference conversation type.")
            return self._with_conversation_type(
                self._validate_session_preference(confidence, entities),
                conversation_type,
            )
        if memory_type == "clarification":
            if conversation_type != "clarification_reply":
                return self._reject("Clarifications require clarification_reply conversation type.")
            return self._with_conversation_type(
                self._validate_clarification(text, confidence),
                conversation_type,
            )
        return self._reject("Unsupported memory proposal type.")

    def _validate_session_goal(
        self,
        text: str,
        confidence: float,
        entities: dict[str, Any],
    ) -> MemoryWriteDecision:
        """Internal helper for validate session goal."""
        if not text:
            return self._reject("Session goal proposal requires text.")
        if not self._has_goal_signal(text, entities):
            return self._reject("Session goal proposal has no graph or follow-up signal.")
        return self._allow({"memoryType": "session_goal", "text": text, "confidence": confidence})

    def _validate_temporary_filter(
        self,
        confidence: float,
        entities: dict[str, Any],
    ) -> MemoryWriteDecision:
        """Internal helper for validate temporary filter."""
        filters = {}
        for key, value in entities.items():
            if key not in self._ALLOWED_FILTER_KEYS:
                continue
            normalized = self._normalize_filter(key, value)
            if normalized is not None:
                filters[key] = normalized
        if not filters:
            return self._reject("Temporary filter proposal has no valid filters.")
        return self._allow({"memoryType": "temporary_filter", "entities": filters, "confidence": confidence})

    def _validate_session_preference(
        self,
        confidence: float,
        entities: dict[str, Any],
    ) -> MemoryWriteDecision:
        """Internal helper for validate session preference."""
        preferences = {}
        for key, value in entities.items():
            if key not in self._ALLOWED_PREFERENCE_KEYS:
                continue
            normalized = self._normalize_preference(key, value)
            if normalized is not None:
                preferences[key] = normalized
        if not preferences:
            return self._reject("Session preference proposal has no valid preferences.")
        return self._allow({"memoryType": "session_preference", "entities": preferences, "confidence": confidence})

    def _validate_clarification(self, text: str, confidence: float) -> MemoryWriteDecision:
        """Internal helper for validate clarification."""
        if not text:
            return self._reject("Clarification proposal requires text.")
        return self._allow({"memoryType": "clarification", "text": text, "confidence": confidence})

    def _normalize_filter(self, key: str, value: Any) -> Any:
        """Internal helper for normalize filter."""
        if key == "direction" and str(value) in {"downstream", "upstream"}:
            return str(value)
        if key == "relationship" and str(value).upper() == "AFFECTS":
            return "AFFECTS"
        if key == "protocol":
            normalized = str(value or "").strip()
            return normalized if 0 < len(normalized) <= 60 and not self._contains_secret(normalized) else None
        if key == "propagate" and isinstance(value, bool):
            return value
        if key == "systemType" and str(value) in {"Internal", "External"}:
            return str(value)
        if key == "maxDepth":
            try:
                return max(1, min(10, int(value)))
            except (TypeError, ValueError):
                return None
        return None

    def _normalize_preference(self, key: str, value: Any) -> Any:
        """Internal helper for normalize preference."""
        if key == "answerStyle" and str(value) == "simple":
            return "simple"
        if key == "detailLevel" and str(value) in {"short", "detailed"}:
            return str(value)
        if key == "includeCypher" and isinstance(value, bool):
            return value
        return None

    def _has_goal_signal(self, text: str, entities: dict[str, Any]) -> bool:
        """Internal helper for has goal signal."""
        normalized = text.lower()
        if any(term in normalized for term in self._GOAL_TERMS):
            return True
        return any(key in entities for key in {"direction", "systemId", "systemIds", "rawSystemId"})

    def _contains_secret(self, text: str) -> bool:
        """Internal helper for contains secret."""
        return any(pattern.search(str(text or "")) for pattern in self._SECRET_PATTERNS)

    def _bounded_confidence(self, value: Any) -> float:
        """Internal helper for bounded confidence."""
        try:
            return max(0.0, min(1.0, float(value)))
        except (TypeError, ValueError):
            return 0.0

    def _allow(self, proposal: dict[str, Any]) -> MemoryWriteDecision:
        """Internal helper for allow."""
        return MemoryWriteDecision(allowed=True, proposal=proposal)

    def _reject(self, reason: str) -> MemoryWriteDecision:
        """Internal helper for reject."""
        return MemoryWriteDecision(allowed=False, reason=reason)

    def _with_conversation_type(
        self,
        decision: MemoryWriteDecision,
        conversation_type: str,
    ) -> MemoryWriteDecision:
        """Internal helper for with conversation type."""
        if not decision.allowed or not decision.proposal:
            return decision
        return MemoryWriteDecision(
            allowed=True,
            proposal={**decision.proposal, "conversationType": conversation_type},
        )

"""Service-layer logic for response builders."""

from typing import Any

from ..ai_model import GeminiTextClient
from ..graph import GraphChatPromptBuilder
from .constants import (
    DEFAULT_FOLLOW_UPS,
    GENERIC_CHAT_CONTEXT,
    NEEDS_CLARIFICATION_CONTEXT,
    SAFE_QUERY_FAILURE_CONTEXT,
    UNSUPPORTED_CONTEXT,
)


ROUTE_RESPONSE_CONFIG = {
    "needs_clarification": {
        "context": NEEDS_CLARIFICATION_CONTEXT,
        "status": "needs_clarification",
        "intent": "routeNeedsClarification",
        "message": "The chatbot needs a more specific graph question.",
    },
    "unsupported": {
        "context": UNSUPPORTED_CONTEXT,
        "status": "unsupported",
        "intent": "routeUnsupported",
        "message": "The chatbot cannot support this request.",
    },
    "generic_chat": {
        "context": GENERIC_CHAT_CONTEXT,
        "status": "ok",
        "intent": "genericChat",
        "message": "Answered without graph tool execution.",
    },
}


# Builds graph-chat responses that do not execute graph tools.
class GraphChatResponseFactory:
    """Encapsulates graph chat response factory behavior."""
    def __init__(
        self,
        model_client: GeminiTextClient | None = None,
        prompt_builder: GraphChatPromptBuilder | None = None,
    ):
        """Internal helper for initialize the instance."""
        self.model_client = model_client or GeminiTextClient()
        self.prompt_builder = prompt_builder or GraphChatPromptBuilder()

    # Sends non-graph questions to GenAI without exposing graph tools.
    def build_non_graph_response(
        self,
        question: str,
        history: list[dict[str, Any]],
        route_decision: dict[str, Any],
    ) -> dict[str, Any]:
        """Build non graph response."""
        config = ROUTE_RESPONSE_CONFIG.get(route_decision["route"], ROUTE_RESPONSE_CONFIG["generic_chat"])
        context_defaults = config["context"]
        context = {
            **context_defaults,
            "reason": route_decision.get("reason") or context_defaults["reason"],
        }
        answer = self.synthesize_product_fallback_answer(question, history, context)
        return {
            "status": config["status"],
            "intent": config["intent"],
            "message": config["message"],
            "answer": answer,
            "data": None,
            "toolTrace": [],
            "aiExplanation": "",
            "routeDecision": route_decision,
            "followUpSuggestions": DEFAULT_FOLLOW_UPS,
        }

    # Returns a safe response for write or destructive graph requests.
    def build_disabled_write_response(
        self,
        question: str,
        history: list[dict[str, Any]],
        disabled_request: dict[str, Any],
    ) -> dict[str, Any]:
        """Build disabled write response."""
        context = {
            "reason": f"The user asked to {disabled_request['operation']} a graph {disabled_request['target']}.",
            "policy": disabled_request["policy"],
            "alternatives": disabled_request["alternatives"],
        }
        answer = self.synthesize_product_fallback_answer(question, history, context)
        return {
            "status": "unsupported",
            "intent": "blockedWriteOperation",
            "params": {
                "operation": disabled_request["operation"],
                "target": disabled_request["target"],
            },
            "message": "This chatbot cannot perform destructive graph operations.",
            "confidence": 0.95,
            "reason": context["reason"],
            "alternatives": ["listSystems", "getSystemById", "explainImportCsv"],
            "answer": answer,
            "followUpSuggestions": [
                "List systems.",
                "How do I import a CSV?",
                "What systems are affected by AUTH-SVC?",
            ],
        }

    # Builds a helpful response when graph query execution cannot proceed.
    def synthesize_safe_query_failure_answer(
        self,
        question: str,
        history: list[dict[str, Any]],
        failure_reason: str,
    ) -> str:
        """Perform synthesize safe query failure answer."""
        return self.synthesize_product_fallback_answer(
            question,
            history,
            {
                **SAFE_QUERY_FAILURE_CONTEXT,
                "reason": failure_reason,
            },
        )

    # Answers capability or product questions without graph tool execution.
    def synthesize_product_fallback_answer(
        self,
        question: str,
        history: list[dict[str, Any]],
        context: dict[str, Any],
    ) -> str:
        """Perform synthesize product fallback answer."""
        try:
            answer = self.model_client.generate_text(
                self.prompt_builder.build_product_fallback_prompt(question, history, context),
                "product fallback",
            )
            if answer:
                return answer
        except Exception:
            pass
        return f"{context.get('policy')} You can still inspect the graph or use the existing controlled import and add-system workflows."


# Normalizes chat history before it reaches routing, model, or tool orchestration.
class GraphChatHistoryNormalizer:
    # Normalizes chat history into a compact list of recent turns.
    """Encapsulates graph chat history normalizer behavior."""
    def normalize(self, history: Any) -> list[dict[str, Any]]:
        """Perform normalize."""
        if not isinstance(history, list):
            return []

        normalized = []
        for turn in history:
            if not isinstance(turn, dict):
                continue
            role = "assistant" if turn.get("role") == "assistant" else "user"
            message = str(turn.get("message") or turn.get("content") or "").strip()
            answer = str(turn.get("answer") or "").strip()
            intent = turn.get("intent") if isinstance(turn.get("intent"), str) else None
            params = turn.get("params") if isinstance(turn.get("params"), dict) else {}
            normalized_params = {
                "systemId": self._normalize_optional_string(params.get("systemId")),
                "protocol": self._normalize_optional_string(params.get("protocol")),
                "systemType": self._normalize_optional_string(params.get("systemType")),
            }

            if message or answer or intent or any(normalized_params.values()):
                normalized.append(
                    {
                        "role": role,
                        "message": message,
                        "answer": answer,
                        "intent": intent,
                        "params": normalized_params,
                    }
                )

        return normalized[-6:]

    # Normalizes optional string fields from request history.
    def _normalize_optional_string(self, value: Any) -> str | None:
        """Internal helper for normalize optional string."""
        if not value:
            return None
        normalized = str(value).strip()
        return normalized or None
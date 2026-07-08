"""Service-layer logic for chat service."""

import re
from typing import Any

from ..ai_model import GeminiTextClient, GraphExplanationService
from ..graph import (
    DestructiveGraphRequestPolicy,
    GraphChatAnswerVerifier,
    GraphChatPromptBuilder,
    GraphService,
    SystemReferenceResolver,
)
from ..ai_agent import LangGraphInvestigationAgentRunner
from ..memory import LongTermMemoryService, PostgresSessionService
from .constants import DEFAULT_FOLLOW_UPS
from .intent_routing import GraphIntentClassifier, GraphToolRoutingPolicy
from .memory_curation import MemoryCurationService
from .memory_coordinator import GraphChatMemoryCoordinator
from .response_builders import GraphChatHistoryNormalizer, GraphChatResponseFactory
from .tool_explanations import GraphToolExplanationBuilder
from .verification_policy import GraphAnswerVerificationPolicy


# Coordinates destructive-request checks, tool execution, model answers, and verification.
class GraphChatService:
    """Encapsulates graph chat service behavior."""
    def __init__(
        self,
        graph_service: GraphService | None = None,
        model_client: GeminiTextClient | None = None,
        verifier: GraphChatAnswerVerifier | None = None,
        prompt_builder: GraphChatPromptBuilder | None = None,
        explanation_service: GraphExplanationService | None = None,
        agent_runner: LangGraphInvestigationAgentRunner | None = None,
        routing_policy: GraphToolRoutingPolicy | None = None,
        intent_classifier: GraphIntentClassifier | None = None,
        response_factory: GraphChatResponseFactory | None = None,
        history_normalizer: GraphChatHistoryNormalizer | None = None,
        explanation_builder: GraphToolExplanationBuilder | None = None,
        verification_policy: GraphAnswerVerificationPolicy | None = None,
        session_service: PostgresSessionService | None = None,
        long_term_memory_service: LongTermMemoryService | None = None,
        memory_coordinator: GraphChatMemoryCoordinator | None = None,
        memory_curation_service: MemoryCurationService | None = None,
    ):
        """Internal helper for initialize the instance."""
        self.graph_service = graph_service or GraphService()
        self.model_client = model_client or GeminiTextClient()
        self.verifier = verifier or GraphChatAnswerVerifier()
        self.prompt_builder = prompt_builder or GraphChatPromptBuilder()
        self.explanation_service = explanation_service or GraphExplanationService()
        self.resolver = SystemReferenceResolver(self.graph_service)
        self.destructive_policy = DestructiveGraphRequestPolicy()
        self.agent_runner = agent_runner or LangGraphInvestigationAgentRunner()
        self.routing_policy = routing_policy or GraphToolRoutingPolicy()
        self.intent_classifier = intent_classifier or GraphIntentClassifier(self.model_client)
        self.response_factory = response_factory or GraphChatResponseFactory(
            self.model_client,
            self.prompt_builder,
        )
        self.history_normalizer = history_normalizer or GraphChatHistoryNormalizer()
        self.explanation_builder = explanation_builder or GraphToolExplanationBuilder(self.explanation_service)
        self.verification_policy = verification_policy or GraphAnswerVerificationPolicy()
        self.memory_coordinator = memory_coordinator or GraphChatMemoryCoordinator(
            session_service=session_service,
            long_term_memory_service=long_term_memory_service,
            history_normalizer=self.history_normalizer,
        )
        self.memory_curation_service = memory_curation_service or MemoryCurationService(self.model_client, self.resolver)

    # Answers one graph-chat question with structured data and explanation metadata.
    def answer_graph_query(
        self,
        question: str,
        history: list[dict[str, Any]] | None = None,
        user_id: str = "",
        session_id: str = "",
    ) -> dict[str, Any]:
        """Perform answer graph query."""
        normalized_question = str(question or "").strip()
        normalized_history = self._normalize_history(history)
        if not normalized_question:
            raise ValueError("question is required.")

        disabled_write_request = self.destructive_policy.detect(normalized_question)
        if disabled_write_request:
            return self._build_disabled_write_response(normalized_question, normalized_history, disabled_write_request)

        normalized_session_id = str(session_id or "").strip()
        if not normalized_session_id and self.routing_policy.has_generic_intent(normalized_question):
            route_decision = {
                "route": "generic_chat",
                "confidence": 1,
                "reason": "Backend override: matched deterministic generic chat pattern before session creation.",
                "possibleGraphIntent": "unknown",
            }
            return self._build_non_graph_response(normalized_question, normalized_history, route_decision)

        memory_context = self.memory_coordinator.prepare(user_id, session_id, normalized_question)
        if memory_context:
            normalized_history = memory_context["history"]
        session_state = memory_context.get("sessionState", {}) if memory_context else {}

        route_decision = self._classify_route(normalized_question, normalized_history, session_state)
        if route_decision["route"] == "memory_curation":
            if not memory_context:
                return {
                    "status": "unsupported",
                    "intent": "memoryCuration",
                    "message": "Long-term memory curation requires a userId.",
                    "answer": "I can curate this as long-term memory only when the request includes a userId, because memory proposals need durable session attribution before they can enter the pipeline.",
                    "data": None,
                    "toolTrace": [],
                    "longTermMemoryProposals": [],
                    "routeDecision": route_decision,
                }
            response = self.memory_curation_service.curate(normalized_question, normalized_history, self.resolver)
            response["routeDecision"] = route_decision
            return self.memory_coordinator.finalize(memory_context, normalized_question, response)

        if route_decision["route"] != "graph_query":
            if route_decision["route"] == "needs_clarification":
                response = self._build_non_graph_response(normalized_question, normalized_history, route_decision)
                return self.memory_coordinator.finalize(memory_context, normalized_question, response)
            response = self._build_non_graph_response(normalized_question, normalized_history, route_decision)
            return response

        agent_result = self._run_graph_tool_agent(normalized_question, normalized_history, memory_context)
        if agent_result:
            response = self._verify_graph_agent_result(normalized_question, agent_result)
            response["routeDecision"] = route_decision
            return self.memory_coordinator.finalize(memory_context, normalized_question, response)

        direct_tool_response = self._run_direct_graph_tool(normalized_question, force=True)
        if direct_tool_response:
            response = self._verify_graph_agent_result(normalized_question, direct_tool_response)
            response["routeDecision"] = route_decision
            return self.memory_coordinator.finalize(memory_context, normalized_question, response)

        response = {
            "status": "unsupported",
            "intent": "graphToolAgentFallback",
            "message": "The graph agent could not complete this request safely.",
            "reason": "The primary read-only graph agent failed or returned invalid output.",
            "answer": self._synthesize_safe_query_failure_answer(
                normalized_question,
                normalized_history,
                "The primary read-only graph agent could not produce a safe answer for this request.",
            ),
            "followUpSuggestions": DEFAULT_FOLLOW_UPS,
            "routeDecision": route_decision,
        }
        return self.memory_coordinator.finalize(memory_context, normalized_question, response)

    # Runs the LangGraph tool loop for one graph-chat question.
    def _run_graph_tool_agent(
        self,
        question: str,
        history: list[dict[str, Any]],
        memory_context: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        """Internal helper for run graph tool agent."""
        try:
            agent_result = self.agent_runner.run(
                question,
                history,
                self.graph_service,
                self.resolver,
                user_id=memory_context.get("userId", "") if memory_context else "",
                session_id=memory_context.get("sessionId", "") if memory_context else "",
                session_state=memory_context.get("sessionState", {}) if memory_context else {},
                session_events=memory_context.get("sessionEvents", []) if memory_context else [],
                long_term_memory_service=(
                    self.memory_coordinator.long_term_memory_service if memory_context else None
                ),
            )
            agent_result["aiExplanation"] = self._synthesize_graph_tool_explanation(
                question,
                history,
                agent_result.get("toolTrace") or [],
                agent_result.get("data"),
                agent_result.get("memoryReferences") or [],
            )
            if not agent_result.get("followUpSuggestions"):
                agent_result["followUpSuggestions"] = DEFAULT_FOLLOW_UPS
            return agent_result
        except Exception as error:
            print("[LangGraph] investigation agent failed:", str(error))
            return None

    # Executes simple read-only graph tools without waiting for an LLM tool-selection loop.
    def _run_direct_graph_tool(self, question: str, force: bool = False) -> dict[str, Any] | None:
        """Internal helper for run direct graph tool."""
        tool_name = self.routing_policy.select_direct_tool(question)
        if not tool_name:
            return None

        try:
            print("[GraphTool] direct graph tool selected:", {"tool": tool_name, "question": question})
            actual_tool_name = tool_name
            if tool_name == "countSystems":
                systems = self.graph_service.list_systems()
                data = {"count": len(systems), "label": "systems"}
                answer = f"You have {len(systems)} systems currently registered in the inventory."
            elif tool_name == "listSystems":
                systems = self.graph_service.list_systems()
                data = systems
                answer = self._format_list_answer("systems", systems)
            elif tool_name == "listProtocols":
                protocols = self.graph_service.list_protocols()
                data = protocols
                answer = self._format_list_answer("protocols", protocols)
            elif tool_name == "listSystemTypes":
                system_types = self.graph_service.list_system_types()
                data = system_types
                answer = self._format_list_answer("system types", system_types)
            else:
                return None
        except Exception as error:
            if force:
                print("[GraphTool] direct graph tool failed:", str(error))
            return None

        response = {
            "status": "ok",
            "intent": "graphToolAgent",
            "message": "Answered via read-only graph tool.",
            "answer": answer,
            "data": data,
            "toolTrace": [
                {
                    "step": 1,
                    "tool": actual_tool_name,
                    "args": {},
                    "reason": "Selected by deterministic graph routing before model fallback.",
                    "result": self._summarize_direct_tool_result(data),
                }
            ],
            "aiExplanation": "",
            "followUpSuggestions": DEFAULT_FOLLOW_UPS,
        }
        print(
            "[GraphTool] direct graph tool response:",
            {
                "tool": actual_tool_name,
                "answer": response["answer"],
                "result": response["toolTrace"][0]["result"],
            },
        )
        return response

    # Formats a direct list-tool answer without inventing missing data.
    def _format_list_answer(self, label: str, values: list[Any]) -> str:
        """Internal helper for format list answer."""
        if not values:
            return f"No {label} are currently registered in the graph."
        return (
            f"Found {len(values)} registered {label} in the graph. "
            "The complete result set is shown below for inspection."
        )

    # Builds compact direct-tool trace metadata for frontend and verifier use.
    def _summarize_direct_tool_result(self, data: Any) -> Any:
        """Internal helper for summarize direct tool result."""
        if isinstance(data, list):
            return {"kind": "array", "count": len(data), "sample": data[:5]}
        return data

    # Classifies whether the request should enter the graph-agent tool loop.
    def _classify_route(
        self,
        question: str,
        history: list[dict[str, Any]],
        session_state: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Internal helper for classify route."""
        route_decision = self.intent_classifier.classify(question, history, session_state or {})
        return self._apply_route_safety_overrides(question, route_decision, session_state or {})

    # Keeps backend-owned routing safety after Gemini's first-pass classification.
    def _apply_route_safety_overrides(
        self,
        question: str,
        route_decision: dict[str, Any],
        session_state: dict[str, Any],
    ) -> dict[str, Any]:
        """Internal helper for apply route safety overrides."""
        if self.routing_policy.has_memory_retrieval_intent(question):
            return {
                **route_decision,
                "route": "graph_query",
                "confidence": max(self._route_confidence(route_decision), 1),
                "reason": self._append_route_reason(
                    route_decision,
                    "Backend override: matched deterministic long-term memory retrieval pattern.",
                ),
                "possibleGraphIntent": "memory_retrieval",
            }

        if self.routing_policy.has_memory_curation_intent(question):
            return {
                **route_decision,
                "route": "memory_curation",
                "confidence": max(self._route_confidence(route_decision), 1),
                "reason": self._append_route_reason(
                    route_decision,
                    "Backend override: matched deterministic long-term memory curation pattern.",
                ),
                "possibleGraphIntent": route_decision.get("possibleGraphIntent") or "memory_curation",
            }

        if self.routing_policy.has_graph_intent(question):
            return {
                **route_decision,
                "route": "graph_query",
                "confidence": max(self._route_confidence(route_decision), 1),
                "reason": self._append_route_reason(
                    route_decision,
                    "Backend override: matched deterministic graph intent pattern.",
                ),
            }

        if (
            route_decision.get("route") == "generic_chat"
            and self._looks_like_resolution_update(question)
            and self._current_session_system_ids(session_state)
        ):
            return {
                **route_decision,
                "route": "graph_query",
                "confidence": max(self._route_confidence(route_decision), 0.95),
                "reason": self._append_route_reason(
                    route_decision,
                    "Backend override: resolution/root-cause follow-up for the current session system.",
                ),
                "possibleGraphIntent": "resolution_update",
            }

        if self.routing_policy.has_generic_intent(question):
            return {
                **route_decision,
                "route": "generic_chat",
                "confidence": max(self._route_confidence(route_decision), 1),
                "reason": self._append_route_reason(
                    route_decision,
                    "Backend override: matched deterministic generic chat pattern.",
                ),
                "possibleGraphIntent": route_decision.get("possibleGraphIntent") or "unknown",
            }

        return route_decision

    def _looks_like_resolution_update(self, question: str) -> bool:
        """Internal helper for looks like resolution update."""
        normalized = str(question or "").lower()
        return bool(
            re.search(
                r"\b(fixed|resolved|recovered|restored|restarted|restart|rolled back|rollback|"
                r"mitigated|root cause|because of|caused by|was down because|runtime errors?)\b",
                normalized,
            )
        )

    def _current_session_system_ids(self, session_state: dict[str, Any]) -> list[str]:
        """Internal helper for current session system ids."""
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

    def _append_route_reason(self, route_decision: dict[str, Any], reason: str) -> str:
        """Internal helper for append route reason."""
        existing_reason = str(route_decision.get("reason") or "").strip()
        return f"{existing_reason} {reason}".strip() if existing_reason else reason

    def _route_confidence(self, route_decision: dict[str, Any]) -> float:
        """Internal helper for route confidence."""
        try:
            return max(0, min(1, float(route_decision.get("confidence") or 0)))
        except (TypeError, ValueError):
            return 0

    # Sends non-graph questions to GenAI without exposing graph tools.
    def _build_non_graph_response(
        self,
        question: str,
        history: list[dict[str, Any]],
        route_decision: dict[str, Any],
    ) -> dict[str, Any]:
        """Internal helper for build non graph response."""
        return self.response_factory.build_non_graph_response(question, history, route_decision)

    # Asks the explanation service to describe the graph result behind an answer.
    def _synthesize_graph_tool_explanation(
        self,
        question: str,
        history: list[dict[str, Any]],
        tool_trace: list[dict[str, Any]],
        graph_data: Any,
        memory_references: list[dict[str, Any]] | None = None,
    ) -> str:
        """Internal helper for synthesize graph tool explanation."""
        return self.explanation_builder.synthesize(question, history, tool_trace, graph_data, memory_references or [])

    # Runs answer verification only for graph answers with higher hallucination risk.
    def _verify_graph_agent_result(self, question: str, agent_result: dict[str, Any]) -> dict[str, Any]:
        """Internal helper for verify graph agent result."""
        if not agent_result.get("answer") or not isinstance(agent_result.get("toolTrace"), list):
            return agent_result
        if self._uses_only_memory_or_resolution_tools(agent_result):
            return agent_result
        if not self._should_verify_graph_answer(question, agent_result):
            return agent_result

        verification_tool_trace = self._authoritative_verification_tool_trace(agent_result)
        if not verification_tool_trace:
            return agent_result
        verification = self.verifier.verify(
            {
                "question": question,
                "answer": agent_result.get("answer"),
                "graphData": agent_result.get("data"),
                "toolTrace": verification_tool_trace,
                "aiExplanation": agent_result.get("aiExplanation"),
            }
        )
        return self.verifier.apply_to_result(agent_result, verification)

    def _uses_only_memory_or_resolution_tools(self, agent_result: dict[str, Any]) -> bool:
        """Internal helper for uses only memory or resolution tools."""
        tool_trace = agent_result.get("toolTrace") or []
        tool_names = [
            str(item.get("tool") or "").strip()
            for item in tool_trace
            if isinstance(item, dict) and str(item.get("tool") or "").strip()
        ]
        if "recallLongTermMemory" not in tool_names:
            return False
        non_authoritative_tools = {
            "recallLongTermMemory",
            "resolveSystemReference",
            "proposeLongTermMemory",
            "proposeSessionMemoryUpdate",
        }
        return all(tool_name in non_authoritative_tools for tool_name in tool_names)

    def _authoritative_verification_tool_trace(self, agent_result: dict[str, Any]) -> list[dict[str, Any]]:
        """Internal helper for authoritative verification tool trace."""
        non_authoritative_tools = {
            "recallLongTermMemory",
            "proposeLongTermMemory",
            "proposeSessionMemoryUpdate",
        }
        return [
            item
            for item in (agent_result.get("toolTrace") or [])
            if isinstance(item, dict) and str(item.get("tool") or "").strip() not in non_authoritative_tools
        ]

    # Decides whether the answer needs the extra verifier model call.
    def _should_verify_graph_answer(self, question: str, agent_result: dict[str, Any]) -> bool:
        """Internal helper for should verify graph answer."""
        return self.verification_policy.should_verify(question, agent_result)

    # Builds a helpful response when graph query execution cannot proceed.
    def _synthesize_safe_query_failure_answer(
        self,
        question: str,
        history: list[dict[str, Any]],
        failure_reason: str,
    ) -> str:
        """Internal helper for synthesize safe query failure answer."""
        return self.response_factory.synthesize_safe_query_failure_answer(question, history, failure_reason)

    # Returns a safe response for write or destructive graph requests.
    def _build_disabled_write_response(
        self,
        question: str,
        history: list[dict[str, Any]],
        disabled_request: dict[str, Any],
    ) -> dict[str, Any]:
        """Internal helper for build disabled write response."""
        return self.response_factory.build_disabled_write_response(question, history, disabled_request)

    # Normalizes chat history into a compact list of recent turns.
    def _normalize_history(self, history: Any) -> list[dict[str, Any]]:
        """Internal helper for normalize history."""
        return self.history_normalizer.normalize(history)
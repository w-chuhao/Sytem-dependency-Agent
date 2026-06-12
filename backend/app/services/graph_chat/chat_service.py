from typing import Any

from ..ai_model import GeminiTextClient, GraphExplanationService
from ..graph import (
    DestructiveGraphRequestPolicy,
    GraphAnswerVerifier,
    GraphChatPromptBuilder,
    GraphService,
    SystemReferenceResolver,
)
from ..ai_agent import LangGraphInvestigationAgentRunner
from ..memory import PostgresSessionService, UserPreferenceService
from .constants import DEFAULT_FOLLOW_UPS
from .intent_routing import GraphIntentClassifier, GraphToolRoutingPolicy
from .memory_coordinator import GraphChatMemoryCoordinator
from .response_builders import GraphChatHistoryNormalizer, GraphChatResponseFactory
from .tool_explanations import GraphToolExplanationBuilder
from .verification_policy import GraphAnswerVerificationPolicy


# Coordinates destructive-request checks, tool execution, model answers, and verification.
class GraphChatService:
    def __init__(
        self,
        graph_service: GraphService | None = None,
        model_client: GeminiTextClient | None = None,
        verifier: GraphAnswerVerifier | None = None,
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
        preference_service: UserPreferenceService | None = None,
        memory_coordinator: GraphChatMemoryCoordinator | None = None,
    ):
        self.graph_service = graph_service or GraphService()
        self.model_client = model_client or GeminiTextClient()
        self.verifier = verifier or GraphAnswerVerifier()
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
            session_service,
            preference_service,
            self.history_normalizer,
        )

    # Answers one graph-chat question with structured data and explanation metadata.
    def answer_graph_query(
        self,
        question: str,
        history: list[dict[str, Any]] | None = None,
        user_id: str = "",
        session_id: str = "",
    ) -> dict[str, Any]:
        normalized_question = str(question or "").strip()
        normalized_history = self._normalize_history(history)
        if not normalized_question:
            raise ValueError("question is required.")
        memory_context = self.memory_coordinator.prepare(user_id, session_id, normalized_question)
        if memory_context:
            normalized_history = memory_context["history"]

        disabled_write_request = self.destructive_policy.detect(normalized_question)
        if disabled_write_request:
            response = self._build_disabled_write_response(normalized_question, normalized_history, disabled_write_request)
            return self.memory_coordinator.finalize(memory_context, normalized_question, response)

        route_decision = self._classify_route(normalized_question, normalized_history)
        if route_decision["route"] != "graph_query":
            response = self._build_non_graph_response(normalized_question, normalized_history, route_decision)
            return self.memory_coordinator.finalize(memory_context, normalized_question, response)

        agent_result = self._run_graph_tool_agent(normalized_question, normalized_history, memory_context)
        if agent_result:
            response = self._verify_graph_agent_result(normalized_question, agent_result)
            return self.memory_coordinator.finalize(memory_context, normalized_question, response)

        direct_tool_response = self._run_direct_graph_tool(normalized_question, force=True)
        if direct_tool_response:
            response = self._verify_graph_agent_result(normalized_question, direct_tool_response)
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
        }
        return self.memory_coordinator.finalize(memory_context, normalized_question, response)

    # Runs the LangGraph tool loop for one graph-chat question.
    def _run_graph_tool_agent(
        self,
        question: str,
        history: list[dict[str, Any]],
        memory_context: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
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
                profile_preferences=memory_context.get("profilePreferences", []) if memory_context else [],
                preference_service=self.memory_coordinator.preference_service if memory_context else None,
            )
            agent_result["aiExplanation"] = self._synthesize_graph_tool_explanation(
                question,
                history,
                agent_result.get("toolTrace") or [],
                agent_result.get("data"),
            )
            if not agent_result.get("followUpSuggestions"):
                agent_result["followUpSuggestions"] = DEFAULT_FOLLOW_UPS
            return agent_result
        except Exception as error:
            print("[LangGraph] investigation agent failed:", str(error))
            return None

    # Executes simple read-only graph tools without waiting for an LLM tool-selection loop.
    def _run_direct_graph_tool(self, question: str, force: bool = False) -> dict[str, Any] | None:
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
        if not values:
            return f"No {label} are currently registered in the graph."
        bullets = "\n".join(f"- {value}" for value in values)
        return f"The registered {label} are:\n{bullets}"

    # Builds compact direct-tool trace metadata for frontend and verifier use.
    def _summarize_direct_tool_result(self, data: Any) -> Any:
        if isinstance(data, list):
            return {"kind": "array", "count": len(data), "sample": data[:5]}
        return data

    # Classifies whether the request should enter the graph-agent tool loop.
    def _classify_route(self, question: str, history: list[dict[str, Any]]) -> dict[str, Any]:
        if self.routing_policy.has_generic_intent(question):
            return {
                "route": "generic_chat",
                "confidence": 1,
                "reason": "Matched deterministic generic chat pattern.",
                "possibleGraphIntent": "unknown",
            }
        if self.routing_policy.has_graph_intent(question):
            return {
                "route": "graph_query",
                "confidence": 1,
                "reason": "Matched deterministic graph intent pattern.",
                "possibleGraphIntent": "unknown",
            }
        return self.intent_classifier.classify(question, history)

    # Sends non-graph questions to GenAI without exposing graph tools.
    def _build_non_graph_response(
        self,
        question: str,
        history: list[dict[str, Any]],
        route_decision: dict[str, Any],
    ) -> dict[str, Any]:
        return self.response_factory.build_non_graph_response(question, history, route_decision)

    # Asks the explanation service to describe the graph result behind an answer.
    def _synthesize_graph_tool_explanation(
        self,
        question: str,
        history: list[dict[str, Any]],
        tool_trace: list[dict[str, Any]],
        graph_data: Any,
    ) -> str:
        return self.explanation_builder.synthesize(question, history, tool_trace, graph_data)

    # Builds a graph explanation context object from a successful tool result.
    def _build_graph_explanation_context_from_tool_result(
        self,
        tool_trace: list[dict[str, Any]],
        graph_data: Any,
    ) -> dict[str, Any]:
        return self.explanation_builder.build_context(tool_trace, graph_data)

    # Runs answer verification only for graph answers with higher hallucination risk.
    def _verify_graph_agent_result(self, question: str, agent_result: dict[str, Any]) -> dict[str, Any]:
        if not agent_result.get("answer") or not isinstance(agent_result.get("toolTrace"), list):
            return agent_result
        if not self._should_verify_graph_answer(question, agent_result):
            return agent_result

        verification = self.verifier.verify(
            {
                "question": question,
                "answer": agent_result.get("answer"),
                "graphData": agent_result.get("data"),
                "toolTrace": agent_result.get("toolTrace"),
                "aiExplanation": agent_result.get("aiExplanation"),
            }
        )
        return self.verifier.apply_to_result(agent_result, verification)

    # Decides whether the answer needs the extra verifier model call.
    def _should_verify_graph_answer(self, question: str, agent_result: dict[str, Any]) -> bool:
        return self.verification_policy.should_verify(question, agent_result)

    # Detects candidate ambiguity without verifying clarification-only responses.
    def _has_ambiguous_resolution_signal(
        self,
        tool_trace: list[dict[str, Any]],
        agent_result: dict[str, Any],
    ) -> bool:
        return self.verification_policy.has_ambiguous_resolution_signal(tool_trace, agent_result)

    # Answers capability or product questions without graph tool execution.
    def _synthesize_product_fallback_answer(
        self,
        question: str,
        history: list[dict[str, Any]],
        context: dict[str, Any],
    ) -> str:
        return self.response_factory.synthesize_product_fallback_answer(question, history, context)

    # Builds a helpful response when graph query execution cannot proceed.
    def _synthesize_safe_query_failure_answer(
        self,
        question: str,
        history: list[dict[str, Any]],
        failure_reason: str,
    ) -> str:
        return self.response_factory.synthesize_safe_query_failure_answer(question, history, failure_reason)

    # Returns a safe response for write or destructive graph requests.
    def _build_disabled_write_response(
        self,
        question: str,
        history: list[dict[str, Any]],
        disabled_request: dict[str, Any],
    ) -> dict[str, Any]:
        return self.response_factory.build_disabled_write_response(question, history, disabled_request)

    # Normalizes chat history into a compact list of recent turns.
    def _normalize_history(self, history: Any) -> list[dict[str, Any]]:
        return self.history_normalizer.normalize(history)

    # Normalizes optional string fields from request history.
    def _normalize_optional_string(self, value: Any) -> str | None:
        return self.history_normalizer._normalize_optional_string(value)

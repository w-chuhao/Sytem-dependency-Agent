"""Service-layer orchestration for graph chat."""

from typing import Any

from ...ai_agent import LangGraphInvestigationAgentRunner
from ...ai_context import capture_context_diagnostics
from ...ai_model import AITextClient, GraphExplanationService
from ...graph import (
    DestructiveGraphRequestPolicy,
    GraphChatAnswerVerifier,
    GraphChatPromptBuilder,
    GraphService,
    SystemReferenceResolver,
)
from ..intent_routing import GraphIntentClassifier, GraphToolRoutingPolicy
from ..follow_up import ShortTermContextSelector
from ...memory import GraphChatMemoryCoordinator, LongTermMemoryService, MemoryCurationService, PostgresSessionService
from ..response_builders import GraphChatHistoryNormalizer, GraphChatResponseFactory
from ..tool_explanations import GraphToolExplanationBuilder
from ..verification_policy import GraphAnswerVerificationPolicy
from .direct_tools import format_list_answer, run_direct_graph_tool, summarize_direct_tool_result
from .routing import classify_route
from .verification import (
    authoritative_verification_tool_trace,
    uses_only_memory_or_resolution_tools,
    verify_graph_agent_result,
)


class GraphChatService:
    """Coordinate graph chat routing, tool execution, and safe responses."""

    def __init__(
        self,
        graph_service: GraphService | None = None,
        model_client: AITextClient | None = None,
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
        context_selector: ShortTermContextSelector | None = None,
    ):
        """Initialize graph chat collaborators with safe defaults."""
        self.graph_service = graph_service or GraphService()
        self.model_client = model_client or AITextClient()
        self.context_selector = context_selector or ShortTermContextSelector(self.model_client)
        self.verifier = verifier or GraphChatAnswerVerifier()
        self.prompt_builder = prompt_builder or GraphChatPromptBuilder()
        self.explanation_service = explanation_service or GraphExplanationService()
        self.resolver = SystemReferenceResolver(self.graph_service)
        self.destructive_policy = DestructiveGraphRequestPolicy()
        self.agent_runner = agent_runner or LangGraphInvestigationAgentRunner()
        # Model-led routing stays intact; this policy is used only by the bounded
        # deterministic fallback after the model pipeline cannot complete safely.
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

    @capture_context_diagnostics
    def answer_graph_query(
        self,
        question: str,
        history: list[dict[str, Any]] | None = None,
        user_id: str = "",
        session_id: str = "",
    ) -> dict[str, Any]:
        """Answer one graph-chat question with structured response metadata."""
        normalized_question = str(question or "").strip()
        normalized_history = self._normalize_history(history)
        if not normalized_question:
            raise ValueError("question is required.")

        disabled_write_request = self.destructive_policy.detect(normalized_question)
        if disabled_write_request:
            return self._build_disabled_write_response(normalized_question, normalized_history, disabled_write_request)

        context_decision = self.context_selector.select(
            normalized_question, bool(str(session_id or "").strip() or normalized_history),
        )
        if context_decision["required"]:
            memory_context = self.memory_coordinator.prepare(user_id, session_id, normalized_question)
        else:
            memory_context = self.memory_coordinator.open_session(user_id, session_id, normalized_question)
            normalized_history = []
        if memory_context:
            # A newly created session has no stored turns; preserve browser context.
            normalized_history = memory_context.get("history") or normalized_history
        session_state = memory_context.get("sessionState", {}) if memory_context else {}

        route_decision = self._classify_route(normalized_question, normalized_history, session_state)
        route_decision["sessionContext"] = context_decision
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
            if route_decision.get("routingFailure"):
                response = self._build_ai_unavailable_response(route_decision)
                return self.memory_coordinator.finalize(memory_context, normalized_question, response)
            response = self._build_non_graph_response(normalized_question, normalized_history, route_decision)
            if route_decision["route"] == "generic_chat":
                return self.memory_coordinator.finalize(memory_context, normalized_question, response)
            return response

        agent_result = self._run_graph_tool_agent(
            normalized_question,
            normalized_history,
            memory_context,
            route_decision.get("incidentFrame"),
        )
        fallback_agent_result = None
        if agent_result and agent_result.pop("_fallbackRequired", False):
            fallback_agent_result = agent_result
        elif agent_result:
            response = self._verify_graph_agent_result(normalized_question, agent_result)
            response["routeDecision"] = route_decision
            return self.memory_coordinator.finalize(memory_context, normalized_question, response)

        direct_tool_response = self._run_direct_graph_tool(normalized_question, force=True)
        if direct_tool_response:
            response = self._verify_graph_agent_result(normalized_question, direct_tool_response)
            if fallback_agent_result:
                combined_trace = [
                    *(fallback_agent_result.get("toolTrace") or []),
                    *(response.get("toolTrace") or []),
                ]
                response["toolTrace"] = [
                    {**item, "step": index}
                    for index, item in enumerate(combined_trace, start=1)
                ]
                response["evidence"] = fallback_agent_result.get("evidence") or []
                response["references"] = fallback_agent_result.get("references") or []
                response["orchestrationTrace"] = fallback_agent_result.get("orchestrationTrace") or []
            response["routeDecision"] = route_decision
            return self.memory_coordinator.finalize(memory_context, normalized_question, response)

        if fallback_agent_result:
            fallback_agent_result["routeDecision"] = route_decision
            return self.memory_coordinator.finalize(memory_context, normalized_question, fallback_agent_result)

        response = self._build_ai_unavailable_response(route_decision)
        return self.memory_coordinator.finalize(memory_context, normalized_question, response)

    def _run_graph_tool_agent(
        self,
        question: str,
        history: list[dict[str, Any]],
        memory_context: dict[str, Any] | None = None,
        incident_frame: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        """Run the LangGraph tool loop for one graph-chat question."""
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
                incident_frame=incident_frame or {},
            )
            # An explicit empty explanation is a valid concise answer; only fill a missing field.
            if not agent_result.get("_fallbackRequired") and agent_result.get("aiExplanation") is None:
                agent_result["aiExplanation"] = self._synthesize_graph_tool_explanation(
                    question,
                    history,
                    agent_result.get("toolTrace") or [],
                    agent_result.get("data"),
                    agent_result.get("memoryReferences") or [],
                )
            return agent_result
        except Exception as error:
            print("[LangGraph] investigation agent failed:", str(error))
            return None

    def _run_direct_graph_tool(self, question: str, force: bool = False) -> dict[str, Any] | None:
        """Execute a deterministic graph tool without entering the model tool loop."""
        return run_direct_graph_tool(self.graph_service, self.routing_policy, question, force=force)

    def _format_list_answer(self, label: str, values: list[Any]) -> str:
        """Format a compact list answer for deterministic tool responses."""
        return format_list_answer(label, values)

    def _summarize_direct_tool_result(self, data: Any) -> Any:
        """Summarize deterministic tool output for traces and verification."""
        return summarize_direct_tool_result(data)

    def _classify_route(
        self,
        question: str,
        history: list[dict[str, Any]],
        session_state: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Classify whether the request should enter the graph-agent tool loop."""
        return classify_route(self.intent_classifier, self.routing_policy, question, history, session_state)

    def _build_ai_unavailable_response(self, route_decision: dict[str, Any]) -> dict[str, Any]:
        """Return a transparent failure without substituting deterministic tools."""
        return {
            "status": "unsupported",
            "intent": "agentUnavailable",
            "message": "The AI investigation service is temporarily unavailable.",
            "reason": route_decision.get("reason") or "The AI router could not complete this request.",
            "answer": "I couldn't complete this investigation because the AI service did not return a valid response after 4 attempts. Please try again.",
            "data": None,
            "toolTrace": [],
            "agentDiagnostics": {
                "routingAttempts": route_decision.get("routingAttempts"),
                "routingRetryReasons": route_decision.get("routingRetryReasons", []),
            },
            "followUpSuggestions": [],
        }

    def _build_agent_unavailable_result(self, error: Exception) -> dict[str, Any]:
        """Normalize runner failures without exposing provider internals to users."""
        message = " ".join(str(error or "").split())[:200]
        return {
            "status": "unsupported",
            "intent": "agentUnavailable",
            "message": "The AI investigation service is temporarily unavailable.",
            "answer": "I couldn't complete this investigation because the AI service was unavailable. Please try again.",
            "data": None,
            "toolTrace": [],
            "agentDiagnostics": {"runnerFailure": message or "The investigation runner failed."},
            "followUpSuggestions": [],
        }

    def _build_non_graph_response(
        self,
        question: str,
        history: list[dict[str, Any]],
        route_decision: dict[str, Any],
    ) -> dict[str, Any]:
        """Send non-graph questions to the model without exposing graph tools."""
        return self.response_factory.build_non_graph_response(question, history, route_decision)

    def _synthesize_graph_tool_explanation(
        self,
        question: str,
        history: list[dict[str, Any]],
        tool_trace: list[dict[str, Any]],
        graph_data: Any,
        memory_references: list[dict[str, Any]] | None = None,
    ) -> str:
        """Ask the explanation service to describe the graph result behind an answer."""
        return self.explanation_builder.synthesize(question, history, tool_trace, graph_data, memory_references or [])

    def _verify_graph_agent_result(self, question: str, agent_result: dict[str, Any]) -> dict[str, Any]:
        """Run verification for graph answers that need extra grounding checks."""
        return verify_graph_agent_result(self.verifier, self.verification_policy, question, agent_result)

    def _uses_only_memory_or_resolution_tools(self, agent_result: dict[str, Any]) -> bool:
        """Detect answers grounded only in memory or resolution helper tools."""
        return uses_only_memory_or_resolution_tools(agent_result)

    def _authoritative_verification_tool_trace(self, agent_result: dict[str, Any]) -> list[dict[str, Any]]:
        """Strip non-authoritative tools before verifier execution."""
        return authoritative_verification_tool_trace(agent_result)

    def _should_verify_graph_answer(self, question: str, agent_result: dict[str, Any]) -> bool:
        """Decide whether the answer needs the extra verifier model call."""
        return self.verification_policy.should_verify(question, agent_result)

    def _synthesize_safe_query_failure_answer(
        self,
        question: str,
        history: list[dict[str, Any]],
        failure_reason: str,
    ) -> str:
        """Build a helpful response when graph query execution cannot proceed."""
        return self.response_factory.synthesize_safe_query_failure_answer(question, history, failure_reason)

    def _build_disabled_write_response(
        self,
        question: str,
        history: list[dict[str, Any]],
        disabled_request: dict[str, Any],
    ) -> dict[str, Any]:
        """Return a safe response for write or destructive graph requests."""
        return self.response_factory.build_disabled_write_response(question, history, disabled_request)

    def _normalize_history(self, history: Any) -> list[dict[str, Any]]:
        """Normalize chat history into a compact list of recent turns."""
        return self.history_normalizer.normalize(history)

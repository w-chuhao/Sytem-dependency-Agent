"""Service-layer logic for the LangGraph graph chat workflow."""

import json
import re
import time
from typing import Any

from ...ai_model import AIAgentClient, AITextClient
from ...graph import GraphChatAnswerVerifier, GraphService, GraphToolResultSummarizer, SystemReferenceResolver
from ..constants import AGENT_MAX_REVIEW_CYCLES, AGENT_MAX_STEPS, INVESTIGATION_AGENT_PROMPT, REASONING_MODEL_PROMPT
from ..run_context import AgentRunContext, get_current_run_context, reset_current_run_context, set_current_run_context
from ..tool_execution_guard import ToolExecutionGuard
from ..tools.dependency_graph import DependencyGraphToolProvider
from ..tools.evidence_search import EvidenceSearchToolProvider
from ..tools.knowledge_search import KnowledgeSearchToolProvider
from ..tools.operational_data import OperationalDataToolProvider
from ..tools.long_term_memory import LongTermMemoryToolProvider
from ..tools.short_term_memory import ShortTermMemoryToolProvider
from ..tools.tool_provider_base import ToolProvider
from ..workflow_state import AgentFinalAnswer, AgentState
from .edges import LangGraphWorkflowEdgeMixin
from .nodes import LangGraphWorkflowNodeMixin


class LangGraphInvestigationAgentRunner(LangGraphWorkflowNodeMixin, LangGraphWorkflowEdgeMixin):
    """Encapsulates LangGraph investigation agent runner behavior."""

    def __init__(
        self,
        tool_providers: list[ToolProvider] | None = None,
        summarizer: GraphToolResultSummarizer | None = None,
        model_client: AITextClient | None = None,
        execution_guard: ToolExecutionGuard | None = None,
        max_steps: int = AGENT_MAX_STEPS,
        ai_agent_client: AIAgentClient | None = None,
        reasoning_client: AITextClient | None = None,
        verifier: GraphChatAnswerVerifier | None = None,
        max_review_cycles: int = AGENT_MAX_REVIEW_CYCLES,
    ):
        """Internal helper for initialize the instance."""
        self.tool_providers = tool_providers or [
            DependencyGraphToolProvider(),
            EvidenceSearchToolProvider(),
            KnowledgeSearchToolProvider(),
            OperationalDataToolProvider(),
            ShortTermMemoryToolProvider(),
            LongTermMemoryToolProvider(),
        ]
        self.summarizer = summarizer or GraphToolResultSummarizer()
        self.legacy_single_model = bool(
            model_client is not None
            and ai_agent_client is None
            and reasoning_client is None
            and verifier is None
        )
        self.ai_agent_client = ai_agent_client or model_client or AIAgentClient()
        # Preserve the existing injected-model test seam while production uses strict model roles.
        self.model_client = self.ai_agent_client
        self.reasoning_client = reasoning_client or (None if self.legacy_single_model else AITextClient())
        self.verifier = verifier or (None if self.legacy_single_model else GraphChatAnswerVerifier())
        self.execution_guard = execution_guard or ToolExecutionGuard()
        self.max_steps = max_steps
        self.max_review_cycles = max_review_cycles
        self.tools = self._build_tools()
        self.tool_map = {tool.name: tool for tool in self.tools}
        self.available_tools = self._describe_tools(self.tools)
        self.graph = self._build_graph()

    # Runs one graph-chat request through the compiled LangGraph workflow.
    def run(
        self,
        question: str,
        history: list[dict[str, Any]],
        graph_service: GraphService,
        resolver: SystemReferenceResolver,
        user_id: str = "",
        session_id: str = "",
        session_state: dict[str, Any] | None = None,
        session_events: list[dict[str, Any]] | None = None,
        long_term_memory_service: Any = None,
        incident_frame: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Perform run."""
        context = AgentRunContext(
            graph_service=graph_service,
            resolver=resolver,
            question=question,
            user_id=user_id,
            session_id=session_id,
            long_term_memory_service=long_term_memory_service,
            session_state=session_state or {},
            incident_frame=incident_frame or {},
        )
        # Reuse the compiled workflow and tool registry; only request data changes.
        token = set_current_run_context(context)
        try:
            result = self.graph.invoke(
                {
                    "question": question,
                    "history": history,
                    "userId": user_id,
                    "sessionId": session_id,
                    "sessionState": session_state or {},
                    "incidentFrame": incident_frame or {},
                    "sessionEvents": session_events or [],
                    "stateUpdates": {},
                    "intent": "graph_query",
                    "plan": [],
                    "evidence": [],
                    "references": [],
                    "availableTools": self.available_tools,
                    "toolTrace": [],
                    "lastToolData": None,
                    "answerDraft": {},
                    "verification": {},
                    "evidenceRequest": [],
                    "aiExplanation": "",
                    "orchestrationTrace": [],
                    "agentDiagnostics": [],
                    "stepCount": 0,
                    "maxSteps": self.max_steps,
                    "reviewCount": 0,
                    "maxReviewCycles": self.max_review_cycles,
                    "status": "running",
                }
            )
        except Exception as error:
            message = str(error) or "The AI agent pipeline failed."
            result = {
                "status": "unsupported",
                "fallbackRequired": True,
                "reason": message,
                "toolTrace": context.tool_trace,
                "evidence": context.evidence,
                "references": context.references,
                "orchestrationTrace": [{"stage": "pipeline", "status": "error", "reason": message}],
                "finalAnswer": {
                    "type": "final_answer",
                    "status": "unsupported",
                    "message": "The AI agent pipeline could not complete this request safely.",
                    "answer": "The AI agent pipeline could not complete this request safely.",
                    "followUpSuggestions": [],
                },
            }
        finally:
            reset_current_run_context(token)
        final_answer = self._extract_final_answer(result)
        response = {
            "status": self._normalize_status(final_answer.status),
            "intent": "graphToolAgent",
            "message": final_answer.message,
            "answer": final_answer.answer.strip(),
            "data": self._response_data(context),
            "toolTrace": context.tool_trace,
            "evidence": context.evidence,
            "references": context.references,
            "memoryReferences": [],
            "memoryProposals": context.memory_proposals,
            "longTermMemoryProposals": context.long_term_memory_proposals,
            "followUpSuggestions": final_answer.followUpSuggestions,
            "aiExplanation": str(result.get("aiExplanation") or ""),
            "verification": result.get("verification") or {},
            "retrievalContext": result.get("retrievalContext") or {},
            "evidenceSufficiency": result.get("evidenceSufficiency") or {},
            "orchestrationTrace": result.get("orchestrationTrace") or [],
            "agentDiagnostics": result.get("agentDiagnostics", []) if isinstance(result, dict) else [],
            "_fallbackRequired": bool(result.get("fallbackRequired")),
        }
        if context.long_term_memory_references:
            response["memoryReferences"] = [
                *response.get("memoryReferences", []),
                *context.long_term_memory_references,
            ]
        if isinstance(context.last_tool_data, dict) and isinstance(context.last_tool_data.get("candidates"), list):
            response["candidates"] = context.last_tool_data["candidates"]
        return response

    # Builds the explicit ReAct-style LangGraph flow while preserving backend safety checks.
    def _build_graph(self) -> Any:
        """Internal helper for build graph."""
        try:
            from langgraph.graph import END, StateGraph
        except ImportError as error:
            raise RuntimeError("langgraph is required.") from error

        workflow = StateGraph(AgentState)
        # LangGraph owns the agent/tools loop; backend services own validation and response shape.
        workflow.add_node("prepare_request", self._prepare_request_node)
        workflow.add_node("ai_agent", self._ai_agent_node)
        workflow.add_node("tools", self._tools_node)
        workflow.add_node("reasoning", self._reasoning_node)
        workflow.add_node("verifier", self._verifier_node)
        workflow.add_node("normalize_evidence", self._normalize_evidence_node)
        workflow.add_node("finalize", self._finalize_node)
        workflow.add_node("unsupported", self._unsupported_node)
        workflow.set_entry_point("prepare_request")
        workflow.add_conditional_edges("prepare_request", self._should_start_with_evidence,
                                       {"tools": "tools", "ai_agent": "ai_agent"})
        workflow.add_conditional_edges(
            "ai_agent",
            self._should_continue_after_ai_agent,
            {
                "tools": "tools",
                "reasoning": "reasoning",
                "finalize": "normalize_evidence",
                "unsupported": "unsupported",
            },
        )
        workflow.add_conditional_edges(
            "tools",
            self._should_continue_after_tools,
            {
                "ai_agent": "ai_agent",
                "finalize": "normalize_evidence",
                "unsupported": "unsupported",
            },
        )
        workflow.add_conditional_edges(
            "reasoning",
            self._should_continue_after_reasoning,
            {"verifier": "verifier", "finalize": "normalize_evidence", "unsupported": "unsupported"},
        )
        workflow.add_conditional_edges(
            "verifier",
            self._should_continue_after_verifier,
            {"ai_agent": "ai_agent", "finalize": "normalize_evidence", "unsupported": "unsupported"},
        )
        workflow.add_edge("normalize_evidence", "finalize")
        workflow.add_edge("finalize", END)
        workflow.add_edge("unsupported", END)
        return workflow.compile()

    def _response_data(self, context: AgentRunContext) -> Any:
        """Internal helper for response data."""
        if context.primary_tool_data is not None:
            return context.primary_tool_data
        if context.tool_trace and context.tool_trace[-1].get("tool") in {
            "proposeSessionMemoryUpdate",
            "proposeLongTermMemory",
        }:
            return None
        return context.last_tool_data

    def _extract_system_ids(self, value: Any) -> list[str]:
        """Internal helper for extract system ids."""
        if isinstance(value, list):
            return [str(item).strip() for item in value if isinstance(item, str) and str(item).strip()]
        return []

    def _normalize_identifier(self, value: str) -> str:
        """Internal helper for normalize identifier."""
        return re.sub(r"[^a-z0-9]+", "", str(value or "").lower().strip())

    # Converts a monotonic start time into a non-negative millisecond duration.
    def _elapsed_ms(self, started_at: float) -> int:
        """Internal helper for elapsed ms."""
        return max(0, round((time.perf_counter() - started_at) * 1000))

    # Builds the LangChain-compatible tools exposed to the model for this runner.
    def _build_tools(self) -> list[Any]:
        """Internal helper for build tools."""
        tools = []
        for provider in self.tool_providers:
            tools.extend(provider.build_tools())
        return tools

    # Serializes tool names and schemas into the prompt-visible tool list.
    def _describe_tools(self, tools: list[Any]) -> list[dict[str, Any]]:
        """Internal helper for describe tools."""
        descriptions = []
        for tool in tools:
            args_schema = getattr(tool, "args_schema", None)
            schema = args_schema.model_json_schema() if args_schema and hasattr(args_schema, "model_json_schema") else {}
            descriptions.append(
                {
                    "name": tool.name,
                    "description": getattr(tool, "description", "") or "",
                    "args": schema.get("properties", {}),
                    "required": schema.get("required", []),
                    "$defs": schema.get("$defs", {}),
                    "additionalProperties": schema.get("additionalProperties", True),
                }
            )
        return descriptions

    # Builds the model prompt from current workflow state, tools, evidence, and history.
    def _build_step_prompt(self, state: AgentState) -> str:
        """Internal helper for build step prompt."""
        return "\n".join(
            [
                INVESTIGATION_AGENT_PROMPT.strip(),
                "",
                f"Workflow intent: {state.get('intent') or 'graph_query'}",
                f"Current plan: {json.dumps(state.get('plan') or [])}",
                f"Evidence gathered: {json.dumps(state.get('evidence') or [])}",
                f"References gathered: {json.dumps(state.get('references') or [])}",
                f"Session state: {json.dumps(state.get('sessionState') or {})}",
                f"Incident frame: {json.dumps(state.get('incidentFrame') or {})}",
                f"Max remaining tool steps: {max(0, int(state.get('maxSteps') or 0) - int(state.get('stepCount') or 0))}",
                f"Available tools: {json.dumps(state.get('availableTools') or [])}",
                f"Executed tool trace: {json.dumps(state.get('toolTrace') or [])}",
                f"Verifier evidence requests: {json.dumps(state.get('evidenceRequest') or [])}",
                f"Retrieval context (query hints, not evidence): {json.dumps(state.get('retrievalContext') or {})}",
                f"Evidence sufficiency: {json.dumps(state.get('evidenceSufficiency') or {})}",
                f"Recent conversation: {self._serialize_history(state.get('history') or [])}",
                f"Current user question: {state.get('question') or ''}",
            ]
        )

    def _build_reasoning_prompt(self, state: AgentState) -> str:
        """Build a tool-free prompt for the final answer reasoning model."""
        context = get_current_run_context()
        successful_evidence = [
            item
            for item in (state.get("evidence") or [])
            if isinstance(item, dict) and item.get("status") == "ok"
        ]
        return "\n".join(
            [
                REASONING_MODEL_PROMPT.strip(),
                "",
                f"Current user question: {state.get('question') or ''}",
                f"Recent conversation: {self._serialize_history(state.get('history') or [])}",
                f"AI agent draft: {json.dumps(state.get('answerDraft') or {})}",
                f"Evidence sufficiency (explicitly disclose missing parts; do not invent answers): {json.dumps(state.get('evidenceSufficiency') or {})}",
                f"Successful evidence: {json.dumps(successful_evidence)}",
                f"References: {json.dumps(state.get('references') or [])}",
                f"Current authoritative graph/tool data: {json.dumps(self._response_data(context) if context else None)}",
                f"Full recalled long-term memory (historical only): {json.dumps(context.long_term_memory_references if context else [])}",
                f"Executed tool trace (audit context; failed entries are not evidence): {json.dumps(state.get('toolTrace') or [])}",
            ]
        )

    # Keeps recent chat history compact before placing it in the model prompt.
    def _serialize_history(self, history: list[dict[str, Any]]) -> str:
        """Internal helper for serialize history."""
        if not history:
            return "[]"
        return json.dumps(
            [
                {
                    "role": turn.get("role"),
                    "message": turn.get("message"),
                    "answer": turn.get("answer"),
                    "intent": turn.get("intent"),
                    "params": turn.get("params"),
                }
                for turn in history
            ]
        )

    # Converts LangGraph final state into the typed answer object used by the API response.
    def _extract_final_answer(self, result: Any) -> AgentFinalAnswer:
        """Internal helper for extract final answer."""
        parsed = result.get("finalAnswer") if isinstance(result, dict) else None
        if not isinstance(parsed, dict):
            return AgentFinalAnswer(
                status="unsupported",
                message="The investigation agent returned an unsupported output shape.",
                answer="The investigation agent returned an unsupported output shape.",
            )
        return AgentFinalAnswer(
            status=str(parsed.get("status") or "ok"),
            message=str(parsed.get("message") or "Answered via read-only investigation agent."),
            answer=str(parsed.get("answer") or "").strip(),
            followUpSuggestions=[
                str(item).strip()
                for item in parsed.get("followUpSuggestions", [])
                if str(item).strip()
            ][:3],
        )

    # Keeps public status values limited to the frontend contract.
    def _normalize_status(self, status: str) -> str:
        """Internal helper for normalize status."""
        return status if status in {"ok", "needs_clarification", "unsupported"} else "ok"

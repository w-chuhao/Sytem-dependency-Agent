"""Service-layer logic for graph chat workflow."""

import json
import re
import time
from typing import Any

from ..ai_model import GeminiTextClient
from ..graph import GraphService, GraphToolResultSummarizer, SystemReferenceResolver, extract_json
from .constants import AGENT_MAX_STEPS, INVESTIGATION_AGENT_PROMPT
from .run_context import (
    AgentRunContext,
    get_current_run_context,
    record_tool_result,
    reset_current_run_context,
    set_current_run_context,
)
from .workflow_state import AgentFinalAnswer, AgentState
from .tool_execution_guard import ToolExecutionGuard, build_tool_error_result
from .tools.tool_provider_base import ToolProvider
from .tools.dependency_graph import DependencyGraphToolProvider
from .tools.long_term_memory import LongTermMemoryToolProvider
from .tools.short_term_memory import ShortTermMemoryToolProvider


GROUPING_TOOLS = {
    "groupSystemsByType",
    "groupSystemsByTier",
    "groupSystemsByComponentKind",
    "groupSystemsByOwnerDomain",
}
SYSTEM_STATUS_MEMORY_SIGNALS = re.compile(
    r"\b("
    r"affected|affects|blast radius|broken|degraded|dependency|dependencies|down|"
    r"failed|failing|failure|impact|incident|outage|root cause|root-cause|status|"
    r"troubleshoot|troubleshooting|unavailable"
    r")\b",
    re.IGNORECASE,
)
ROOT_CAUSE_QUESTION_SIGNALS = re.compile(
    r"\b(root cause|root-cause|root causes|caused by|cause of|why|upstream)\b",
    re.IGNORECASE,
)
CURRENT_GRAPH_CHECK_TOOLS = {"listAffectedSystems", "listRootCauses", "getDownstreamGraph", "queryDependencyGraph"}


# Runs the read-only LangGraph workflow that selects backend tools and returns a frontend-ready answer.
class LangGraphInvestigationAgentRunner:
    """Encapsulates lang graph investigation agent runner behavior."""
    def __init__(
        self,
        tool_providers: list[ToolProvider] | None = None,
        summarizer: GraphToolResultSummarizer | None = None,
        model_client: GeminiTextClient | None = None,
        execution_guard: ToolExecutionGuard | None = None,
        max_steps: int = AGENT_MAX_STEPS,
    ):
        """Internal helper for initialize the instance."""
        self.tool_providers = tool_providers or [
            DependencyGraphToolProvider(),
            ShortTermMemoryToolProvider(),
            LongTermMemoryToolProvider(),
        ]
        self.summarizer = summarizer or GraphToolResultSummarizer()
        self.model_client = model_client or GeminiTextClient()
        self.execution_guard = execution_guard or ToolExecutionGuard()
        self.max_steps = max_steps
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
                    "stepCount": 0,
                    "maxSteps": self.max_steps,
                    "status": "running",
                }
            )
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
        workflow.add_node("agent", self._agent_node)
        workflow.add_node("tools", self._tools_node)
        workflow.add_node("normalize_evidence", self._normalize_evidence_node)
        workflow.add_node("finalize", self._finalize_node)
        workflow.add_node("unsupported", self._unsupported_node)
        workflow.set_entry_point("prepare_request")
        workflow.add_edge("prepare_request", "agent")
        workflow.add_conditional_edges(
            "agent",
            self._should_continue_after_agent,
            {
                "tools": "tools",
                "finalize": "normalize_evidence",
                "unsupported": "unsupported",
            },
        )
        workflow.add_conditional_edges(
            "tools",
            self._should_continue_after_tools,
            {
                "agent": "agent",
                "finalize": "normalize_evidence",
                "unsupported": "unsupported",
            },
        )
        workflow.add_edge("normalize_evidence", "finalize")
        workflow.add_edge("finalize", END)
        workflow.add_edge("unsupported", END)
        return workflow.compile()

    # Normalizes missing state fields before the model sees the request.
    def _prepare_request_node(self, state: AgentState) -> AgentState:
        """Internal helper for prepare request node."""
        return {
            **state,
            "intent": state.get("intent") or "graph_query",
            "plan": state.get("plan") or [],
            "evidence": state.get("evidence") or [],
            "references": state.get("references") or [],
            "answerDraft": state.get("answerDraft") or {},
            "verification": state.get("verification") or {},
        }

    # Calls the model to choose either the next tool call or a final answer.
    def _agent_node(self, state: AgentState) -> AgentState:
        """Internal helper for agent node."""
        step = int(state.get("stepCount") or 0) + 1
        model = getattr(self.model_client, "model", None) or "configured model"
        print(f"[Gemini] investigation agent step {step} using {model}")
        text = self.model_client.generate_text(
            self._build_step_prompt(state),
            f"investigation agent step {step}",
        )
        parsed = extract_json(text)
        print("[Gemini] investigation agent response:", parsed)

        if parsed.get("type") == "tool_call":
            return {**state, "stepCount": step, "nextAction": parsed, "status": "tool_call"}
        if parsed.get("type") == "final_answer":
            required_action = self._required_long_term_memory_recall_action()
            if required_action:
                return {**state, "stepCount": step, "nextAction": required_action, "status": "tool_call"}
            required_action = self._required_current_graph_check_action()
            if required_action:
                return {**state, "stepCount": step, "nextAction": required_action, "status": "tool_call"}
            return {**state, "stepCount": step, "finalAnswer": parsed, "answerDraft": parsed, "status": "final_answer"}
        return {
            **state,
            "stepCount": step,
            "status": "unsupported",
            "reason": "The investigation agent returned an unsupported output shape.",
        }

    # Calls the selected backend tool after deterministic safety validation.
    def _tools_node(
        self,
        state: AgentState,
    ) -> AgentState:
        """Internal helper for tools node."""
        context = get_current_run_context()
        if context is None:
            return {**state, "status": "unsupported", "reason": "Investigation agent run context is missing."}

        action = state.get("nextAction") or {}
        tool_name = str(action.get("tool") or "").strip()
        tool = self.tool_map.get(tool_name)
        args = action.get("args") if isinstance(action.get("args"), dict) else {}
        reason = str(action.get("reason") or "Selected by LangGraph tool loop.").strip()

        decision = self.execution_guard.validate(tool_name, tool, args)
        source = self._tool_trace_source(tool_name, decision.metadata)
        if not decision.allowed:
            result = build_tool_error_result(tool_name, decision)
            record_tool_result(
                context,
                self.summarizer,
                tool_name,
                args,
                result,
                reason,
                status="error",
                error_type=decision.error_type,
                source=source,
            )
            return {
                **state,
                "toolTrace": context.tool_trace,
                "evidence": context.evidence,
                "references": context.references,
                "lastToolData": context.last_tool_data,
                "nextAction": {},
                "status": "unsupported",
                "reason": decision.message,
            }

        if self._uses_stale_or_ungrounded_system_id(context, decision.metadata, args):
            result = {
                "status": "stale_or_ungrounded_system_id",
                "tool": tool_name,
                "message": (
                    f"{tool_name} requires a systemId grounded in the current user question "
                    "or a resolveSystemReference result from this same turn."
                ),
                "issues": [
                    "Do not reuse selectedSystems, visitedSystemIds, or lastResultSet for a new system-specific question.",
                    "Call resolveSystemReference for the system named in the current question before running this tool.",
                ],
            }
            record_tool_result(
                context,
                self.summarizer,
                tool_name,
                args,
                result,
                reason,
                status="error",
                error_type="stale_or_ungrounded_system_id",
                source=source,
            )
            return {
                **state,
                "toolTrace": context.tool_trace,
                "evidence": context.evidence,
                "references": context.references,
                "lastToolData": context.last_tool_data,
                "nextAction": {},
                "status": "tool_executed",
            }

        if self._uses_stale_or_ungrounded_grouping_context(context, tool_name, args):
            result = {
                "status": "stale_or_ungrounded_system_id",
                "tool": tool_name,
                "message": (
                    f"{tool_name} cannot group a previous result set for a new system-specific outage "
                    "or status question before the mentioned system is resolved in this turn."
                ),
                "issues": [
                    "Do not reuse lastResultSet for a new outage, impact, or system-status question.",
                    "Call resolveSystemReference for the system named in the current question before grouping or traversal.",
                ],
            }
            record_tool_result(
                context,
                self.summarizer,
                tool_name,
                args,
                result,
                reason,
                status="error",
                error_type="stale_or_ungrounded_system_id",
                source=source,
            )
            return {
                **state,
                "toolTrace": context.tool_trace,
                "evidence": context.evidence,
                "references": context.references,
                "lastToolData": context.last_tool_data,
                "nextAction": {},
                "status": "tool_executed",
            }

        if self._is_duplicate_successful_graph_tool_call(context, tool_name, args):
            return {
                **state,
                "toolTrace": context.tool_trace,
                "evidence": context.evidence,
                "references": context.references,
                "lastToolData": context.last_tool_data,
                "nextAction": {},
                "status": "tool_executed",
            }

        started_at = time.perf_counter()
        try:
            result = tool.invoke(args)
        except Exception as error:
            error_type = self._classify_tool_exception(error)
            result = {
                "status": error_type,
                "tool": tool_name,
                "message": self._build_tool_error_message(tool_name, error_type),
                "issues": [str(error) or "Tool invocation failed."],
            }
            duration_ms = self._elapsed_ms(started_at)
            record_tool_result(
                context,
                self.summarizer,
                tool_name,
                args,
                result,
                reason,
                status="error",
                error_type=error_type,
                duration_ms=duration_ms,
                source=source,
            )
            return {
                **state,
                "toolTrace": context.tool_trace,
                "evidence": context.evidence,
                "references": context.references,
                "lastToolData": context.last_tool_data,
                "nextAction": {},
                "status": "tool_executed",
            }

        duration_ms = self._elapsed_ms(started_at)
        record_tool_result(
            context,
            self.summarizer,
            tool_name,
            args,
            result,
            reason,
            status="ok",
            error_type=None,
            duration_ms=duration_ms,
            source=source,
        )
        if tool_name == "recallLongTermMemory" and isinstance(result, list):
            context.long_term_memory_references = result
        if tool_name == "resolveSystemReference" and isinstance(result, dict) and result.get("status") != "resolved":
            return {
                **state,
                "toolTrace": context.tool_trace,
                "evidence": context.evidence,
                "references": context.references,
                "lastToolData": context.last_tool_data,
                "nextAction": {},
                "status": "final_answer",
                "finalAnswer": self._build_reference_resolution_answer(result),
            }
        if tool_name == "resolveSystemReference":
            self._auto_recall_long_term_memory(context, result)
        elif tool_name in CURRENT_GRAPH_CHECK_TOOLS:
            self._auto_recall_long_term_memory_for_system_id(
                context,
                self._system_id_arg(args),
                "Automatically recalled long-term memory after checking the current dependency graph.",
            )
        return {
            **state,
            "toolTrace": context.tool_trace,
            "evidence": context.evidence,
            "references": context.references,
            "lastToolData": context.last_tool_data,
            "nextAction": {},
            "status": "tool_executed",
        }

    # Maps tool invocation exceptions into stable frontend-facing error types.
    def _classify_tool_exception(self, error: Exception) -> str:
        """Internal helper for classify tool exception."""
        error_type_name = type(error).__name__.lower()
        if "validation" in error_type_name or "schema" in error_type_name:
            return "invalid_tool_args"
        return "tool_runtime_error"

    # Builds a concise operator-facing message for a failed tool call.
    def _build_tool_error_message(self, tool_name: str, error_type: str) -> str:
        """Internal helper for build tool error message."""
        if error_type == "invalid_tool_args":
            return f"Invalid arguments for {tool_name}."
        return f"{tool_name} failed during execution."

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

    def _tool_trace_source(self, tool_name: str, metadata: Any) -> str:
        """Internal helper for tool trace source."""
        if tool_name in {"recallLongTermMemory", "proposeLongTermMemory"}:
            return "long_term_memory"
        if metadata and metadata.mode == "memory_proposal":
            return "long_term_memory" if metadata.risk == "medium" else "session_memory"
        if metadata and metadata.domain == "memory":
            return "memory"
        return "dependency_graph"

    # Blocks stale system IDs from prior turns unless the current turn grounds them.
    def _uses_stale_or_ungrounded_system_id(
        self,
        context: AgentRunContext,
        metadata: Any,
        args: dict[str, Any],
    ) -> bool:
        """Internal helper for uses stale or ungrounded system id."""
        if not metadata or not metadata.requires_resolved_system:
            return False

        system_id = str(args.get("systemId") or args.get("startSystemId") or "").strip()
        if not system_id:
            return False

        if self._question_allows_previous_system_context(context.question):
            return False

        normalized_question = self._normalize_identifier(context.question)
        normalized_system_id = self._normalize_identifier(system_id)
        if normalized_system_id and normalized_system_id in normalized_question:
            return False

        return system_id not in self._current_turn_resolved_system_ids(context.tool_trace)

    # Blocks previous-result grouping when the current turn is a new outage/status prompt.
    def _uses_stale_or_ungrounded_grouping_context(
        self,
        context: AgentRunContext,
        tool_name: str,
        args: dict[str, Any],
    ) -> bool:
        """Internal helper for uses stale or ungrounded grouping context."""
        if tool_name not in GROUPING_TOOLS:
            return False
        if self._question_allows_previous_system_context(context.question):
            return False
        if not self._looks_like_memory_relevant_system_question(context.question):
            return False

        current_turn_systems = self._current_turn_resolved_system_ids(context.tool_trace)
        requested_system_ids = [
            str(item).strip()
            for item in (args.get("systemIds") or [])
            if str(item).strip()
        ]
        if not requested_system_ids:
            return True

        normalized_question = self._normalize_identifier(context.question)
        for system_id in requested_system_ids:
            normalized_system_id = self._normalize_identifier(system_id)
            if system_id in current_turn_systems:
                continue
            if normalized_system_id and normalized_system_id in normalized_question:
                continue
            return True
        return False

    # Recalls durable memories after a system is grounded, without depending on model tool choice.
    def _auto_recall_long_term_memory(
        self,
        context: AgentRunContext,
        resolve_result: Any,
    ) -> None:
        """Internal helper for auto recall long term memory."""
        if not isinstance(resolve_result, dict) or resolve_result.get("status") != "resolved":
            return

        system_id = str(resolve_result.get("resolvedSystemId") or "").strip()
        self._auto_recall_long_term_memory_for_system_id(
            context,
            system_id,
            "Automatically recalled long-term memory after resolving the current system.",
        )

    def _auto_recall_long_term_memory_for_system_id(
        self,
        context: AgentRunContext,
        system_id: str,
        reason: str,
    ) -> None:
        """Internal helper for auto recall long term memory for system id."""
        system_id = str(system_id or "").strip()
        if not system_id or not context.user_id or not context.long_term_memory_service:
            return
        if not self._looks_like_memory_relevant_system_question(context.question):
            return
        if not self._system_id_is_grounded_in_question(context, system_id):
            return
        if self._already_recalled_long_term_memory(context, system_id):
            return

        args = {"query": context.question, "systemIds": [system_id], "limit": 5}
        started_at = time.perf_counter()
        try:
            memories = context.long_term_memory_service.recall_memories(
                context.user_id,
                context.question,
                system_ids=[system_id],
                limit=5,
            )
        except Exception as error:
            duration_ms = self._elapsed_ms(started_at)
            result = {
                "status": "tool_runtime_error",
                "tool": "recallLongTermMemory",
                "message": "recallLongTermMemory failed during execution.",
                "issues": [str(error) or "Tool invocation failed."],
            }
            record_tool_result(
                context,
                self.summarizer,
                "recallLongTermMemory",
                args,
                result,
                reason,
                status="error",
                error_type="tool_runtime_error",
                duration_ms=duration_ms,
                source="long_term_memory",
            )
            return

        duration_ms = self._elapsed_ms(started_at)
        context.long_term_memory_references = memories
        record_tool_result(
            context,
            self.summarizer,
            "recallLongTermMemory",
            args,
            memories,
            reason,
            status="ok",
            error_type=None,
            duration_ms=duration_ms,
            source="long_term_memory",
        )

    def _already_recalled_long_term_memory(self, context: AgentRunContext, system_id: str) -> bool:
        """Internal helper for already recalled long term memory."""
        for trace_item in context.tool_trace:
            if not isinstance(trace_item, dict) or trace_item.get("tool") != "recallLongTermMemory":
                continue
            args = trace_item.get("args") if isinstance(trace_item.get("args"), dict) else {}
            recalled_system_ids = [str(item).strip() for item in args.get("systemIds", []) if str(item).strip()]
            if system_id in recalled_system_ids:
                return True
        return False

    # Ensures a final incident answer has seen exact-system memories when a grounded system is known.
    def _required_long_term_memory_recall_action(self) -> dict[str, Any] | None:
        """Internal helper for required long term memory recall action."""
        context = get_current_run_context()
        if context is None or not context.user_id or not context.long_term_memory_service:
            return None
        if not self._looks_like_memory_relevant_system_question(context.question):
            return None

        system_id = self._current_turn_system_id_for_graph_check(context)
        if not system_id or self._already_recalled_long_term_memory(context, system_id):
            return None

        return {
            "type": "tool_call",
            "tool": "recallLongTermMemory",
            "args": {"query": context.question, "systemIds": [system_id], "limit": 5},
            "reason": "Backend-required long-term memory recall before finalizing a current incident/status answer.",
        }

    # Ensures memory can enrich current incident answers but cannot replace the
    # graph traversal that establishes present dependency impact or root-cause candidates.
    def _required_current_graph_check_action(self) -> dict[str, Any] | None:
        """Internal helper for required current graph check action."""
        context = get_current_run_context()
        if context is None or not self._requires_current_graph_check(context.question):
            return None

        system_id = self._current_turn_system_id_for_graph_check(context)
        if not system_id:
            return None

        tool_name = self._required_current_graph_tool(context.question)
        if self._already_checked_current_graph(context, system_id, tool_name):
            return None

        return {
            "type": "tool_call",
            "tool": tool_name,
            "args": {"systemId": system_id},
            "reason": (
                "Backend-required current graph check before finalizing a current "
                "incident/status answer; long-term memory is advisory context only."
            ),
        }

    def _requires_current_graph_check(self, question: str) -> bool:
        """Internal helper for requires current graph check."""
        return self._looks_like_memory_relevant_system_question(question)

    def _required_current_graph_tool(self, question: str) -> str:
        """Internal helper for required current graph tool."""
        if ROOT_CAUSE_QUESTION_SIGNALS.search(str(question or "")):
            return "listRootCauses"
        return "listAffectedSystems"

    def _already_checked_current_graph(
        self,
        context: AgentRunContext,
        system_id: str,
        required_tool: str,
    ) -> bool:
        """Internal helper for already checked current graph."""
        acceptable_tools = {required_tool}
        if required_tool == "listAffectedSystems":
            acceptable_tools.update({"getDownstreamGraph", "queryDependencyGraph"})

        for trace_item in context.tool_trace:
            if not isinstance(trace_item, dict) or trace_item.get("status") != "ok":
                continue
            if trace_item.get("tool") not in acceptable_tools:
                continue
            args = trace_item.get("args") if isinstance(trace_item.get("args"), dict) else {}
            checked_system_id = str(args.get("systemId") or args.get("startSystemId") or "").strip()
            if checked_system_id == system_id:
                return True
        return False

    def _is_duplicate_successful_graph_tool_call(
        self,
        context: AgentRunContext,
        tool_name: str,
        args: dict[str, Any],
    ) -> bool:
        """Internal helper for is duplicate successful graph tool call."""
        if tool_name not in CURRENT_GRAPH_CHECK_TOOLS:
            return False

        system_id = self._system_id_arg(args)
        if not system_id:
            return False

        for trace_item in context.tool_trace:
            if not isinstance(trace_item, dict) or trace_item.get("status") != "ok":
                continue
            if trace_item.get("tool") != tool_name:
                continue
            previous_args = trace_item.get("args") if isinstance(trace_item.get("args"), dict) else {}
            if self._system_id_arg(previous_args) == system_id:
                return True
        return False

    def _current_turn_system_id_for_graph_check(self, context: AgentRunContext) -> str:
        """Internal helper for current turn system id for graph check."""
        resolved_ids = self._current_turn_resolved_system_ids(context.tool_trace)
        if resolved_ids:
            return sorted(resolved_ids)[0]

        for trace_item in reversed(context.tool_trace):
            if not isinstance(trace_item, dict):
                continue
            args = trace_item.get("args") if isinstance(trace_item.get("args"), dict) else {}
            candidate_ids = []
            if trace_item.get("tool") == "recallLongTermMemory":
                candidate_ids = [str(item).strip() for item in args.get("systemIds", []) if str(item).strip()]
            elif trace_item.get("tool") in CURRENT_GRAPH_CHECK_TOOLS:
                candidate_ids = [str(args.get("systemId") or args.get("startSystemId") or "").strip()]

            for candidate_id in candidate_ids:
                if candidate_id and self._system_id_is_grounded_in_question(context, candidate_id):
                    return candidate_id
        return ""

    def _system_id_arg(self, args: dict[str, Any]) -> str:
        """Internal helper for system id arg."""
        return str(args.get("systemId") or args.get("startSystemId") or "").strip()

    def _system_id_is_grounded_in_question(self, context: AgentRunContext, system_id: str) -> bool:
        """Internal helper for system id is grounded in question."""
        if system_id in self._current_turn_resolved_system_ids(context.tool_trace):
            return True
        normalized_question = self._normalize_identifier(context.question)
        normalized_system_id = self._normalize_identifier(system_id)
        return bool(normalized_system_id and normalized_system_id in normalized_question)

    def _looks_like_memory_relevant_system_question(self, question: str) -> bool:
        """Internal helper for looks like memory relevant system question."""
        return bool(SYSTEM_STATUS_MEMORY_SIGNALS.search(str(question or "")))

    # Allows previous selected/result systems only for explicit follow-up wording.
    def _question_allows_previous_system_context(self, question: str) -> bool:
        """Internal helper for question allows previous system context."""
        normalized = str(question or "").lower()
        return bool(
            re.search(
                r"\b(them|those|these|that|it|same|previous|prior|last result|last results|result set|the systems)\b",
                normalized,
            )
        )

    # Reads successful resolver outputs from this request's tool trace.
    def _current_turn_resolved_system_ids(self, tool_trace: list[dict[str, Any]]) -> set[str]:
        """Internal helper for current turn resolved system ids."""
        resolved_ids = set()
        for trace_item in tool_trace:
            if not isinstance(trace_item, dict) or trace_item.get("tool") != "resolveSystemReference":
                continue
            result = trace_item.get("result") if isinstance(trace_item.get("result"), dict) else {}
            system_id = str(result.get("resolvedSystemId") or "").strip()
            if system_id:
                resolved_ids.add(system_id)
        return resolved_ids

    def _normalize_identifier(self, value: str) -> str:
        """Internal helper for normalize identifier."""
        return re.sub(r"[^a-z0-9]+", "", str(value or "").lower().strip())

    # Converts a monotonic start time into a non-negative millisecond duration.
    def _elapsed_ms(self, started_at: float) -> int:
        """Internal helper for elapsed ms."""
        return max(0, round((time.perf_counter() - started_at) * 1000))

    # Builds the final clarification answer when a system name cannot be resolved safely.
    def _build_reference_resolution_answer(self, result: dict[str, Any]) -> dict[str, Any]:
        """Internal helper for build reference resolution answer."""
        status = str(result.get("status") or "not_found")
        message = str(result.get("message") or "The requested system could not be resolved.").strip()
        closest = str(result.get("closestSystemId") or "").strip()
        if status == "ambiguous" and closest:
            answer = f"{message} Please choose the intended system before I continue."
        elif closest:
            answer = f"{message} Please confirm if you meant `{closest}` before I continue."
        else:
            answer = f"{message} Please check the system ID and try again."

        return {
            "type": "final_answer",
            "status": "needs_clarification",
            "message": "The requested system could not be resolved.",
            "answer": answer,
            "followUpSuggestions": [
                candidate.get("suggestedQuestion")
                for candidate in result.get("candidates", [])
                if isinstance(candidate, dict) and candidate.get("suggestedQuestion")
            ][:3],
            "intent": "graphToolAgent",
        }

    # Copies accumulated tool trace and evidence from the per-run context into LangGraph state.
    def _normalize_evidence_node(self, state: AgentState) -> AgentState:
        """Internal helper for normalize evidence node."""
        context = get_current_run_context()
        if context is None:
            return state
        return {
            **state,
            "toolTrace": context.tool_trace,
            "evidence": context.evidence,
            "references": context.references,
            "lastToolData": context.last_tool_data,
        }

    # Leaves the completed state unchanged before LangGraph exits.
    def _finalize_node(self, state: AgentState) -> AgentState:
        """Internal helper for finalize node."""
        return state

    # Converts unsupported model or tool states into a safe final answer.
    def _unsupported_node(self, state: AgentState) -> AgentState:
        """Internal helper for unsupported node."""
        if state.get("finalAnswer"):
            return state
        reason = state.get("reason") or "The investigation agent could not complete this request safely."
        return {
            **state,
            "status": "unsupported",
            "finalAnswer": {
                "type": "final_answer",
                "status": "unsupported",
                "message": str(reason),
                "answer": str(reason),
                "followUpSuggestions": [],
                "intent": "graphToolAgent",
            },
        }

    # Decides the next LangGraph edge after the agent response.
    def _should_continue_after_agent(self, state: AgentState) -> str:
        """Internal helper for should continue after agent."""
        status = state.get("status")
        if status == "tool_call":
            return "tools"
        if status == "final_answer":
            return "finalize"
        return "unsupported"

    # Decides whether to loop back to the agent after one tool call.
    def _should_continue_after_tools(self, state: AgentState) -> str:
        """Internal helper for should continue after tools."""
        if state.get("status") == "unsupported":
            return "unsupported"
        if state.get("status") == "final_answer":
            return "finalize"
        if int(state.get("stepCount") or 0) >= int(state.get("maxSteps") or AGENT_MAX_STEPS):
            return "unsupported"
        return "agent"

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
                f"Max remaining tool steps: {max(0, int(state.get('maxSteps') or 0) - int(state.get('stepCount') or 0))}",
                f"Available tools: {json.dumps(state.get('availableTools') or [])}",
                f"Executed tool trace: {json.dumps(state.get('toolTrace') or [])}",
                f"Recent conversation: {self._serialize_history(state.get('history') or [])}",
                f"Current user question: {state.get('question') or ''}",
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
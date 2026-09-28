"""LangGraph workflow node handlers and related guard logic."""

import json
import re
import time
from typing import Any

from ...graph import extract_json
from ..run_context import (
    AgentRunContext,
    get_current_run_context,
    record_tool_result,
)
from ..tool_execution_guard import build_tool_error_result
from ..workflow_state import AgentState


GROUPING_TOOLS = {
    "groupSystemsByType",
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


class LangGraphWorkflowNodeMixin:
    """Node implementations for the graph-chat LangGraph workflow."""

    MAX_MODEL_ATTEMPTS = 4

    # Normalizes missing state fields before the model sees the request.
    def _prepare_request_node(self, state: AgentState) -> AgentState:
        """Internal helper for prepare request node."""
        prepared = {
            **state,
            "intent": state.get("intent") or "graph_query",
            "plan": state.get("plan") or [],
            "evidence": state.get("evidence") or [],
            "references": state.get("references") or [],
            "answerDraft": state.get("answerDraft") or {},
            "verification": state.get("verification") or {},
            "agentDiagnostics": state.get("agentDiagnostics") or [],
        }
        if state.get("evidenceFirst"):
            action = self._required_evidence_search_action()
            if action:
                return {**prepared, "nextAction": action, "status": "tool_call"}
        return prepared

    # Calls the model to choose either the next tool call or a final answer.
    def _agent_node(self, state: AgentState) -> AgentState:
        """Internal helper for agent node."""
        step = int(state.get("stepCount") or 0) + 1
        diagnostics = list(state.get("agentDiagnostics") or [])
        model = getattr(self.model_client, "model", None) or "configured model"
        for attempt in range(1, self.MAX_MODEL_ATTEMPTS + 1):
            print(f"[AI] investigation agent step {step}, attempt {attempt} using {model}")
            try:
                response_text = self.model_client.generate_text(
                    self._build_step_prompt(state),
                    f"investigation agent step {step}",
                )
            except Exception as error:
                diagnostics.append(self._model_retry_diagnostic(step, attempt, error))
                print(
                    f"[AI] investigation agent rejected response at step {step}, "
                    f"attempt {attempt}: model_request_failed"
                )
                continue

            try:
                parsed = extract_json(response_text)
            except Exception as error:
                diagnostic = self._model_retry_diagnostic(
                    step,
                    attempt,
                    error,
                    response_length=len(str(response_text or "")),
                )
                diagnostics.append(diagnostic)
                print(
                    f"[AI] investigation agent rejected response at step {step}, "
                    f"attempt {attempt}: {diagnostic['outcome']} "
                    f"response_chars={diagnostic.get('responseLength', 0)}"
                )
                continue

            if not isinstance(parsed, dict) or parsed.get("type") not in {"tool_call", "final_answer"}:
                diagnostic = {
                    "step": step,
                    "attempt": attempt,
                    "outcome": "invalid_action_shape",
                    "reason": "The investigation model JSON object did not contain an allowed action type.",
                    "responseLength": len(str(response_text or "")),
                }
                diagnostics.append(diagnostic)
                print(
                    f"[AI] investigation agent rejected response at step {step}, "
                    f"attempt {attempt}: invalid_action_shape "
                    f"response_chars={diagnostic['responseLength']}"
                )
                continue

            print(f"[AI] investigation agent accepted {parsed['type']} at step {step}")
            if parsed["type"] == "tool_call":
                return {
                    **state,
                    "stepCount": step,
                    "nextAction": parsed,
                    "status": "tool_call",
                    "agentDiagnostics": diagnostics,
                }
            required_action = self._required_evidence_search_action()
            if required_action:
                return {
                    **state,
                    "stepCount": step,
                    "nextAction": required_action,
                    "status": "tool_call",
                    "agentDiagnostics": diagnostics,
                }
            required_action = self._required_system_resolution_action()
            if required_action:
                return {
                    **state,
                    "stepCount": step,
                    "nextAction": required_action,
                    "status": "tool_call",
                    "agentDiagnostics": diagnostics,
                }
            required_action = self._required_current_graph_check_action()
            if required_action:
                return {
                    **state,
                    "stepCount": step,
                    "nextAction": required_action,
                    "status": "tool_call",
                    "agentDiagnostics": diagnostics,
                }
            return {
                **state,
                "stepCount": step,
                "finalAnswer": parsed,
                "answerDraft": parsed,
                "status": "final_answer",
                "agentDiagnostics": diagnostics,
            }
        return {
            **state,
            "stepCount": step,
            "status": "unsupported",
            "reason": "The AI investigation service did not return a valid response after 4 attempts.",
            "agentDiagnostics": diagnostics,
        }

    def _required_evidence_search_action(self) -> dict[str, Any] | None:
        """Search uploaded knowledge before finalizing when the tool is available."""
        context = get_current_run_context()
        if context is None or "searchUploadedEvidence" not in self.tool_map:
            return None
        if any(
            isinstance(item, dict) and item.get("tool") == "searchUploadedEvidence"
            for item in context.tool_trace
        ):
            return None
        return {
            "type": "tool_call",
            "tool": "searchUploadedEvidence",
            "args": {"query": context.question, "limit": 5},
            "reason": "Search the knowledge base before completing this investigation.",
        }

    def _required_system_resolution_action(self) -> dict[str, Any] | None:
        """Resolve a named outage system before accepting an impact answer."""
        context = get_current_run_context()
        if context is None or "resolveSystemReference" not in self.tool_map:
            return None
        if not self._requires_current_graph_check(context.question):
            return None
        system_reference = str(
            (context.incident_frame or {}).get("affectedSystemReference") or ""
        ).strip()
        if not system_reference or self._current_turn_resolved_system_ids(context.tool_trace):
            return None
        if any(
            isinstance(item, dict) and item.get("tool") == "resolveSystemReference"
            for item in context.tool_trace
        ):
            return None
        return {
            "type": "tool_call",
            "tool": "resolveSystemReference",
            "args": {"rawSystemId": system_reference},
            "reason": "Resolve the affected system before checking current dependency impact.",
        }

    def _required_current_graph_check_action(self) -> dict[str, Any] | None:
        """Require current dependency evidence for a resolved outage/status system."""
        context = get_current_run_context()
        if context is None or not self._requires_current_graph_check(context.question):
            return None
        resolved_system_ids = self._current_turn_resolved_system_ids(context.tool_trace)
        if not resolved_system_ids:
            return None
        system_id = next(iter(resolved_system_ids))
        tool_name = (
            "listRootCauses"
            if ROOT_CAUSE_QUESTION_SIGNALS.search(context.question)
            else "listAffectedSystems"
        )
        acceptable_tools = {tool_name}
        if tool_name == "listAffectedSystems":
            acceptable_tools.update({"getDownstreamGraph", "queryDependencyGraph"})
        for item in context.tool_trace:
            if not isinstance(item, dict) or item.get("status") != "ok":
                continue
            if item.get("tool") not in acceptable_tools:
                continue
            args = item.get("args") if isinstance(item.get("args"), dict) else {}
            if str(args.get("systemId") or args.get("startSystemId") or "").strip() == system_id:
                return None
        return {
            "type": "tool_call",
            "tool": tool_name,
            "args": {"systemId": system_id},
            "reason": "Check current dependency evidence before finalizing the investigation.",
        }

    def _requires_current_graph_check(self, question: str) -> bool:
        """Identify questions whose answer needs current graph topology."""
        return bool(SYSTEM_STATUS_MEMORY_SIGNALS.search(str(question or "")))

    def _model_retry_diagnostic(
        self,
        step: int,
        attempt: int,
        error: Exception,
        response_length: int | None = None,
    ) -> dict[str, Any]:
        """Record safe retry metadata without retaining prompts or model output."""
        is_invalid_json = isinstance(error, json.JSONDecodeError)
        diagnostic = {
            "step": step,
            "attempt": attempt,
            "outcome": "invalid_json" if is_invalid_json else "model_request_failed",
            "reason": (
                "The investigation model response did not contain a valid JSON object."
                if is_invalid_json
                else "The investigation model request failed."
            ),
            "errorType": type(error).__name__,
        }
        if response_length is not None:
            diagnostic["responseLength"] = response_length
        return diagnostic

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
        args = self._ground_incident_system_reference(context, tool_name, args)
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
        return {
            **state,
            "toolTrace": context.tool_trace,
            "evidence": context.evidence,
            "references": context.references,
            "lastToolData": context.last_tool_data,
            "nextAction": {},
            "status": "tool_executed",
        }

    def _ground_incident_system_reference(
        self,
        context: AgentRunContext,
        tool_name: str,
        args: dict[str, Any],
    ) -> dict[str, Any]:
        """Use the parsed affected system for the first resolver call in an incident turn."""
        if tool_name != "resolveSystemReference":
            return args
        if any(item.get("tool") == "resolveSystemReference" for item in context.tool_trace):
            return args

        system_reference = str(
            (context.incident_frame or {}).get("affectedSystemReference") or ""
        ).strip()
        if not system_reference:
            return args
        return {**args, "rawSystemId": system_reference}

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

    # Reads tool-result source category for trace rendering and memory handling.
    def _tool_trace_source(self, tool_name: str, metadata: Any) -> str:
        """Internal helper for tool trace source."""
        if tool_name in {"recallLongTermMemory", "proposeLongTermMemory"}:
            return "long_term_memory"
        if metadata and metadata.mode == "memory_proposal":
            return "long_term_memory" if metadata.risk == "medium" else "session_memory"
        if metadata and metadata.domain == "memory":
            return "memory"
        if metadata and metadata.domain == "evidence":
            return "evidence"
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

    def _system_id_arg(self, args: dict[str, Any]) -> str:
        """Internal helper for system id arg."""
        return str(args.get("systemId") or args.get("startSystemId") or "").strip()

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

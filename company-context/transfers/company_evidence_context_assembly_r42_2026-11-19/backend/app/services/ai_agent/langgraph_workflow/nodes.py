"""LangGraph workflow node handlers and related guard logic."""

import re
import time
from typing import Any

from pydantic import ValidationError

from ...graph import extract_json
from ...memory.tool_trace import authoritative_verification_tool_trace
from ..knowledge_intent import requires_knowledge_search
from ..conversation_retrieval import prepare_retrieval_context, retrieval_tool_args
from ..evidence_sufficiency import MAX_SUFFICIENCY_LOOKUPS, source_failures, validate_sufficiency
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
CURRENT_GRAPH_CHECK_TOOLS = {"listAffectedSystems", "listRootCauses", "getDownstreamGraph", "queryDependencyGraph"}


class LangGraphWorkflowNodeMixin:
    """Node implementations for the graph-chat LangGraph workflow."""

    # Normalizes missing state fields before the model sees the request.
    def _prepare_request_node(self, state: AgentState) -> AgentState:
        """Require shared retrieval for knowledge questions before model tool selection."""
        prepared = {
            **state,
            "intent": state.get("intent") or "graph_query",
            "plan": state.get("plan") or [],
            "evidence": state.get("evidence") or [],
            "references": state.get("references") or [],
            "answerDraft": state.get("answerDraft") or {},
            "verification": state.get("verification") or {},
            "agentDiagnostics": state.get("agentDiagnostics") or [],
            "retrievalContext": prepare_retrieval_context(
                str(state.get("question") or ""), state.get("history") or [], state.get("sessionState") or {},
            ),
        }
        if requires_knowledge_search(str(state.get("question") or "")) and "searchKnowledge" in self.tool_map:
            return {**prepared, "status": "tool_call", "nextAction": {
                "type": "tool_call", "tool": "searchKnowledge",
                "args": {"query": prepared["retrievalContext"]["query"], "limit": 5},
                "reason": "Backend-required search of documents and active memory.",
            }}
        return prepared

    # Calls AI_AGENT only for tool selection and evidence-grounded drafting.
    def _ai_agent_node(self, state: AgentState) -> AgentState:
        """Choose the next approved tool or produce a draft for the reasoning model."""
        step = int(state.get("stepCount") or 0) + 1
        model = getattr(self.ai_agent_client, "model", None) or "configured AI_AGENT"
        print(f"[AI_AGENT] orchestration step {step} using {model}")
        text = self.ai_agent_client.generate_text(
            self._build_step_prompt(state),
            f"AI agent orchestration step {step}",
        )
        parsed = extract_json(text)
        print(
            "[AI_AGENT] orchestration response metadata:",
            {
                "step": step,
                "type": parsed.get("type"),
                "tool": parsed.get("tool") if parsed.get("type") == "tool_call" else None,
                "answerChars": len(str(parsed.get("answer") or "")),
            },
        )

        if parsed.get("type") == "tool_call":
            return {**state, "nextAction": parsed, "status": "tool_call"}
        if parsed.get("type") in {"answer_draft", "final_answer"}:
            state = self._assess_evidence_sufficiency(state, parsed)
            if state.get("status") == "tool_call":
                return state
            if self.legacy_single_model:
                return {**state, "finalAnswer": parsed, "answerDraft": parsed, "status": "final_answer"}
            draft = {**parsed, "type": "answer_draft"}
            return {**state, "answerDraft": draft, "nextAction": {}, "status": "answer_draft"}
        return {
            **state,
            "status": "unsupported",
            "fallbackRequired": True,
            "reason": "AI_AGENT returned an unsupported output shape.",
        }

    def _assess_evidence_sufficiency(self, state: AgentState, draft: dict[str, Any]) -> AgentState:
        """Dispatch at most two additional lookups through the normal tool guard.

        Older agent clients can omit the assessment and retain verifier-based
        evidence recovery. Invalid supplied assessments never bypass verification.
        """
        proposal = draft.get("evidenceSufficiency")
        if proposal is None:
            return {**state, "status": "answer_draft", "evidenceSufficiency": {
                "status": "not_provided", "sufficient": False, "answeredParts": [], "missingParts": [],
                "nextTools": [], "sourceFailures": source_failures(state.get("toolTrace") or []),
            }}
        try:
            assessment = validate_sufficiency(proposal, state.get("toolTrace") or [])
        except (ValidationError, ValueError, TypeError):
            assessment = {"sufficient": False, "answeredParts": [],
                          "missingParts": ["The evidence coverage assessment was invalid."],
                          "nextTools": [], "sourceFailures": source_failures(state.get("toolTrace") or [])}
        count = int(state.get("sufficiencyLookupCount") or 0)
        lookups = assessment.get("nextTools") or []
        action = lookups[0] if lookups else None
        if action:
            tool_name = action["tool"]
            action = {**action, "args": retrieval_tool_args(
                tool_name, action["args"], str(state.get("question") or ""), state.get("retrievalContext") or {},
            )}
            decision = self.execution_guard.validate(tool_name, self.tool_map.get(tool_name), action["args"])
            repeated = any(item.get("tool") == tool_name and item.get("args") == action["args"]
                           for item in state.get("toolTrace") or [])
            can_lookup = (decision.allowed and decision.metadata is not None
                          and decision.metadata.mode == "read_only" and not repeated
                          and count < MAX_SUFFICIENCY_LOOKUPS
                          # Leave room to return from the tool loop and write a partial answer.
                          and int(state.get("stepCount") or 0) + 1 < int(state.get("maxSteps") or 0))
        else:
            can_lookup = False
        trace = [*(state.get("orchestrationTrace") or []),
                 {"stage": "evidence_sufficiency", **assessment, "lookupScheduled": bool(can_lookup)}]
        updated = {**state, "evidenceSufficiency": assessment, "orchestrationTrace": trace,
                   "evidenceRequest": assessment["missingParts"], "status": "answer_draft"}
        if can_lookup:
            return {**updated, "status": "tool_call", "nextAction": {"type": "tool_call", **action},
                    "sufficiencyLookupCount": count + 1}
        return updated

    def _reasoning_node(self, state: AgentState) -> AgentState:
        """Generate the user-facing answer without exposing tools to the reasoning model."""
        if self.reasoning_client is None:
            return {**state, "status": "unsupported", "reason": "The reasoning model is unavailable."}
        review_count = int(state.get("reviewCount") or 0) + 1
        assembled = self._assemble_reasoning_context(state)
        text = self.reasoning_client.generate_text(
            assembled.prompt,
            f"graph answer reasoning pass {review_count}",
        )
        parsed = extract_json(text)
        if parsed.get("type") != "final_answer" or not str(parsed.get("answer") or "").strip():
            raise RuntimeError("The reasoning model returned an unsupported output shape.")
        trace = [
            *(state.get("orchestrationTrace") or []),
            {"stage": "reasoning", "status": "ok", "pass": review_count},
        ]
        return {
            **state,
            "finalAnswer": parsed,
            "aiExplanation": str(parsed.get("aiExplanation") or "").strip(),
            "reviewCount": review_count,
            "writerManifest": assembled.manifest,
            "orchestrationTrace": trace,
            "status": "final_answer",
        }

    def _verifier_node(self, state: AgentState) -> AgentState:
        """Verify the reasoning answer and request additional evidence when necessary."""
        context = get_current_run_context()
        if context is None or self.verifier is None:
            return {
                **state,
                "status": "unsupported",
                "fallbackRequired": True,
                "reason": "The answer verifier is unavailable.",
            }
        final_answer = state.get("finalAnswer") or {}
        verification = self.verifier.verify(
            {
                "question": state.get("question") or "",
                "answer": final_answer.get("answer") or "",
                "aiExplanation": state.get("aiExplanation") or "",
                "toolTrace": authoritative_verification_tool_trace({"toolTrace": context.tool_trace}),
                "graphData": context.primary_tool_data if context.primary_tool_data is not None else context.last_tool_data,
                "memoryReferences": context.long_term_memory_references,
                "availableTools": self.available_tools,
                "evidence": [item for item in context.evidence if item.get("status") == "ok"],
                "evidenceSufficiency": state.get("evidenceSufficiency") or {},
                "writerManifest": state.get("writerManifest") or {},
                "references": context.references,
            }
        )
        status = verification.get("status")
        trace = [
            *(state.get("orchestrationTrace") or []),
            {"stage": "verifier", "status": str(status or "unverified"), "pass": state.get("reviewCount") or 0},
        ]
        if status == "revised" and verification.get("correctedAnswer"):
            final_answer = {**final_answer, "answer": verification["correctedAnswer"]}
        if status == "revised" and verification.get("correctedAiExplanation"):
            state = {**state, "aiExplanation": verification["correctedAiExplanation"]}
        if status == "needs_more_evidence":
            return {
                **state,
                "answerDraft": final_answer,
                "finalAnswer": {},
                "verification": verification,
                "evidenceRequest": verification.get("evidenceRequests") or [],
                "orchestrationTrace": trace,
                "status": "needs_more_evidence",
            }
        if status not in {"approved", "revised"}:
            return {
                **state,
                "verification": verification,
                "orchestrationTrace": trace,
                "status": "unsupported",
                "fallbackRequired": True,
                "reason": "The verifier could not approve the generated answer.",
            }
        return {
            **state,
            "finalAnswer": final_answer,
            "verification": verification,
            "evidenceRequest": [],
            "orchestrationTrace": trace,
            "status": "final_answer",
        }


    # Calls the selected backend tool after deterministic safety validation.
    def _tools_node(
        self,
        state: AgentState,
    ) -> AgentState:
        """Internal helper for tools node."""
        state = {**state, "stepCount": int(state.get("stepCount") or 0) + 1}
        context = get_current_run_context()
        if context is None:
            return {**state, "status": "unsupported", "reason": "Investigation agent run context is missing."}

        action = state.get("nextAction") or {}
        tool_name = str(action.get("tool") or "").strip()
        tool = self.tool_map.get(tool_name)
        args = action.get("args") if isinstance(action.get("args"), dict) else {}
        args = retrieval_tool_args(tool_name, args, str(state.get("question") or ""), state.get("retrievalContext") or {})
        args = self._ground_incident_system_reference(context, tool_name, args)
        reason = str(action.get("reason") or "Selected by LangGraph tool loop.").strip()

        decision = self.execution_guard.validate(tool_name, tool, args)
        source = self._tool_trace_source(tool_name, decision.metadata)
        if not decision.allowed:
            # An unsupported field can be corrected from the capability catalog.
            # Invalid tools and prohibited domains still terminate the run.
            recoverable = tool_name == "queryOperationalData" and decision.error_type == "invalid_tool_args"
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
                "status": "tool_executed" if recoverable else "unsupported",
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
        if isinstance(error, ValueError) or "validation" in error_type_name or "schema" in error_type_name:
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
        if tool_name == "describeDataCapabilities":
            return "capability"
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
            if previous_args == args:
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
        if state.get("finalAnswer") and not state.get("fallbackRequired"):
            return state
        exhausted = (
            state.get("status") in {"tool_executed", "needs_more_evidence"}
            and (
                int(state.get("stepCount") or 0) >= int(state.get("maxSteps") or 0)
                or int(state.get("reviewCount") or 0) >= int(state.get("maxReviewCycles") or 0)
            )
        )
        reason = state.get("reason") or (
            "The bounded AI agent pipeline exhausted its tool or review budget."
            if exhausted
            else "The investigation agent could not complete this request safely."
        )
        return {
            **state,
            "status": "unsupported",
            "fallbackRequired": bool(state.get("fallbackRequired") or exhausted),
            "finalAnswer": {
                "type": "final_answer",
                "status": "unsupported",
                "message": str(reason),
                "answer": str(reason),
                "followUpSuggestions": [],
                "intent": "graphToolAgent",
            },
        }

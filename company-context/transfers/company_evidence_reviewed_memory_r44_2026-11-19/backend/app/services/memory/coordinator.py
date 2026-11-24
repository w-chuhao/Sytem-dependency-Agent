"""Service-layer logic for graph chat memory coordination."""

from typing import Any
from ..ai_context import current_diagnostics
from .long_term.admission import MemoryAdmissionService, retrieved_document_ids

from .ingestion import IngestionPipelineService
from .long_term import LongTermMemoryService, LongTermMemoryWriteGuard
from .short_term import PostgresSessionService, ShortTermMemoryBuilder, MemoryWriteGuard


class GraphChatMemoryCoordinator:
    """Encapsulates graph chat memory coordinator behavior."""

    def __init__(
        self,
        session_service: PostgresSessionService | None = None,
        long_term_memory_service: LongTermMemoryService | None = None,
        ingestion_pipeline_service: IngestionPipelineService | None = None,
        history_normalizer: Any | None = None,
        memory_builder: ShortTermMemoryBuilder | None = None,
        memory_write_guard: MemoryWriteGuard | None = None,
        long_term_memory_write_guard: LongTermMemoryWriteGuard | None = None,
        admission_service: MemoryAdmissionService | None = None,
    ):
        """Internal helper for initialize the instance."""
        self.session_service = session_service or PostgresSessionService()
        self.long_term_memory_service = long_term_memory_service or LongTermMemoryService()
        self.ingestion_pipeline_service = ingestion_pipeline_service or IngestionPipelineService(
            memory_service=self.long_term_memory_service
        )
        self.history_normalizer = history_normalizer or self._default_history_normalizer()
        self.memory_builder = memory_builder or ShortTermMemoryBuilder()
        self.memory_write_guard = memory_write_guard or MemoryWriteGuard()
        self.long_term_memory_write_guard = long_term_memory_write_guard or LongTermMemoryWriteGuard()
        self.admission_service = admission_service or MemoryAdmissionService()

    def _default_history_normalizer(self) -> Any:
        """Load the graph-chat normalizer lazily to avoid package import cycles."""
        from ..graph_chat.response_builders import GraphChatHistoryNormalizer

        return GraphChatHistoryNormalizer()

    def open_session(self, user_id: str, session_id: str, question: str) -> dict[str, Any] | None:
        """Establish session ownership and attribution without loading prior context."""
        normalized_user_id = str(user_id or "").strip()
        if not normalized_user_id:
            self._log_tool("skipMemory", {"reason": "missing userId"})
            return None

        deleted_count = self.session_service.delete_expired_sessions()
        self._log_tool("deleteExpiredSessions", {"deletedCount": deleted_count})
        session = self.session_service.get_or_create_session(normalized_user_id, str(session_id or "").strip() or None)
        actual_session_id = str(session["id"])
        self.session_service.update_title_if_empty(actual_session_id, question)
        self._log_tool(
            "getOrCreateSession",
            {
                "requestedSessionId": str(session_id or "").strip() or None,
                "sessionId": actual_session_id,
                "userId": normalized_user_id,
            },
        )
        return {"userId": normalized_user_id, "sessionId": actual_session_id}

    def prepare(self, user_id: str, session_id: str, question: str) -> dict[str, Any] | None:
        """Load bounded short-term memory after the model requests session context."""
        context = self.open_session(user_id, session_id, question)
        if not context:
            return None
        actual_session_id = context["sessionId"]
        session_state = self.session_service.get_state(actual_session_id)
        self._log_tool(
            "loadSessionState",
            {
                "sessionId": actual_session_id,
                "stateKeys": sorted(session_state.keys()) if isinstance(session_state, dict) else [],
            },
        )
        stored_history = self.session_service.load_recent_history(actual_session_id)
        memory_history = self.memory_builder.history_from_state(session_state)
        # Bound notes and transcript independently so notes cannot evict real turns.
        history = [
            *self.history_normalizer.normalize(memory_history),
            *self.history_normalizer.normalize(stored_history),
        ]
        self._log_tool(
            "loadSessionContext",
            {
                "sessionId": actual_session_id,
                "storedHistoryCount": len(stored_history),
                "memoryContextCount": len(memory_history),
                "normalizedHistoryCount": len(history),
            },
        )
        return {
            "userId": context["userId"],
            "sessionId": actual_session_id,
            "history": history,
            "sessionState": session_state,
            "sessionEvents": history,
        }

    def finalize(
        self,
        memory_context: dict[str, Any] | None,
        question: str,
        response: dict[str, Any],
    ) -> dict[str, Any]:
        """Persist assistant output, tool events, and latest quick-access state."""
        if not memory_context:
            return response

        session_id = memory_context["sessionId"]
        user_event = self.session_service.append_event(
            session_id,
            "user_message",
            role="user",
            content=question,
            payload={"message": question},
        )
        self._log_tool(
            "appendSessionEvent",
            {
                "sessionId": session_id,
                "eventType": "user_message",
                "reason": "display transcript",
            },
        )
        for trace_item in response.get("toolTrace") or []:
            if isinstance(trace_item, dict):
                self.session_service.append_event(
                    session_id,
                    "tool_call",
                    role="system",
                    content=trace_item.get("tool"),
                    payload=trace_item,
                )
                self._log_tool(
                    "appendSessionEvent",
                    {
                        "sessionId": session_id,
                        "eventType": "tool_call",
                        "tool": trace_item.get("tool"),
                        "status": trace_item.get("status"),
                    },
                )

        validated_proposals = self.memory_write_guard.validate_many(response.get("memoryProposals") or [])
        long_term_write_results = self.long_term_memory_write_guard.validate_many_with_results(
            response.get("longTermMemoryProposals") or [],
            response,
        )
        scope_id = str((memory_context.get("sessionState") or {}).get("scopeId") or "default-team")
        candidate_fingerprints = set()
        for result in long_term_write_results:
            if not result.get("accepted"):
                continue
            try:
                admitted = self.admission_service.prepare(result["proposal"], scope_id=scope_id,
                    question=question, event_id=str((user_event or {}).get("id") or ""), session_id=session_id,
                    available_chunk_ids=retrieved_document_ids(response))
                repository = self.long_term_memory_service.repository
                fingerprint = admitted["details"]["admission"]["fingerprint"]
                if fingerprint in candidate_fingerprints or repository.candidate_exists(scope_id, fingerprint):
                    raise ValueError("This exact learning candidate already exists.")
                candidate_fingerprints.add(fingerprint)
                result["proposal"] = admitted
            except ValueError as error:
                result.update(accepted=False, reason=str(error))
                result.pop("proposal", None)
        validated_long_term_proposals = [
            result["proposal"]
            for result in long_term_write_results
            if result.get("accepted") and isinstance(result.get("proposal"), dict)
        ]
        queued_long_term_memory_jobs = self.ingestion_pipeline_service.enqueue_many(
            memory_context["userId"],
            validated_long_term_proposals,
            source_session_id=session_id,
            scope_id=scope_id,
            source_event_ids=[str(user_event["id"])] if user_event and user_event.get("id") else [],
        )
        self._attach_queued_long_term_jobs(long_term_write_results, queued_long_term_memory_jobs)
        if response.get("longTermMemoryProposals") or queued_long_term_memory_jobs:
            self._log_tool(
                "enqueueLongTermMemoryIngestion",
                {
                    "sessionId": session_id,
                    "proposalCount": len(response.get("longTermMemoryProposals") or []),
                    "validatedProposalCount": len(validated_long_term_proposals),
                    "queuedCount": len(queued_long_term_memory_jobs),
                },
            )
        # Read unexposed state only for persistence merging, so a standalone
        # answer cannot reset the session's existing working memory.
        current_state = memory_context.get("sessionState")
        if not isinstance(current_state, dict):
            current_state = self.session_service.get_state(session_id)
        memory_update = self.memory_builder.build(
            current_state,
            question,
            response,
            validated_proposals,
        )
        self._log_tool(
            "buildShortTermMemory",
            {
                "sessionId": session_id,
                "contextCount": len(memory_update.useful_context),
                "proposalCount": len(response.get("memoryProposals") or []),
                "validatedProposalCount": len(validated_proposals),
            },
        )

        session_state = self.session_service.update_state(session_id, memory_update.state)
        self._log_tool(
            "updateSessionState",
            {
                "sessionId": session_id,
                "selectedSystems": session_state.get("selectedSystems", []) if isinstance(session_state, dict) else [],
                "visitedSystemCount": len(session_state.get("visitedSystemIds", [])) if isinstance(session_state, dict) else 0,
            },
        )
        self.session_service.append_event(
            session_id,
            "state_update",
            role="system",
            payload={"state": session_state},
        )
        self._log_tool(
            "appendSessionEvent",
            {
                "sessionId": session_id,
                "eventType": "state_update",
            },
        )
        memory_references = response.get("memoryReferences")
        if memory_references:
            memory_references = [*memory_references, *queued_long_term_memory_jobs]
        else:
            memory_references = queued_long_term_memory_jobs

        response_with_memory = {
            **response,
            "sessionId": session_id,
            "userId": memory_context["userId"],
            "sessionState": session_state,
            "memoryReferences": memory_references,
        }
        if long_term_write_results:
            response_with_memory["memoryWriteResults"] = self._display_memory_write_results(long_term_write_results)
        self.session_service.append_event(
            session_id,
            "assistant_message",
            role="assistant",
            content=str(response_with_memory.get("answer") or response_with_memory.get("message") or ""),
            payload={"response": self._build_display_response(response_with_memory),
                     "contextDiagnostics": current_diagnostics()},
        )
        self._log_tool(
            "appendSessionEvent",
            {
                "sessionId": session_id,
                "eventType": "assistant_message",
                "reason": "display transcript",
            },
        )
        return response_with_memory

    def _log_tool(self, tool_name: str, payload: dict[str, Any]) -> None:
        """Internal helper for log tool."""
        print("[MemoryTool]", {"tool": tool_name, **payload})

    def _build_display_response(self, response: dict[str, Any]) -> dict[str, Any]:
        """Internal helper for build display response."""
        return {
            key: response.get(key)
            for key in [
                "status",
                "intent",
                "message",
                "answer",
                "data",
                "toolTrace",
                "verification",
                "aiExplanation",
                "followUpSuggestions",
                "candidates",
                "params",
                "reason",
                "sessionId",
                "userId",
                "memoryReferences",
                "memoryProposals",
                "longTermMemoryProposals",
                "memoryWriteResults",
            ]
            if key in response
        }

    def _attach_queued_long_term_jobs(
        self,
        write_results: list[dict[str, Any]],
        queued_jobs: list[dict[str, Any]],
    ) -> None:
        """Internal helper for attach queued long term jobs."""
        queued_iter = iter(queued_jobs)
        for result in write_results:
            result.pop("proposal", None)
            if result.get("accepted"):
                result["job"] = next(queued_iter, None)

    def _display_memory_write_results(self, write_results: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Internal helper for display memory write results."""
        display_results = []
        for result in write_results:
            display = {
                key: result.get(key)
                for key in ["type", "accepted", "reason", "memoryType", "title"]
                if key in result
            }
            job = result.get("job")
            if isinstance(job, dict):
                display.update(
                    {
                        "jobId": job.get("jobId"),
                        "status": job.get("status"),
                        "stage": job.get("stage"),
                        "systemIds": job.get("systemIds") or [],
                    }
                )
            display_results.append(display)
        return display_results

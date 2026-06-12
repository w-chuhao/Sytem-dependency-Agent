from typing import Any

from ..ai_agent.memory_references import build_user_preference_memory_references
from ..memory import PostgresSessionService, UserPreferenceService
from .response_builders import GraphChatHistoryNormalizer
from .short_term_memory import ShortTermMemoryBuilder


# Owns durable chat-session loading, event writes, and quick-access state updates.
class GraphChatMemoryCoordinator:
    def __init__(
        self,
        session_service: PostgresSessionService | None = None,
        preference_service: UserPreferenceService | None = None,
        history_normalizer: GraphChatHistoryNormalizer | None = None,
        memory_builder: ShortTermMemoryBuilder | None = None,
    ):
        self.session_service = session_service or PostgresSessionService()
        self.preference_service = preference_service or UserPreferenceService()
        self.history_normalizer = history_normalizer or GraphChatHistoryNormalizer()
        self.memory_builder = memory_builder or ShortTermMemoryBuilder()

    # Creates or resumes a durable chat session and loads event/state/profile memory.
    def prepare(self, user_id: str, session_id: str, question: str) -> dict[str, Any] | None:
        normalized_user_id = str(user_id or "").strip()
        if not normalized_user_id:
            self._log_tool("skipMemory", {"reason": "missing userId"})
            return None

        deleted_count = self.session_service.delete_expired_sessions()
        self._log_tool("deleteExpiredSessions", {"deletedCount": deleted_count})
        session = self.session_service.get_or_create_session(normalized_user_id, str(session_id or "").strip() or None)
        actual_session_id = str(session["id"])
        self._log_tool(
            "getOrCreateSession",
            {
                "requestedSessionId": str(session_id or "").strip() or None,
                "sessionId": actual_session_id,
                "userId": normalized_user_id,
            },
        )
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
        history = self.history_normalizer.normalize([*stored_history, *memory_history])
        self._log_tool(
            "loadSessionContext",
            {
                "sessionId": actual_session_id,
                "storedHistoryCount": len(stored_history),
                "memoryContextCount": len(memory_history),
                "normalizedHistoryCount": len(history),
            },
        )
        profile_preferences = self.preference_service.recall_preferences(normalized_user_id)
        self._log_tool(
            "recallUserPreferences",
            {
                "userId": normalized_user_id,
                "count": len(profile_preferences),
            },
        )
        return {
            "userId": normalized_user_id,
            "sessionId": actual_session_id,
            "history": history,
            "sessionState": session_state,
            "sessionEvents": history,
            "profilePreferences": profile_preferences,
        }

    # Persists assistant output, tool events, and latest quick-access state.
    def finalize(
        self,
        memory_context: dict[str, Any] | None,
        question: str,
        response: dict[str, Any],
    ) -> dict[str, Any]:
        if not memory_context:
            return response

        session_id = memory_context["sessionId"]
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

        memory_update = self.memory_builder.build(memory_context.get("sessionState") or {}, question, response)
        self._log_tool(
            "buildShortTermMemory",
            {
                "sessionId": session_id,
                "contextCount": len(memory_update.useful_context),
                "storeUserEvent": memory_update.store_user_event,
                "storeAssistantEvent": memory_update.store_assistant_event,
            },
        )
        if memory_update.store_user_event:
            self.session_service.append_event(
                session_id,
                "user_message",
                role="user",
                content=memory_update.state.get("currentGoal"),
                payload={"memoryContext": memory_update.useful_context},
            )
            self._log_tool(
                "appendSessionEvent",
                {
                    "sessionId": session_id,
                    "eventType": "user_message",
                    "reason": "useful memory context",
                },
            )
        if memory_update.store_assistant_event:
            self.session_service.append_event(
                session_id,
                "assistant_message",
                role="assistant",
                content=str(response.get("answer") or response.get("message") or ""),
                payload={
                    "message": response.get("message") or "",
                    "answer": response.get("answer") or "",
                    "intent": response.get("intent"),
                    "status": response.get("status"),
                },
            )
            self._log_tool(
                "appendSessionEvent",
                {
                    "sessionId": session_id,
                    "eventType": "assistant_message",
                    "reason": "clarification answer",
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
        return {
            **response,
            "sessionId": session_id,
            "userId": memory_context["userId"],
            "sessionState": session_state,
            "memoryReferences": response.get("memoryReferences")
            or build_user_preference_memory_references(memory_context.get("profilePreferences") or []),
        }

    # Builds compact same-session state from the latest answer and tool traces.
    def build_state_update(
        self,
        current_state: dict[str, Any],
        question: str,
        response: dict[str, Any],
    ) -> dict[str, Any]:
        return self.memory_builder.build(current_state, question, response).state

    def _log_tool(self, tool_name: str, payload: dict[str, Any]) -> None:
        print("[MemoryTool]", {"tool": tool_name, **payload})

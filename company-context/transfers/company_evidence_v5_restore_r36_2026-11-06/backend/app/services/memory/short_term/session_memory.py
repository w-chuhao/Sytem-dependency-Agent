"""Service-layer logic for session memory."""

from copy import deepcopy
from typing import Any
from uuid import UUID, uuid4

from ....repositories.postgres_session_repository import PostgresSessionRepository


DEFAULT_SESSION_STATE: dict[str, Any] = {
    "currentGoal": None,
    "recentContext": [],
    "selectedSystems": [],
    "resolvedSystems": {},
    "visitedSystemIds": [],
    "temporaryFilters": {
        "direction": None,
        "relationship": None,
        "protocol": None,
        "propagate": None,
        "systemType": None,
        "maxDepth": None,
    },
    "taskProgress": {
        "currentStep": None,
        "completedSteps": [],
        "nextStep": None,
    },
    "sessionPreferences": {
        "answerStyle": None,
        "includeCypher": False,
        "detailLevel": None,
    },
    "pendingClarification": None,
    "lastToolResults": [],
    "lastResultSet": {
        "sourceTool": None,
        "resultType": None,
        "systemIds": [],
        "count": 0,
        "createdFromQuestion": None,
    },
    "references": [],
    "evidence": [],
}

SESSION_EXPIRY_HOURS = 12
SESSION_TITLE_MAX_LENGTH = 80


# Coordinates session validation and mapping while repositories own SQL.
class PostgresSessionService:
    """Encapsulates postgres session service behavior."""
    def __init__(self, repository: PostgresSessionRepository | None = None):
        """Internal helper for initialize the instance."""
        self.repository = repository or PostgresSessionRepository()

    # Returns an existing session or creates a new one for the anonymous browser user.
    def get_or_create_session(self, user_id: str, session_id: str | None = None) -> dict[str, Any]:
        """Return or create session."""
        normalized_user_id = self._normalize_user_id(user_id)
        normalized_session_id = self._normalize_uuid(session_id)
        if normalized_session_id:
            row = self.repository.get_session(normalized_session_id, normalized_user_id)
            if row:
                return row
        new_session_id = normalized_session_id or uuid4()
        return self.repository.create_session(new_session_id, normalized_user_id, deepcopy(DEFAULT_SESSION_STATE))

    # Deletes sessions inactive for the configured prototype retention window.
    def delete_expired_sessions(self, expire_after_hours: int = SESSION_EXPIRY_HOURS) -> int:
        """Perform delete expired sessions."""
        normalized_hours = max(1, int(expire_after_hours))
        return self.repository.delete_expired_sessions(normalized_hours)

    # Returns recent active sessions for the ChatGPT-style chat list.
    def list_sessions(self, user_id: str, limit: int = 30) -> list[dict[str, Any]]:
        """Return sessions."""
        normalized_user_id = self._normalize_user_id(user_id)
        rows = self.repository.list_sessions(normalized_user_id, max(1, min(100, int(limit))))
        return [self._map_session_summary(row) for row in rows]

    # Sets the first-question title once; existing non-empty titles are preserved.
    def update_title_if_empty(self, session_id: str, title: str) -> None:
        """Update title if empty."""
        normalized_title = self._normalize_title(title)
        if not normalized_title:
            return
        self.repository.update_title_if_empty(self._required_uuid(session_id), normalized_title)

    # Appends one immutable event to the session log.
    def append_event(
        self,
        session_id: str,
        event_type: str,
        role: str | None = None,
        content: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Perform append event."""
        return self.repository.append_event(
            uuid4(),
            self._required_uuid(session_id),
            event_type,
            role,
            content,
            payload or {},
        )

    # Loads recent chat messages in the compact shape already used by graph chat prompts.
    def load_recent_history(self, session_id: str, limit: int = 12) -> list[dict[str, Any]]:
        """Load recent history."""
        rows = self.repository.load_recent_message_events(self._required_uuid(session_id), max(1, limit))
        history = []
        for row in reversed(rows):
            payload = row.get("payload") if isinstance(row.get("payload"), dict) else {}
            # Assistant events store their structured answer inside response.
            response = payload.get("response")
            if isinstance(response, dict):
                payload = response
            role = row.get("role") or ("assistant" if row.get("event_type") == "assistant_message" else "user")
            history.append(
                {
                    "role": role,
                    "message": row.get("content") or payload.get("message") or "",
                    "answer": payload.get("answer") or "",
                    "intent": payload.get("intent"),
                    "params": payload.get("params") if isinstance(payload.get("params"), dict) else {},
                }
            )
        return history

    # Reads the latest quick-access state for a session.
    def get_state(self, session_id: str) -> dict[str, Any]:
        """Return state."""
        state = self.repository.get_state(self._required_uuid(session_id))
        if not isinstance(state, dict):
            return deepcopy(DEFAULT_SESSION_STATE)
        return self._merge_state(state)

    # Merges and persists the latest quick-access state.
    def update_state(self, session_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        """Update state."""
        current = self.get_state(session_id)
        merged = self._merge_state({**current, **updates})
        self.repository.upsert_state(self._required_uuid(session_id), merged)
        return merged

    # Converts stored session events into frontend chat history rows.
    def load_frontend_history(self, session_id: str, limit: int = 50) -> list[dict[str, Any]]:
        """Load frontend history."""
        rows = self.repository.load_display_message_events(self._required_uuid(session_id), max(1, limit))
        return [self._map_display_history_row(row) for row in rows]

    # Loads visible history for a session after verifying the browser user owns it.
    def load_frontend_history_for_user(self, user_id: str, session_id: str, limit: int = 50) -> list[dict[str, Any]]:
        """Load frontend history for user."""
        normalized_user_id = self._normalize_user_id(user_id)
        normalized_session_id = self._required_uuid(session_id)
        if not self.repository.get_session(normalized_session_id, normalized_user_id):
            return []
        return self.load_frontend_history(str(normalized_session_id), limit=limit)

    def _merge_state(self, state: dict[str, Any]) -> dict[str, Any]:
        """Internal helper for merge state."""
        merged = deepcopy(DEFAULT_SESSION_STATE)
        for key in merged:
            if key in state:
                if isinstance(merged[key], dict) and isinstance(state[key], dict):
                    merged[key] = {**merged[key], **state[key]}
                else:
                    merged[key] = state[key]
        return merged

    def _normalize_user_id(self, user_id: str) -> str:
        """Internal helper for normalize user id."""
        normalized = str(user_id or "").strip()
        if not normalized:
            raise ValueError("userId is required for durable memory.")
        return normalized

    def _normalize_uuid(self, value: str | None) -> UUID | None:
        """Internal helper for normalize uuid."""
        if not value:
            return None
        try:
            return UUID(str(value))
        except ValueError:
            return None

    def _required_uuid(self, value: str) -> UUID:
        """Internal helper for required uuid."""
        normalized = self._normalize_uuid(value)
        if normalized is None:
            raise ValueError("A valid sessionId is required.")
        return normalized

    def _normalize_title(self, title: str) -> str:
        """Internal helper for normalize title."""
        normalized = " ".join(str(title or "").split())
        if len(normalized) <= SESSION_TITLE_MAX_LENGTH:
            return normalized
        return normalized[: SESSION_TITLE_MAX_LENGTH - 1].rstrip() + "..."

    def _map_session_summary(self, row: dict[str, Any]) -> dict[str, Any]:
        """Internal helper for map session summary."""
        return {
            "sessionId": str(row["id"]),
            "title": row.get("title") or "New chat",
            "createdAt": row["created_at"].isoformat() if row.get("created_at") else None,
            "updatedAt": row["updated_at"].isoformat() if row.get("updated_at") else None,
        }

    def _map_display_history_row(self, row: dict[str, Any]) -> dict[str, Any]:
        """Internal helper for map display history row."""
        payload = row.get("payload") if isinstance(row.get("payload"), dict) else {}
        role = row.get("role") or ("assistant" if row.get("event_type") == "assistant_message" else "user")
        if role == "assistant":
            response = payload.get("response") if isinstance(payload.get("response"), dict) else None
            if response:
                return {
                    "role": "assistant",
                    "message": response.get("message") or row.get("content") or "",
                    "answer": response.get("answer") or "",
                    "intent": response.get("intent"),
                    "params": response.get("params") if isinstance(response.get("params"), dict) else {},
                    "result": response,
                }
            return {
                "role": "assistant",
                "message": row.get("content") or payload.get("message") or "",
                "answer": payload.get("answer") or "",
                "intent": payload.get("intent"),
                "params": payload.get("params") if isinstance(payload.get("params"), dict) else {},
            }
        return {
            "role": "user",
            "message": row.get("content") or payload.get("message") or "",
        }

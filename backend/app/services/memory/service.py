from copy import deepcopy
from typing import Any
from uuid import UUID, uuid4

from ...repositories.postgres_session_repository import PostgresSessionRepository
from ...repositories.user_preference_repository import UserPreferenceRepository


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

SESSION_EXPIRY_HOURS = 48
SESSION_TITLE_MAX_LENGTH = 80


# Coordinates session validation and mapping while repositories own SQL.
class PostgresSessionService:
    def __init__(self, repository: PostgresSessionRepository | None = None):
        self.repository = repository or PostgresSessionRepository()

    # Returns an existing session or creates a new one for the anonymous browser user.
    def get_or_create_session(self, user_id: str, session_id: str | None = None) -> dict[str, Any]:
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
        normalized_hours = max(1, int(expire_after_hours))
        return self.repository.delete_expired_sessions(normalized_hours)

    # Returns recent active sessions for the ChatGPT-style chat list.
    def list_sessions(self, user_id: str, limit: int = 30) -> list[dict[str, Any]]:
        normalized_user_id = self._normalize_user_id(user_id)
        rows = self.repository.list_sessions(normalized_user_id, max(1, min(100, int(limit))))
        return [self._map_session_summary(row) for row in rows]

    # Sets the first-question title once; existing non-empty titles are preserved.
    def update_title_if_empty(self, session_id: str, title: str) -> None:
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
        rows = self.repository.load_recent_message_events(self._required_uuid(session_id), max(1, limit))
        history = []
        for row in reversed(rows):
            payload = row.get("payload") if isinstance(row.get("payload"), dict) else {}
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
        state = self.repository.get_state(self._required_uuid(session_id))
        if not isinstance(state, dict):
            return deepcopy(DEFAULT_SESSION_STATE)
        return self._merge_state(state)

    # Merges and persists the latest quick-access state.
    def update_state(self, session_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        current = self.get_state(session_id)
        merged = self._merge_state({**current, **updates})
        self.repository.upsert_state(self._required_uuid(session_id), merged)
        return merged

    # Converts stored session events into frontend chat history rows.
    def load_frontend_history(self, session_id: str, limit: int = 50) -> list[dict[str, Any]]:
        rows = self.repository.load_display_message_events(self._required_uuid(session_id), max(1, limit))
        return [self._map_display_history_row(row) for row in rows]

    # Loads visible history for a session after verifying the browser user owns it.
    def load_frontend_history_for_user(self, user_id: str, session_id: str, limit: int = 50) -> list[dict[str, Any]]:
        normalized_user_id = self._normalize_user_id(user_id)
        normalized_session_id = self._required_uuid(session_id)
        if not self.repository.get_session(normalized_session_id, normalized_user_id):
            return []
        return self.load_frontend_history(str(normalized_session_id), limit=limit)

    def _merge_state(self, state: dict[str, Any]) -> dict[str, Any]:
        merged = deepcopy(DEFAULT_SESSION_STATE)
        for key in merged:
            if key in state:
                if isinstance(merged[key], dict) and isinstance(state[key], dict):
                    merged[key] = {**merged[key], **state[key]}
                else:
                    merged[key] = state[key]
        return merged

    def _normalize_user_id(self, user_id: str) -> str:
        normalized = str(user_id or "").strip()
        if not normalized:
            raise ValueError("userId is required for durable memory.")
        return normalized

    def _normalize_uuid(self, value: str | None) -> UUID | None:
        if not value:
            return None
        try:
            return UUID(str(value))
        except ValueError:
            return None

    def _required_uuid(self, value: str) -> UUID:
        normalized = self._normalize_uuid(value)
        if normalized is None:
            raise ValueError("A valid sessionId is required.")
        return normalized

    def _normalize_title(self, title: str) -> str:
        normalized = " ".join(str(title or "").split())
        if len(normalized) <= SESSION_TITLE_MAX_LENGTH:
            return normalized
        return normalized[: SESSION_TITLE_MAX_LENGTH - 1].rstrip() + "..."

    def _map_session_summary(self, row: dict[str, Any]) -> dict[str, Any]:
        return {
            "sessionId": str(row["id"]),
            "title": row.get("title") or "New chat",
            "createdAt": row["created_at"].isoformat() if row.get("created_at") else None,
            "updatedAt": row["updated_at"].isoformat() if row.get("updated_at") else None,
        }

    def _map_display_history_row(self, row: dict[str, Any]) -> dict[str, Any]:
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


# Coordinates preference validation and mapping while repositories own SQL.
class UserPreferenceService:
    def __init__(self, repository: UserPreferenceRepository | None = None):
        self.repository = repository or UserPreferenceRepository()

    # Returns all preferences saved for one anonymous browser user.
    def recall_preferences(self, user_id: str) -> list[dict[str, Any]]:
        normalized_user_id = str(user_id or "").strip()
        if not normalized_user_id:
            return []
        return [self._map_preference(row) for row in self.repository.recall_preferences(normalized_user_id)]

    # Inserts or updates one structured preference for the current user.
    def save_preference(
        self,
        user_id: str,
        key: str,
        value: str,
        source_session_id: str | None = None,
        confidence: float = 1.0,
    ) -> dict[str, Any]:
        normalized_user_id = str(user_id or "").strip()
        normalized_key = str(key or "").strip().lower()
        normalized_value = str(value or "").strip()
        if not normalized_user_id:
            raise ValueError("userId is required.")
        if not normalized_key:
            raise ValueError("preference key is required.")
        if not normalized_value:
            raise ValueError("preference value is required.")

        normalized_session_id = UUID(str(source_session_id)) if source_session_id else None
        bounded_confidence = min(1.0, max(0.0, float(confidence)))
        row = self.repository.upsert_preference(
            normalized_user_id,
            normalized_key,
            normalized_value,
            normalized_session_id,
            bounded_confidence,
        )
        return {"status": "ok", **self._map_preference(row)}

    def _map_preference(self, row: dict[str, Any]) -> dict[str, Any]:
        return {
            "key": row["preference_key"],
            "value": row["preference_value"],
            "confidence": float(row["confidence"]),
            "updatedAt": row["updated_at"].isoformat() if row.get("updated_at") else None,
        }

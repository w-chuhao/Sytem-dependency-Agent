"""Repository logic for postgres session repository."""

from datetime import date, datetime
import json
from typing import Any, Callable
from uuid import UUID

from ..core.postgres import postgres_connection


# Owns SQL for durable agent sessions, events, and quick-access session state.
class PostgresSessionRepository:
    """Encapsulates postgres session repository behavior."""
    def __init__(self, connection_factory: Callable[[], Any] = postgres_connection):
        """Internal helper for initialize the instance."""
        self.connection_factory = connection_factory

    # Returns one session row for the requested user, if it exists.
    def get_session(self, session_id: UUID, user_id: str) -> dict[str, Any] | None:
        """Return session."""
        with self.connection_factory() as connection:
            row = connection.execute(
                """
                SELECT id, user_id, title, status, created_at, updated_at, ended_at
                FROM agent_sessions
                WHERE id = %s AND user_id = %s
                """,
                (session_id, user_id),
            ).fetchone()
        return dict(row) if row else None

    # Deletes inactive sessions; related events/state cascade and preferences keep only NULL provenance.
    def delete_expired_sessions(self, expire_after_hours: int) -> int:
        """Perform delete expired sessions."""
        with self.connection_factory() as connection:
            rows = connection.execute(
                """
                DELETE FROM agent_sessions
                WHERE updated_at < now() - make_interval(hours => %s)
                RETURNING id
                """,
                (expire_after_hours,),
            ).fetchall()
        return len(rows)

    # Lists active sessions for one browser user, newest activity first.
    def list_sessions(self, user_id: str, limit: int) -> list[dict[str, Any]]:
        """Return sessions."""
        with self.connection_factory() as connection:
            rows = connection.execute(
                """
                SELECT id, user_id, title, status, created_at, updated_at, ended_at
                FROM agent_sessions
                WHERE user_id = %s
                  AND status = 'active'
                ORDER BY updated_at DESC
                LIMIT %s
                """,
                (user_id, max(1, limit)),
            ).fetchall()
        return [dict(row) for row in rows]

    # Creates a new session and initializes its default state.
    def create_session(self, session_id: UUID, user_id: str, initial_state: dict[str, Any]) -> dict[str, Any]:
        """Create session."""
        with self.connection_factory() as connection:
            row = connection.execute(
                """
                INSERT INTO agent_sessions (id, user_id)
                VALUES (%s, %s)
                RETURNING id, user_id, title, status, created_at, updated_at, ended_at
                """,
                (session_id, user_id),
            ).fetchone()
            connection.execute(
                """
                INSERT INTO session_state (session_id, state)
                VALUES (%s, %s)
                ON CONFLICT (session_id) DO NOTHING
                """,
                (session_id, self._json(initial_state)),
            )
        return dict(row)

    # Sets a readable session title from the first user question without renaming existing chats.
    def update_title_if_empty(self, session_id: UUID, title: str) -> None:
        """Update title if empty."""
        with self.connection_factory() as connection:
            connection.execute(
                """
                UPDATE agent_sessions
                SET title = %s
                WHERE id = %s
                  AND (title IS NULL OR btrim(title) = '')
                """,
                (title, session_id),
            )

    # Appends one immutable session event and touches the parent session timestamp.
    def append_event(
        self,
        event_id: UUID,
        session_id: UUID,
        event_type: str,
        role: str | None,
        content: str | None,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Perform append event."""
        with self.connection_factory() as connection:
            row = connection.execute(
                """
                INSERT INTO session_events (id, session_id, event_type, role, content, payload)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id, session_id, event_type, role, content, payload, created_at
                """,
                (event_id, session_id, event_type, role, content, self._json(payload)),
            ).fetchone()
            connection.execute(
                "UPDATE agent_sessions SET updated_at = now() WHERE id = %s",
                (session_id,),
            )
        return dict(row)

    # Loads recent user/assistant message events for prompt history.
    def load_recent_message_events(self, session_id: UUID, limit: int) -> list[dict[str, Any]]:
        """Load recent message events."""
        with self.connection_factory() as connection:
            rows = connection.execute(
                """
                SELECT event_type, role, content, payload
                FROM session_events
                WHERE session_id = %s
                  AND event_type IN ('user_message', 'assistant_message')
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (session_id, max(1, limit)),
            ).fetchall()
        return [dict(row) for row in rows]

    # Loads visible chat transcript events oldest-first for frontend replay.
    def load_display_message_events(self, session_id: UUID, limit: int) -> list[dict[str, Any]]:
        """Load display message events."""
        with self.connection_factory() as connection:
            rows = connection.execute(
                """
                SELECT event_type, role, content, payload, created_at
                FROM session_events
                WHERE session_id = %s
                  AND event_type IN ('user_message', 'assistant_message')
                ORDER BY created_at ASC
                LIMIT %s
                """,
                (session_id, max(1, limit)),
            ).fetchall()
        return [dict(row) for row in rows]

    # Reads stored quick-access state for one session.
    def get_state(self, session_id: UUID) -> dict[str, Any] | None:
        """Return state."""
        with self.connection_factory() as connection:
            row = connection.execute(
                "SELECT state FROM session_state WHERE session_id = %s",
                (session_id,),
            ).fetchone()
        return dict(row)["state"] if row else None

    # Upserts latest quick-access session state and increments its version.
    def upsert_state(self, session_id: UUID, state: dict[str, Any]) -> None:
        """Perform upsert state."""
        with self.connection_factory() as connection:
            connection.execute(
                """
                INSERT INTO session_state (session_id, state, version, updated_at)
                VALUES (%s, %s, 1, now())
                ON CONFLICT (session_id) DO UPDATE
                SET state = EXCLUDED.state,
                    version = session_state.version + 1,
                    updated_at = now()
                """,
                (session_id, self._json(state)),
            )

    def _json(self, value: dict[str, Any]) -> Any:
        """Encode database identifiers/timestamps nested in session traces and state."""
        try:
            from psycopg.types.json import Jsonb
        except ImportError:
            return value
        return Jsonb(value, dumps=lambda item: json.dumps(item, default=self._json_default))

    @staticmethod
    def _json_default(value: Any) -> str:
        """Preserve known database scalar values without stringifying arbitrary objects."""
        if isinstance(value, UUID):
            return str(value)
        if isinstance(value, (datetime, date)):
            return value.isoformat()
        raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")

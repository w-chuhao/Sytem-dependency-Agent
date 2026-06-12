from typing import Any, Callable
from uuid import UUID

from ..core.postgres import postgres_connection


# Owns SQL for cross-session user preference memory.
class UserPreferenceRepository:
    def __init__(self, connection_factory: Callable[[], Any] = postgres_connection):
        self.connection_factory = connection_factory

    # Returns all saved preferences for one user.
    def recall_preferences(self, user_id: str) -> list[dict[str, Any]]:
        with self.connection_factory() as connection:
            rows = connection.execute(
                """
                SELECT preference_key, preference_value, confidence, updated_at
                FROM user_preferences
                WHERE user_id = %s
                ORDER BY preference_key
                """,
                (user_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    # Inserts or updates one saved preference.
    def upsert_preference(
        self,
        user_id: str,
        key: str,
        value: str,
        source_session_id: UUID | None,
        confidence: float,
    ) -> dict[str, Any]:
        with self.connection_factory() as connection:
            row = connection.execute(
                """
                INSERT INTO user_preferences (
                    user_id,
                    preference_key,
                    preference_value,
                    source_session_id,
                    confidence
                )
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (user_id, preference_key) DO UPDATE
                SET preference_value = EXCLUDED.preference_value,
                    source_session_id = EXCLUDED.source_session_id,
                    confidence = EXCLUDED.confidence,
                    updated_at = now()
                RETURNING preference_key, preference_value, confidence, updated_at
                """,
                (user_id, key, value, source_session_id, confidence),
            ).fetchone()
        return dict(row)

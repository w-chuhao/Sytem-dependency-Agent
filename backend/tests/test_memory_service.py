from datetime import UTC, datetime
from uuid import UUID

from backend.app.repositories.postgres_session_repository import PostgresSessionRepository
from backend.app.repositories.user_preference_repository import UserPreferenceRepository
from backend.app.services.memory import DEFAULT_SESSION_STATE, PostgresSessionService, UserPreferenceService


class FakeSessionRepository:
    def __init__(self):
        self.created = None
        self.events = []
        self.state = {"currentGoal": "old goal", "visitedSystemIds": ["AUTH-SVC"]}

    def get_session(self, session_id, user_id):
        self.requested = (session_id, user_id)
        return {"id": session_id, "user_id": user_id}

    def create_session(self, session_id, user_id, initial_state):
        self.created = (session_id, user_id, initial_state)
        return {"id": session_id, "user_id": user_id}

    def delete_expired_sessions(self, expire_after_hours):
        self.deleted_expiry_hours = expire_after_hours
        return 2

    def append_event(self, event_id, session_id, event_type, role, content, payload):
        self.events.append((event_id, session_id, event_type, role, content, payload))
        return {"id": event_id, "session_id": session_id, "event_type": event_type}

    def load_recent_message_events(self, session_id, limit):
        self.history_request = (session_id, limit)
        return [
            {
                "event_type": "assistant_message",
                "role": "assistant",
                "content": "answer",
                "payload": {"answer": "answer", "intent": "graphToolAgent"},
            },
            {
                "event_type": "user_message",
                "role": "user",
                "content": "question",
                "payload": {"message": "question"},
            },
        ]

    def get_state(self, session_id):
        self.state_request = session_id
        return self.state

    def upsert_state(self, session_id, state):
        self.upserted = (session_id, state)
        self.state = state


class FakePreferenceRepository:
    def __init__(self):
        self.saved = None

    def recall_preferences(self, user_id):
        self.recalled_user_id = user_id
        return [
            {
                "preference_key": "dietary",
                "preference_value": "vegetarian",
                "confidence": 1,
                "updated_at": datetime(2026, 6, 12, tzinfo=UTC),
            }
        ]

    def upsert_preference(self, user_id, key, value, source_session_id, confidence):
        self.saved = (user_id, key, value, source_session_id, confidence)
        return {
            "preference_key": key,
            "preference_value": value,
            "confidence": confidence,
            "updated_at": datetime(2026, 6, 12, tzinfo=UTC),
        }


def test_session_service_delegates_to_repository_and_maps_history():
    repository = FakeSessionRepository()
    service = PostgresSessionService(repository)
    session_id = "11111111-1111-1111-1111-111111111111"

    session = service.get_or_create_session(" local-user ", session_id)
    history = service.load_recent_history(session_id, limit=3)
    state = service.update_state(session_id, {"currentGoal": "new goal"})

    assert session["id"] == UUID(session_id)
    assert repository.requested == (UUID(session_id), "local-user")
    assert repository.history_request == (UUID(session_id), 3)
    assert history[0]["role"] == "user"
    assert history[1]["answer"] == "answer"
    assert state["currentGoal"] == "new goal"
    assert state["visitedSystemIds"] == ["AUTH-SVC"]
    assert repository.upserted == (UUID(session_id), state)


def test_session_service_creates_default_state_when_session_id_is_missing():
    repository = FakeSessionRepository()
    service = PostgresSessionService(repository)

    session = service.get_or_create_session("local-user")

    assert session["user_id"] == "local-user"
    assert repository.created[1] == "local-user"
    assert repository.created[2] == DEFAULT_SESSION_STATE


def test_session_service_deletes_expired_sessions_with_48_hour_default():
    repository = FakeSessionRepository()
    service = PostgresSessionService(repository)

    deleted_count = service.delete_expired_sessions()

    assert deleted_count == 2
    assert repository.deleted_expiry_hours == 48


def test_preference_service_delegates_to_repository_and_normalizes_values():
    repository = FakePreferenceRepository()
    service = UserPreferenceService(repository)
    session_id = "11111111-1111-1111-1111-111111111111"

    recalled = service.recall_preferences(" local-user ")
    saved = service.save_preference(" local-user ", " Dietary ", " Vegetarian ", session_id, confidence=2)

    assert repository.recalled_user_id == "local-user"
    assert recalled == [
        {
            "key": "dietary",
            "value": "vegetarian",
            "confidence": 1.0,
            "updatedAt": "2026-06-12T00:00:00+00:00",
        }
    ]
    assert repository.saved == ("local-user", "dietary", "Vegetarian", UUID(session_id), 1.0)
    assert saved["status"] == "ok"
    assert saved["key"] == "dietary"


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows

    def fetchone(self):
        return self.rows[0] if self.rows else None

    def fetchall(self):
        return self.rows


class FakeConnection:
    def __init__(self, rows=None):
        self.rows = rows or []
        self.executed = []

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, sql, params=()):
        self.executed.append((sql, params))
        return FakeCursor(self.rows)


def test_postgres_session_repository_owns_session_sql():
    connection = FakeConnection([{"id": "session-1", "user_id": "local-user"}])
    repository = PostgresSessionRepository(lambda: connection)

    row = repository.get_session(UUID("11111111-1111-1111-1111-111111111111"), "local-user")

    assert row["user_id"] == "local-user"
    assert "FROM agent_sessions" in connection.executed[0][0]
    assert "WHERE id = %s AND user_id = %s" in connection.executed[0][0]


def test_postgres_session_repository_deletes_expired_session_sql():
    connection = FakeConnection([{"id": "session-1"}, {"id": "session-2"}])
    repository = PostgresSessionRepository(lambda: connection)

    deleted_count = repository.delete_expired_sessions(48)

    assert deleted_count == 2
    assert "DELETE FROM agent_sessions" in connection.executed[0][0]
    assert "updated_at < now() - make_interval(hours => %s)" in connection.executed[0][0]
    assert "RETURNING id" in connection.executed[0][0]
    assert connection.executed[0][1] == (48,)


def test_user_preference_repository_owns_preference_sql():
    connection = FakeConnection([{"preference_key": "dietary", "preference_value": "vegetarian"}])
    repository = UserPreferenceRepository(lambda: connection)

    rows = repository.recall_preferences("local-user")

    assert rows[0]["preference_key"] == "dietary"
    assert "FROM user_preferences" in connection.executed[0][0]
    assert connection.executed[0][1] == ("local-user",)

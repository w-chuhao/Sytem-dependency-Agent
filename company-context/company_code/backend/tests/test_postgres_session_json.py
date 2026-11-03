"""Exercise session JSON adaptation with the real psycopg dumper, without a DB."""

from copy import deepcopy
from datetime import UTC, date, datetime
import json
from uuid import UUID

import pytest
from psycopg.types.json import Jsonb, JsonbDumper

from backend.app.repositories.postgres_session_repository import PostgresSessionRepository


SESSION_ID = UUID("11111111-1111-1111-1111-111111111111")
EVENT_ID = UUID("22222222-2222-2222-2222-222222222222")
SOURCE_ID = UUID("33333333-3333-3333-3333-333333333333")


def decode_jsonb(value):
    return json.loads(JsonbDumper(Jsonb).dump(value))


class EncodingConnection:
    """Serialize JSON parameters during execute, as the failing driver path does."""

    def __init__(self):
        self.calls = []

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, sql, params=()):
        encoded = tuple(decode_jsonb(item) if isinstance(item, Jsonb) else item for item in params)
        self.calls.append((sql, params, encoded))
        return self

    def fetchone(self):
        return {"id": EVENT_ID, "session_id": SESSION_ID}


def test_tool_event_encodes_nested_uuid_and_dates_without_changing_sql_identifiers():
    connection = EncodingConnection()
    repository = PostgresSessionRepository(lambda: connection)
    timestamp = datetime(2026, 10, 12, 9, 30, tzinfo=UTC)
    payload = {
        "tool": "recallLongTermMemory",
        "result": [{"id": SOURCE_ID, "createdAt": timestamp, "sourceDate": date(2026, 10, 11)}],
        "metadata": {"relatedIds": [SOURCE_ID], "count": 1, "score": 0.75, "ok": True, "missing": None},
    }
    original = deepcopy(payload)

    repository.append_event(EVENT_ID, SESSION_ID, "tool_call", "system", "recall", payload)

    sql, params, encoded = connection.calls[0]
    assert "INSERT INTO session_events" in sql
    assert params[:2] == encoded[:2] == (EVENT_ID, SESSION_ID)
    assert isinstance(encoded[0], UUID)
    assert encoded[-1]["result"] == [{
        "id": str(SOURCE_ID), "createdAt": "2026-10-12T09:30:00+00:00", "sourceDate": "2026-10-11",
    }]
    assert encoded[-1]["metadata"] == {
        "relatedIds": [str(SOURCE_ID)], "count": 1, "score": 0.75, "ok": True, "missing": None,
    }
    assert payload == original
    assert "UPDATE agent_sessions" in connection.calls[1][0]


@pytest.mark.parametrize("operation", ["create", "upsert"])
def test_session_state_uses_the_same_json_boundary(operation):
    connection = EncodingConnection()
    repository = PostgresSessionRepository(lambda: connection)
    state = {"lastToolResults": [{"id": SOURCE_ID}], "visitedSystemIds": ["AUTH-SVC"]}

    if operation == "create":
        repository.create_session(SESSION_ID, "local-user", state)
    else:
        repository.upsert_state(SESSION_ID, state)

    _, raw, encoded = next(call for call in connection.calls if "INSERT INTO session_state" in call[0])
    assert raw[0] == encoded[0] == SESSION_ID
    assert encoded[1] == {"lastToolResults": [{"id": str(SOURCE_ID)}], "visitedSystemIds": ["AUTH-SVC"]}
    assert state["lastToolResults"][0]["id"] == SOURCE_ID


def test_ordinary_json_values_and_unicode_keep_their_types():
    value = {"text": "系统", "items": [False, None, 3, 0.25, {"empty": ""}]}
    assert decode_jsonb(PostgresSessionRepository()._json(value)) == value


def test_unknown_objects_still_fail_instead_of_becoming_misleading_strings():
    with pytest.raises(TypeError, match="Object of type object is not JSON serializable"):
        decode_jsonb(PostgresSessionRepository()._json({"result": object()}))


def test_serializer_is_local_to_the_session_repository():
    assert decode_jsonb(PostgresSessionRepository()._json({"id": SOURCE_ID})) == {"id": str(SOURCE_ID)}
    with pytest.raises(TypeError, match="UUID"):
        decode_jsonb(Jsonb({"id": SOURCE_ID}))

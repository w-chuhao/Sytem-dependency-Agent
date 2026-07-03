from datetime import UTC, datetime
from uuid import UUID

from backend.app.repositories.long_term_memory_repository import LongTermMemoryRepository
from backend.app.services.memory.long_term_memory import LongTermMemoryService, LongTermMemoryWriteGuard


class FakeEmbeddingClient:
    def __init__(self):
        self.requests = []

    def embed_text(self, text, purpose="embedding"):
        self.requests.append((purpose, text))
        return [0.1, 0.2, 0.3]


class FakeLongTermMemoryRepository:
    def __init__(self):
        self.inserted = []

    def insert_memory(self, memory):
        self.inserted.append(memory)
        return {
            **memory,
            "memory_type": memory["memory_type"],
            "system_ids": memory["system_ids"],
            "evidence_references": memory["evidence_references"],
            "created_at": datetime(2026, 6, 29, tzinfo=UTC),
            "updated_at": datetime(2026, 6, 29, tzinfo=UTC),
        }

    def list_memories(self, scope_id, memory_type="", system_ids=None, limit=10):
        self.list_request = (scope_id, memory_type, system_ids, limit)
        return []

    def search_memories(self, scope_id, query_embedding, memory_type="", system_ids=None, limit=5):
        self.search_request = (scope_id, query_embedding, memory_type, system_ids, limit)
        return [
            {
                "id": UUID("11111111-1111-1111-1111-111111111111"),
                "memory_type": "failure_pattern",
                "title": "Checkout timeout pattern",
                "summary": "Checkout timeouts previously followed payment-api 504s.",
                "system_ids": ["checkout-api", "payment-api"],
                "confidence": 0.9,
                "evidence_references": [],
                "similarity": 0.88,
                "created_at": datetime(2026, 6, 29, tzinfo=UTC),
                "updated_at": datetime(2026, 6, 29, tzinfo=UTC),
            }
        ]


class FakeLongTermMemoryPipelineRepository:
    def __init__(self):
        self.search_request = None

    def search_chunks(self, scope_id, query_embedding, memory_type="", system_ids=None, limit=5):
        self.search_request = (scope_id, query_embedding, memory_type, system_ids, limit)
        return []


def test_long_term_memory_guard_accepts_failure_pattern_with_evidence():
    guard = LongTermMemoryWriteGuard()

    decision = guard.validate(
        {
            "memoryType": "failure_pattern",
            "title": "Checkout timeout after payment-api 504s",
            "summary": "Checkout timeout incidents can follow payment-api 504 spikes.",
            "confidence": 0.9,
            "systemIds": ["checkout-api", "payment-api"],
            "details": {"likelyCause": "payment-api degradation"},
        },
        {"toolTrace": [{"tool": "listAffectedSystems", "status": "ok"}]},
    )

    assert decision.allowed is True
    assert decision.proposal["memoryType"] == "failure_pattern"
    assert decision.proposal["systemIds"] == ["checkout-api", "payment-api"]
    assert "Checkout timeout" in decision.proposal["embeddingText"]


def test_long_term_memory_guard_rejects_secret_like_memory():
    guard = LongTermMemoryWriteGuard()

    decision = guard.validate(
        {
            "memoryType": "investigation_summary",
            "title": "Credential finding",
            "summary": "The password=abc123 was used during the incident.",
            "confidence": 0.95,
            "evidenceReferences": [{"type": "tool_trace"}],
        },
        {},
    )

    assert decision.allowed is False


def test_long_term_memory_guard_rejects_failure_pattern_without_systems():
    guard = LongTermMemoryWriteGuard()

    decision = guard.validate(
        {
            "memoryType": "failure_pattern",
            "title": "Timeout pattern",
            "summary": "Timeouts happened after upstream errors.",
            "confidence": 0.9,
            "evidenceReferences": [{"type": "tool_trace"}],
        },
        {},
    )

    assert decision.allowed is False


def test_long_term_memory_service_embeds_and_persists_memory():
    repository = FakeLongTermMemoryRepository()
    pipeline_repository = FakeLongTermMemoryPipelineRepository()
    embedding_client = FakeEmbeddingClient()
    service = LongTermMemoryService(repository, embedding_client, pipeline_repository)

    saved = service.save_memory(
        " local-user ",
        {
            "memoryType": "investigation_summary",
            "title": "AUTH-SVC impact check",
            "summary": "AUTH-SVC affected PAYMENTS-SVC.",
            "confidence": 0.85,
            "systemIds": ["AUTH-SVC", "PAYMENTS-SVC"],
            "details": {},
            "evidenceReferences": [{"type": "tool_trace", "tool": "listAffectedSystems"}],
            "embeddingText": "AUTH-SVC affected PAYMENTS-SVC.",
        },
        "22222222-2222-2222-2222-222222222222",
    )

    assert embedding_client.requests == [("long-term memory embedding", "AUTH-SVC affected PAYMENTS-SVC.")]
    assert repository.inserted[0]["user_id"] == "local-user"
    assert repository.inserted[0]["scope_id"] == "default-team"
    assert repository.inserted[0]["embedding"] == [0.1, 0.2, 0.3]
    assert saved["userId"] == "local-user"
    assert saved["scopeId"] == "default-team"
    assert saved["memoryType"] == "investigation_summary"
    assert saved["systemIds"] == ["AUTH-SVC", "PAYMENTS-SVC"]


def test_long_term_memory_service_searches_with_query_embedding():
    repository = FakeLongTermMemoryRepository()
    pipeline_repository = FakeLongTermMemoryPipelineRepository()
    embedding_client = FakeEmbeddingClient()
    service = LongTermMemoryService(repository, embedding_client, pipeline_repository)

    results = service.recall_memories(
        "local-user",
        "checkout timeout",
        memory_type="failure_pattern",
        system_ids=["checkout-api"],
        limit=3,
    )

    assert embedding_client.requests == [("long-term memory recall", "checkout timeout")]
    assert pipeline_repository.search_request == (
        "default-team",
        [0.1, 0.2, 0.3],
        "failure_pattern",
        ["checkout-api"],
        3,
    )
    assert repository.search_request == ("default-team", [0.1, 0.2, 0.3], "failure_pattern", ["checkout-api"], 3)
    assert results[0]["type"] == "long_term_memory"
    assert results[0]["similarity"] == 0.88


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


def test_long_term_memory_repository_owns_insert_sql():
    connection = FakeConnection(
        [
            {
                "id": UUID("11111111-1111-1111-1111-111111111111"),
                "memory_type": "investigation_summary",
            }
        ]
    )
    repository = LongTermMemoryRepository(lambda: connection)

    repository.insert_memory(
        {
            "id": UUID("11111111-1111-1111-1111-111111111111"),
            "user_id": "local-user",
            "scope_id": "default-team",
            "memory_type": "investigation_summary",
            "title": "Title",
            "summary": "Summary",
            "details": {},
            "system_ids": ["AUTH-SVC"],
            "source_session_id": None,
            "source_event_ids": [],
            "evidence_references": [],
            "confidence": 0.8,
            "embedding_text": "Summary",
            "embedding_provider": "gemini",
            "embedding_model": "text-embedding-004",
            "embedding": [0.1, 0.2],
            "status": "active",
            "expires_at": None,
        }
    )

    assert "INSERT INTO long_term_memories" in connection.executed[0][0]
    assert connection.executed[0][1]["embedding"] == "[0.1,0.2]"

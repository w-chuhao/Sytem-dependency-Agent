"""Tests for long term memory behavior."""

import logging
from datetime import UTC, datetime
from uuid import UUID

import pytest

from backend.app.repositories.ingestion_pipeline_repository import IngestionPipelineRepository
from backend.app.repositories.long_term_memory_repository import LongTermMemoryRepository
from backend.app.services.ai_agent.tools.memory_schemas import ProposeLongTermMemoryArgs, RecallLongTermMemoryArgs
from backend.app.services.memory.long_term import LongTermMemoryService, LongTermMemoryWriteGuard
from backend.app.services.memory.ingestion.pipeline import IngestionPipelineService
from backend.app.services.memory.long_term.metadata import map_memory_row, normalize_optional_metadata
from backend.app.services.memory.long_term.retrieval.diagnostics import RecallDiagnostics


def test_map_memory_row_preserves_structured_historical_evidence():
    """Expose retrieved incident facts to the answer verifier alongside provenance."""
    mapped = map_memory_row(
        {
            "id": UUID("11111111-1111-1111-1111-111111111111"),
            "memory_type": "incident",
            "title": "Checkout outage",
            "summary": "Checkout timed out during a prior incident.",
            "details": {
                "likelyCause": "payment-api returned 504 responses",
                "resolution": "increased the payment connection pool",
            },
            "status": "active",
            "system_ids": ["checkout-api", "payment-api"],
            "evidence_references": [{"source": "incident-2026-06-29"}],
        }
    )

    assert mapped["details"]["likelyCause"] == "payment-api returned 504 responses"
    assert mapped["details"]["resolution"] == "increased the payment connection pool"
    assert mapped["evidenceReferences"] == [{"source": "incident-2026-06-29"}]


def reviewed_rows(rows):
    """Ordinary recall fixtures represent human-approved learning; legacy cases use raw rows."""
    return [{**row, "details": {**row.get("details", {}), "admission": {"review": {
        "version": "reviewed-learning-v1", "approved": True}}}} for row in rows]


class FakeEmbeddingClient:
    """Test double for fake embedding client scenarios."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.requests = []

    def embed_text(self, text, purpose="embedding"):
        """Perform embed text."""
        self.requests.append((purpose, text))
        return [0.1, 0.2, 0.3]


class FakeLongTermMemoryRepository:
    """Test double for fake long term memory repository scenarios."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.inserted = []
        self.rows = {}
        self.list_rows = []
        self.search_rows = [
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
        self.status_updates = []

    def insert_memory(self, memory):
        """Perform insert memory."""
        self.inserted.append(memory)
        return {
            **memory,
            "memory_type": memory["memory_type"],
            "system_ids": memory["system_ids"],
            "evidence_references": memory["evidence_references"],
            "created_at": datetime(2026, 6, 29, tzinfo=UTC),
            "updated_at": datetime(2026, 6, 29, tzinfo=UTC),
        }

    def list_memories(self, scope_id, memory_type="", system_ids=None, limit=10, **metadata_filters):
        """Return memories."""
        self.list_request = (scope_id, memory_type, system_ids, limit)
        self.list_metadata_filters = metadata_filters
        return reviewed_rows(self.list_rows[:limit])

    def list_memories_by_status(self, scope_id, status, memory_type="", limit=30):
        """Return memories by status."""
        self.list_status_request = (scope_id, status, memory_type, limit)
        return [
            row
            for row in self.rows.values()
            if row.get("scope_id") == scope_id
            and row.get("status") == status
            and (not memory_type or row.get("memory_type") == memory_type)
        ][:limit]

    def list_review_candidates(self, scope_id, memory_type="", limit=30):
        self.list_status_request = (scope_id, "pending_review", memory_type, limit)
        return [row for row in self.rows.values() if row["scope_id"] == scope_id and row["status"] in {"active", "pending_review"}][:limit]

    def get_memory(self, memory_id, scope_id):
        """Return memory."""
        row = self.rows.get(str(memory_id))
        if row and row.get("scope_id") == scope_id and row.get("status") != "deleted":
            return row
        return None

    def update_review_status(self, memory_id, scope_id, status):
        """Update review status."""
        self.status_updates.append((str(memory_id), scope_id, status))
        row = self.rows.get(str(memory_id))
        if not row or row.get("scope_id") != scope_id or row.get("status") != "pending_review":
            return None
        row = {**row, "status": status, "updated_at": datetime(2026, 6, 30, tzinfo=UTC)}
        self.rows[str(memory_id)] = row
        return row

    def search_memories(self, scope_id, query_embedding, memory_type="", system_ids=None, limit=5, **metadata_filters):
        """Perform search memories."""
        self.search_request = (scope_id, query_embedding, memory_type, system_ids, limit)
        self.search_metadata_filters = metadata_filters
        return reviewed_rows(self.search_rows[:limit])


class FakeIngestionPipelineRepository:
    """Test double for fake ingestion pipeline repository scenarios."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.search_request = None
        self.rows = []

    def search_chunks(self, scope_id, query_embedding, memory_type="", system_ids=None, limit=5, **metadata_filters):
        """Perform search chunks."""
        self.search_request = (scope_id, query_embedding, memory_type, system_ids, limit)
        self.search_metadata_filters = metadata_filters
        return reviewed_rows(self.rows)


class FakeRecallVerifier:
    """Test double for online recall verifier scenarios."""

    def __init__(self, result):
        """Initialize fake verifier result."""
        self.result = result
        self.calls = []

    def verify(self, input_data):
        """Capture verifier input and return configured result."""
        self.calls.append(input_data)
        return self.result


class FakeRecallSettings:
    """Settings override for online recall evaluation tests."""

    long_term_memory_recall_min_similarity = 0.75
    long_term_memory_recall_min_overlap_terms = 2
    long_term_memory_recall_verifier_enabled = True
    long_term_memory_recall_verifier_fail_closed = False


def enable_online_recall_verifier(service):
    """Opt a test into the legacy live recall verification path."""
    service.recall_evaluation_gate.settings = FakeRecallSettings()


def test_long_term_memory_guard_accepts_failure_pattern_with_evidence():
    """Verify long term memory guard accepts failure pattern with evidence."""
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
    """Verify long term memory guard rejects secret like memory."""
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


def test_long_term_memory_guard_rejects_memory_without_subject_system():
    """Verify long term memory guard rejects memory without subject system."""
    guard = LongTermMemoryWriteGuard()

    decision = guard.validate(
        {
            "memoryType": "resolution_note",
            "title": "Checkout recovery",
            "summary": "Checkout recovered after payment-api stabilized.",
            "confidence": 0.9,
            "evidenceReferences": [{"type": "tool_trace"}],
        },
        {},
    )

    assert decision.allowed is False
    assert "system id" in decision.reason.lower()


def test_long_term_memory_tool_schema_requires_confidence():
    """Verify long term memory tool schema requires confidence."""
    with pytest.raises(ValueError):
        ProposeLongTermMemoryArgs(
            memoryType="failure_pattern",
            title="auth-app outage impact",
            summary="auth-app outages block customer-app login.",
            systemIds=["auth-app", "customer-app"],
        )


def test_long_term_memory_tool_schema_requires_system_ids():
    """Verify long term memory tool schema requires system ids."""
    with pytest.raises(ValueError):
        ProposeLongTermMemoryArgs(
            memoryType="resolution_note",
            title="Checkout recovery",
            summary="Checkout recovered after payment-api stabilized.",
            confidence=0.9,
            evidenceReferences=[{"type": "tool_trace"}],
        )


@pytest.mark.parametrize("confidence", [-0.1, 1.1])
def test_long_term_memory_tool_schema_rejects_invalid_confidence_range(confidence):
    """Verify long term memory tool schema rejects invalid confidence range."""
    with pytest.raises(ValueError):
        ProposeLongTermMemoryArgs(
            memoryType="failure_pattern",
            title="auth-app outage impact",
            summary="auth-app outages block customer-app login.",
            confidence=confidence,
            systemIds=["auth-app", "customer-app"],
        )


def test_long_term_memory_schema_allows_low_confidence_for_backend_rejection():
    """Verify long term memory schema allows low confidence for backend rejection."""
    args = ProposeLongTermMemoryArgs(
        memoryType="failure_pattern",
        title="auth-app outage impact",
        summary="auth-app outages block customer-app login.",
        confidence=0.5,
        systemIds=["auth-app", "customer-app"],
    )
    guard = LongTermMemoryWriteGuard()

    decision = guard.validate(args.model_dump(), {"toolTrace": [{"tool": "getSystemById", "status": "ok"}]})

    assert args.confidence == 0.5
    assert decision.allowed is False
    assert "confidence is too low" in decision.reason.lower()


def test_long_term_memory_schema_accepts_optional_retrieval_metadata():
    """Verify optional retrieval fields do not change the required proposal contract."""
    args = ProposeLongTermMemoryArgs(
        memoryType="failure_pattern",
        title="Checkout timeout",
        summary="Checkout timed out after a payment deployment.",
        confidence=0.9,
        systemIds=["checkout-api"],
        symptomLabels=["Timeout"],
        causeLabels=["Stale pool"],
        resolutionLabels=["Restart payment API"],
        incidentClass="deployment-related",
        dependencyPathSystemIds=["checkout-api", "payment-api"],
        sourceTimestamp="2026-07-10T09:30:00Z",
    )
    recall = RecallLongTermMemoryArgs(query="checkout timeout")

    assert args.dependencyPathSystemIds == ["checkout-api", "payment-api"]
    assert recall.symptomLabels == []


def test_optional_metadata_normalization_dedupes_without_reordering_path():
    """Verify labels and dependency IDs are normalized predictably."""
    normalized = normalize_optional_metadata(
        {
            "symptomLabels": [" Timeout ", "timeout", "HTTP 504"],
            "dependencyPathSystemIds": ["checkout-api", " payment-api ", "CHECKOUT-API"],
            "sourceTimestamp": "2026-07-10T09:30:00Z",
        }
    )

    assert normalized["symptomLabels"] == ["timeout", "http 504"]
    assert normalized["dependencyPathSystemIds"] == ["checkout-api", "payment-api"]
    assert normalized["sourceTimestamp"].isoformat() == "2026-07-10T09:30:00+00:00"


def test_long_term_memory_guard_preserves_optional_retrieval_metadata():
    """Verify accepted proposals carry normalized optional metadata into ingestion."""
    guard = LongTermMemoryWriteGuard()

    decision = guard.validate(
        {
            "memoryType": "failure_pattern",
            "title": "Checkout timeout",
            "summary": "Checkout timed out after payment-api deployment.",
            "confidence": 0.9,
            "systemIds": ["checkout-api"],
            "symptomLabels": [" Timeout ", "timeout"],
            "causeLabels": ["stale connection pool"],
            "dependencyPathSystemIds": ["checkout-api", "payment-api"],
            "sourceTimestamp": "2026-07-10T09:30:00Z",
            "evidenceReferences": [{"type": "tool_trace"}],
        },
        {},
    )

    assert decision.allowed is True
    assert decision.proposal["symptomLabels"] == ["timeout"]
    assert decision.proposal["dependencyPathSystemIds"] == ["checkout-api", "payment-api"]
    assert decision.proposal["sourceTimestamp"].isoformat() == "2026-07-10T09:30:00+00:00"


def test_long_term_memory_service_embeds_and_persists_memory():
    """Verify long term memory service embeds and persists memory."""
    repository = FakeLongTermMemoryRepository()
    pipeline_repository = FakeIngestionPipelineRepository()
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
            "symptomLabels": ["Login timeout"],
            "incidentClass": "dependency-outage",
            "dependencyPathSystemIds": ["AUTH-SVC", "PAYMENTS-SVC"],
            "sourceTimestamp": "2026-07-10T09:30:00Z",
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
    assert repository.inserted[0]["symptom_labels"] == ["login timeout"]
    assert repository.inserted[0]["incident_class"] == "dependency-outage"
    assert repository.inserted[0]["dependency_path_system_ids"] == ["AUTH-SVC", "PAYMENTS-SVC"]
    assert saved["userId"] == "local-user"
    assert saved["scopeId"] == "default-team"
    assert saved["memoryType"] == "investigation_summary"
    assert saved["systemIds"] == ["AUTH-SVC", "PAYMENTS-SVC"]
    assert saved["symptomLabels"] == ["login timeout"]
    assert saved["sourceTimestamp"] == "2026-07-10T09:30:00+00:00"


def test_structured_recall_falls_back_to_legacy_memories():
    """Verify missing optional metadata does not make older memories unreachable."""
    class LegacyFallbackRepository(FakeLongTermMemoryRepository):
        def __init__(self):
            super().__init__()
            self.filter_calls = []

        def search_memories(
            self, scope_id, query_embedding, memory_type="", system_ids=None, limit=5, **metadata_filters
        ):
            self.filter_calls.append(metadata_filters)
            return [] if metadata_filters else reviewed_rows(self.search_rows[:limit])

        def list_memories(self, scope_id, memory_type="", system_ids=None, limit=10, **metadata_filters):
            return []

    repository = LegacyFallbackRepository()
    service = LongTermMemoryService(repository, FakeEmbeddingClient(), FakeIngestionPipelineRepository())

    results = service.recall_memories(
        "local-user",
        "checkout timeout",
        system_ids=["checkout-api"],
        symptom_labels=["timeout"],
    )

    assert repository.filter_calls == [{"symptom_labels": ["timeout"]}, {}]
    assert [row["memoryId"] for row in results] == ["11111111-1111-1111-1111-111111111111"]


def test_recall_verifier_receives_structured_memory_metadata():
    """Verify the online evaluator can judge explicit incident metadata."""
    repository = FakeLongTermMemoryRepository()
    repository.search_rows[0].update(
        {
            "symptom_labels": ["timeout"],
            "cause_labels": ["payment-api 504"],
            "resolution_labels": ["restart payment-api"],
            "incident_class": "dependency-outage",
            "dependency_path_system_ids": ["checkout-api", "payment-api"],
            "source_timestamp": datetime(2026, 7, 10, tzinfo=UTC),
        }
    )
    verifier = FakeRecallVerifier(
        {
            "status": "passed",
            "model": "fake-verifier",
            "issues": [],
            "judgments": [
                {
                    "memoryId": "11111111-1111-1111-1111-111111111111",
                    "relevance": "expected",
                    "reason": "Structured incident metadata matches.",
                }
            ],
        }
    )
    service = LongTermMemoryService(
        repository, FakeEmbeddingClient(), FakeIngestionPipelineRepository(), recall_verifier=verifier
    )
    enable_online_recall_verifier(service)

    results = service.recall_memories(
        "local-user",
        "checkout timeout",
        symptom_labels=["timeout"],
        incident_class="dependency-outage",
    )

    assert results[0]["incidentClass"] == "dependency-outage"
    assert verifier.calls[0]["symptomLabels"] == ["timeout"]
    assert verifier.calls[0]["memories"][0]["dependencyPathSystemIds"] == [
        "checkout-api",
        "payment-api",
    ]


def test_recall_diagnostics_are_sanitized_and_flag_controlled(caplog):
    """Verify diagnostics emit safe process metadata only when enabled."""
    test_logger = logging.getLogger("test.memory.recall")
    caplog.set_level("INFO", logger="test.memory.recall")
    diagnostics = RecallDiagnostics(True, logger=test_logger)
    diagnostics.emit("started", candidate_count=3, memory_ids=["memory-1"])

    messages = [record.getMessage() for record in caplog.records]
    assert any('"candidate_count": 3' in message for message in messages)
    assert all("checkout timeout secret" not in message for message in messages)

    caplog.clear()
    RecallDiagnostics(False, logger=test_logger).emit("started", candidate_count=3)
    assert caplog.records == []


def test_long_term_memory_service_searches_with_query_embedding():
    """Verify long term memory service searches with query embedding."""
    repository = FakeLongTermMemoryRepository()
    pipeline_repository = FakeIngestionPipelineRepository()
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
        2,
    )
    assert repository.search_request == ("default-team", [0.1, 0.2, 0.3], "failure_pattern", ["checkout-api"], 2)
    assert results[0]["type"] == "long_term_memory"
    assert results[0]["similarity"] == 0.88
    assert results[0]["matchReason"] == "semantic_memory_match"


def test_long_term_memory_service_recalls_exact_system_match_when_vector_search_misses():
    """Verify long term memory service recalls exact system match when vector search misses."""
    repository = FakeLongTermMemoryRepository()
    repository.search_rows = []
    repository.list_rows = [
        {
            "id": UUID("804760dd-7935-4b69-b86b-a90f4869d685"),
            "memory_type": "investigation_summary",
            "title": "Payment app latency correlation with payment gateway",
            "summary": "Observed payment app slowdowns coinciding with intermittent payment gateway latency.",
            "system_ids": ["payment-app", "payment-gateway"],
            "confidence": 0.76,
            "evidence_references": [],
            "created_at": datetime(2026, 6, 29, tzinfo=UTC),
            "updated_at": datetime(2026, 6, 29, tzinfo=UTC),
        }
    ]
    pipeline_repository = FakeIngestionPipelineRepository()
    service = LongTermMemoryService(repository, FakeEmbeddingClient(), pipeline_repository)

    results = service.recall_memories(
        "telegram:5057677168",
        "payment app is down",
        system_ids=["payment-app"],
    )

    assert [result["memoryId"] for result in results] == ["804760dd-7935-4b69-b86b-a90f4869d685"]
    assert results[0]["matchReason"] == "system_id_match"
    assert results[0]["similarity"] is None
    assert repository.list_request == ("default-team", "", ["payment-app"], 2)


def test_long_term_memory_service_dedupes_semantic_and_system_id_matches():
    """Verify long term memory service dedupes semantic and system id matches."""
    duplicate_row = {
        "id": UUID("11111111-1111-1111-1111-111111111111"),
        "memory_type": "failure_pattern",
        "title": "Checkout timeout pattern",
        "summary": "Checkout timeouts previously followed payment-api 504s.",
        "system_ids": ["checkout-api", "payment-api"],
        "confidence": 0.9,
        "evidence_references": [],
        "created_at": datetime(2026, 6, 29, tzinfo=UTC),
        "updated_at": datetime(2026, 6, 29, tzinfo=UTC),
    }
    repository = FakeLongTermMemoryRepository()
    repository.list_rows = [duplicate_row]
    service = LongTermMemoryService(repository, FakeEmbeddingClient(), FakeIngestionPipelineRepository())

    results = service.recall_memories(
        "local-user",
        "checkout timeout",
        memory_type="failure_pattern",
        system_ids=["checkout-api"],
    )

    assert [result["memoryId"] for result in results] == ["11111111-1111-1111-1111-111111111111"]
    assert results[0]["matchReason"] == "semantic_memory_match"


def test_long_term_memory_service_filters_low_quality_unrelated_recall():
    """Verify long term memory service filters low-quality unrelated recall."""
    class EmptyFallbackRepository(FakeLongTermMemoryRepository):
        """Test support class for empty fallback repository cases."""
        def search_memories(self, scope_id, query_embedding, memory_type="", system_ids=None, limit=5):
            """Perform search memories."""
            self.search_request = (scope_id, query_embedding, memory_type, system_ids, limit)
            return []

    repository = EmptyFallbackRepository()
    pipeline_repository = FakeIngestionPipelineRepository()
    pipeline_repository.rows = [
        {
            "id": UUID("11111111-1111-1111-1111-111111111111"),
            "memory_type": "failure_pattern",
            "title": "Failure Pattern: Validation Inconsistency in Dependency Imports",
            "summary": "CSV import preview and apply validation can diverge.",
            "system_ids": ["auth-app"],
            "confidence": 0.9,
            "evidence_references": [],
            "similarity": 0.6723,
            "created_at": datetime(2026, 6, 29, tzinfo=UTC),
            "updated_at": datetime(2026, 6, 29, tzinfo=UTC),
        },
        {
            "id": UUID("22222222-2222-2222-2222-222222222222"),
            "memory_type": "failure_pattern",
            "title": "auth-app outage blocks customer-app login",
            "summary": "When auth-app is unavailable, customer-app login and session checks fail.",
            "system_ids": ["auth-app", "customer-app"],
            "confidence": 0.92,
            "evidence_references": [],
            "similarity": 0.91,
            "created_at": datetime(2026, 6, 29, tzinfo=UTC),
            "updated_at": datetime(2026, 6, 29, tzinfo=UTC),
        },
    ]
    service = LongTermMemoryService(repository, FakeEmbeddingClient(), pipeline_repository)

    results = service.recall_memories(
        "local-user",
        "auth-app was down and customer-app login session checks failed",
        system_ids=["auth-app"],
    )

    assert [result["memoryId"] for result in results] == ["22222222-2222-2222-2222-222222222222"]


def test_long_term_memory_service_verifies_recalled_memories_before_returning_them():
    """Verify online recall verification blocks irrelevant memories from agent context."""
    repository = FakeLongTermMemoryRepository()
    repository.search_rows = [
        {
            "id": UUID("11111111-1111-1111-1111-111111111111"),
            "memory_type": "failure_pattern",
            "title": "Payment app DB pool exhaustion",
            "summary": "Payment app outages previously followed database connection pool exhaustion.",
            "system_ids": ["payment-app"],
            "confidence": 0.91,
            "evidence_references": [],
            "similarity": 0.93,
            "created_at": datetime(2026, 6, 29, tzinfo=UTC),
            "updated_at": datetime(2026, 6, 29, tzinfo=UTC),
        },
        {
            "id": UUID("22222222-2222-2222-2222-222222222222"),
            "memory_type": "failure_pattern",
            "title": "Payment app dashboard cosmetic issue",
            "summary": "Payment app dashboard styling changed during a release.",
            "system_ids": ["payment-app"],
            "confidence": 0.9,
            "evidence_references": [],
            "similarity": 0.91,
            "created_at": datetime(2026, 6, 29, tzinfo=UTC),
            "updated_at": datetime(2026, 6, 29, tzinfo=UTC),
        },
    ]
    verifier = FakeRecallVerifier(
        {
            "status": "passed",
            "model": "fake-verifier",
            "issues": [],
            "judgments": [
                {
                    "memoryId": "11111111-1111-1111-1111-111111111111",
                    "title": "Payment app DB pool exhaustion",
                    "relevance": "expected",
                    "reason": "Same system and outage symptom.",
                    "criteria": {"system_match": True, "symptom_match": True, "noise_risk": "low"},
                },
                {
                    "memoryId": "22222222-2222-2222-2222-222222222222",
                    "title": "Payment app dashboard cosmetic issue",
                    "relevance": "irrelevant",
                    "reason": "Styling change is unrelated to outage troubleshooting.",
                },
            ],
        }
    )
    service = LongTermMemoryService(
        repository,
        FakeEmbeddingClient(),
        FakeIngestionPipelineRepository(),
        recall_verifier=verifier,
    )
    enable_online_recall_verifier(service)

    results = service.recall_memories("local-user", "payment app is down", system_ids=["payment-app"])

    assert [result["memoryId"] for result in results] == ["11111111-1111-1111-1111-111111111111"]
    assert results[0]["retrievalEvaluation"]["status"] == "passed"
    assert results[0]["retrievalEvaluation"]["relevance"] == "expected"
    assert results[0]["retrievalEvaluation"]["criteria"]["system_match"] is True
    assert verifier.calls[0]["query"] == "payment app is down"


def test_long_term_memory_service_allows_acceptable_recall():
    """Verify acceptable memories are returned as cautious supporting context."""
    repository = FakeLongTermMemoryRepository()
    verifier = FakeRecallVerifier(
        {
            "status": "passed",
            "model": "fake-verifier",
            "issues": [],
            "judgments": [
                {
                    "memoryId": "11111111-1111-1111-1111-111111111111",
                    "title": "Checkout timeout pattern",
                    "relevance": "acceptable",
                    "reason": "Same incident class and adjacent dependency.",
                }
            ],
        }
    )
    service = LongTermMemoryService(
        repository,
        FakeEmbeddingClient(),
        FakeIngestionPipelineRepository(),
        recall_verifier=verifier,
    )
    enable_online_recall_verifier(service)

    results = service.recall_memories("local-user", "checkout timeout", system_ids=["checkout-api"])

    assert [result["memoryId"] for result in results] == ["11111111-1111-1111-1111-111111111111"]
    assert results[0]["retrievalEvaluation"]["relevance"] == "acceptable"


def test_long_term_memory_service_keeps_unknown_and_omitted_recall_judgments_as_advisory():
    """Verify uncertain verifier judgments cannot erase plausible recall context."""
    repository = FakeLongTermMemoryRepository()
    repository.search_rows = [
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
        },
        {
            "id": UUID("22222222-2222-2222-2222-222222222222"),
            "memory_type": "failure_pattern",
            "title": "Checkout timeout payment dependency",
            "summary": "Checkout timeout incidents involved a downstream payment dependency.",
            "system_ids": ["checkout-api", "payment-api"],
            "confidence": 0.9,
            "evidence_references": [],
            "similarity": 0.87,
            "created_at": datetime(2026, 6, 29, tzinfo=UTC),
            "updated_at": datetime(2026, 6, 29, tzinfo=UTC),
        },
    ]
    verifier = FakeRecallVerifier(
        {
            "status": "passed",
            "model": "fake-verifier",
            "issues": [],
            "judgments": [
                {
                    "memoryId": "11111111-1111-1111-1111-111111111111",
                    "title": "Checkout timeout pattern",
                    "relevance": "unknown",
                    "reason": "Insufficient context.",
                }
            ],
        }
    )
    service = LongTermMemoryService(
        repository,
        FakeEmbeddingClient(),
        FakeIngestionPipelineRepository(),
        recall_verifier=verifier,
    )
    enable_online_recall_verifier(service)

    results = service.recall_memories("local-user", "checkout timeout", system_ids=["checkout-api"])

    assert [result["memoryId"] for result in results] == [
        "11111111-1111-1111-1111-111111111111",
        "22222222-2222-2222-2222-222222222222",
    ]
    assert all(result["retrievalEvaluation"]["relevance"] == "unverified" for result in results)


def test_long_term_memory_service_marks_recall_unverified_when_verifier_is_unavailable():
    """Verify unavailable online verifier does not silently hide retrieved memories."""
    repository = FakeLongTermMemoryRepository()
    verifier = FakeRecallVerifier(
        {
            "status": "skipped",
            "model": "fake-verifier",
            "issues": ["AI_MODEL_API_KEY is not configured."],
            "judgments": [],
        }
    )
    service = LongTermMemoryService(
        repository,
        FakeEmbeddingClient(),
        FakeIngestionPipelineRepository(),
        recall_verifier=verifier,
    )
    enable_online_recall_verifier(service)

    results = service.recall_memories("local-user", "checkout timeout", system_ids=["checkout-api"])

    assert [result["memoryId"] for result in results] == ["11111111-1111-1111-1111-111111111111"]
    assert results[0]["retrievalEvaluation"]["status"] == "skipped"
    assert results[0]["retrievalEvaluation"]["relevance"] == "unverified"


def test_long_term_memory_service_blocks_unverified_recall_when_fail_closed():
    """Verify strict mode blocks memories when verifier is unavailable."""
    repository = FakeLongTermMemoryRepository()
    verifier = FakeRecallVerifier(
        {
            "status": "skipped",
            "model": "fake-verifier",
            "issues": ["AI_MODEL_API_KEY is not configured."],
            "judgments": [],
        }
    )
    service = LongTermMemoryService(
        repository,
        FakeEmbeddingClient(),
        FakeIngestionPipelineRepository(),
        recall_verifier=verifier,
    )
    settings = FakeRecallSettings()
    settings.long_term_memory_recall_verifier_fail_closed = True
    service.recall_evaluation_gate.settings = settings

    results = service.recall_memories("local-user", "checkout timeout", system_ids=["checkout-api"])

    assert results == []


def test_long_term_memory_service_skips_verifier_when_no_plausible_candidates():
    """Verify cost control avoids verifier calls when cheap filters find no candidate."""
    repository = FakeLongTermMemoryRepository()
    repository.search_rows = [
        {
            "id": UUID("11111111-1111-1111-1111-111111111111"),
            "memory_type": "failure_pattern",
            "title": "Billing invoice formatting note",
            "summary": "Billing invoice labels changed during a reporting release.",
            "system_ids": ["billing-app"],
            "confidence": 0.9,
            "evidence_references": [],
            "similarity": 0.91,
            "created_at": datetime(2026, 6, 29, tzinfo=UTC),
            "updated_at": datetime(2026, 6, 29, tzinfo=UTC),
        }
    ]
    verifier = FakeRecallVerifier({"status": "passed", "model": "fake-verifier", "issues": [], "judgments": []})
    service = LongTermMemoryService(
        repository,
        FakeEmbeddingClient(),
        FakeIngestionPipelineRepository(),
        recall_verifier=verifier,
    )

    results = service.recall_memories("local-user", "payment checkout outage", system_ids=["payment-app"])

    assert results == []
    assert verifier.calls == []


def pending_review_memory(**overrides):
    """Perform pending review memory."""
    row = {
        "id": UUID("11111111-1111-1111-1111-111111111111"),
        "user_id": "local-user",
        "scope_id": "default-team",
        "memory_type": "failure_pattern",
        "title": "Checkout timeout after payment-api 504s",
        "summary": "Checkout timeout incidents can follow payment-api 504 spikes.",
        "details": {"likelyCause": "payment-api degradation"},
        "system_ids": ["checkout-api", "payment-api"],
        "confidence": 0.9,
        "evidence_references": [{"type": "tool_trace", "tool": "listAffectedSystems"}],
        "embedding_text": "Checkout timeout payment-api 504 failure pattern.",
        "status": "pending_review",
        "created_at": datetime(2026, 6, 29, tzinfo=UTC),
        "updated_at": datetime(2026, 6, 29, tzinfo=UTC),
    }
    return {**row, **overrides}


def test_long_term_memory_service_lists_pending_review_queue():
    """Verify long term memory service lists pending review queue."""
    repository = FakeLongTermMemoryRepository()
    repository.rows = {
        "11111111-1111-1111-1111-111111111111": pending_review_memory(),
        "22222222-2222-2222-2222-222222222222": pending_review_memory(
            id=UUID("22222222-2222-2222-2222-222222222222"),
            status="active",
        ),
    }
    service = LongTermMemoryService(repository, FakeEmbeddingClient(), FakeIngestionPipelineRepository())

    memories = service.list_pending_review_memories("local-user", memory_type="failure_pattern", limit=10)

    assert [memory["memoryId"] for memory in memories] == ["11111111-1111-1111-1111-111111111111", "22222222-2222-2222-2222-222222222222"]
    assert repository.list_status_request == ("default-team", "pending_review", "failure_pattern", 10)


def test_long_term_memory_service_blocks_legacy_review_without_curated_support():
    """Verify long term memory service approves valid pending review memory."""
    repository = FakeLongTermMemoryRepository()
    repository.rows = {"11111111-1111-1111-1111-111111111111": pending_review_memory()}
    service = LongTermMemoryService(repository, FakeEmbeddingClient(), FakeIngestionPipelineRepository())

    with pytest.raises(ValueError, match="Legacy memories need re-curation"):
        service.approve_pending_memory("local-user", "11111111-1111-1111-1111-111111111111")
    assert repository.status_updates == []


def test_long_term_memory_service_rejects_pending_review_memory():
    """Verify long term memory service rejects pending review memory."""
    repository = FakeLongTermMemoryRepository()
    repository.rows = {"11111111-1111-1111-1111-111111111111": pending_review_memory()}
    service = LongTermMemoryService(repository, FakeEmbeddingClient(), FakeIngestionPipelineRepository())

    memory = service.reject_pending_memory("local-user", "11111111-1111-1111-1111-111111111111")

    assert memory["status"] == "rejected"
    assert repository.status_updates == [
        ("11111111-1111-1111-1111-111111111111", "default-team", "rejected")
    ]


def test_long_term_memory_service_blocks_approval_when_final_guard_fails():
    """Verify long term memory service blocks approval when final guard fails."""
    repository = FakeLongTermMemoryRepository()
    repository.rows = {
        "11111111-1111-1111-1111-111111111111": pending_review_memory(
            evidence_references=[],
        )
    }
    service = LongTermMemoryService(repository, FakeEmbeddingClient(), FakeIngestionPipelineRepository())

    with pytest.raises(ValueError, match="cannot be approved"):
        service.approve_pending_memory("local-user", "11111111-1111-1111-1111-111111111111")

    assert repository.status_updates == []


class FakeCursor:
    """Test double for fake cursor scenarios."""
    def __init__(self, rows):
        """Internal helper for initialize the instance."""
        self.rows = rows

    def fetchone(self):
        """Perform fetchone."""
        return self.rows[0] if self.rows else None

    def fetchall(self):
        """Perform fetchall."""
        return self.rows


class FakeConnection:
    """Test double for fake connection scenarios."""
    def __init__(self, rows=None):
        """Internal helper for initialize the instance."""
        self.rows = rows or []
        self.executed = []

    def __enter__(self):
        """Internal helper for enter."""
        return self

    def __exit__(self, *_args):
        """Internal helper for exit."""
        return False

    def execute(self, sql, params=()):
        """Perform execute."""
        self.executed.append((sql, params))
        return FakeCursor(self.rows)


def test_long_term_memory_repository_owns_insert_sql():
    """Verify long term memory repository owns insert sql."""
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
            "embedding_provider": "ai",
            "embedding_model": "text-embedding-004",
            "embedding": [0.1, 0.2],
            "status": "active",
            "expires_at": None,
        }
    )

    assert "INSERT INTO long_term_memories" in connection.executed[0][0]
    assert connection.executed[0][1]["embedding"] == "[0.1,0.2]"


def test_long_term_memory_repository_parameterizes_structured_filters():
    """Verify optional metadata filters remain backend-owned SQL parameters."""
    connection = FakeConnection([])
    repository = LongTermMemoryRepository(lambda: connection)

    repository.search_memories(
        "default-team",
        [0.1, 0.2],
        system_ids=["checkout-api"],
        symptom_labels=["timeout"],
        cause_labels=["stale pool"],
        incident_class="deployment-related",
        dependency_path_system_ids=["checkout-api", "payment-api"],
    )

    sql, params = connection.executed[-1]
    assert "symptom_labels && %(symptom_labels)s" in sql
    assert "cause_labels && %(cause_labels)s" in sql
    assert "incident_class = %(incident_class)s" in sql
    assert params["dependency_path_system_ids"] == ["checkout-api", "payment-api"]


def test_chunk_repository_parameterizes_structured_memory_filters():
    """Verify chunk retrieval applies the same typed memory constraints."""
    connection = FakeConnection([])
    repository = IngestionPipelineRepository(lambda: connection)

    repository.search_chunks(
        "default-team",
        [0.1, 0.2],
        resolution_labels=["restart payment-api"],
        incident_class="dependency-outage",
    )

    sql, params = connection.executed[-1]
    assert "memory.resolution_labels && %(resolution_labels)s" in sql
    assert "memory.incident_class = %(incident_class)s" in sql
    assert params["resolution_labels"] == ["restart payment-api"]


def test_pipeline_links_exact_original_references_without_similarity_search():
    """Promotion provenance is limited to the evidence source selected by the user."""
    source_id = UUID("33333333-3333-3333-3333-333333333333")
    chunk_id = UUID("44444444-4444-4444-4444-444444444444")
    memory_id = UUID("55555555-5555-5555-5555-555555555555")
    job_id = UUID("66666666-6666-6666-6666-666666666666")

    class FakeEvidenceRepository:
        def __init__(self):
            self.query = None
            self.links = None

        def promotion_for_memory_job(self, requested_job_id, scope_id):
            assert requested_job_id == job_id
            assert scope_id == "default-team"
            return {"id": UUID("77777777-7777-7777-7777-777777777777")}

        def top_chunks_for_memory_link(self, scope_id, requested_source_id, embedding):
            self.query = (scope_id, requested_source_id, embedding)
            return [{"id": chunk_id, "source_id": source_id, "citation_label": "Incident > Impact"}]

        def insert_memory_evidence_links(self, links):
            self.links = links

    service = IngestionPipelineService.__new__(IngestionPipelineService)
    evidence_repository = FakeEvidenceRepository()
    service.evidence_repository = evidence_repository

    warnings = service._link_original_evidence(
        memory_id,
        {"id": job_id, "scope_id": "default-team"},
        {
            "evidenceReferences": [
                {"type": "evidence_chunk", "sourceId": str(source_id), "chunkId": str(chunk_id), "citation": "Incident > Impact"},
                {"type": "tool_trace", "tool": "listAffectedSystems"},
            ]
        },
        [0.1, 0.2],
    )

    assert warnings == []
    assert evidence_repository.query is None
    assert evidence_repository.links == [
        {
            "memory_id": memory_id,
            "source_id": source_id,
            "chunk_id": chunk_id,
            "promotion_id": None,
            "citation_label": f"Incident > Impact | chunk {chunk_id}",
        }
    ]

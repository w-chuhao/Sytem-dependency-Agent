"""Offline tests for the live retrieval benchmark support code."""

import json

import pytest

from backend.app.evaluation_test.retrieval.database import RetrievalEvaluationDatabase
from backend.app.evaluation_test.retrieval.fixtures import build_retrieval_fixture, validate_retrieval_fixture
from backend.app.evaluation_test.retrieval.metrics import build_retrieval_report
from backend.app.evaluation_test.retrieval.scoped_service import ScopedLongTermMemoryService


def test_retrieval_fixture_has_expected_size_balance_and_stable_ids():
    fixture = build_retrieval_fixture()
    second_fixture = build_retrieval_fixture()

    assert len(fixture["memories"]) == 48
    assert len(fixture["cases"]) == 100
    assert sum(not case["expectedEmpty"] for case in fixture["cases"]) == 80
    assert sum(case["expectedEmpty"] for case in fixture["cases"]) == 20
    assert [item["memoryId"] for item in fixture["memories"]] == [
        item["memoryId"] for item in second_fixture["memories"]
    ]
    assert len({case["caseId"] for case in fixture["cases"]}) == 100


def test_retrieval_fixture_expected_ids_all_reference_seeded_memories():
    fixture = build_retrieval_fixture()
    memory_ids = {memory["memoryId"] for memory in fixture["memories"]}

    assert all(set(case["expectedMemoryIds"]).issubset(memory_ids) for case in fixture["cases"])
    validate_retrieval_fixture(fixture)


def test_retrieval_fixture_validation_rejects_wrong_case_count():
    fixture = build_retrieval_fixture()
    fixture["cases"].pop()

    with pytest.raises(ValueError, match="exactly 100"):
        validate_retrieval_fixture(fixture)


def test_retrieval_report_calculates_ranking_negative_and_latency_metrics():
    direct_results = [
        {
            "caseId": "positive-1",
            "category": "symptom",
            "expectedEmpty": False,
            "expectedMemoryIds": ["expected-a"],
            "returnedMemoryIds": ["noise", "expected-a"],
            "returned": [
                {"memoryId": "noise", "retrievalEvaluation": {"status": "passed", "relevance": "acceptable"}},
                {"memoryId": "expected-a", "retrievalEvaluation": {"status": "passed", "relevance": "expected"}},
            ],
            "latencyMs": 10,
            "error": "",
        },
        {
            "caseId": "positive-2",
            "category": "symptom",
            "expectedEmpty": False,
            "expectedMemoryIds": ["missing"],
            "returnedMemoryIds": [],
            "returned": [],
            "latencyMs": 20,
            "error": "",
        },
        {
            "caseId": "negative-1",
            "category": "negative",
            "expectedEmpty": True,
            "expectedMemoryIds": [],
            "returnedMemoryIds": [],
            "returned": [],
            "latencyMs": 30,
            "error": "",
        },
        {
            "caseId": "negative-2",
            "category": "negative",
            "expectedEmpty": True,
            "expectedMemoryIds": [],
            "returnedMemoryIds": ["false-positive"],
            "returned": [],
            "latencyMs": 40,
            "error": "",
        },
    ]

    report = build_retrieval_report(direct_results)

    assert report["direct"]["positive"]["hitRateAt1"] == 0
    assert report["direct"]["positive"]["hitRateAt3"] == 0.5
    assert report["direct"]["positive"]["recallAt5"] == 0.5
    assert report["direct"]["positive"]["precisionAt5"] == 0.25
    assert report["direct"]["positive"]["mrrAt5"] == 0.25
    assert report["direct"]["negative"]["noResultAccuracy"] == 0.5
    assert report["direct"]["negative"]["falsePositiveRate"] == 0.5
    assert report["direct"]["latency"]["p50Ms"] == 25
    assert report["direct"]["verifierRelevance"] == {"acceptable": 1, "expected": 1}
    json.dumps(report)


class RecordingMemoryService:
    def __init__(self):
        self.calls = []

    def recall_memories(self, user_id, query, **kwargs):
        self.calls.append((user_id, query, kwargs))
        return []


def test_scoped_service_forces_evaluation_scope_and_ignores_override():
    service = RecordingMemoryService()
    scoped = ScopedLongTermMemoryService(service, "retrieval-eval-test-run")

    scoped.recall_memories(
        "eval-user",
        "query",
        memory_type="failure_pattern",
        system_ids=["system-a"],
        limit=5,
        scope_id="default-team",
    )

    assert service.calls == [
        (
            "eval-user",
            "query",
            {
                "memory_type": "failure_pattern",
                "system_ids": ["system-a"],
                "limit": 5,
                "scope_id": "retrieval-eval-test-run",
            },
        )
    ]


def test_scoped_service_rejects_production_scope():
    with pytest.raises(ValueError, match="retrieval-eval"):
        ScopedLongTermMemoryService(RecordingMemoryService(), "default-team")


class FakeConnection:
    def __init__(self):
        self.executed = []

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, sql, params=()):
        self.executed.append((" ".join(sql.split()), params))
        return self


def test_database_cleanup_uses_scope_parameter_for_every_delete():
    connection = FakeConnection()
    database = RetrievalEvaluationDatabase(lambda: connection)

    database.cleanup("retrieval-eval-safe-run")

    assert len(connection.executed) == 5
    assert all(params == ("retrieval-eval-safe-run",) for _, params in connection.executed)
    assert all("DELETE FROM" in sql for sql, _ in connection.executed)
    assert not any("TRUNCATE" in sql for sql, _ in connection.executed)


def test_database_cleanup_refuses_non_evaluation_scope():
    connection = FakeConnection()
    database = RetrievalEvaluationDatabase(lambda: connection)

    with pytest.raises(ValueError, match="Refusing"):
        database.cleanup("default-team")

    assert connection.executed == []

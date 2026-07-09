"""Tests for long-term memory retrieval evaluation."""

from backend.app.services.graph_chat.memory.retrieval_evaluation import (
    RetrievalBenchmarkCase,
    RetrievalEvaluationService,
)
from backend.app.services.graph_chat.memory.retrieval_evaluation.metrics import calculate_metrics
from backend.app.services.graph_chat.memory.retrieval_evaluation.verifier import RetrievalQualityVerifier


class FakeMemoryService:
    """Test double for retrieval evaluation recall."""

    def __init__(self, memories):
        """Initialize fake memory responses."""
        self.memories = memories
        self.calls = []

    def recall_memories(
        self,
        user_id,
        query,
        memory_type="",
        system_ids=None,
        limit=5,
        scope_id="default-team",
    ):
        """Return configured memories."""
        self.calls.append(
            {
                "user_id": user_id,
                "query": query,
                "memory_type": memory_type,
                "system_ids": system_ids or [],
                "limit": limit,
                "scope_id": scope_id,
            }
        )
        return self.memories[:limit]


class FakeVerifier:
    """Test double for retrieval verifier."""

    def __init__(self):
        """Initialize verifier calls."""
        self.calls = []

    def verify(self, input_data):
        """Capture verifier input."""
        self.calls.append(input_data)
        return {"status": "passed", "model": "fake-verifier", "issues": [], "judgments": []}


def test_retrieval_metrics_calculate_recall_precision_and_mrr():
    """Verify retrieval metrics for top-three benchmark results."""
    memories = [
        {"memoryId": "memory-a", "title": "Expected A"},
        {"memoryId": "memory-x", "title": "Noisy X"},
        {"memoryId": "memory-b", "title": "Expected B"},
        {"memoryId": "memory-c", "title": "Late Expected C"},
    ]

    result = calculate_metrics(
        memories,
        expected_titles=["Expected A", "Expected B", "Late Expected C"],
        acceptable_titles=["Acceptable D"],
        irrelevant_titles=["Noisy X"],
        k=3,
    )

    assert result.recall_at_3 == 2 / 3
    assert result.precision_at_3 == 2 / 3
    assert result.mrr == 1
    assert result.noisy_titles_at_3 == ["Noisy X"]


def test_retrieval_evaluation_service_runs_benchmark_cases():
    """Verify retrieval evaluation calls recall and aggregates metrics."""
    memories = [
        {
            "memoryId": "memory-a",
            "memoryType": "failure_pattern",
            "title": "Payment app latency correlation with payment gateway",
            "summary": "Payment app slowdowns coincided with gateway latency.",
            "systemIds": ["payment-app", "payment-gateway"],
            "similarity": 0.91,
            "matchReason": "semantic_chunk_match",
        }
    ]
    benchmark = RetrievalBenchmarkCase(
        query_id="payment",
        query="payment app slowdowns",
        expected_titles=["Payment app latency correlation with payment gateway"],
        system_ids=["payment-app"],
        memory_type="failure_pattern",
    )
    verifier = FakeVerifier()
    service = RetrievalEvaluationService(
        memory_service=FakeMemoryService(memories),
        verifier=verifier,
        benchmarks=[benchmark],
    )

    report = service.run("local-user")

    assert report["benchmarkCount"] == 1
    assert report["metrics"] == {"recallAt3": 1.0, "precisionAt3": 1.0, "mrr": 1.0}
    assert report["cases"][0]["retrieved"][0]["matchReason"] == "semantic_chunk_match"
    assert verifier.calls[0]["query"] == "payment app slowdowns"


def test_retrieval_verifier_skips_without_api_key():
    """Verify retrieval verifier returns a stable skipped result when unconfigured."""
    verifier = RetrievalQualityVerifier()

    class FakeSettings:
        ai_model_api_key = ""

    verifier.settings = FakeSettings()

    result = verifier.verify({"query": "payment app"})

    assert result["status"] == "skipped"
    assert "AI_MODEL_API_KEY" in result["issues"][0]

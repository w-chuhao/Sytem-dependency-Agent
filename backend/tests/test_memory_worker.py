"""Tests for combined memory worker orchestration."""

from backend.app.services.graph_chat.memory.worker import MemoryWorkerService


class FakeIngestionService:
    """Test double for ingestion worker calls."""

    def __init__(self, results=None):
        """Initialize fake ingestion results."""
        self.results = results if results is not None else [{"jobId": "job-1"}]
        self.calls = []

    def process_next_batch(self, limit=None):
        """Capture requested ingestion limit."""
        self.calls.append(limit)
        return self.results


class FakeRetrievalEvaluationService:
    """Test double for retrieval evaluation worker calls."""

    def __init__(self):
        """Initialize fake retrieval evaluation calls."""
        self.calls = []

    def run(self, user_id="retrieval-eval", include_verifier=True):
        """Capture retrieval evaluation options."""
        self.calls.append({"user_id": user_id, "include_verifier": include_verifier})
        return {"status": "ok", "benchmarkCount": 1}


class FakeSettings:
    """Test settings for worker orchestration."""

    memory_retrieval_eval_enabled = False
    memory_retrieval_eval_interval_seconds = 300
    memory_retrieval_eval_user_id = "retrieval-eval"


def build_worker():
    """Build a worker with fake dependencies."""
    worker = MemoryWorkerService(FakeIngestionService(), FakeRetrievalEvaluationService())
    worker.settings = FakeSettings()
    return worker


def test_memory_worker_runs_ingestion_without_retrieval_evaluation_by_default():
    """Verify default worker cycle preserves ingestion-only behavior."""
    worker = build_worker()

    result = worker.run_once(limit=2)

    assert worker.ingestion_service.calls == [2]
    assert worker.retrieval_evaluation_service.calls == []
    assert result["ingestion"]["processed"] == 1
    assert result["retrievalEvaluation"] is None


def test_memory_worker_can_run_retrieval_evaluation_with_verifier_disabled():
    """Verify worker can run retrieval evaluation on demand."""
    worker = build_worker()

    result = worker.run_once(
        limit=1,
        run_retrieval_eval=True,
        include_verifier=False,
        retrieval_eval_user_id="eval-user",
    )

    assert worker.ingestion_service.calls == [1]
    assert worker.retrieval_evaluation_service.calls == [
        {"user_id": "eval-user", "include_verifier": False}
    ]
    assert result["retrievalEvaluation"] == {"status": "ok", "benchmarkCount": 1}

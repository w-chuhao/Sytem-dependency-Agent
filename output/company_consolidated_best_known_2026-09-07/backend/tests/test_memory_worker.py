"""Tests for combined memory worker orchestration."""

from backend.app.services.memory.ingestion.worker import MemoryWorkerService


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


def build_worker():
    """Build a worker with fake dependencies."""
    return MemoryWorkerService(FakeIngestionService())


def test_memory_worker_runs_ingestion_by_default():
    """Verify default worker cycle processes ingestion work."""
    worker = build_worker()

    result = worker.run_once(limit=2)

    assert worker.ingestion_service.calls == [2]
    assert result["ingestion"]["processed"] == 1


def test_memory_worker_returns_empty_ingestion_result_when_no_jobs_claimed():
    """Verify worker returns a stable shape when no ingestion jobs are claimed."""
    worker = build_worker()
    worker.ingestion_service.results = []

    result = worker.run_once(limit=1)

    assert worker.ingestion_service.calls == [1]
    assert result["ingestion"]["processed"] == 0
    assert result["ingestion"]["results"] == []

"""Worker orchestration for memory ingestion jobs."""

import argparse
import time
from typing import Any, TYPE_CHECKING

from .pipeline import IngestionPipelineService
if TYPE_CHECKING:
    from ...evidence import EvidenceService


class MemoryWorkerService:
    """Coordinates background memory jobs."""

    def __init__(
        self,
        ingestion_service: IngestionPipelineService | None = None,
        evidence_service: "EvidenceService | None" = None,
    ):
        """Initialize worker dependencies."""
        self.ingestion_service = ingestion_service or IngestionPipelineService()
        self.evidence_service = evidence_service

    def run_once(
        self,
        limit: int | None = None,
    ) -> dict[str, Any]:
        """Process one ingestion batch."""
        ingestion_results = self.ingestion_service.process_next_batch(limit)
        evidence_results = self.evidence_service.process_next_jobs(limit or 3) if self.evidence_service else []
        return {
            "ingestion": {
                "processed": len(ingestion_results),
                "results": ingestion_results,
            },
            "evidence": {"processed": len(evidence_results), "results": evidence_results},
        }

    def run_loop(
        self,
        limit: int | None = None,
        sleep_seconds: float = 5.0,
    ) -> None:
        """Continuously process memory work."""
        while True:
            result = self.run_once(limit)
            if result["ingestion"]["processed"] or result["evidence"]["processed"]:
                print("[MemoryWorker]", result)
            time.sleep(max(0.1, float(sleep_seconds)))


def run_worker_once(
    limit: int | None = None,
) -> dict[str, Any]:
    """Run one combined memory and evidence worker cycle."""
    from ...evidence import EvidenceService
    return MemoryWorkerService(evidence_service=EvidenceService()).run_once(limit)


def run_worker_loop(
    limit: int | None = None,
    sleep_seconds: float = 5.0,
) -> None:
    """Run the memory worker loop."""
    from ...evidence import EvidenceService
    MemoryWorkerService(evidence_service=EvidenceService()).run_loop(limit, sleep_seconds)


def main(argv: list[str] | None = None) -> None:
    """CLI entrypoint for memory ingestion work."""
    parser = argparse.ArgumentParser(description="Process memory ingestion jobs.")
    parser.add_argument("--once", action="store_true", help="Process one batch and exit.")
    parser.add_argument("--loop", action="store_true", help="Continuously process queued work.")
    parser.add_argument("--memory-only", action="store_true", help="Leave evidence jobs to the dedicated evidence worker.")
    parser.add_argument("--limit", type=int, default=None, help="Maximum ingestion jobs to claim per batch.")
    parser.add_argument("--sleep-seconds", type=float, default=5.0, help="Delay between loop iterations.")
    args = parser.parse_args(argv)

    from ...evidence import EvidenceService

    worker = MemoryWorkerService(evidence_service=None if args.memory_only else EvidenceService())
    if args.loop:
        worker.run_loop(args.limit, args.sleep_seconds)
        return
    result = worker.run_once(args.limit)
    print("[MemoryWorker]", result)

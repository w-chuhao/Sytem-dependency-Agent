"""Combined worker orchestration for memory ingestion and retrieval evaluation."""

import argparse
import time
from typing import Any

from ....core.config import get_settings
from .ingestion_pipeline import IngestionPipelineService
from .retrieval_evaluation import RetrievalEvaluationService


class MemoryWorkerService:
    """Coordinates background memory jobs."""

    def __init__(
        self,
        ingestion_service: IngestionPipelineService | None = None,
        retrieval_evaluation_service: RetrievalEvaluationService | None = None,
    ):
        """Initialize worker dependencies."""
        self.ingestion_service = ingestion_service or IngestionPipelineService()
        self.retrieval_evaluation_service = retrieval_evaluation_service or RetrievalEvaluationService()
        self.settings = get_settings()

    def run_once(
        self,
        limit: int | None = None,
        run_retrieval_eval: bool = False,
        include_verifier: bool = True,
        retrieval_eval_user_id: str = "",
    ) -> dict[str, Any]:
        """Process one ingestion batch and optionally run retrieval evaluation."""
        ingestion_results = self.ingestion_service.process_next_batch(limit)
        retrieval_result = None
        if run_retrieval_eval:
            retrieval_result = self.retrieval_evaluation_service.run(
                retrieval_eval_user_id or self.settings.memory_retrieval_eval_user_id,
                include_verifier=include_verifier,
            )
        return {
            "ingestion": {
                "processed": len(ingestion_results),
                "results": ingestion_results,
            },
            "retrievalEvaluation": retrieval_result,
        }

    def run_loop(
        self,
        limit: int | None = None,
        sleep_seconds: float = 5.0,
        run_retrieval_eval: bool | None = None,
        include_verifier: bool = True,
        retrieval_eval_user_id: str = "",
    ) -> None:
        """Continuously process memory work."""
        eval_enabled = self.settings.memory_retrieval_eval_enabled if run_retrieval_eval is None else run_retrieval_eval
        eval_interval = max(1.0, float(self.settings.memory_retrieval_eval_interval_seconds or 300.0))
        next_eval_at = 0.0
        while True:
            should_eval = bool(eval_enabled and time.monotonic() >= next_eval_at)
            result = self.run_once(
                limit,
                run_retrieval_eval=should_eval,
                include_verifier=include_verifier,
                retrieval_eval_user_id=retrieval_eval_user_id,
            )
            if result["ingestion"]["processed"] or result["retrievalEvaluation"]:
                print("[MemoryWorker]", result)
            if should_eval:
                next_eval_at = time.monotonic() + eval_interval
            time.sleep(max(0.1, float(sleep_seconds)))


def run_worker_once(
    limit: int | None = None,
    run_retrieval_eval: bool = False,
    include_verifier: bool = True,
) -> dict[str, Any]:
    """Run one combined memory worker cycle."""
    return MemoryWorkerService().run_once(limit, run_retrieval_eval, include_verifier)


def run_worker_loop(
    limit: int | None = None,
    sleep_seconds: float = 5.0,
    run_retrieval_eval: bool | None = None,
    include_verifier: bool = True,
) -> None:
    """Run the combined memory worker loop."""
    MemoryWorkerService().run_loop(limit, sleep_seconds, run_retrieval_eval, include_verifier)


def main(argv: list[str] | None = None) -> None:
    """CLI entrypoint for memory ingestion and retrieval evaluation work."""
    parser = argparse.ArgumentParser(description="Process memory ingestion jobs and optional retrieval evaluation.")
    parser.add_argument("--once", action="store_true", help="Process one batch and exit.")
    parser.add_argument("--loop", action="store_true", help="Continuously process queued work.")
    parser.add_argument("--limit", type=int, default=None, help="Maximum ingestion jobs to claim per batch.")
    parser.add_argument("--sleep-seconds", type=float, default=5.0, help="Delay between loop iterations.")
    parser.add_argument("--run-retrieval-eval", action="store_true", help="Run retrieval benchmark evaluation.")
    parser.add_argument("--retrieval-eval-only", action="store_true", help="Skip ingestion and run retrieval evaluation once.")
    parser.add_argument("--skip-retrieval-verifier", action="store_true", help="Compute metrics without Gemini verifier judging.")
    args = parser.parse_args(argv)

    worker = MemoryWorkerService()
    include_verifier = not args.skip_retrieval_verifier
    if args.retrieval_eval_only:
        result = worker.retrieval_evaluation_service.run(include_verifier=include_verifier)
        print("[MemoryWorker]", {"retrievalEvaluation": result})
        return
    if args.loop:
        worker.run_loop(
            args.limit,
            args.sleep_seconds,
            run_retrieval_eval=args.run_retrieval_eval or None,
            include_verifier=include_verifier,
        )
        return
    result = worker.run_once(args.limit, args.run_retrieval_eval, include_verifier)
    print("[MemoryWorker]", result)

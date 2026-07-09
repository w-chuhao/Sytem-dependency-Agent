"""Coordinator for long-term memory retrieval benchmark evaluation."""

from dataclasses import asdict
from typing import Any

from ..long_term_memory import DEFAULT_MEMORY_SCOPE_ID, LongTermMemoryService
from .benchmarks import DEFAULT_RETRIEVAL_BENCHMARKS, RetrievalBenchmarkCase
from .metrics import average_metric, calculate_metrics
from .verifier import RetrievalQualityVerifier


class RetrievalEvaluationService:
    """Runs judged retrieval queries against the active long-term memory store."""

    def __init__(
        self,
        memory_service: LongTermMemoryService | None = None,
        verifier: RetrievalQualityVerifier | None = None,
        benchmarks: list[RetrievalBenchmarkCase] | None = None,
    ):
        """Initialize retrieval evaluation dependencies."""
        self.memory_service = memory_service or LongTermMemoryService()
        self.verifier = verifier or RetrievalQualityVerifier()
        self.benchmarks = benchmarks or DEFAULT_RETRIEVAL_BENCHMARKS

    def run(
        self,
        user_id: str = "retrieval-eval",
        scope_id: str = DEFAULT_MEMORY_SCOPE_ID,
        include_verifier: bool = True,
    ) -> dict[str, Any]:
        """Run all retrieval benchmark cases and return aggregate metrics."""
        case_results = [
            self._run_case(case, user_id, scope_id, include_verifier)
            for case in self.benchmarks
        ]
        return {
            "status": "ok",
            "benchmarkCount": len(case_results),
            "metrics": {
                "recallAt3": average_metric([result["metrics"]["recallAt3"] for result in case_results]),
                "precisionAt3": average_metric([result["metrics"]["precisionAt3"] for result in case_results]),
                "mrr": average_metric([result["metrics"]["mrr"] for result in case_results]),
            },
            "cases": case_results,
        }

    def _run_case(
        self,
        case: RetrievalBenchmarkCase,
        user_id: str,
        scope_id: str,
        include_verifier: bool,
    ) -> dict[str, Any]:
        """Run one judged retrieval query."""
        retrieved = self.memory_service.recall_memories(
            user_id,
            case.query,
            memory_type=case.memory_type,
            system_ids=case.system_ids,
            limit=case.limit,
            scope_id=scope_id,
        )
        metric_result = calculate_metrics(
            retrieved,
            expected_titles=case.expected_titles,
            expected_memory_ids=case.expected_memory_ids,
            acceptable_titles=case.acceptable_titles,
            irrelevant_titles=case.irrelevant_titles,
            k=3,
        )
        metrics = {
            "recallAt3": metric_result.recall_at_3,
            "precisionAt3": metric_result.precision_at_3,
            "mrr": metric_result.mrr,
            "expectedFoundAt3": metric_result.expected_found_at_3,
            "expectedMissingAt3": metric_result.expected_missing_at_3,
            "noisyTitlesAt3": metric_result.noisy_titles_at_3,
        }
        verifier_result = (
            self.verifier.verify(
                {
                    "query": case.query,
                    "expectedTitles": case.expected_titles,
                    "acceptableTitles": case.acceptable_titles,
                    "irrelevantTitles": case.irrelevant_titles,
                    "retrievedMemories": self._summarize_memories(retrieved),
                    "metrics": metrics,
                }
            )
            if include_verifier
            else {"status": "skipped", "model": "", "issues": ["Verifier disabled."], "judgments": []}
        )
        return {
            "queryId": case.query_id,
            "query": case.query,
            "benchmark": asdict(case),
            "retrieved": self._summarize_memories(retrieved),
            "metrics": metrics,
            "verifier": verifier_result,
        }

    def _summarize_memories(self, memories: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Keep evaluation output compact and stable."""
        return [
            {
                "memoryId": memory.get("memoryId"),
                "memoryType": memory.get("memoryType"),
                "title": memory.get("title"),
                "summary": memory.get("summary"),
                "systemIds": memory.get("systemIds") or [],
                "similarity": memory.get("similarity"),
                "matchReason": memory.get("matchReason"),
            }
            for memory in memories
        ]

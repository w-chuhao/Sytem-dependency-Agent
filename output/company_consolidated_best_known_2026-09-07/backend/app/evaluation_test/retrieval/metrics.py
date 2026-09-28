"""Metric aggregation and report serialization for retrieval evaluation."""

from collections import Counter, defaultdict
from statistics import median
from typing import Any


def _percentile(values: list[float], percentile: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    position = (len(ordered) - 1) * percentile
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return round(ordered[lower] + (ordered[upper] - ordered[lower]) * fraction, 2)


def _positive_metrics(results: list[dict[str, Any]]) -> dict[str, float | int]:
    if not results:
        return {
            "caseCount": 0,
            "hitRateAt1": 0.0,
            "hitRateAt3": 0.0,
            "hitRateAt5": 0.0,
            "recallAt5": 0.0,
            "precisionAt5": 0.0,
            "mrrAt5": 0.0,
        }
    hit_totals = {1: 0, 3: 0, 5: 0}
    recalls: list[float] = []
    precisions: list[float] = []
    reciprocal_ranks: list[float] = []
    for result in results:
        expected = set(result.get("expectedMemoryIds") or [])
        returned = list(result.get("returnedMemoryIds") or [])[:5]
        for k in hit_totals:
            if expected.intersection(returned[:k]):
                hit_totals[k] += 1
        relevant_count = len(expected.intersection(returned))
        recalls.append(relevant_count / len(expected) if expected else 0.0)
        precisions.append(relevant_count / len(returned) if returned else 0.0)
        first_rank = next((index for index, memory_id in enumerate(returned, start=1) if memory_id in expected), None)
        reciprocal_ranks.append(1 / first_rank if first_rank else 0.0)
    count = len(results)
    return {
        "caseCount": count,
        "hitRateAt1": round(hit_totals[1] / count, 4),
        "hitRateAt3": round(hit_totals[3] / count, 4),
        "hitRateAt5": round(hit_totals[5] / count, 4),
        "recallAt5": round(sum(recalls) / count, 4),
        "precisionAt5": round(sum(precisions) / count, 4),
        "mrrAt5": round(sum(reciprocal_ranks) / count, 4),
    }


def _negative_metrics(results: list[dict[str, Any]]) -> dict[str, float | int]:
    if not results:
        return {"caseCount": 0, "noResultAccuracy": 0.0, "falsePositiveRate": 0.0}
    empty_count = sum(not result.get("returnedMemoryIds") for result in results)
    return {
        "caseCount": len(results),
        "noResultAccuracy": round(empty_count / len(results), 4),
        "falsePositiveRate": round(1 - (empty_count / len(results)), 4),
    }


def _latency_metrics(results: list[dict[str, Any]]) -> dict[str, float]:
    values = [float(result.get("latencyMs") or 0) for result in results if not result.get("error")]
    return {
        "medianMs": round(median(values), 2) if values else 0.0,
        "p50Ms": _percentile(values, 0.50),
        "p95Ms": _percentile(values, 0.95),
    }


def build_retrieval_report(
    direct_results: list[dict[str, Any]],
    workflow_results: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Aggregate direct-retrieval and LangGraph smoke results."""
    workflow_results = workflow_results or []
    positives = [result for result in direct_results if not result.get("expectedEmpty")]
    negatives = [result for result in direct_results if result.get("expectedEmpty")]
    categories: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for result in direct_results:
        categories[str(result.get("category") or "unknown")].append(result)

    verifier_statuses: Counter[str] = Counter()
    verifier_relevance: Counter[str] = Counter()
    for result in direct_results:
        for item in result.get("returned") or []:
            evaluation = item.get("retrievalEvaluation") if isinstance(item, dict) else None
            if isinstance(evaluation, dict):
                verifier_statuses[str(evaluation.get("status") or "unknown")] += 1
                verifier_relevance[str(evaluation.get("relevance") or "unknown")] += 1

    category_metrics = {}
    for category, results in sorted(categories.items()):
        category_positives = [result for result in results if not result.get("expectedEmpty")]
        category_negatives = [result for result in results if result.get("expectedEmpty")]
        category_metrics[category] = (
            _positive_metrics(category_positives) if category_positives else _negative_metrics(category_negatives)
        )

    workflow_positives = [result for result in workflow_results if not result.get("expectedEmpty")]
    workflow_negatives = [result for result in workflow_results if result.get("expectedEmpty")]
    workflow_recall_calls = sum(bool(result.get("recallToolSelected")) for result in workflow_results)

    return {
        "direct": {
            "caseCount": len(direct_results),
            "positive": _positive_metrics(positives),
            "negative": _negative_metrics(negatives),
            "latency": _latency_metrics(direct_results),
            "errorCount": sum(bool(result.get("error")) for result in direct_results),
            "failureCount": sum(result.get("passed") is False for result in direct_results),
            "verifierStatuses": dict(sorted(verifier_statuses.items())),
            "verifierRelevance": dict(sorted(verifier_relevance.items())),
            "categories": category_metrics,
        },
        "workflow": {
            "caseCount": len(workflow_results),
            "recallToolSelectionRate": round(workflow_recall_calls / len(workflow_results), 4)
            if workflow_results
            else 0.0,
            "positive": _positive_metrics(workflow_positives),
            "negative": _negative_metrics(workflow_negatives),
            "latency": _latency_metrics(workflow_results),
            "errorCount": sum(bool(result.get("error")) for result in workflow_results),
            "failureCount": sum(result.get("passed") is False for result in workflow_results),
        },
    }

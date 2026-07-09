"""Metric calculations for long-term memory retrieval benchmarks."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class RetrievalMetricResult:
    """Scores for one retrieval benchmark case."""

    recall_at_3: float | None
    precision_at_3: float | None
    mrr: float | None
    expected_found_at_3: list[str]
    expected_missing_at_3: list[str]
    noisy_titles_at_3: list[str]


def memory_key(memory: dict[str, Any]) -> str:
    """Return the strongest stable identity available for a memory result."""
    memory_id = str(memory.get("memoryId") or "").strip()
    if memory_id:
        return f"id:{memory_id.lower()}"
    title = str(memory.get("title") or "").strip()
    return f"title:{title.casefold()}" if title else ""


def title_key(title: str) -> str:
    """Return a normalized benchmark title key."""
    normalized = str(title or "").strip()
    return f"title:{normalized.casefold()}" if normalized else ""


def id_key(memory_id: str) -> str:
    """Return a normalized benchmark memory-id key."""
    normalized = str(memory_id or "").strip()
    return f"id:{normalized.lower()}" if normalized else ""


def memory_match_keys(memory: dict[str, Any]) -> set[str]:
    """Return all stable keys that may match benchmark labels."""
    keys = {memory_key(memory)}
    title = str(memory.get("title") or "").strip()
    memory_id = str(memory.get("memoryId") or "").strip()
    if title:
        keys.add(title_key(title))
    if memory_id:
        keys.add(id_key(memory_id))
    return {key for key in keys if key}


def calculate_metrics(
    retrieved_memories: list[dict[str, Any]],
    expected_titles: list[str],
    expected_memory_ids: list[str] | None = None,
    acceptable_titles: list[str] | None = None,
    irrelevant_titles: list[str] | None = None,
    k: int = 3,
) -> RetrievalMetricResult:
    """Calculate recall@k, precision@k, and MRR for one benchmark case."""
    expected_keys = {
        *[title_key(title) for title in expected_titles],
        *[id_key(memory_id) for memory_id in (expected_memory_ids or [])],
    }
    expected_keys = {key for key in expected_keys if key}
    acceptable_keys = {title_key(title) for title in (acceptable_titles or []) if title_key(title)}
    irrelevant_keys = {title_key(title) for title in (irrelevant_titles or []) if title_key(title)}
    relevant_for_precision = expected_keys.union(acceptable_keys)

    top_k = retrieved_memories[: max(1, int(k))]
    retrieved_top_keys = [memory_match_keys(memory) for memory in top_k]
    found_expected = {
        expected_key
        for expected_key in expected_keys
        if any(expected_key in memory_keys for memory_keys in retrieved_top_keys)
    }
    noisy_titles = [
        str(memory.get("title") or "").strip()
        for memory, keys in zip(top_k, retrieved_top_keys)
        if keys.intersection(irrelevant_keys)
    ]

    recall = len(found_expected) / len(expected_keys) if expected_keys else None
    precision = (
        sum(1 for keys in retrieved_top_keys if keys.intersection(relevant_for_precision)) / len(top_k)
        if top_k and relevant_for_precision
        else None
    )
    return RetrievalMetricResult(
        recall_at_3=recall,
        precision_at_3=precision,
        mrr=_mean_reciprocal_rank(retrieved_memories, expected_keys),
        expected_found_at_3=sorted(found_expected),
        expected_missing_at_3=sorted(expected_keys.difference(found_expected)),
        noisy_titles_at_3=[title for title in noisy_titles if title],
    )


def _mean_reciprocal_rank(
    retrieved_memories: list[dict[str, Any]],
    expected_keys: set[str],
) -> float | None:
    """Return reciprocal rank of the first expected memory for one query."""
    if not expected_keys:
        return None
    for index, memory in enumerate(retrieved_memories, start=1):
        if memory_match_keys(memory).intersection(expected_keys):
            return 1 / index
    return 0.0


def average_metric(values: list[float | None]) -> float | None:
    """Average non-null metric values."""
    numeric_values = [float(value) for value in values if value is not None]
    if not numeric_values:
        return None
    return sum(numeric_values) / len(numeric_values)

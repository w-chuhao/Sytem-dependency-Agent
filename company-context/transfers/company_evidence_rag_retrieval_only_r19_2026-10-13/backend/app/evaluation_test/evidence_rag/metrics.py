"""Reviewed passage precision and literal coverage, independent of retrieval scores."""

from typing import Any

from .diagnostics import unique_phrase_indices

def validate_relevance_judgments(case: dict[str, Any]) -> None:
    """Missing labels are allowed; ambiguous or conflicting labels are not."""
    if "relevanceJudgments" not in case:
        return
    judgments = case["relevanceJudgments"]
    if not isinstance(judgments, list):
        raise ValueError("relevanceJudgments must be a list.")
    seen = set()
    for judgment in judgments:
        if not isinstance(judgment, dict):
            raise ValueError("Each relevance judgment must be an object.")
        for field in ("sourceId", "chunkId"):
            if not isinstance(judgment.get(field), str) or not judgment[field].strip():
                raise ValueError(f"Relevance judgments require a non-empty {field}.")
        if not isinstance(judgment.get("relevant"), bool):
            raise ValueError("Relevance judgments require a boolean relevant value.")
        key = (judgment["sourceId"], judgment["chunkId"])
        if key in seen:
            raise ValueError("Duplicate sourceId/chunkId relevance judgment.")
        seen.add(key)


def passage_judgments(case: dict[str, Any], evidence: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Join human labels by source and chunk, never by source alone or score."""
    labels = {
        (item["sourceId"], item["chunkId"]): item["relevant"]
        for item in case.get("relevanceJudgments", [])
    }
    seen = set()
    rows = []
    for item in evidence:
        key = (str(item.get("sourceId") or ""), str(item.get("chunkId") or ""))
        duplicate = bool(all(key) and key in seen)
        seen.add(key)
        rows.append({"relevant": labels.get(key), "duplicate": duplicate})
    return rows


def evaluation_cutoffs(limit: int) -> list[int]:
    """Include standard supported cutoffs and the configured retrieval limit."""
    bounded = max(1, min(20, int(limit)))
    return sorted({k for k in (1, 3, 5, bounded) if k <= bounded})


def evaluate_metrics(
    case: dict[str, Any], passages: list[dict[str, Any]], limit: int,
) -> dict[str, Any]:
    """Score retrieved prefixes using reviewed labels and literal phrase diagnostics."""
    expected_sources = set(case["expectedSourceIds"])
    phrase_count = len(unique_phrase_indices(case["expectedAnswerSpans"]))
    by_k = {}
    for k in evaluation_cutoffs(limit):
        prefix = passages[:k]
        status = (
            "unlabelled" if "relevanceJudgments" not in case else
            "incomplete_labels" if any(item["relevant"] is None for item in prefix) else "scored"
        )
        relevant = sum(item["relevant"] is True and not item["duplicate"] for item in prefix)
        first_relevant = next((item["rank"] for item in prefix if item["relevant"] is True), None)
        matched = {index for item in prefix for index in item["matchedPhraseIndices"]}
        by_k[str(k)] = {
            "sourceHit": float(any(item["sourceId"] in expected_sources for item in prefix))
            if expected_sources else None,
            "precision": round(relevant / k, 4) if status == "scored" else None,
            "passageReciprocalRank": (
                round(1 / first_relevant, 4) if first_relevant else 0.0
            ) if status == "scored" else None,
            "literalPhraseCoverage": round(len(matched) / phrase_count, 4) if phrase_count else None,
            "relevanceStatus": status,
        }
    return {"byK": by_k}


def summarize_metrics(results: list[dict[str, Any]], limit: int) -> dict[str, Any]:
    """Macro-average answerable cases; preserve the denominator for every metric."""
    answerable = [result for result in results if result["expectedOutcome"] != "insufficient_evidence"]
    by_k = {}
    for k in evaluation_cutoffs(limit):
        group = [result["metrics"]["byK"][str(k)] for result in answerable]
        summary = {}
        for field, name in (
            ("sourceHit", "sourceHit"), ("precision", "precision"),
            ("passageReciprocalRank", "passageMRR"),
            ("literalPhraseCoverage", "literalPhraseCoverage"),
        ):
            values = [metric[field] for metric in group if metric[field] is not None]
            summary[name] = {
                "score": round(sum(values) / len(values), 4) if values else None,
                "scoredCaseCount": len(values),
                "unscoredCaseCount": len(group) - len(values),
            }
        by_k[str(k)] = summary
    return {"aggregation": "macro_mean_per_case", "byK": by_k}

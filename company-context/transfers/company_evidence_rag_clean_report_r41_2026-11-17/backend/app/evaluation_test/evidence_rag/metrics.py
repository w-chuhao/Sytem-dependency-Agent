"""Reviewed passage precision and literal coverage, independent of retrieval scores."""

from math import log2
from typing import Any

from .diagnostics import phrase_coverage


def validate_relevance_judgments(case: dict[str, Any]) -> None:
    """Missing labels are allowed; ambiguous or conflicting labels are not."""
    if not isinstance(case.get("relevanceJudgmentsComplete", False), bool):
        raise ValueError("relevanceJudgmentsComplete must be a boolean.")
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


METRIC_NAMES = (
    "precisionAtK", "retrievedPhraseCoverageAtK", "answerHitAtK",
    "answerReciprocalRankAtK", "sourceHitAtK", "chunkHitAtK",
    "citationHitAtK", "passageReciprocalRankAtK", "recallAtK", "ndcgAtK",
)


def reference_metrics(case: dict[str, Any], labels: list[dict[str, Any]], k: int) -> dict[str, Any]:
    """Conservative binary recall/NDCG require a complete reviewed reference set."""
    positives = sum(item["relevant"] for item in case.get("relevanceJudgments", []))
    status = (
        "not_applicable" if case.get("expectedOutcome") == "insufficient_evidence" else
        "incomplete_reference_set" if not case.get("relevanceJudgmentsComplete", False) else
        "no_relevant_reference" if not positives else
        "incomplete_labels" if any(row["relevant"] is None for row in labels) else "scored"
    )
    recall = ndcg = None
    if status == "scored":
        ranks = [rank for rank, row in enumerate(labels, 1) if row["relevant"] and not row["duplicate"]]
        recall = round(len(ranks) / positives, 4)
        ideal = sum(1 / log2(rank + 1) for rank in range(1, min(k, positives) + 1))
        ndcg = round(sum(1 / log2(rank + 1) for rank in ranks) / ideal, 4)
    return {"recallAtK": {"score": recall, "status": status},
            "ndcgAtK": {"score": ndcg, "status": status}}


def reviewed_precision(case: dict[str, Any], evidence: list[dict[str, Any]], k: int) -> dict[str, Any]:
    """Score reviewed IDs without reading passage text; missing labels stay unscored."""
    evidence = evidence[:k]
    labels = passage_judgments(case, evidence)
    is_answer = case.get("expectedOutcome") != "insufficient_evidence"
    unjudged = sum(item["relevant"] is None for item in labels)
    relevant = sum(item["relevant"] is True and not item["duplicate"] for item in labels)
    status = (
        "not_applicable" if not is_answer else
        "unlabelled" if "relevanceJudgments" not in case else
        "incomplete_labels" if unjudged else "scored"
    )
    scoreable = status == "scored"
    return {
        "k": k, "score": round(relevant / k, 4) if scoreable else None,
        "status": status, "relevantChunks": relevant,
        "returnedChunks": len(evidence), "unjudgedChunks": unjudged,
        "duplicateChunks": sum(row["duplicate"] for row in labels),
        "precisionAmongReturned": round(relevant / len(evidence), 4) if scoreable and evidence else None,
    }


def evaluate_metrics(case: dict[str, Any], evidence: list[dict[str, Any]], k: int) -> dict[str, Any]:
    """Score a result prefix; missing reference labels are never implicit hits."""
    evidence = evidence[:k]
    labels = passage_judgments(case, evidence)
    is_answer = case.get("expectedOutcome") != "insufficient_evidence"
    precision = reviewed_precision(case, evidence, k)
    status = precision["status"]
    scoreable = status == "scored"
    spans = (case.get("expectedAnswerSpans") or []) if is_answer else []
    texts = [str(item.get("text") or "") for item in evidence]
    coverage = phrase_coverage(texts, spans)
    first_complete = next(
        (rank for rank in range(1, len(texts) + 1)
         if phrase_coverage(texts[:rank], spans)["score"] == 1), None
    )
    first_relevant = next((i for i, row in enumerate(labels, 1) if row["relevant"] is True), None)
    sources = {str(item.get("sourceId") or "") for item in evidence}
    chunks = {str(item.get("chunkId") or "") for item in evidence}
    citations = {(str(item.get("sourceId") or ""), str(item.get("chunkId") or "")) for item in evidence}
    expected_citations = {
        (str(item["sourceId"]), str(item["chunkId"])) for item in case.get("expectedCitations") or []
    }
    return {
        "precisionAtK": precision,
        **reference_metrics(case, labels, k),
        "retrievedPhraseCoverageAtK": {"k": k, **coverage},
        "answerHitAtK": {"score": int(coverage["score"] == 1) if coverage["score"] is not None else None},
        "firstCompleteAnswerRank": first_complete,
        "answerReciprocalRankAtK": {
            "score": round(1 / first_complete, 4) if first_complete else 0.0 if spans else None
        },
        "sourceHitAtK": _id_hit(case.get("expectedSourceIds") or [], sources, is_answer),
        "chunkHitAtK": _id_hit(case.get("expectedChunkIds") or [], chunks, is_answer),
        "citationHitAtK": _id_hit(expected_citations, citations, is_answer),
        "passageReciprocalRankAtK": {
            "score": round(1 / first_relevant, 4) if scoreable and first_relevant else 0.0 if scoreable else None,
            "status": status,
        },
    }


def _id_hit(expected, returned: set, applicable: bool) -> dict[str, Any]:
    """ID metrics mean any reviewed expected item was returned, not corpus recall."""
    return {
        "score": int(bool(set(expected) & returned)) if expected and applicable else None,
        "status": "not_applicable" if not applicable else "scored" if expected else "unlabelled",
    }


def summarize_metrics(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Macro-average comparable cases and expose each metric's denominator."""
    by_k = {}
    cutoffs = sorted({int(k) for result in results for k in result["metricsByK"]})
    for k in cutoffs:
        group = [result["metricsByK"][str(k)] for result in results if str(k) in result["metricsByK"]]
        summary = {"caseCount": len(group)}
        for name in METRIC_NAMES:
            scored = [metric[name]["score"] for metric in group if metric[name]["score"] is not None]
            summary[name] = {
                "score": round(sum(scored) / len(scored), 4) if scored else None,
                "scoredCaseCount": len(scored), "unscoredCaseCount": len(group) - len(scored),
            }
        by_k[str(k)] = summary
    return {"aggregation": "macro_mean_per_case", "byK": by_k}

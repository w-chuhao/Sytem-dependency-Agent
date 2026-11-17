"""Small report views over scored results; presentation never changes coverage."""

from typing import Any

from .expansion import compact_expansion
from .metrics import METRIC_NAMES, summarize_metrics


def additional_summary(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Expose new reference metrics and reviewed MRR with their own denominators."""
    completed = [row for row in results if row["status"] == "completed"]
    groups = summarize_metrics(completed)["byK"]
    return {
        output: {k: group[metric] for k, group in groups.items()}
        for output, metric in (("recallAtK", "recallAtK"), ("ndcgAtK", "ndcgAtK"),
                               ("passageMrrAtK", "passageReciprocalRankAtK"))
    }


def detailed_result(result: dict[str, Any]) -> dict[str, Any]:
    """Keep case metrics first and display each additional cited child only once."""
    view = {key: result[key] for key in (
        "caseId", "question", "retrievalQuery", "scopeId", "configuredSystemIds", "appliedFilters",
        "expectedAnswerSpans", "status",
    )}
    view["metricsByK"] = {}
    if result["status"] == "error":
        return {**view, "error": result["error"]}
    rank = result["firstCompleteAnswerRank"]
    view.update(outcome="inspection" if result["expectedOutcome"] == "insufficient_evidence"
                else "hit" if rank is not None else "miss",
                firstCompleteAnswerRank=rank, phraseCoverage=result["phraseCoverage"],
                searchBackend=result["searchBackend"], fallbackUsed=result["fallbackUsed"],
                searchLatencyMs=result["searchLatencyMs"])
    for k, metrics in result["metricsByK"].items():
        scores = {name: metrics[name]["score"] for name in METRIC_NAMES}
        reasons = {name: metrics[name].get("status", "not_applicable")
                   for name in METRIC_NAMES if metrics[name]["score"] is None}
        if reasons:
            scores["unscoredReasons"] = reasons
        view["metricsByK"][k] = scores
    if "aiPrecision" in result:
        view["aiPrecision"] = result["aiPrecision"]
    expansion = result.get("contextExpansion")
    if expansion is not None:
        view["contextExpansion"] = {**compact_expansion(expansion), "latencyMs": expansion["latencyMs"]}
        # Retain actionable failures without repeating step payloads or parent text.
        errors = [{key: step[key] for key in ("step", "anchorRank", "sourceId", "anchorChunkId", "error")}
                  for step in expansion["steps"] if step["status"] == "error"]
        if errors:
            view["contextExpansion"]["errors"] = errors
    view["retrievedTopK"] = [_passage(row) for row in result["retrievedTopK"]]
    seen = {(row.get("sourceId"), row.get("chunkId")) for row in result["retrievedTopK"]}
    extra = []
    for step in (expansion or {}).get("steps", []):
        for row in step["results"]:
            identity = (row.get("sourceId"), row.get("chunkId"))
            if step["status"] == "completed" and row.get("citation") and identity not in seen:
                seen.add(identity)
                extra.append(_passage(row))
    view["expandedPassages"] = extra
    return view


def _passage(row: dict[str, Any]) -> dict[str, Any]:
    return {"sourceId": row.get("sourceId"), "chunkId": row.get("chunkId"), "text": str(row.get("text") or "")}

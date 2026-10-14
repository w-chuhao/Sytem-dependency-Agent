"""Reviewed passage precision and literal coverage, independent of retrieval scores."""

from typing import Any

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


def _coverage(texts: list[str], spans: list[str]) -> dict[str, Any]:
    # Match inside individual passages: concatenation can invent a phrase across
    # unrelated chunk boundaries. Count a repeated reference phrase only once.
    unique = {}
    for span in spans:
        normalized = " ".join(str(span).casefold().split())
        if normalized:
            unique.setdefault(normalized, str(span))
    normalized_texts = [" ".join(text.casefold().split()) for text in texts]
    matched, missing = [], []
    for phrase, original in unique.items():
        (matched if any(phrase in text for text in normalized_texts) else missing).append(original)
    return {
        "score": round(len(matched) / len(unique), 4) if unique else None,
        "matchedAnswerSpans": matched,
        "missingAnswerSpans": missing,
        "matchedAnswerSpanCount": len(matched),
        "expectedAnswerSpanCount": len(unique),
        "method": "normalized_literal_phrase_match",
    }


def evaluate_metrics(
    case: dict[str, Any], evidence: list[dict[str, Any]], generation: dict[str, str], k: int,
) -> dict[str, Any]:
    """Keep fixed-K precision separate from returned-set precision and coverage."""
    evidence = evidence[:k]
    labels = passage_judgments(case, evidence)
    is_answer = case.get("expectedOutcome") != "insufficient_evidence"
    labelled = "relevanceJudgments" in case
    unjudged = sum(item["relevant"] is None for item in labels)
    relevant = sum(item["relevant"] is True and not item["duplicate"] for item in labels)
    status = (
        "not_applicable" if not is_answer else
        "unlabelled" if not labelled else
        "incomplete_labels" if unjudged else "scored"
    )
    scoreable = status == "scored"
    spans = case.get("expectedAnswerSpans") or []
    texts = [str(item.get("text") or "") for item in evidence]
    generated = _coverage([generation.get("answer") or ""], spans)
    if generation.get("status") != "ok":
        generated["score"] = None
    generated["generationStatus"] = generation.get("status")
    first_relevant = next((i for i, row in enumerate(labels, 1) if row["relevant"] is True), None)
    return {
        "precisionAtK": {
            "k": k, "score": round(relevant / k, 4) if scoreable else None,
            "status": status, "relevantChunks": relevant,
            "returnedChunks": len(evidence), "unjudgedChunks": unjudged,
            "duplicateChunks": sum(row["duplicate"] for row in labels),
            "precisionAmongReturned": round(relevant / len(evidence), 4) if scoreable and evidence else None,
        },
        "retrievedPhraseCoverageAtK": {"k": k, **_coverage(texts, spans)},
        "generationContextPhraseCoverage": _coverage(texts[:1], spans),
        "generatedAnswerPhraseCoverage": generated,
        "passageReciprocalRankAtK": round(1 / first_relevant, 4) if scoreable and first_relevant else 0.0 if scoreable else None,
    }


def summarize_metrics(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Macro-average comparable cases and expose every metric's denominator."""
    metrics = [result["metrics"] for result in results if "metrics" in result]
    by_k = {}
    for k in sorted({metric["precisionAtK"]["k"] for metric in metrics}):
        group = [metric for metric in metrics if metric["precisionAtK"]["k"] == k]
        summary = {"caseCount": len(group)}
        for name in (
            "precisionAtK", "retrievedPhraseCoverageAtK", "generationContextPhraseCoverage",
            "generatedAnswerPhraseCoverage", "passageReciprocalRankAtK",
        ):
            values = [metric[name].get("score") if isinstance(metric[name], dict) else metric[name] for metric in group]
            scored = [value for value in values if value is not None]
            summary[name] = {
                "score": round(sum(scored) / len(scored), 4) if scored else None,
                "scoredCaseCount": len(scored), "unscoredCaseCount": len(group) - len(scored),
            }
        by_k[str(k)] = summary
    return {"aggregation": "macro_mean_per_case", "byK": by_k}

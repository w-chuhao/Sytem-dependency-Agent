"""Compact macro scores with separate human and model judgment denominators."""


def _mean(values):
    return round(sum(values) / len(values), 4) if values else None


def _precision_summary(answers: list[dict], field: str, limit: int) -> dict:
    metrics = [row.get(field) or {"score": None, "status": "unlabelled"} for row in answers]
    scored = [row["score"] for row in metrics if row["score"] is not None]
    return {
        "k": limit, "score": _mean(scored), "scoredCaseCount": len(scored),
        "unscoredCaseCount": len(metrics) - len(scored),
        "uncertainCaseCount": sum(row["status"] == "uncertain" for row in metrics),
        "errorCaseCount": sum(row["status"] == "error" for row in metrics),
    }


def summarize_answer_metrics(results: list[dict], limit: int) -> dict:
    """Exclude execution errors/negatives, never merge AI labels into human truth."""
    answers = [row for row in results if row["status"] == "completed"
               and row["expectedOutcome"] != "insufficient_evidence"]
    summary = {
        "scoredAnswerCases": len(answers),
        "coverage": _mean([row["phraseCoverage"] for row in answers]),
        "answerMrr": _mean([row["answerReciprocalRank"] for row in answers]),
        "reviewedPrecisionAtK": _precision_summary(answers, "reviewedPrecision", limit),
    }
    if any("aiPrecision" in row for row in results):
        summary["aiPrecisionAtK"] = _precision_summary(answers, "aiPrecision", limit)
    return summary

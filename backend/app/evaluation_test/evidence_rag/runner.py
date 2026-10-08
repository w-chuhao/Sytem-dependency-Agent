"""Command-line runner and report formatting for private evidence-RAG evaluation."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ...services.evidence import EvidenceService
from .cases import DocumentOnlyAnswerGenerator, evaluate_case, load_cases, summarize_retrieval_metrics
from .diagnostics import answer_coverage


DEFAULT_CASES_PATH = Path(__file__).with_name("evaluation_cases.json")
DEFAULT_SCOPE_ID = "default-team"


def run_evaluation(
    *,
    case_path: Path,
    scope_id: str | None = None,
    retrieval_limit: int = 5,
) -> dict[str, Any]:
    """Run the private benchmark and return a serializable comparison report."""
    payload = load_cases(case_path, require_filled=True)
    resolved_scope = str(scope_id or payload.get("scopeId") or DEFAULT_SCOPE_ID).strip()
    service = EvidenceService()
    answer_generator = DocumentOnlyAnswerGenerator()
    evaluated = [
        evaluate_case(
            service,
            case,
            scope_id=resolved_scope,
            answer_generator=answer_generator,
            limit=max(1, min(20, int(retrieval_limit))),
        )
        for case in payload["cases"]
    ]
    return {
        "datasetName": payload.get("datasetName", ""),
        "datasetVersion": payload.get("datasetVersion", ""),
        "scopeId": resolved_scope,
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "summary": summarize_results(evaluated),
        "results": [compact_result(result) for result in evaluated],
    }


def summarize_results(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Produce stable answer and top-K retrieval metrics."""
    answer_results = [result for result in results if result["expectedOutcome"] != "insufficient_evidence"]
    negative_results = [result for result in results if result["expectedOutcome"] == "insufficient_evidence"]
    total_spans = sum(int(result.get("expectedAnswerSpanCount", 0)) for result in answer_results)
    return {
        "totalCases": len(results),
        "passedCases": sum(bool(result["passed"]) for result in results),
        "failedCases": sum(not result["passed"] for result in results),
        "passRate": _ratio(sum(bool(result["passed"]) for result in results), len(results)),
        "answerCaseCount": len(answer_results),
        **summarize_retrieval_metrics(results),
        "answerSpanCoverage": _ratio(
            sum(int(result.get("matchedAnswerSpanCount", 0)) for result in answer_results),
            total_spans,
        ),
        "insufficientEvidenceCaseCount": len(negative_results),
        "insufficientEvidenceAccuracy": _ratio(
            sum(bool(result["passed"]) for result in negative_results),
            len(negative_results),
        ),
    }


def compact_result(result: dict[str, Any]) -> dict[str, Any]:
    """Keep Rank 1 answer context and compact top-K ranking diagnostics."""
    evidence = (result.get("retrievedEvidence") or [None])[0]
    expected_answer = [
        item.get("expectedSpan")
        for item in result.get("answerSpanDiagnostics") or []
        if item.get("expectedSpan")
    ]
    generation = result.get("generation") or {}
    rank_one = evidence if isinstance(evidence, dict) else {}
    top_k = [
        _compact_ranked_result(item, expected_answer)
        for item in result.get("retrievedEvidence") or []
    ]
    compact = {
        "caseId": result["caseId"],
        "passed": bool(result["passed"]),
        "question": result.get("question") or "",
        "retrievalQuery": result.get("retrievalQuery") or result.get("question") or "",
        "appliedFilters": result.get("appliedFilters") or {},
        "expectedAnswer": expected_answer,
        "expectedSourceRank": result.get("expectedSourceRank"),
        "reciprocalRank": result.get("reciprocalRank"),
        "returnedSourceId": rank_one.get("sourceId") or None,
        "semanticScore": rank_one.get("semanticScore"),
        "lexicalScore": rank_one.get("lexicalScore"),
        "hybridScore": rank_one.get("hybridScore"),
        "retrievedRank1": _compact_rank_one(evidence),
        "retrievedTopK": top_k,
        "firstFullAnswerRank": next(
            (item["rank"] for item in top_k if item["answerCoverage"] == "full"), None
        ),
        "retrievalPassed": result.get("retrievalPassed"),
        "generationPassed": result.get("generationPassed"),
        "generatedAnswerCoverage": answer_coverage(generation.get("answer") or "", expected_answer),
        "generatedAnswer": generation.get("answer") or "",
    }
    if result.get("reason"):
        compact["reason"] = result["reason"]
    if generation.get("status") == "failed":
        compact["generationError"] = generation.get("error") or "Unknown model error."
    return compact


def format_console_report(report: dict[str, Any]) -> str:
    """Render a readable benchmark summary and Rank-1 answer comparison."""
    summary = report["summary"]
    lines = [
        f"Evidence RAG benchmark: {summary['passedCases']}/{summary['totalCases']} passed "
        f"({summary['passRate'] or 0:.1%})",
        "Retrieval: "
        f"R@1={_format_metric(summary.get('answerSourceRecallAt1'))}, "
        f"R@3={_format_metric(summary.get('answerSourceRecallAt3'))}, "
        f"R@5={_format_metric(summary.get('answerSourceRecallAt5'))}, "
        f"MRR={_format_metric(summary.get('meanReciprocalRank'))}",
    ]
    for result in report["results"]:
        status = "PASS" if result["passed"] else "FAIL"
        expected = "; ".join(result["expectedAnswer"]) or "insufficient evidence"
        lines.extend(["", f"{status} {result['caseId']}", f"  Question: {result['question']}", f"  Expected: {expected}"])
        if result.get("retrievalQuery") != result.get("question"):
            lines.append(f"  Retrieval query: {result['retrievalQuery']}")
        if result.get("appliedFilters"):
            lines.append(f"  Filters: {result['appliedFilters']}")
        if result.get("expectedSourceRank") is not None:
            lines.append(f"  Expected source rank: {result['expectedSourceRank']}")
        _append_rank_one(lines, result.get("retrievedRank1"))
        for item in result.get("retrievedTopK") or []:
            lines.append(
                f"  Rank {item['rank']}: answer={item['answerCoverage']} "
                f"({item['matchedAnswerSpanCount']}/{item['expectedAnswerSpanCount']} phrases), "
                f"characters={item['textCharacterCount']}, source={item['sourceId']}, "
                f"chunk={item['chunkId']}"
            )
            if item["matchedAnswerSpans"]:
                lines.append(f"    Found: {'; '.join(item['matchedAnswerSpans'])}")
            if item["missingAnswerSpans"]:
                lines.append(f"    Missing: {'; '.join(item['missingAnswerSpans'])}")
        coverage = result.get("generatedAnswerCoverage") or {}
        lines.append(
            f"  Checks: retrieval assertions={result.get('retrievalPassed')}, "
            f"generated answer phrases={result.get('generationPassed')}"
        )
        if coverage.get("missingAnswerSpans"):
            lines.append(f"  Missing from generated answer: {'; '.join(coverage['missingAnswerSpans'])}")
        lines.append(f"  Generated: {result['generatedAnswer'] or '[no answer generated]'}")
        if result.get("reason"):
            lines.append(f"  Reason: {result['reason']}")
    return "\n".join(lines)


def write_report(report: dict[str, Any], path: Path | None) -> Path | None:
    if path is None:
        return None
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return path


def main() -> int:
    case_path = Path(os.getenv("EVIDENCE_RAG_EVALUATION_CASES") or DEFAULT_CASES_PATH)
    scope_id = os.getenv("EVIDENCE_RAG_EVALUATION_SCOPE") or None
    retrieval_limit = int(os.getenv("EVIDENCE_RAG_EVALUATION_LIMIT") or "5")
    report = run_evaluation(case_path=case_path, scope_id=scope_id, retrieval_limit=retrieval_limit)
    report_path_text = os.getenv("EVIDENCE_RAG_EVALUATION_REPORT", "").strip()
    write_report(report, Path(report_path_text) if report_path_text else None)
    print(format_console_report(report))
    return 1 if report["summary"]["failedCases"] else 0


def _ratio(numerator: int, denominator: int) -> float | None:
    return round(numerator / denominator, 4) if denominator else None


def _compact_rank_one(evidence: Any) -> dict[str, Any] | None:
    if not isinstance(evidence, dict):
        return None
    return {
        "sourceId": evidence.get("sourceId") or "",
        "chunkId": evidence.get("chunkId") or "",
        "filename": evidence.get("filename") or "",
        "citation": evidence.get("citation") or "",
        "section": evidence.get("section") or "",
        "text": evidence.get("text") or "",
        "scores": {
            "semantic": evidence.get("semanticScore"),
            "lexical": evidence.get("lexicalScore"),
            "hybrid": evidence.get("hybridScore"),
        },
    }


def _compact_ranked_result(evidence: dict[str, Any], expected_answer: list[Any]) -> dict[str, Any]:
    return {
        "rank": evidence.get("rank"),
        "sourceId": evidence.get("sourceId") or "",
        "chunkId": evidence.get("chunkId") or "",
        "citation": evidence.get("citation") or "",
        "semanticScore": evidence.get("semanticScore"),
        "lexicalScore": evidence.get("lexicalScore"),
        "hybridScore": evidence.get("hybridScore"),
        "section": evidence.get("section") or "",
        "text": evidence.get("text") or "",
        **answer_coverage(evidence.get("text") or "", expected_answer),
    }


def _append_rank_one(lines: list[str], evidence: dict[str, Any] | None) -> None:
    if evidence is None:
        lines.append("  Returned source ID: none")
        lines.append("  Scores: semantic=unavailable, lexical=unavailable, hybrid=unavailable")
        lines.append("  Retrieved Rank 1: none")
        return
    source = evidence.get("citation") or evidence.get("filename") or evidence.get("sourceId") or "unknown source"
    section = evidence.get("section") or ""
    scores = evidence.get("scores") or {}
    score_text = ", ".join(
        f"{name}={value:.3f}" for name, value in scores.items() if isinstance(value, (float, int))
    ) or "unavailable"
    text = " ".join(str(evidence.get("text") or "").split()) or "[empty text]"
    lines.append(f"  Returned source ID: {evidence.get('sourceId') or 'none'}")
    lines.append(f"  Retrieved from: {source}{f' | {section}' if section else ''}")
    lines.append(f"  Scores: {score_text}")
    lines.append(f"  Retrieved Rank 1: {text}")


def _format_metric(value: Any) -> str:
    return f"{value:.3f}" if isinstance(value, (float, int)) else "n/a"


if __name__ == "__main__":
    raise SystemExit(main())

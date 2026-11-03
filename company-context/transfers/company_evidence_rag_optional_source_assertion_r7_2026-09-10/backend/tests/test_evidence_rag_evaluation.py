"""Validation and opt-in live execution for user-authored evidence-RAG cases."""

import json
import os
from pathlib import Path
from datetime import datetime, timezone
from typing import Any

import pytest

try:  # Container image: /app is the Python package root.
    from app.evaluation_test.evidence_rag import evaluate_case, load_cases
    from app.services.evidence import EvidenceService
except ModuleNotFoundError:  # Repository-root pytest: backend is the package root.
    from backend.app.evaluation_test.evidence_rag import evaluate_case, load_cases
    from backend.app.services.evidence import EvidenceService


EVALUATION_DIR = Path(__file__).resolve().parents[1] / "app" / "evaluation_test" / "evidence_rag"
DEFAULT_CASES_PATH = EVALUATION_DIR / "evaluation_cases.json"
SAMPLE_CASES_PATH = EVALUATION_DIR / "evaluation_cases.sample.json"
DEFAULT_SCOPE_ID = "default-team"


def test_sample_evidence_rag_cases_have_a_valid_contract():
    """Keep the checked-in placeholder-only sample useful without running retrieval."""
    payload = load_cases(SAMPLE_CASES_PATH)

    assert len(payload["cases"]) >= 6
    assert all(case["systemIds"] == [] for case in payload["cases"])


def test_evidence_rag_answer_case_can_omit_chunk_and_citation_assertions():
    class RetrievalService:
        def search(self, **_kwargs):
            return [{
                "sourceId": "source-1",
                "chunkId": "chunk-1",
                "text": "Increase retry timeout to 30 seconds.",
                "systemIds": ["payments-api", "postgres-primary"],
            }]

    case = {
        "caseId": "source-and-span-only",
        "question": "What mitigation is recommended?",
        "expectedOutcome": "answer",
        "systemIds": [],
        "filters": {},
        "conversationHistory": [],
        "expectedSourceIds": ["source-1"],
        "expectedChunkIds": [],
        "expectedAnswerSpans": ["Increase retry timeout to 30 seconds."],
        "expectedCitations": [],
    }

    result = evaluate_case(RetrievalService(), case, scope_id="team-a")

    assert result["passed"] is True
    assert result["returnedSystemIds"] == ["payments-api", "postgres-primary"]


def test_evidence_rag_answer_case_can_omit_source_assertion_and_report_returned_source():
    class RetrievalService:
        def search(self, **_kwargs):
            return [{
                "sourceId": "source-discovered-during-evaluation",
                "chunkId": "chunk-1",
                "text": "Increase retry timeout to 30 seconds.",
                "systemIds": ["payments-api"],
            }]

    case = {
        "caseId": "answer-with-discovered-source",
        "question": "What mitigation is recommended?",
        "expectedOutcome": "answer",
        "systemIds": [],
        "filters": {},
        "conversationHistory": [],
        "expectedSourceIds": [],
        "expectedChunkIds": [],
        "expectedAnswerSpans": ["Increase retry timeout to 30 seconds."],
        "expectedCitations": [],
    }

    result = evaluate_case(RetrievalService(), case, scope_id="team-a")

    assert result["passed"] is True
    assert result["sourceAssertionProvided"] is False
    assert result["returnedSourceIds"] == ["source-discovered-during-evaluation"]


def test_filled_evidence_rag_cases_against_live_retrieval(capsys: pytest.CaptureFixture[str]):
    """Run only when explicitly enabled because it calls Postgres and embeddings."""
    if os.getenv("RUN_EVIDENCE_RAG_EVALUATION") != "1":
        pytest.skip("Set RUN_EVIDENCE_RAG_EVALUATION=1 to run filled evidence-RAG cases live.")

    case_path = Path(os.getenv("EVIDENCE_RAG_EVALUATION_CASES") or DEFAULT_CASES_PATH)
    payload = load_cases(case_path, require_filled=True)
    scope_id = str(os.getenv("EVIDENCE_RAG_EVALUATION_SCOPE") or payload.get("scopeId") or DEFAULT_SCOPE_ID).strip()

    service = EvidenceService()
    results = [
        evaluate_case(service, case, scope_id=scope_id)
        for case in payload["cases"]
    ]
    report = {
        "datasetName": payload.get("datasetName", ""),
        "datasetVersion": payload.get("datasetVersion", ""),
        "scopeId": scope_id,
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "summary": _summarize(results),
        "results": results,
    }
    report_path = _write_report(report)
    with capsys.disabled():
        print(_format_console_report(report))
    failures = [result for result in results if not result["passed"]]
    capsys.readouterr()
    if failures:
        pytest.fail(_failure_message(report, report_path))


def _summarize(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Produce stable before/after metrics from the retrieval-only benchmark."""
    answer_results = [result for result in results if result["expectedOutcome"] != "insufficient_evidence"]
    source_labeled_answers = [result for result in answer_results if result.get("sourceAssertionProvided")]
    negative_results = [result for result in results if result["expectedOutcome"] == "insufficient_evidence"]
    total_spans = sum(int(result.get("expectedAnswerSpanCount", 0)) for result in answer_results)
    return {
        "totalCases": len(results),
        "passedCases": sum(bool(result["passed"]) for result in results),
        "failedCases": sum(not result["passed"] for result in results),
        "passRate": _ratio(sum(bool(result["passed"]) for result in results), len(results)),
        "answerCaseCount": len(answer_results),
        "sourceLabeledAnswerCaseCount": len(source_labeled_answers),
        "answerSourceRecallAt10": _ratio(
            sum(not result.get("missingSourceIds", []) for result in source_labeled_answers),
            len(source_labeled_answers),
        ),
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


def _ratio(numerator: int, denominator: int) -> float | None:
    return round(numerator / denominator, 4) if denominator else None


def _write_report(report: dict[str, Any]) -> Path | None:
    """Persist a comparison artifact only when the caller explicitly chooses a path."""
    report_path = os.getenv("EVIDENCE_RAG_EVALUATION_REPORT", "").strip()
    if not report_path:
        return None
    path = Path(report_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return path


def _failure_message(report: dict[str, Any], report_path: Path | None) -> str:
    """Keep pytest failures short; the detailed case report is already printed or saved."""
    failed_case_ids = [result["caseId"] for result in report["results"] if not result["passed"]]
    preview = ", ".join(failed_case_ids[:12])
    if len(failed_case_ids) > 12:
        preview += f", … (+{len(failed_case_ids) - 12} more)"
    summary = report["summary"]
    report_hint = (
        f" Full details: {report_path}."
        if report_path
        else " Set EVIDENCE_RAG_EVALUATION_REPORT to save the full JSON report."
    )
    return (
        f"Evidence RAG benchmark: {summary['passedCases']}/{summary['totalCases']} cases passed. "
        f"Failed: {preview}.{report_hint}"
    )


def _format_console_report(report: dict[str, Any]) -> str:
    """Print a readable case-by-case result even when pytest captures normal output."""
    summary = report["summary"]
    lines = [
        "Evidence RAG benchmark",
        f"Passed: {summary['passedCases']}/{summary['totalCases']} ({summary['passRate'] or 0:.1%})",
        f"Source recall@10: {summary['answerSourceRecallAt10'] or 0:.1%} | "
        f"Answer-span coverage: {summary['answerSpanCoverage'] or 0:.1%}",
    ]
    for result in report["results"]:
        status = "PASS" if result["passed"] else "FAIL"
        if result["expectedOutcome"] == "insufficient_evidence":
            systems = ", ".join(result["returnedSystemIds"]) or "-"
            lines.append(
                f"{status} {result['caseId']} | systems={systems} | "
                f"{result['reason'] or 'No evidence returned.'}"
            )
            continue
        source_status = (
            "not-asserted"
            if not result.get("sourceAssertionProvided")
            else "matched" if not result["missingSourceIds"] else "missing"
        )
        systems = ", ".join(result["returnedSystemIds"]) or "-"
        lines.append(
            f"{status} {result['caseId']} | source={source_status} | "
            f"answer={result['matchedAnswerSpanCount']}/{result['expectedAnswerSpanCount']} | systems={systems}"
        )
        for span in result["answerSpanDiagnostics"]:
            if span["matched"]:
                continue
            lines.append(
                f"  Missing: {span['expectedSpan']}\n"
                f"  Closest ({span['closestSimilarity']:.1%}): {span['closestRetrievedExcerpt']}"
            )
        if result["systemFilterDiagnosis"]:
            lines.append(f"  Diagnostic: {result['systemFilterDiagnosis']['message']}")
    return "\n".join(lines)

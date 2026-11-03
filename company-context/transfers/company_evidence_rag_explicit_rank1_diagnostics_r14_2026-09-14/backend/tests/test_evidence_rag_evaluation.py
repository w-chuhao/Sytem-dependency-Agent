"""Validation and opt-in live execution for user-authored evidence-RAG cases."""

import json
import os
from pathlib import Path
from datetime import datetime, timezone
from typing import Any

import pytest

try:  # Container image: /app is the Python package root.
    from app.evaluation_test.evidence_rag import DocumentOnlyAnswerGenerator, evaluate_case, load_cases
    from app.services.evidence import EvidenceService
except ModuleNotFoundError:  # Repository-root pytest: backend is the package root.
    from backend.app.evaluation_test.evidence_rag import DocumentOnlyAnswerGenerator, evaluate_case, load_cases
    from backend.app.services.evidence import EvidenceService


BACKEND_ROOT = Path(__file__).resolve().parents[1]
EVALUATION_DIR = BACKEND_ROOT / "app" / "evaluation_test" / "evidence_rag"
if not EVALUATION_DIR.is_dir():  # Container image mounts the application package directly at /app.
    EVALUATION_DIR = BACKEND_ROOT / "evaluation_test" / "evidence_rag"
DEFAULT_CASES_PATH = EVALUATION_DIR / "evaluation_cases.json"
DEFAULT_SCOPE_ID = "default-team"


class StaticAnswerGenerator:
    """Avoid live model calls while testing the document-only evaluation contract."""

    def __init__(self, answer: str):
        self.answer = answer

    def generate(self, _question: str, _evidence: dict[str, Any] | None) -> str:
        return self.answer


def test_evidence_rag_cases_have_a_valid_contract():
    """Validate the private live case file when it is available in this environment."""
    if not DEFAULT_CASES_PATH.is_file():
        pytest.skip("The private evaluation_cases.json file is not present in this environment.")
    payload = load_cases(DEFAULT_CASES_PATH)

    assert payload["cases"]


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

    result = evaluate_case(
        RetrievalService(), case, scope_id="team-a",
        answer_generator=StaticAnswerGenerator("Increase retry timeout to 30 seconds. (payment-runbook.docx · Mitigation actions)"),
    )

    assert result["passed"] is True
    assert result["returnedSystemIds"] == ["payments-api", "postgres-primary"]
    assert result["retrievedEvidence"] == [{
        "rank": 1,
        "sourceId": "source-1",
        "chunkId": "chunk-1",
        "citation": "",
        "filename": "",
        "section": "",
        "chunkType": "content",
        "pageNumbers": [],
        "tableNumbers": [],
        "systemIds": ["payments-api", "postgres-primary"],
        "semanticScore": None,
        "lexicalScore": None,
        "hybridScore": None,
        "ranking": {},
        "text": "Increase retry timeout to 30 seconds.",
    }]
    assert result["generation"]["status"] == "ok"
    assert result["generationPassed"] is True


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

    result = evaluate_case(
        RetrievalService(), case, scope_id="team-a",
        answer_generator=StaticAnswerGenerator("Increase retry timeout to 30 seconds."),
    )

    assert result["passed"] is True
    assert result["sourceAssertionProvided"] is False
    assert result["returnedSourceIds"] == ["source-discovered-during-evaluation"]


def test_evidence_rag_legacy_call_without_generator_remains_readable():
    class RetrievalService:
        def search(self, **_kwargs):
            return [{"sourceId": "source-1", "chunkId": "chunk-1", "text": "Retry after 30 seconds.", "systemIds": []}]

    case = {
        "caseId": "legacy-call", "question": "When should we retry?", "expectedOutcome": "answer",
        "systemIds": [], "filters": {}, "conversationHistory": [], "expectedSourceIds": [],
        "expectedChunkIds": [], "expectedAnswerSpans": ["30 seconds"], "expectedCitations": [],
    }

    result = evaluate_case(RetrievalService(), case, scope_id="team-a")

    assert result["passed"] is True
    assert result["generation"]["mode"] == "compatibility_fallback"


def test_compact_report_keeps_only_the_rank_one_comparison():
    result = {
        "caseId": "timeout", "passed": True, "question": "When should we retry?", "reason": "",
        "answerSpanDiagnostics": [{"expectedSpan": "30 seconds"}],
        "retrievedEvidence": [{
            "sourceId": "source-1", "chunkId": "chunk-1", "filename": "runbook.docx",
            "citation": "runbook.docx · Retry", "section": "Retry", "text": "Retry after 30 seconds.",
            "semanticScore": 0.8, "lexicalScore": 0.5, "hybridScore": 0.7,
        }],
        "generation": {"status": "ok", "answer": "Retry after 30 seconds."},
        "retrievalDiagnostics": [{"unused": True}],
    }

    compact = _compact_result(result)

    assert compact == {
        "caseId": "timeout", "passed": True, "question": "When should we retry?",
        "expectedAnswer": ["30 seconds"],
        "returnedSourceId": "source-1",
        "semanticScore": 0.8,
        "lexicalScore": 0.5,
        "hybridScore": 0.7,
        "retrievedRank1": {
            "sourceId": "source-1", "chunkId": "chunk-1", "filename": "runbook.docx",
            "citation": "runbook.docx · Retry", "section": "Retry", "text": "Retry after 30 seconds.",
            "scores": {"semantic": 0.8, "lexical": 0.5, "hybrid": 0.7},
        },
        "generatedAnswer": "Retry after 30 seconds.",
    }

    output = _format_console_report({
        "summary": {"passedCases": 1, "totalCases": 1, "passRate": 1.0},
        "results": [compact],
    })
    assert "Expected: 30 seconds" in output
    assert "Returned source ID: source-1" in output
    assert "Retrieved from: runbook.docx · Retry | Retry" in output
    assert "Retrieved Rank 1: Retry after 30 seconds." in output
    assert "semantic=0.800, lexical=0.500, hybrid=0.700" in output
    assert "retrievalDiagnostics" not in output


def test_compact_report_exposes_empty_rank_one_diagnostics():
    compact = _compact_result({
        "caseId": "missing", "passed": False, "question": "Who owns APS?",
        "answerSpanDiagnostics": [{"expectedSpan": "Platform Team"}],
        "retrievedEvidence": [],
        "generation": {"status": "ok", "answer": "The uploaded evidence does not contain the answer."},
        "reason": "Missing sources: source-1",
    })

    assert compact["returnedSourceId"] is None
    assert compact["semanticScore"] is None
    assert compact["lexicalScore"] is None
    assert compact["hybridScore"] is None

    output = _format_console_report({
        "summary": {"passedCases": 0, "totalCases": 1, "passRate": 0.0},
        "results": [compact],
    })
    assert "Returned source ID: none" in output
    assert "semantic=unavailable, lexical=unavailable, hybrid=unavailable" in output


def test_filled_evidence_rag_cases_against_live_retrieval(capsys: pytest.CaptureFixture[str]):
    """Run only when explicitly enabled because it calls Postgres and embeddings."""
    if os.getenv("RUN_EVIDENCE_RAG_EVALUATION") != "1":
        pytest.skip("Set RUN_EVIDENCE_RAG_EVALUATION=1 to run filled evidence-RAG cases live.")

    case_path = Path(os.getenv("EVIDENCE_RAG_EVALUATION_CASES") or DEFAULT_CASES_PATH)
    payload = load_cases(case_path, require_filled=True)
    scope_id = str(os.getenv("EVIDENCE_RAG_EVALUATION_SCOPE") or payload.get("scopeId") or DEFAULT_SCOPE_ID).strip()

    service = EvidenceService()
    answer_generator = DocumentOnlyAnswerGenerator()
    evaluated_results = [
        evaluate_case(service, case, scope_id=scope_id, answer_generator=answer_generator)
        for case in payload["cases"]
    ]
    report = {
        "datasetName": payload.get("datasetName", ""),
        "datasetVersion": payload.get("datasetVersion", ""),
        "scopeId": scope_id,
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "summary": _summarize(evaluated_results),
        "results": [_compact_result(result) for result in evaluated_results],
    }
    report_path = _write_report(report)
    with capsys.disabled():
        print(_format_console_report(report))
    failures = [result for result in evaluated_results if not result["passed"]]
    capsys.readouterr()
    if failures:
        pytest.fail(_failure_message(report, report_path))


def _summarize(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Produce stable before/after metrics for the top-one document-answer benchmark."""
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
        "answerSourceRecallAt1": _ratio(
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


def _compact_result(result: dict[str, Any]) -> dict[str, Any]:
    """Keep the saved report centered on the expected-versus-actual comparison."""
    evidence = (result.get("retrievedEvidence") or [None])[0]
    expected_answer = [
        diagnostic.get("expectedSpan")
        for diagnostic in result.get("answerSpanDiagnostics") or []
        if diagnostic.get("expectedSpan")
    ]
    generation = result.get("generation") or {}
    rank_one = evidence if isinstance(evidence, dict) else {}
    compact = {
        "caseId": result["caseId"],
        "passed": bool(result["passed"]),
        "question": result.get("question") or "",
        "expectedAnswer": expected_answer,
        "returnedSourceId": rank_one.get("sourceId") or None,
        "semanticScore": rank_one.get("semanticScore"),
        "lexicalScore": rank_one.get("lexicalScore"),
        "hybridScore": rank_one.get("hybridScore"),
        "retrievedRank1": _compact_retrieved_evidence(evidence),
        "generatedAnswer": generation.get("answer") or "",
    }
    if result.get("reason"):
        compact["reason"] = result["reason"]
    if generation.get("status") == "failed":
        compact["generationError"] = generation.get("error") or "Unknown model error."
    return compact


def _compact_retrieved_evidence(evidence: Any) -> dict[str, Any] | None:
    """Expose only the first chunk, its origin, and useful ranking scores."""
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
    """Print the expected answer beside the single chunk used for generation."""
    summary = report["summary"]
    lines = [
        f"Evidence RAG benchmark: {summary['passedCases']}/{summary['totalCases']} passed "
        f"({summary['passRate'] or 0:.1%})",
    ]
    for result in report["results"]:
        status = "PASS" if result["passed"] else "FAIL"
        expected = "; ".join(result["expectedAnswer"]) or "insufficient evidence"
        lines.extend([f"", f"{status} {result['caseId']}", f"  Question: {result['question']}", f"  Expected: {expected}"])
        _append_rank_one(lines, result.get("retrievedRank1"))
        lines.append(f"  Generated: {result['generatedAnswer'] or '[no answer generated]'}")
        if result.get("reason"):
            lines.append(f"  Reason: {result['reason']}")
    return "\n".join(lines)


def _append_rank_one(lines: list[str], evidence: dict[str, Any] | None) -> None:
    """Render the one chunk passed into answer generation."""
    if evidence is None:
        lines.append("  Returned source ID: none")
        lines.append("  Scores: semantic=unavailable, lexical=unavailable, hybrid=unavailable")
        lines.append("  Retrieved Rank 1: none")
        return
    source = evidence.get("citation") or evidence.get("filename") or evidence.get("sourceId") or "unknown source"
    section = evidence.get("section") or ""
    scores = evidence.get("scores") or {}
    score_text = ", ".join(
        f"{name}={value:.3f}"
        for name, value in scores.items()
        if isinstance(value, (float, int))
    ) or "unavailable"
    text = " ".join(str(evidence.get("text") or "").split()) or "[empty text]"
    lines.append(f"  Returned source ID: {evidence.get('sourceId') or 'none'}")
    lines.append(f"  Retrieved from: {source}{f' | {section}' if section else ''}")
    lines.append(f"  Scores: {score_text}")
    lines.append(f"  Retrieved Rank 1: {text}")


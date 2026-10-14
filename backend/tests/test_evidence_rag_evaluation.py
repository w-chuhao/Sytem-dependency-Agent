"""Validation and opt-in live execution for user-authored evidence-RAG cases."""

import os
from pathlib import Path
from datetime import datetime, timezone
from typing import Any

import pytest

try:  # Container image: /app is the Python package root.
    from app.evaluation_test.evidence_rag import DocumentOnlyAnswerGenerator, evaluate_case, load_cases, summarize_retrieval_metrics
    from app.evaluation_test.evidence_rag import runner as rag_runner
except ModuleNotFoundError:  # Repository-root pytest: backend is the package root.
    from backend.app.evaluation_test.evidence_rag import DocumentOnlyAnswerGenerator, evaluate_case, load_cases, summarize_retrieval_metrics
    from backend.app.evaluation_test.evidence_rag import runner as rag_runner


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


def test_evidence_rag_uses_standalone_query_filters_and_reports_top_k_rank():
    class RetrievalService:
        def search(self, **kwargs):
            self.kwargs = kwargs
            return [
                {"sourceId": "noise", "chunkId": "chunk-1", "text": "Adjacent context.", "systemIds": []},
                {"sourceId": "expected", "chunkId": "chunk-2", "text": "First mitigation is drain traffic.", "systemIds": ["payments-api"]},
            ]

    case = {
        "caseId": "follow-up", "question": "What is the first step?",
        "standaloneRetrievalQuery": "Payments API PAY-429 first mitigation step",
        "expectedOutcome": "answer", "systemIds": ["payments-api"],
        "filters": {"documentType": "runbook", "lifecycleStatus": "active"},
        "conversationHistory": [{"role": "user", "content": "How should PAY-429 be handled?"}],
        "expectedSourceIds": ["expected"], "expectedChunkIds": [],
        "expectedAnswerSpans": ["drain traffic"], "expectedCitations": [],
    }
    service = RetrievalService()

    result = evaluate_case(
        service, case, scope_id="team-a",
        answer_generator=StaticAnswerGenerator("The first mitigation is to drain traffic."), limit=5,
    )

    assert service.kwargs["query"] == case["standaloneRetrievalQuery"]
    assert service.kwargs["filters"] == case["filters"]
    assert result["retrievalQuery"] == case["standaloneRetrievalQuery"]
    assert result["appliedFilters"] == case["filters"]
    assert result["passed"] is False
    assert result["expectedSourceRank"] == 2
    assert result["sourceHitAt1"] is False
    assert result["sourceHitAt3"] is True
    assert result["reciprocalRank"] == 0.5

    metrics = summarize_retrieval_metrics([result])
    assert metrics["answerSourceRecallAt1"] == 0.0
    assert metrics["answerSourceRecallAt3"] == 1.0
    assert metrics["answerSourceRecallAt5"] == 1.0
    assert metrics["meanReciprocalRank"] == 0.5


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


def test_compact_report_keeps_rank_one_generation_and_top_k_coverage():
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

    compact = rag_runner.compact_result(result)

    assert compact == {
        "caseId": "timeout", "passed": True, "question": "When should we retry?",
        "retrievalQuery": "When should we retry?", "appliedFilters": {},
        "expectedAnswer": ["30 seconds"],
        "expectedSourceRank": None, "reciprocalRank": None,
        "returnedSourceId": "source-1",
        "semanticScore": 0.8,
        "lexicalScore": 0.5,
        "hybridScore": 0.7,
        "retrievedRank1": {
            "sourceId": "source-1", "chunkId": "chunk-1", "filename": "runbook.docx",
            "citation": "runbook.docx · Retry", "section": "Retry", "text": "Retry after 30 seconds.",
            "scores": {"semantic": 0.8, "lexical": 0.5, "hybrid": 0.7},
        },
        "retrievedTopK": [{
            "rank": None, "sourceId": "source-1", "chunkId": "chunk-1",
            "citation": "runbook.docx · Retry", "semanticScore": 0.8,
            "lexicalScore": 0.5, "hybridScore": 0.7,
            "section": "Retry", "text": "Retry after 30 seconds.",
            "answerCoverage": "full", "matchedAnswerSpans": ["30 seconds"],
            "missingAnswerSpans": [], "matchedAnswerSpanCount": 1,
            "expectedAnswerSpanCount": 1, "textCharacterCount": 23,
        }],
        "firstFullAnswerRank": None,
        "retrievalPassed": None, "generationPassed": None,
        "generatedAnswerCoverage": {
            "answerCoverage": "full", "matchedAnswerSpans": ["30 seconds"],
            "missingAnswerSpans": [], "matchedAnswerSpanCount": 1,
            "expectedAnswerSpanCount": 1, "textCharacterCount": 23,
        },
        "generatedAnswer": "Retry after 30 seconds.",
    }

    output = rag_runner.format_console_report({
        "summary": {"passedCases": 1, "totalCases": 1, "passRate": 1.0},
        "results": [compact],
    })
    assert "Expected: 30 seconds" in output
    assert "Returned source ID: source-1" in output
    assert "Retrieved from: runbook.docx · Retry | Retry" in output
    assert "Retrieved Rank 1: Retry after 30 seconds." in output
    assert "semantic=0.800, lexical=0.500, hybrid=0.700" in output
    assert "retrievalDiagnostics" not in output


def test_extra_context_does_not_fail_span_matching_and_generation_miss_is_visible():
    text = "Unrelated background. " * 100 + "Drain traffic, then wait 30 seconds. " + "Other notes. " * 100

    class RetrievalService:
        def search(self, **_kwargs):
            return [{"sourceId": "expected", "chunkId": "c1", "text": text}]

    case = {
        "caseId": "extra-context", "question": "What should I do?", "expectedOutcome": "answer",
        "systemIds": [], "filters": {}, "conversationHistory": [], "expectedSourceIds": ["expected"],
        "expectedChunkIds": [], "expectedCitations": [], "expectedAnswerSpans": ["drain traffic", "30 seconds"],
    }
    hit = evaluate_case(
        RetrievalService(), case, scope_id="team-a", answer_generator=StaticAnswerGenerator(text),
    )
    assert hit["passed"] is True  # Extra surrounding text is not an exact-answer mismatch.
    miss = evaluate_case(
        RetrievalService(), case, scope_id="team-a", answer_generator=StaticAnswerGenerator("Wait half a minute."),
    )
    report = rag_runner.compact_result(miss)
    assert report["passed"] is False
    assert report["retrievalPassed"] is True
    assert report["generationPassed"] is False
    assert report["firstFullAnswerRank"] == 1
    assert report["retrievedTopK"][0]["answerCoverage"] == "full"
    assert report["generatedAnswerCoverage"]["missingAnswerSpans"] == ["drain traffic", "30 seconds"]


def test_top_k_report_distinguishes_wrong_passage_partial_answer_and_full_answer():
    class RetrievalService:
        def search(self, **_kwargs):
            return [
                {"sourceId": "expected", "chunkId": "c1", "text": "Background only."},
                {"sourceId": "expected", "chunkId": "c2", "text": "Drain traffic."},
                {"sourceId": "expected", "chunkId": "c3", "text": "DRAIN  traffic and wait 30 seconds."},
            ]

    case = {
        "caseId": "ranks", "question": "What should I do?", "expectedOutcome": "answer",
        "systemIds": [], "filters": {}, "conversationHistory": [], "expectedSourceIds": ["expected"],
        "expectedChunkIds": [], "expectedCitations": [], "expectedAnswerSpans": ["drain traffic", "30 seconds"],
    }
    result = evaluate_case(
        RetrievalService(), case, scope_id="team-a", answer_generator=StaticAnswerGenerator("Background only."),
    )
    compact = rag_runner.compact_result(result)
    assert compact["passed"] is False  # Rank 3 must not rescue Rank-1 generation.
    assert compact["expectedSourceRank"] == 1
    assert compact["firstFullAnswerRank"] == 3
    assert [item["answerCoverage"] for item in compact["retrievedTopK"]] == ["none", "partial", "full"]
    assert compact["retrievedTopK"][1]["missingAnswerSpans"] == ["30 seconds"]
    assert compact["retrievedTopK"][2]["text"] == "DRAIN  traffic and wait 30 seconds."
    output = rag_runner.format_console_report({
        "summary": {"passedCases": 0, "totalCases": 1, "passRate": 0.0}, "results": [compact],
    })
    assert "Rank 1: answer=none (0/2 phrases)" in output
    assert "Rank 2: answer=partial (1/2 phrases)" in output
    assert "Rank 3: answer=full (2/2 phrases)" in output


def test_no_answer_case_reports_unlabelled_coverage_not_a_vacuous_hit():
    class RetrievalService:
        def search(self, **_kwargs):
            return [{"sourceId": "noise", "chunkId": "c1", "text": "Unrelated content."}]

    case = {
        "caseId": "no-answer", "question": "Unknown?", "expectedOutcome": "insufficient_evidence",
        "systemIds": [], "filters": {}, "conversationHistory": [], "expectedSourceIds": [],
        "expectedChunkIds": [], "expectedCitations": [], "expectedAnswerSpans": [],
    }
    result = evaluate_case(RetrievalService(), case, scope_id="team-a")
    compact = rag_runner.compact_result(result)
    assert compact["passed"] is False
    assert compact["firstFullAnswerRank"] is None
    assert compact["retrievedTopK"][0]["answerCoverage"] == "unlabelled"


def test_compact_report_exposes_empty_rank_one_diagnostics():
    compact = rag_runner.compact_result({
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

    output = rag_runner.format_console_report({
        "summary": {"passedCases": 0, "totalCases": 1, "passRate": 0.0},
        "results": [compact],
    })
    assert "Returned source ID: none" in output
    assert "semantic=unavailable, lexical=unavailable, hybrid=unavailable" in output


def test_filled_evidence_rag_cases_against_live_retrieval(capsys: pytest.CaptureFixture[str]):
    """Run only when explicitly enabled because it calls Postgres and embeddings."""
    if os.getenv("RUN_EVIDENCE_RAG_EVALUATION") != "1":
        pytest.skip("Set RUN_EVIDENCE_RAG_EVALUATION=1 to run filled evidence-RAG cases live.")

    try:
        from app.services.evidence import EvidenceService
    except ModuleNotFoundError:
        from backend.app.services.evidence import EvidenceService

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
        "summary": rag_runner.summarize_results(evaluated_results),
        "results": [rag_runner.compact_result(result) for result in evaluated_results],
    }
    report_path_text = os.getenv("EVIDENCE_RAG_EVALUATION_REPORT", "").strip()
    report_path = rag_runner.write_report(report, Path(report_path_text) if report_path_text else None)
    with capsys.disabled():
        print(rag_runner.format_console_report(report))
    failures = [result for result in evaluated_results if not result["passed"]]
    capsys.readouterr()
    if failures:
        pytest.fail(_failure_message(report, report_path))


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

"""Document retrieval contracts, reporting, and opt-in live execution."""

import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

try:
    from app.evaluation_test.evidence_rag import evaluate_case, load_cases, validate_cases
    from app.evaluation_test.evidence_rag import runner
except ModuleNotFoundError:
    from backend.app.evaluation_test.evidence_rag import evaluate_case, load_cases, validate_cases
    from backend.app.evaluation_test.evidence_rag import runner


def make_case(**overrides):
    case = {
        "caseId": "resolution", "question": "What resolved the timeouts?",
        "expectedOutcome": "answer", "systemIds": [], "filters": {}, "conversationHistory": [],
        "expectedSourceIds": ["incident"], "expectedChunkIds": [], "expectedCitations": [],
        "expectedAnswerSpans": ["pool limit", "restart workers"],
    }
    return {**case, **overrides}


class Retrieval:
    def __init__(self, rows):
        self.rows = rows
        self.calls = []

    def search(self, **kwargs):
        self.calls.append(kwargs)
        return self.rows


def passage(chunk, text, source="incident"):
    return {
        "sourceId": source, "chunkId": chunk, "text": text,
        "citation": f"{source} / {chunk}", "parentId": "parent-1",
        "semanticScore": 0.8, "lexicalScore": 0.5, "hybridScore": 0.7,
        "retrievalDiagnostics": {"searchBackend": "opensearch", "rankingMethod": "rrf"},
    }


def test_existing_sample_contract_remains_valid():
    path = runner.DEFAULT_CASES_PATH.with_name("evaluation_cases.sample.json")
    assert load_cases(path)["cases"]


def test_private_case_contract_when_available():
    if not runner.DEFAULT_CASES_PATH.is_file():
        pytest.skip("Private case file is not available.")
    assert load_cases(runner.DEFAULT_CASES_PATH)["cases"]


def test_search_preserves_standalone_query_system_filters_and_lower_rank_answer():
    case = make_case(
        standaloneRetrievalQuery="Payments timeout resolution", systemIds=["payments"],
        filters={"documentType": "incident_report", "sourceDate": "2026-10-01"},
        expectedChunkIds=["c2"], expectedCitations=[{"sourceId": "incident", "chunkId": "c2"}],
    )
    service = Retrieval([passage("c1", "Background"), passage("c2", "Raise pool limit and restart workers")])
    result = evaluate_case(service, case, scope_id="team")
    assert service.calls == [{
        "query": case["standaloneRetrievalQuery"], "scope_id": "team",
        "system_ids": ["payments"], "filters": case["filters"], "limit": 10,
    }]
    assert result["firstCompleteAnswerRank"] == 2
    assert result["firstFullAnswerRank"] == 2
    assert result["answerReciprocalRank"] == 0.5
    assert result["metricsByK"]["1"]["answerHitAtK"]["score"] == 0
    assert result["metricsByK"]["3"]["answerHitAtK"]["score"] == 1
    assert result["metricsByK"]["3"]["chunkHitAtK"]["score"] == 1
    assert result["metricsByK"]["3"]["citationHitAtK"]["score"] == 1
    assert result["metricsByK"]["1"]["sourceHitAtK"]["score"] == 1
    assert "passed" not in result
    assert "generation" not in result


def test_answer_can_be_complete_across_separate_passages():
    result = evaluate_case(Retrieval([
        passage("c1", "Raise pool limit"), passage("c2", "Then restart workers")
    ]), make_case(), scope_id="team")
    assert result["firstCompleteAnswerRank"] == 2
    assert result["firstFullAnswerRank"] is None
    assert result["metricsByK"]["1"]["retrievedPhraseCoverageAtK"]["score"] == 0.5
    assert result["metricsByK"]["3"]["answerHitAtK"]["score"] == 1


@pytest.mark.parametrize("requested,expected", [(0, 1), (2, 2), (5, 5), (10, 10), (20, 10)])
def test_limit_caps_search_report_and_cutoffs(requested, expected):
    service = Retrieval([passage(f"c{i}", "pool limit restart workers") for i in range(20)])
    result = evaluate_case(service, make_case(), scope_id="team", limit=requested)
    assert service.calls[0]["limit"] == expected
    assert len(result["retrievedTopK"]) == expected
    assert result["retrievalLimit"] == expected
    assert max(map(int, result["metricsByK"])) == expected
    assert [row["rank"] for row in result["retrievedTopK"]] == list(range(1, expected + 1))


@pytest.mark.parametrize("backend,configured,url,fallback", [
    ("opensearch", "auto", "configured", False),
    ("postgres", "opensearch", "", True),
    ("postgres", "auto", "configured", True),
    ("postgres", "auto", "", False),
    ("postgres", "postgres", "configured", False),
])
def test_actual_backend_and_fallback_are_reported_even_for_empty_results(backend, configured, url, fallback):
    class BackendSearch:
        settings = SimpleNamespace(evidence_search_backend=configured, opensearch_url=url)

        def search_with_backend(self, **kwargs):
            assert kwargs["filters"] == {"documentType": "runbook"}
            return [], backend

    result = evaluate_case(BackendSearch(), make_case(filters={"documentType": "runbook"}), scope_id="team")
    assert result["searchBackend"] == backend
    assert result["fallbackUsed"] is fallback
    assert result["returnedCount"] == 0


def test_no_answer_cases_are_inspection_only():
    case = make_case(expectedOutcome="insufficient_evidence", expectedSourceIds=[], expectedAnswerSpans=[])
    result = evaluate_case(Retrieval([passage("c1", "Related background")]), case, scope_id="team")
    assert result["status"] == "completed"
    assert result["firstCompleteAnswerRank"] is None
    assert result["answerReciprocalRank"] is None
    assert result["metricsByK"]["5"]["answerHitAtK"]["score"] is None
    assert result["retrievedTopK"][0]["answerCoverage"] == "unlabelled"
    summary = runner.summarize_results([result])
    assert summary["insufficientEvidence"]["emptyResultRate"] == 0
    assert "insufficientEvidenceAccuracy" not in summary


def test_runner_preserves_partial_results_and_excludes_errors_from_quality(tmp_path):
    path = tmp_path / "cases.json"
    path.write_text(json.dumps({"cases": [make_case(), make_case(caseId="bad")]}))
    class SometimesFails(Retrieval):
        def search(self, **kwargs):
            if self.calls:
                raise RuntimeError("search unavailable")
            return super().search(**kwargs)

    report = runner.run_evaluation(context_anchors=0, case_path=path, retrieval_service=SometimesFails([]), retrieval_limit=10, verbose=True)
    assert report["reportVersion"] == 24
    assert report["evaluationMode"] == "document-retrieval"
    assert report["summary"]["executionErrorCount"] == 1
    assert report["summary"]["scoredAnswerCases"] == 1
    assert report["results"][1]["metricsByK"] == {}
    assert report["results"][1]["error"] == "search unavailable"


def test_invalid_search_response_is_an_execution_error():
    result = evaluate_case(Retrieval(None), make_case(), scope_id="team")
    assert result["status"] == "error"
    assert result["metricsByK"] == {}


def test_latency_times_the_search_call_and_unknown_backends_stay_unscored(monkeypatch):
    import importlib

    cases_module = importlib.import_module(evaluate_case.__module__)
    ticks = iter([10.0, 10.25])
    monkeypatch.setattr(cases_module, "perf_counter", lambda: next(ticks))
    result = evaluate_case(Retrieval([]), make_case(), scope_id="team")
    summary = runner.summarize_results([result])
    assert result["searchLatencyMs"] == 250
    assert summary["searchLatencyMs"]["p50"] == 250
    assert summary["searchLatencyMs"]["p95"] == 250
    assert summary["fallback"] == {"rate": None, "scoredCaseCount": 0, "unscoredCaseCount": 1}
    assert summary["backendCounts"] == {"unknown": 1}


def test_json_and_console_show_all_passages_once_without_generation(tmp_path):
    rows = [passage(f"c{i}", f"Unique passage {i}") for i in range(10)]
    path = tmp_path / "cases.json"
    path.write_text(json.dumps({"cases": [make_case()]}))
    report = runner.run_evaluation(context_anchors=0, case_path=path, retrieval_limit=10, retrieval_service=Retrieval(rows), verbose=True)
    destination = tmp_path / "reports" / "run.json"
    runner.write_report(report, destination)
    loaded = json.loads(destination.read_text())
    output = runner.format_console_report(loaded)
    assert "Metrics @10" in output
    assert "Rank 10:" in output
    assert "hybrid=" not in output
    assert set(loaded["results"][0]["retrievedTopK"][0]) == {"sourceId", "chunkId", "text"}
    for row in rows:
        assert destination.read_text().count(row["text"]) == 1
        assert output.count(row["text"]) == 1
    for forbidden in ("generatedAnswer", "generationPassed", "retrievalPassed", "passRate", "usedForGeneration"):
        assert forbidden not in destination.read_text()


@pytest.mark.parametrize("error,exit_code", [(False, 0), (True, 1)])
def test_cli_exit_status_depends_on_execution_not_quality(monkeypatch, tmp_path, error, exit_code):
    result = evaluate_case(Retrieval(None if error else []), make_case(), scope_id="team")
    report = {"summary": runner.summarize_results([result]), "results": [result]}
    calls = []
    def offline_run(**kwargs):
        calls.append(kwargs)
        return report
    destination = tmp_path / "run.json"
    monkeypatch.setattr(runner, "run_evaluation", offline_run)
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_REPORT", str(destination))
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_LIMIT", "10")
    assert runner.main() == exit_code
    assert calls[0]["retrieval_limit"] == 10
    assert json.loads(destination.read_text())["summary"]["executionErrorCount"] == int(error)


def test_bad_cli_input_returns_nonzero(monkeypatch):
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_LIMIT", "invalid")
    assert runner.main() == 1


@pytest.mark.parametrize("changes", [
    {"expectedAnswerSpans": [" "]},
    {"filters": {"sourceDate": "bad"}},
    {"filters": {"unsupported": "value"}},
    {"expectedCitations": [{"sourceId": "s"}]},
])
def test_invalid_cases_rejected(changes):
    with pytest.raises(ValueError):
        validate_cases({"cases": [make_case(**changes)]})


def test_invalid_case_file_never_calls_search(tmp_path):
    path = tmp_path / "cases.json"
    path.write_text(json.dumps({"cases": [make_case(expectedAnswerSpans=[" "])]}))
    service = Retrieval([])
    with pytest.raises(ValueError):
        runner.run_evaluation(context_anchors=0, case_path=path, retrieval_service=service)
    assert service.calls == []


def test_live_document_retrieval(capsys):
    """Explicit opt-in: use CLI settings, optional judge and output policy."""
    if os.getenv("RUN_EVIDENCE_RAG_EVALUATION") != "1":
        pytest.skip("Set RUN_EVIDENCE_RAG_EVALUATION=1 for live document retrieval.")
    with capsys.disabled():
        status = runner.main()
    assert status == 0

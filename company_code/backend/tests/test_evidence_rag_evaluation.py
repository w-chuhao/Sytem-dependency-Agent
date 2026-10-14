"""Case validation, report schema, CLI behavior, and opt-in live retrieval checks."""

import importlib
import json
import os
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

try:
    from app.evaluation_test.evidence_rag import evaluate_case, load_cases, validate_cases
    from app.evaluation_test.evidence_rag import runner
except ModuleNotFoundError:
    from backend.app.evaluation_test.evidence_rag import evaluate_case, load_cases, validate_cases
    from backend.app.evaluation_test.evidence_rag import runner


class Retrieval:
    def __init__(self, rows=None):
        self.rows = rows if rows is not None else [{
            "sourceId": "source-1", "chunkId": "chunk-1", "text": "Wait 30 seconds.",
            "citation": "maintenance.docx / item 1", "semanticScore": 0.8,
            "lexicalScore": 0.1, "hybridScore": 1.0,
            "pageNumbers": [2], "tableNumbers": [1], "slideNumbers": [3],
            "systemIds": ["abc"], "section": "Operations", "provenance": [{"item": 1}],
        }]
        self.calls = []

    def search(self, **kwargs):
        self.calls.append(kwargs)
        return self.rows


def case(outcome="answer"):
    result = {
        "caseId": "owner", "question": "What should ABC do?", "expectedOutcome": outcome,
        "systemIds": ["abc"], "filters": {}, "conversationHistory": [],
        "expectedSourceIds": ["source-1"], "expectedChunkIds": ["chunk-1"],
        "expectedCitations": [{"sourceId": "source-1", "chunkId": "chunk-1"}],
        "expectedAnswerSpans": ["30 seconds"],
    }
    if outcome == "insufficient_evidence":
        for field in ("expectedSourceIds", "expectedChunkIds", "expectedCitations", "expectedAnswerSpans"):
            result[field] = []
    return result


def case_file(tmp_path, cases=None):
    path = tmp_path / "cases.json"
    path.write_text(json.dumps({
        "datasetName": "synthetic", "datasetVersion": "1", "cases": cases or [case()],
    }), encoding="utf-8")
    return path


def test_existing_case_contract_and_search_arguments_are_preserved():
    query_case = case("answer_with_graph_context")
    query_case.update({
        "standaloneRetrievalQuery": "ABC retry procedure",
        "filters": {"documentType": "runbook", "lifecycleStatus": "active", "sourceDate": "2026-10-13"},
        "conversationHistory": [{"role": "user", "content": "ABC is failing"}],
    })
    service = Retrieval()
    result = evaluate_case(service, query_case, scope_id="team-a", limit=3)
    assert service.calls == [{
        "query": "ABC retry procedure", "scope_id": "team-a", "system_ids": ["abc"],
        "filters": query_case["filters"], "limit": 3,
    }]
    assert result["expectedOutcome"] == "answer_with_graph_context"
    assert result["referenceLabels"] == {field: query_case[field] for field in (
        "expectedSourceIds", "expectedChunkIds", "expectedCitations",
    )}
    assert result["retrievedTopK"][0]["pageNumbers"] == [2]
    assert result["retrievedTopK"][0]["tableNumbers"] == [1]
    assert result["retrievedTopK"][0]["slideNumbers"] == [3]
    assert result["retrievedTopK"][0]["provenance"] == [{"item": 1}]


@pytest.mark.parametrize("field,value", [
    ("expectedOutcome", "unknown"), ("question", ""), ("systemIds", "abc"),
    ("systemIds", [None]), ("expectedAnswerSpans", []), ("expectedAnswerSpans", [""]),
    ("expectedSourceIds", [None]), ("expectedChunkIds", [3]),
    ("filters", {"unexpected": "value"}), ("filters", {"sourceDate": "not-a-date"}),
    ("conversationHistory", {}), ("standaloneRetrievalQuery", 7),
    ("expectedCitations", [{"sourceId": "source-1"}]),
])
def test_invalid_cases_are_rejected(field, value):
    query_case = case()
    query_case[field] = value
    with pytest.raises(ValueError):
        validate_cases({"cases": [query_case]})


def test_duplicate_cases_and_labelled_answers_in_negative_cases_are_rejected():
    with pytest.raises(ValueError, match="unique"):
        validate_cases({"cases": [case(), case()]})
    negative = case("insufficient_evidence")
    negative["expectedAnswerSpans"] = ["30 seconds"]
    with pytest.raises(ValueError, match="leave"):
        validate_cases({"cases": [negative]})


@pytest.mark.parametrize("standalone_query", [None, "", " "])
def test_empty_optional_standalone_query_falls_back_to_original_question(standalone_query):
    query_case = case()
    query_case["standaloneRetrievalQuery"] = standalone_query
    result = evaluate_case(Retrieval(), query_case, scope_id="team-a")
    assert result["retrievalQuery"] == query_case["question"]


def test_loading_rejects_missing_malformed_and_unfilled_files(tmp_path):
    with pytest.raises(ValueError, match="not found"):
        load_cases(tmp_path / "missing.json")
    path = tmp_path / "invalid.json"
    path.write_text("{", encoding="utf-8")
    with pytest.raises(ValueError, match="not valid JSON"):
        load_cases(path)
    query_case = case()
    query_case["expectedSourceIds"] = ["<source-id>"]
    path = case_file(tmp_path, [query_case])
    assert load_cases(path)["cases"]
    with pytest.raises(ValueError, match="placeholder"):
        load_cases(path, require_filled=True)


@pytest.mark.parametrize("rows", [None, {}, "error", [None], [{}], [{"sourceId": "s", "chunkId": ""}]])
def test_invalid_search_contract_is_an_error_not_an_empty_result(rows):
    service = Retrieval()
    service.rows = rows
    with pytest.raises(ValueError, match="invalid passages"):
        evaluate_case(service, case(), scope_id="team-a")
    assert len(service.calls) == 1


def test_retrieval_errors_propagate_without_retrying():
    class BrokenRetrieval:
        calls = 0

        def search(self, **kwargs):
            self.calls += 1
            raise RuntimeError("embedding provider unavailable")

    service = BrokenRetrieval()
    with pytest.raises(RuntimeError, match="embedding provider"):
        evaluate_case(service, case(), scope_id="team-a")
    assert service.calls == 1


def test_empty_filtered_search_does_not_retry_without_system_filters():
    service = Retrieval([])
    result = evaluate_case(service, case(), scope_id="team-a")
    assert result["resultCount"] == 0
    assert len(service.calls) == 1
    assert service.calls[0]["system_ids"] == ["abc"]


def test_runner_groups_inspection_cases_and_does_not_duplicate_passages(tmp_path, monkeypatch):
    negative = case("insufficient_evidence")
    negative["caseId"] = "negative"
    service = Retrieval()
    monkeypatch.setattr(runner, "_create_retrieval_service", lambda: service)
    report = runner.run_evaluation(case_path=case_file(tmp_path, [case(), negative]))
    assert report["reportVersion"] == 19
    assert report["evaluationMode"] == "retrieval-only"
    assert report["scopeId"] == "default-team"
    assert len(service.calls) == 2
    assert len(report["results"]) == len(report["insufficientEvidenceResults"]) == 1
    assert "metrics" not in report["insufficientEvidenceResults"][0]
    assert report["summary"]["qualityMetrics"]["byK"]["5"]["sourceHit"]["scoredCaseCount"] == 1
    encoded = json.dumps(report)
    for removed in (
        "generatedAnswer", "generationContext", "generationMode", "generationError", "generationPassed",
        "retrievalPassed", "retrievedRank1", "passedCases", "failedCases", "passRate", "answerSpanCoverage",
        "precisionAmongReturned", "insufficientEvidenceAccuracy", "semanticScore", "lexicalScore", "hybridScore",
        "matchedAnswerSpans", "missingAnswerSpans", "textCharacterCount", "usedForGeneration",
    ):
        assert f'"{removed}"' not in encoded
    assert encoded.count('"retrievalLimit"') == 1
    row = report["results"][0]["retrievedTopK"][0]
    assert row["scores"] == {"semantic": 0.8, "lexical": 0.1, "hybrid": 1.0}
    assert row["matchedPhraseIndices"] == [0]
    output = runner.format_console_report(report)
    assert output.count("Rank 1:") == 2
    assert output.count("Scores:") == 2
    assert output.count("Text: Wait 30 seconds.") == 2
    assert "Insufficient-evidence inspection" in output
    assert "Source Hit@5" in output
    assert "Generated:" not in output
    output_path = tmp_path / "report.json"
    assert runner.write_report(report, output_path) == output_path
    assert json.loads(output_path.read_text(encoding="utf-8")) == report


def test_console_shows_full_text_and_every_rank_once(tmp_path, monkeypatch):
    rows = [{"sourceId": "s", "chunkId": str(i), "text": "X" * 1000 + f" END-{i}"} for i in range(5)]
    service = Retrieval(rows)
    monkeypatch.setattr(runner, "_create_retrieval_service", lambda: service)
    report = runner.run_evaluation(case_path=case_file(tmp_path))
    output = runner.format_console_report(report)
    for rank, row in enumerate(rows, 1):
        assert output.count(f"Rank {rank}:") == 1
        assert output.count(row["text"]) == 1
    assert "END-4" in output


def test_runner_applies_scope_and_limit_before_service_creation(tmp_path, monkeypatch):
    service = Retrieval()
    monkeypatch.setattr(runner, "_create_retrieval_service", lambda: service)
    report = runner.run_evaluation(case_path=case_file(tmp_path), scope_id="team-b", retrieval_limit=4)
    assert report["scopeId"] == "team-b"
    assert report["retrievalLimit"] == 4
    assert list(report["summary"]["qualityMetrics"]["byK"]) == ["1", "3", "4"]
    assert service.calls[0]["scope_id"] == "team-b"
    assert service.calls[0]["limit"] == 4
    with pytest.raises(ValueError, match="scope"):
        runner.run_evaluation(case_path=case_file(tmp_path), scope_id=" ")
    assert len(service.calls) == 1


def test_cli_succeeds_for_zero_metrics_and_reports_execution_errors(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_CASES", str(case_file(tmp_path)))
    monkeypatch.delenv("EVIDENCE_RAG_EVALUATION_SCOPE", raising=False)
    monkeypatch.delenv("EVIDENCE_RAG_EVALUATION_REPORT", raising=False)
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_LIMIT", "5")
    monkeypatch.setattr(runner, "_create_retrieval_service", lambda: Retrieval([]))
    assert runner.main() == 0
    assert "Source Hit@5: 0.0000" in capsys.readouterr().out
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_LIMIT", "invalid")
    assert runner.main() == 1
    assert "evaluation failed" in capsys.readouterr().err
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_LIMIT", "5")

    class BrokenRetrieval:
        def search(self, **kwargs):
            raise RuntimeError("embedding outage")

    monkeypatch.setattr(runner, "_create_retrieval_service", lambda: BrokenRetrieval())
    assert runner.main() == 1
    assert "embedding outage" in capsys.readouterr().err
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_CASES", str(tmp_path / "missing.json"))
    assert runner.main() == 1
    assert "not found" in capsys.readouterr().err


def test_cli_report_write_failure_is_nonzero(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_CASES", str(case_file(tmp_path)))
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_LIMIT", "5")
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_REPORT", str(tmp_path))
    monkeypatch.delenv("EVIDENCE_RAG_EVALUATION_SCOPE", raising=False)
    monkeypatch.setattr(runner, "_create_retrieval_service", lambda: Retrieval([]))
    assert runner.main() == 1
    assert "evaluation failed" in capsys.readouterr().err


def test_factory_constructs_only_repository_embedding_and_existing_retriever(monkeypatch):
    # Import dependencies as test modules so this check stays independent of live config/DBs.
    prefix = runner.__package__.split(".evaluation_test")[0]
    constructed = []
    settings = SimpleNamespace(evidence_retrieval_default_limit=5, ai_embedding_dimensions=2560)

    def construct(name):
        def factory(*args, **kwargs):
            constructed.append((name, args, kwargs))
            return SimpleNamespace(name=name)
        return factory

    def forbidden(*args, **kwargs):
        pytest.fail("Retrieval evaluation must not construct any text or ingestion client")

    modules = {
        f"{prefix}.core.config": {"get_settings": lambda: settings},
        f"{prefix}.repositories.evidence_repository": {"EvidenceRepository": construct("repository")},
        f"{prefix}.services.ai_model": {
            "AIEmbeddingClient": construct("embedding"), "AITextClient": forbidden,
        },
        f"{prefix}.services.evidence": {"EvidenceService": forbidden},
        f"{prefix}.services.evidence.retrieval": {"EvidenceRetrievalService": construct("retriever")},
    }
    for name, attributes in modules.items():
        module = ModuleType(name)
        module.__dict__.update(attributes)
        monkeypatch.setitem(sys.modules, name, module)
    assert runner._create_retrieval_service().name == "retriever"
    assert [item[0] for item in constructed] == ["repository", "embedding", "retriever"]
    assert constructed[-1][2] == {"default_limit": 5, "embedding_dimensions": 2560}


def test_invalid_case_file_never_initializes_retrieval_clients(tmp_path, monkeypatch):
    def forbidden():
        pytest.fail("Validate the case file before initializing providers")
    monkeypatch.setattr(runner, "_create_retrieval_service", forbidden)
    with pytest.raises(ValueError):
        runner.run_evaluation(case_path=tmp_path / "missing.json")
    package = importlib.import_module(runner.__package__)
    assert not hasattr(package, "DocumentOnlyAnswerGenerator")


def test_private_cases_have_a_valid_contract():
    if not runner.DEFAULT_CASES_PATH.is_file():
        pytest.skip("The private evaluation_cases.json is absent in this environment.")
    assert load_cases(runner.DEFAULT_CASES_PATH)["cases"]


def test_filled_evidence_rag_cases_against_live_retrieval(capsys):
    """Opt-in measurement: only retrieval execution errors fail this test."""
    if os.getenv("RUN_EVIDENCE_RAG_EVALUATION") != "1":
        pytest.skip("Set RUN_EVIDENCE_RAG_EVALUATION=1 for live Postgres/embedding evaluation.")
    report = runner.run_evaluation(
        case_path=Path(os.getenv("EVIDENCE_RAG_EVALUATION_CASES") or runner.DEFAULT_CASES_PATH),
        scope_id=os.getenv("EVIDENCE_RAG_EVALUATION_SCOPE") or None,
        retrieval_limit=int(os.getenv("EVIDENCE_RAG_EVALUATION_LIMIT") or "5"),
    )
    report_path = os.getenv("EVIDENCE_RAG_EVALUATION_REPORT", "").strip()
    runner.write_report(report, Path(report_path) if report_path else None)
    with capsys.disabled():
        print(runner.format_console_report(report))
    assert report["reportVersion"] == 19

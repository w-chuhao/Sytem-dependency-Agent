"""Compact reports stop phrase checks at the first complete answer prefix."""

import json

import pytest

try:
    from app.evaluation_test.evidence_rag import evaluate_case
    from app.evaluation_test.evidence_rag import runner
    from app.evaluation_test.evidence_rag.diagnostics import first_answer_hit
except ModuleNotFoundError:
    from backend.app.evaluation_test.evidence_rag import evaluate_case
    from backend.app.evaluation_test.evidence_rag import runner
    from backend.app.evaluation_test.evidence_rag.diagnostics import first_answer_hit


def case(**overrides):
    return {
        "caseId": "resolution", "question": "What fixed it?", "expectedOutcome": "answer",
        "systemIds": [], "filters": {}, "conversationHistory": [], "expectedSourceIds": [],
        "expectedChunkIds": [], "expectedCitations": [], "expectedAnswerSpans": ["pool limit", "restart workers"],
        **overrides,
    }


class Retrieval:
    def __init__(self, rows):
        self.rows, self.calls = rows, []

    def search(self, **kwargs):
        self.calls.append(kwargs)
        return self.rows


def test_first_hit_does_not_read_remaining_passages():
    def passages():
        yield {"text": "POOL  limit increased"}
        yield {"text": "restart workers"}
        raise AssertionError("A passage after the hit was inspected.")

    assert first_answer_hit(passages(), ["pool limit", "POOL limit", "restart workers"]) == {
        "firstCompleteAnswerRank": 2, "checkedRanks": 2, "missingAnswerSpans": [],
    }


def test_compact_case_skips_detailed_scoring_and_stops_after_hit(monkeypatch):
    import importlib

    module = importlib.import_module(evaluate_case.__module__)
    def no_detailed_metrics(*args, **kwargs):
        raise AssertionError("Detailed ranking metrics were calculated.")
    monkeypatch.setattr(module, "evaluate_metrics", no_detailed_metrics)
    class UnreadPassage(dict):
        def get(self, key, default=None):
            if key == "text":
                raise AssertionError("Text after the hit was inspected.")
            return super().get(key, default)

    service = Retrieval([{"text": "pool limit and restart workers"}, UnreadPassage()])
    result = evaluate_case(service, case(), scope_id="team", detailed=False)
    assert result["firstCompleteAnswerRank"] == 1
    assert result["checkedRanks"] == 1
    assert result["returnedCount"] == 2
    assert len(service.calls) == 1
    assert result["metricsByK"] == {}
    assert result["retrievedTopK"] == []


def test_default_report_contains_only_the_first_hit_rank(tmp_path):
    path = tmp_path / "cases.json"
    path.write_text(json.dumps({"cases": [case()]}))
    service = Retrieval([{"text": "background"}, {"text": "pool limit"}, {"text": "restart workers"}])
    report = runner.run_evaluation(context_anchors=0, case_path=path, retrieval_service=service, verbose=False)
    assert report["reportVersion"] == 24
    assert report["reportDetail"] == "compact"
    assert report["results"] == [{"caseId": "resolution", "status": "hit", "hitRank": 3}]
    assert report["retrievalLimit"] == 10
    assert len(service.calls) == 1
    assert service.calls[0]["limit"] == 10
    assert report["summary"]["answerHitAtK"] == {"1": 0, "3": 1, "5": 1, "10": 1}
    assert "HIT resolution: rank 3" in runner.format_console_report(report)


@pytest.mark.parametrize("returned,checked", [(0, 0), (3, 3), (10, 10), (20, 10)])
def test_misses_check_only_available_top_ten_and_never_retry(returned, checked):
    service = Retrieval([{"text": "pool limit"}] * returned)
    result = evaluate_case(service, case(), scope_id="team", detailed=False)
    assert runner.compact_result(result) == {
        "caseId": "resolution", "status": "miss", "checkedRanks": checked,
        "missingAnswerSpans": ["pool limit", "restart workers"] if checked == 0 else ["restart workers"],
    }
    assert len(service.calls) == 1


def test_early_checks_do_not_join_fragments_across_passages():
    result = first_answer_hit([{"text": "pool"}, {"text": "limit"}], ["pool limit"])
    assert result["firstCompleteAnswerRank"] is None
    assert result["checkedRanks"] == 2


def test_summary_separates_misses_errors_and_negative_inspection():
    positive = evaluate_case(Retrieval([]), case(), scope_id="team", detailed=False)
    negative = evaluate_case(Retrieval([]), case(
        caseId="negative", expectedOutcome="insufficient_evidence", expectedAnswerSpans=[],
    ), scope_id="team", detailed=False)
    error = evaluate_case(Retrieval(None), case(caseId="error"), scope_id="team", detailed=False)
    summary = runner.summarize_compact_results([positive, negative, error])
    assert summary["missCases"] == 1
    assert summary["inspectionCases"] == 1
    assert summary["executionErrorCount"] == 1
    assert summary["hitRate"] == 0
    assert runner.compact_result(negative) == {"caseId": "negative", "status": "inspection", "returnedCount": 0}
    assert runner.compact_result(error)["status"] == "error"


@pytest.mark.parametrize("error", [False, True])
def test_file_output_is_silent_except_execution_errors(monkeypatch, tmp_path, capsys, error):
    result = evaluate_case(Retrieval(None if error else []), case(), scope_id="team", detailed=False)
    report = {
        "reportDetail": "compact", "summary": runner.summarize_compact_results([result]),
        "results": [runner.compact_result(result)],
    }
    kwargs_seen = []
    def offline_run(**kwargs):
        kwargs_seen.append(kwargs)
        return report
    monkeypatch.setattr(runner, "run_evaluation", offline_run)
    destination = tmp_path / "aps-baseline.json"
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_REPORT", str(destination))
    monkeypatch.delenv("EVIDENCE_RAG_EVALUATION_LIMIT", raising=False)
    monkeypatch.delenv("EVIDENCE_RAG_EVALUATION_VERBOSE", raising=False)
    assert runner.main() == int(error)
    captured = capsys.readouterr()
    assert captured.out == ""
    assert bool(captured.err) is error
    assert json.loads(destination.read_text()) == report
    assert kwargs_seen[0]["retrieval_limit"] == 10
    assert kwargs_seen[0]["verbose"] is True


def test_verbose_environment_keeps_detailed_report_opt_in(monkeypatch, tmp_path):
    report = {"summary": {"executionErrorCount": 0}, "results": []}
    seen = []
    monkeypatch.setattr(runner, "run_evaluation", lambda **kwargs: seen.append(kwargs) or report)
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_REPORT", str(tmp_path / "detail.json"))
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_VERBOSE", "1")
    assert runner.main() == 0
    assert seen[0]["verbose"] is True


def test_overall_coverage_precision_and_answer_mrr_have_independent_denominators():
    labels = [
        {"sourceId": "s", "chunkId": "c1", "relevant": False},
        {"sourceId": "s", "chunkId": "c2", "relevant": True},
    ]
    hit = evaluate_case(Retrieval([
        {"sourceId": "s", "chunkId": "c1", "text": "background"},
        {"sourceId": "s", "chunkId": "c2", "text": "pool limit and restart workers"},
    ]), case(relevanceJudgments=labels), scope_id="team", detailed=False)
    partial = evaluate_case(Retrieval([{"text": "pool limit"}]), case(), scope_id="team", detailed=False)
    empty = evaluate_case(Retrieval([]), case(relevanceJudgments=[]), scope_id="team", detailed=False)
    negative = evaluate_case(Retrieval([]), case(
        expectedOutcome="insufficient_evidence", expectedAnswerSpans=[],
    ), scope_id="team", detailed=False)
    error = evaluate_case(Retrieval(None), case(), scope_id="team", detailed=False)
    summary = runner.summarize_compact_results([hit, partial, empty, negative, error])
    assert summary["hitRate"] == 0.3333
    assert summary["coverage"] == 0.5
    assert summary["answerMrr"] == 0.1667
    assert summary["scoredAnswerCases"] == 3
    assert summary["reviewedPrecisionAtK"] == {
        "k": 10, "score": 0.05, "scoredCaseCount": 2, "unscoredCaseCount": 1,
        "uncertainCaseCount": 0, "errorCaseCount": 0,
    }


def test_precision_checks_all_returned_ids_without_reading_text_after_a_hit():
    class UnreadText(dict):
        def get(self, key, default=None):
            if key == "text":
                raise AssertionError("Read text after complete answer.")
            return super().get(key, default)
    result = evaluate_case(Retrieval([
        {"sourceId": "s", "chunkId": "hit", "text": "pool limit and restart workers"},
        UnreadText(sourceId="s", chunkId="noise"),
    ]), case(relevanceJudgments=[
        {"sourceId": "s", "chunkId": "hit", "relevant": True},
        {"sourceId": "s", "chunkId": "noise", "relevant": False},
    ]), scope_id="team", detailed=False)
    assert result["checkedRanks"] == 1
    assert result["reviewedPrecision"]["score"] == 0.1
    assert result["phraseCoverage"] == 1


def test_unlabelled_precision_remains_null_and_empty_summary_is_unscored():
    result = evaluate_case(Retrieval([]), case(), scope_id="team", detailed=False)
    summary = runner.summarize_compact_results([result])
    assert summary["reviewedPrecisionAtK"]["score"] is None
    assert summary["reviewedPrecisionAtK"]["unscoredCaseCount"] == 1
    empty = runner.summarize_compact_results([])
    assert empty["coverage"] is None
    assert empty["answerMrr"] is None
    assert empty["hitRate"] is None


def test_compact_coverage_counts_normalized_duplicate_phrases_once():
    result = evaluate_case(Retrieval([{"text": "pool limit"}]), case(
        expectedAnswerSpans=["pool limit", "POOL  LIMIT", "restart workers"],
    ), scope_id="team", detailed=False)
    assert result["phraseCoverage"] == 0.5

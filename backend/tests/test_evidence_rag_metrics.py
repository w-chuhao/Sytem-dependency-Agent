"""Offline quality-metric regressions using reviewed synthetic evidence."""

import json

import pytest

try:
    from app.evaluation_test.evidence_rag.cases import evaluate_case, validate_cases
    from app.evaluation_test.evidence_rag.runner import compact_result, format_console_report, summarize_results, write_report
except ModuleNotFoundError:
    from backend.app.evaluation_test.evidence_rag.cases import evaluate_case, validate_cases
    from backend.app.evaluation_test.evidence_rag.runner import compact_result, format_console_report, summarize_results, write_report


class Retrieval:
    def __init__(self, rows):
        self.rows = rows

    def search(self, **kwargs):
        self.limit = kwargs["limit"]
        return self.rows


class Generator:
    def generate(self, question, evidence):
        self.evidence = evidence
        return "Check health."


def passage(chunk, text, source="runbook"):
    return {
        "sourceId": source, "chunkId": chunk, "text": text, "citation": f"{source} / {chunk}",
        "semanticScore": 0.8, "lexicalScore": 0.5, "hybridScore": 0.7,
    }


def case():
    return {
        "caseId": "retry", "question": "How should PAY-429 be handled?", "expectedOutcome": "answer",
        "systemIds": [], "filters": {}, "conversationHistory": [], "expectedSourceIds": ["runbook"],
        "expectedChunkIds": [], "expectedCitations": [], "expectedAnswerSpans": ["30 seconds", "jitter"],
        "relevanceJudgments": [
            {"sourceId": "runbook", "chunkId": "c1", "relevant": False},
            {"sourceId": "runbook", "chunkId": "c2", "relevant": True},
            {"sourceId": "runbook", "chunkId": "c3", "relevant": True},
        ],
    }


def evaluate(query_case=None, rows=None, generator=None, limit=5):
    return evaluate_case(
        Retrieval(rows if rows is not None else [
            passage("c1", "Check health."), passage("c2", "Wait 30 seconds."), passage("c3", "Add jitter."),
        ]),
        query_case or case(), scope_id="offline-test", answer_generator=generator or Generator(), limit=limit,
    )


def test_precision_uses_reviewed_passages_and_coverage_combines_distinct_facts():
    generator = Generator()
    result = evaluate(generator=generator)
    metrics = result["metrics"]
    assert metrics["precisionAtK"]["score"] == 0.4
    assert metrics["precisionAtK"]["precisionAmongReturned"] == 0.6667
    assert metrics["retrievedPhraseCoverageAtK"]["score"] == 1
    assert metrics["generationContextPhraseCoverage"]["score"] == 0
    assert metrics["generatedAnswerPhraseCoverage"]["score"] == 0
    assert metrics["passageReciprocalRankAtK"] == 0.5
    assert generator.evidence["chunkId"] == "c1"
    assert result["passed"] is False
    assert result["sourceHitAt1"] is True  # Correct source is not correct passage.
    assert compact_result(result)["firstFullAnswerRank"] is None  # Facts are split.


@pytest.mark.parametrize("labels,status", [(None, "unlabelled"), ([], "incomplete_labels")])
def test_missing_judgments_never_count_as_irrelevant_or_as_success(labels, status):
    query_case = case()
    if labels is None:
        query_case.pop("relevanceJudgments")
    else:
        query_case["relevanceJudgments"] = labels
    metrics = evaluate(query_case)["metrics"]
    assert metrics["precisionAtK"]["score"] is None
    assert metrics["precisionAtK"]["status"] == status
    assert metrics["retrievedPhraseCoverageAtK"]["score"] == 1


def test_partial_labels_and_same_chunk_id_from_other_source_need_review():
    result = evaluate(rows=[passage("c2", "30 seconds", source="other")])
    assert result["metrics"]["precisionAtK"]["unjudgedChunks"] == 1
    assert result["metrics"]["precisionAtK"]["score"] is None


def test_duplicates_cannot_inflate_precision():
    result = evaluate(rows=[passage("c2", "30 seconds")] * 5)
    precision = result["metrics"]["precisionAtK"]
    assert precision["score"] == 0.2
    assert precision["duplicateChunks"] == 4
    assert result["metrics"]["retrievedPhraseCoverageAtK"]["score"] == 0.5


def test_empty_answerable_search_scores_zero_but_unanswerable_has_no_coverage():
    result = evaluate(rows=[])
    assert result["metrics"]["precisionAtK"]["score"] == 0
    assert result["metrics"]["retrievedPhraseCoverageAtK"]["score"] == 0
    query_case = case()
    query_case.update(expectedOutcome="insufficient_evidence", expectedAnswerSpans=[], expectedSourceIds=[])
    result = evaluate(query_case, rows=[])
    assert result["metrics"]["precisionAtK"]["status"] == "not_applicable"
    assert result["metrics"]["precisionAtK"]["score"] is None
    assert result["metrics"]["retrievedPhraseCoverageAtK"]["score"] is None


def test_coverage_never_joins_partial_phrases_across_passages_or_counts_duplicate_labels():
    query_case = case()
    query_case["expectedAnswerSpans"] = ["30 seconds", " 30 SECONDS ", "jitter"]
    result = evaluate(query_case, rows=[passage("c2", "30"), passage("c3", "seconds. JITTER")])
    coverage = result["metrics"]["retrievedPhraseCoverageAtK"]
    assert coverage["score"] == 0.5
    assert coverage["expectedAnswerSpanCount"] == 2
    assert coverage["missingAnswerSpans"] == ["30 seconds"]


def test_generation_error_is_unscored_and_reported_without_losing_retrieval_metrics():
    class FailingGenerator:
        def generate(self, *args):
            raise RuntimeError("provider unavailable")

    result = evaluate(generator=FailingGenerator())
    assert result["passed"] is False
    assert result["metrics"]["generatedAnswerPhraseCoverage"]["score"] is None
    assert result["metrics"]["retrievedPhraseCoverageAtK"]["score"] == 1
    assert summarize_results([result])["generationErrorCount"] == 1
    assert compact_result(result)["generationError"] == "provider unavailable"


def test_aggregate_denominators_exclude_unlabelled_precision_and_separate_k():
    unlabelled = case()
    unlabelled.pop("relevanceJudgments")
    results = [evaluate(), evaluate(unlabelled), evaluate(limit=1)]
    summary = summarize_results(results)["qualityMetrics"]
    precision = summary["byK"]["5"]["precisionAtK"]
    assert precision == {"score": 0.4, "scoredCaseCount": 1, "unscoredCaseCount": 1}
    assert summary["byK"]["5"]["retrievedPhraseCoverageAtK"]["scoredCaseCount"] == 2
    assert summary["byK"]["1"]["precisionAtK"]["score"] == 0


@pytest.mark.parametrize("judgments", [None, {}, [None], [{"sourceId": "s", "chunkId": "c", "relevant": "true"}],
                                        [{"sourceId": "", "chunkId": "c", "relevant": True}]])
def test_invalid_labels_are_rejected_before_live_calls(judgments):
    query_case = case()
    query_case["relevanceJudgments"] = judgments
    with pytest.raises(ValueError):
        validate_cases({"cases": [query_case]})


def test_conflicting_or_duplicate_judgments_are_rejected():
    query_case = case()
    query_case["relevanceJudgments"].append(query_case["relevanceJudgments"][0].copy())
    with pytest.raises(ValueError, match="Duplicate"):
        evaluate(query_case)


def test_json_and_console_preserve_actual_text_labels_scores_and_generation_context(tmp_path):
    result = evaluate()
    report = {"summary": summarize_results([result]), "results": [compact_result(result)]}
    destination = tmp_path / "reports" / "run.json"
    write_report(report, destination)
    loaded = json.loads(destination.read_text())
    ranked = loaded["results"][0]["retrievedTopK"]
    assert [item["usedForGeneration"] for item in ranked] == [True, False, False]
    assert [item["relevant"] for item in ranked] == [False, True, True]
    assert ranked[1]["text"] == "Wait 30 seconds."
    assert ranked[1]["hybridScore"] == 0.7
    output = format_console_report(loaded)
    assert "Precision@5: 0.400" in output
    assert "retrieved@5=1.000, Rank-1 context=0.000, generated answer=0.000" in output
    assert "Text: Add jitter." in output
    assert "hybrid=0.700" in output


def test_limit_is_bounded_and_reported_as_actual_k():
    result = evaluate(limit=100)
    assert result["retrievalLimit"] == 20
    assert result["metrics"]["precisionAtK"]["k"] == 20


def test_cli_saves_failed_report_before_returning_nonzero(monkeypatch, tmp_path):
    import importlib

    runner = importlib.import_module(compact_result.__module__)
    result = evaluate()
    report = {"summary": summarize_results([result]), "results": [compact_result(result)]}
    calls = []

    def offline_run(**kwargs):
        calls.append(kwargs)
        return report

    path = tmp_path / "new-report.json"
    monkeypatch.setattr(runner, "run_evaluation", offline_run)
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_REPORT", str(path))
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_LIMIT", "5")
    assert runner.main() == 1
    assert calls[0]["retrieval_limit"] == 5
    assert json.loads(path.read_text())["results"][0]["metrics"]["precisionAtK"]["score"] == 0.4


def test_blank_expected_phrases_are_rejected():
    query_case = case()
    query_case["expectedAnswerSpans"] = [" "]
    with pytest.raises(ValueError, match="non-empty strings"):
        validate_cases({"cases": [query_case]})

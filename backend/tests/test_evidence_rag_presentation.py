"""Reviewed reference metrics and the clean report contract, entirely offline."""

import json
from math import log2

import pytest

try:
    from app.evaluation_test.evidence_rag import runner
    from app.evaluation_test.evidence_rag.metrics import evaluate_metrics, validate_relevance_judgments
except ModuleNotFoundError:
    from backend.app.evaluation_test.evidence_rag import runner
    from backend.app.evaluation_test.evidence_rag.metrics import evaluate_metrics, validate_relevance_judgments


def passage(chunk, text="fact"):
    return {"sourceId": "s", "chunkId": chunk, "text": text, "citation": chunk}


def case(**overrides):
    return {"caseId": "q", "question": "Which fact?", "expectedOutcome": "answer",
            "systemIds": [], "filters": {}, "conversationHistory": [], "expectedSourceIds": [],
            "expectedChunkIds": [], "expectedCitations": [], "expectedAnswerSpans": ["fact"],
            "relevanceJudgmentsComplete": True,
            "relevanceJudgments": [{"sourceId": "s", "chunkId": c, "relevant": relevant}
                                   for c, relevant in (("a", True), ("b", True), ("x", False))],
            **overrides}


def test_reference_scores_discount_rank_and_duplicate_slots():
    metrics = evaluate_metrics(case(), [passage("x"), passage("a"), passage("a")], 3)
    assert metrics["recallAtK"]["score"] == 0.5
    assert metrics["ndcgAtK"]["score"] == round((1 / log2(3)) / (1 + 1 / log2(3)), 4)
    assert metrics["precisionAtK"]["score"] == 0.3333
    assert metrics["passageReciprocalRankAtK"]["score"] == 0.5


@pytest.mark.parametrize("rows,k,recall,ndcg", [([], 5, 0, 0), ([passage("a")], 1, .5, 1),
    ([passage("a"), passage("b")], 5, 1, 1)])
def test_empty_and_short_rankings(rows, k, recall, ndcg):
    metrics = evaluate_metrics(case(), rows, k)
    assert metrics["recallAtK"]["score"] == recall
    assert metrics["ndcgAtK"]["score"] == ndcg


@pytest.mark.parametrize("overrides,rows,reason", [
    ({"relevanceJudgmentsComplete": False}, [passage("a")], "incomplete_reference_set"),
    ({}, [passage("unknown")], "incomplete_labels"),
    ({"relevanceJudgments": []}, [], "no_relevant_reference"),
    ({"expectedOutcome": "insufficient_evidence", "expectedAnswerSpans": []}, [], "not_applicable"),
])
def test_unscored_reference_metrics_have_explicit_reasons(overrides, rows, reason):
    metrics = evaluate_metrics(case(**overrides), rows, 3)
    for name in ("recallAtK", "ndcgAtK"):
        assert metrics[name] == {"score": None, "status": reason}


@pytest.mark.parametrize("value", [1, "true", None, []])
def test_completeness_flag_is_strict_boolean(value):
    with pytest.raises(ValueError, match="boolean"):
        validate_relevance_judgments(case(relevanceJudgmentsComplete=value))


@pytest.mark.parametrize("limit,keys", [(1, ["1"]), (2, ["1", "2"]), (5, ["1", "3", "5"]),
                                       (10, ["1", "3", "5", "10"])])
def test_modes_share_summary_and_cutoffs_without_changing_search(tmp_path, limit, keys):
    class Search:
        def __init__(self):
            self.calls = 0

        def search(self, **kwargs):
            self.calls += 1
            return [passage("a"), passage("a"), passage("b")]

    path = tmp_path / "cases.json"
    path.write_text(json.dumps({"cases": [case()]}))
    service = Search()
    full, compact = [runner.run_evaluation(case_path=path, retrieval_service=service,
                    retrieval_limit=limit, context_anchors=0, verbose=verbose) for verbose in (True, False)]
    assert service.calls == 2
    assert full["summary"] == compact["summary"]
    result = full["results"][0]
    assert list(result["metricsByK"]) == keys
    assert list(result).index("metricsByK") < list(result).index("retrievedTopK")
    assert all(set(row) == {"sourceId", "chunkId", "text"} for row in result["retrievedTopK"])
    assert len(result["retrievedTopK"]) == min(limit, 3)
    assert "retrievedTopK" not in compact["results"][0]
    assert full["summary"]["recallAtK"]["1"]["score"] == .5


def test_legacy_cases_and_errors_have_correct_aggregate_denominators(tmp_path):
    legacy = case(caseId="legacy")
    legacy.pop("relevanceJudgmentsComplete")
    legacy.pop("relevanceJudgments")
    path = tmp_path / "cases.json"
    path.write_text(json.dumps({"cases": [case(), legacy, case(caseId="bad", question="fail")]}))

    class Search:
        def search(self, **kwargs):
            if kwargs["query"] == "fail":
                raise RuntimeError("offline failure")
            return [passage("a")]

    report = runner.run_evaluation(case_path=path, retrieval_service=Search(), context_anchors=0)
    assert report["summary"]["recallAtK"]["10"] == {
        "score": .5, "scoredCaseCount": 1, "unscoredCaseCount": 1}
    assert report["summary"]["executionErrorCount"] == 1
    assert report["results"][1]["metricsByK"]["10"]["unscoredReasons"]["recallAtK"] == "incomplete_reference_set"
    assert report["results"][2]["error"] == "offline failure"


def test_clean_view_keeps_scoring_trace_internal_and_reports_failed_anchors():
    from importlib import import_module
    presentation = import_module(runner.__package__ + ".presentation")

    class Search:
        def search(self, **kwargs):
            return [passage("a", "missing"), passage("a", "missing"), passage("b", "missing")]

    class Context:
        def get_context(self, **kwargs):
            if kwargs["chunk_id"] == "b":
                raise RuntimeError("context offline")
            return {"results": [passage("a", "missing"), passage("c", "fact"), passage("c", "fact")],
                    "parent": {"text": "parent-only", "textTruncated": True}, "truncated": True}

    raw = runner.evaluate_case(Search(), case(), scope_id="team", context_service=Context(), context_anchors=3)
    assert [step["anchorRank"] for step in raw["contextExpansion"]["steps"]] == [1, 3]
    assert raw["contextExpansion"]["steps"][0]["truncated"] is True
    assert raw["contextExpansion"]["steps"][0]["parent"]["textTruncated"] is True
    assert raw["contextExpansion"]["steps"][0]["results"][2]["duplicate"] is True
    view = presentation.detailed_result(raw)
    assert view["expandedPassages"] == [{"sourceId": "s", "chunkId": "c", "text": "fact"}]
    assert view["metricsByK"]["10"]["answerHitAtK"] == 0
    assert view["contextExpansion"]["expandedHit"] is True
    assert view["contextExpansion"]["errors"][0]["anchorRank"] == 3
    assert view["contextExpansion"]["errors"][0]["error"] == "context offline"
    assert "parent-only" not in json.dumps(view)

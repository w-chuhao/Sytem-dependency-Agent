"""Offline regressions for literal answer coverage and reviewed retrieval metrics."""

import pytest

try:
    from app.evaluation_test.evidence_rag.cases import evaluate_case, validate_cases
    from app.evaluation_test.evidence_rag.runner import summarize_results
except ModuleNotFoundError:
    from backend.app.evaluation_test.evidence_rag.cases import evaluate_case, validate_cases
    from backend.app.evaluation_test.evidence_rag.runner import summarize_results


def passage(chunk, text, source="runbook"):
    return {"sourceId": source, "chunkId": chunk, "text": text}


def make_case(**overrides):
    return {
        "caseId": "retry", "question": "How should PAY-429 be handled?", "expectedOutcome": "answer",
        "systemIds": [], "filters": {}, "conversationHistory": [], "expectedSourceIds": ["runbook"],
        "expectedChunkIds": [], "expectedCitations": [], "expectedAnswerSpans": ["30 seconds", "jitter"],
        "relevanceJudgments": [
            {"sourceId": "runbook", "chunkId": "c1", "relevant": False},
            {"sourceId": "runbook", "chunkId": "c2", "relevant": True},
            {"sourceId": "runbook", "chunkId": "c3", "relevant": True},
        ],
        **overrides,
    }


def evaluate(case=None, rows=None, limit=5):
    class Retrieval:
        def search(self, **kwargs):
            return rows if rows is not None else [
                passage("c1", "Check health."), passage("c2", "Wait 30 seconds."), passage("c3", "Add jitter."),
            ]
    return evaluate_case(Retrieval(), case or make_case(), scope_id="offline-test", limit=limit)


def test_precision_and_answer_ranking_measure_different_things():
    result = evaluate()
    at5 = result["metricsByK"]["5"]
    assert at5["precisionAtK"]["score"] == 0.4
    assert at5["precisionAtK"]["precisionAmongReturned"] == 0.6667
    assert at5["retrievedPhraseCoverageAtK"]["score"] == 1
    assert at5["answerHitAtK"]["score"] == 1
    assert at5["passageReciprocalRankAtK"]["score"] == 0.5
    assert at5["answerReciprocalRankAtK"]["score"] == 0.3333
    assert result["firstCompleteAnswerRank"] == 3
    assert result["firstFullAnswerRank"] is None
    assert result["metricsByK"]["1"]["sourceHitAtK"]["score"] == 1
    assert result["metricsByK"]["1"]["answerHitAtK"]["score"] == 0


@pytest.mark.parametrize("labels,status", [(None, "unlabelled"), ([], "incomplete_labels")])
def test_missing_judgments_remain_unscored(labels, status):
    case = make_case()
    if labels is None:
        case.pop("relevanceJudgments")
    else:
        case["relevanceJudgments"] = labels
    at5 = evaluate(case)["metricsByK"]["5"]
    assert at5["precisionAtK"]["score"] is None
    assert at5["precisionAtK"]["status"] == status
    assert at5["passageReciprocalRankAtK"]["score"] is None
    assert at5["answerHitAtK"]["score"] == 1


def test_label_completeness_is_checked_independently_at_each_cutoff():
    case = make_case(relevanceJudgments=[{"sourceId": "runbook", "chunkId": "c1", "relevant": False}])
    result = evaluate(case)
    assert result["metricsByK"]["1"]["precisionAtK"]["score"] == 0
    assert result["metricsByK"]["3"]["precisionAtK"]["status"] == "incomplete_labels"


def test_same_chunk_id_from_another_source_needs_its_own_label():
    at5 = evaluate(rows=[passage("c2", "30 seconds", source="other")])["metricsByK"]["5"]
    assert at5["precisionAtK"]["unjudgedChunks"] == 1
    assert at5["precisionAtK"]["score"] is None


def test_duplicates_keep_ranking_slots_without_inflating_precision():
    at5 = evaluate(rows=[passage("c2", "30 seconds")] * 5)["metricsByK"]["5"]
    assert at5["precisionAtK"]["score"] == 0.2
    assert at5["precisionAtK"]["duplicateChunks"] == 4
    assert at5["retrievedPhraseCoverageAtK"]["score"] == 0.5
    assert at5["answerHitAtK"]["score"] == 0
    assert at5["answerReciprocalRankAtK"]["score"] == 0


def test_empty_answerable_search_is_a_measured_miss():
    result = evaluate(rows=[])
    at5 = result["metricsByK"]["5"]
    assert at5["precisionAtK"]["score"] == 0
    assert at5["retrievedPhraseCoverageAtK"]["score"] == 0
    assert at5["answerHitAtK"]["score"] == 0
    assert at5["answerReciprocalRankAtK"]["score"] == 0
    assert result["firstCompleteAnswerRank"] is None


def test_normalized_duplicate_phrases_count_once_and_fragments_never_join():
    case = make_case(expectedAnswerSpans=["30 seconds", " 30 SECONDS ", "jitter"])
    result = evaluate(case, rows=[passage("c2", "30"), passage("c3", "seconds. JITTER")])
    coverage = result["metricsByK"]["5"]["retrievedPhraseCoverageAtK"]
    assert coverage["score"] == 0.5
    assert coverage["expectedAnswerSpanCount"] == 2
    assert coverage["missingAnswerSpans"] == ["30 seconds"]
    assert result["firstCompleteAnswerRank"] is None
    assert result["retrievedTopK"][0]["expectedAnswerSpanCount"] == 2


def test_extra_surrounding_text_does_not_penalize_phrase_coverage():
    result = evaluate(rows=[passage("c2", "Background. " * 100 + "30 SECONDS with JITTER" + " Notes." * 100)])
    assert result["firstFullAnswerRank"] == 1
    assert result["answerReciprocalRank"] == 1


def test_discovery_cases_do_not_inflate_source_or_id_hits():
    result = evaluate(make_case(expectedSourceIds=[]))
    at5 = result["metricsByK"]["5"]
    for name in ("sourceHitAtK", "chunkHitAtK", "citationHitAtK"):
        assert at5[name]["score"] is None
    assert at5["answerHitAtK"]["score"] == 1


def test_macro_aggregation_exposes_denominators_and_only_available_cutoffs():
    unlabelled = make_case()
    unlabelled.pop("relevanceJudgments")
    results = [evaluate(), evaluate(unlabelled), evaluate(limit=1)]
    by_k = summarize_results(results)["qualityMetrics"]["byK"]
    assert by_k["5"]["precisionAtK"] == {
        "score": 0.4, "scoredCaseCount": 1, "unscoredCaseCount": 1,
    }
    assert by_k["5"]["answerHitAtK"]["scoredCaseCount"] == 2
    assert by_k["1"]["precisionAtK"]["score"] == 0
    assert "10" not in by_k


def test_first_complete_answer_at_ten_is_not_reported_as_hit_at_five():
    rows = [passage(f"c{i}", "Background") for i in range(9)]
    rows.append(passage("last", "30 seconds and jitter"))
    result = evaluate(rows=rows, limit=10)
    assert result["firstCompleteAnswerRank"] == 10
    assert result["metricsByK"]["5"]["answerHitAtK"]["score"] == 0
    assert result["metricsByK"]["10"]["answerHitAtK"]["score"] == 1
    assert result["answerReciprocalRank"] == 0.1


@pytest.mark.parametrize("judgments", [
    None, {}, [None], [{"sourceId": "s", "chunkId": "c", "relevant": "true"}],
    [{"sourceId": "", "chunkId": "c", "relevant": True}],
])
def test_invalid_labels_are_rejected_before_search(judgments):
    with pytest.raises(ValueError):
        validate_cases({"cases": [make_case(relevanceJudgments=judgments)]})


def test_duplicate_labels_are_rejected():
    case = make_case()
    case["relevanceJudgments"].append(case["relevanceJudgments"][0].copy())
    with pytest.raises(ValueError, match="Duplicate"):
        evaluate(case)

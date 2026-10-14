"""Offline metric regressions using reviewed synthetic retrieval passages."""

import pytest

try:
    from app.evaluation_test.evidence_rag import evaluate_case, validate_cases
    from app.evaluation_test.evidence_rag.metrics import evaluation_cutoffs
    from app.evaluation_test.evidence_rag.runner import summarize_results
except ModuleNotFoundError:
    from backend.app.evaluation_test.evidence_rag import evaluate_case, validate_cases
    from backend.app.evaluation_test.evidence_rag.metrics import evaluation_cutoffs
    from backend.app.evaluation_test.evidence_rag.runner import summarize_results


class Retrieval:
    def __init__(self, rows):
        self.rows = rows
        self.calls = []

    def search(self, **kwargs):
        self.calls.append(kwargs)
        return self.rows


def passage(chunk, text, source="runbook"):
    return {
        "sourceId": source, "chunkId": chunk, "text": text,
        "citation": f"{source} / {chunk}", "filename": "runbook.docx",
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


def evaluate(query_case=None, rows=None, limit=5):
    return evaluate_case(
        Retrieval(rows if rows is not None else [
            passage("c1", "Check health."), passage("c2", "Wait 30 seconds."), passage("c3", "Add jitter."),
        ]), query_case or case(), scope_id="offline-test", limit=limit,
    )


def test_standard_metrics_use_reviewed_passages_and_prefixes():
    result = evaluate()
    metrics = result["metrics"]["byK"]
    assert metrics["1"] == {
        "sourceHit": 1, "precision": 0, "passageReciprocalRank": 0,
        "literalPhraseCoverage": 0, "relevanceStatus": "scored",
    }
    assert metrics["3"]["precision"] == 0.6667
    assert metrics["5"]["precision"] == 0.4  # Fixed K, despite only three returned passages.
    assert metrics["5"]["passageReciprocalRank"] == 0.5
    assert metrics["5"]["literalPhraseCoverage"] == 1
    assert [row["matchedPhraseIndices"] for row in result["retrievedTopK"]] == [[], [0], [1]]


@pytest.mark.parametrize("limit,cutoffs", [
    (1, [1]), (2, [1, 2]), (3, [1, 3]), (4, [1, 3, 4]),
    (5, [1, 3, 5]), (10, [1, 3, 5, 10]), (20, [1, 3, 5, 20]),
    (0, [1]), (25, [1, 3, 5, 20]),
])
def test_cutoffs_follow_configured_limit(limit, cutoffs):
    assert evaluation_cutoffs(limit) == cutoffs
    assert list(evaluate(limit=limit)["metrics"]["byK"]) == [str(k) for k in cutoffs]


@pytest.mark.parametrize("labels,status", [(None, "unlabelled"), ([], "incomplete_labels")])
def test_missing_judgments_are_unscored(labels, status):
    query_case = case()
    if labels is None:
        query_case.pop("relevanceJudgments")
    else:
        query_case["relevanceJudgments"] = labels
    for metric in evaluate(query_case)["metrics"]["byK"].values():
        assert metric["precision"] is None
        assert metric["passageReciprocalRank"] is None
        assert metric["relevanceStatus"] == status
        assert metric["literalPhraseCoverage"] is not None


def test_labels_are_checked_per_cutoff_and_full_identity():
    query_case = case()
    query_case["relevanceJudgments"] = query_case["relevanceJudgments"][:1]
    metrics = evaluate(query_case)["metrics"]["byK"]
    assert metrics["1"]["precision"] == 0
    assert metrics["3"]["precision"] is None
    assert metrics["3"]["relevanceStatus"] == "incomplete_labels"
    wrong_source = evaluate(rows=[passage("c2", "30 seconds and jitter", source="other")])
    assert wrong_source["metrics"]["byK"]["1"]["sourceHit"] == 0
    assert wrong_source["retrievedTopK"][0]["relevant"] is None


def test_duplicate_identities_get_no_extra_precision_credit_and_keep_ranks():
    rows = [passage("c2", "Wait 30 seconds."), passage("c2", "Wait 30 seconds."), passage("c3", "Wait 30 seconds.")]
    result = evaluate(rows=rows)
    assert [row["duplicate"] for row in result["retrievedTopK"]] == [False, True, False]
    assert [row["rank"] for row in result["retrievedTopK"]] == [1, 2, 3]
    assert result["metrics"]["byK"]["3"]["precision"] == 0.6667
    assert result["metrics"]["byK"]["5"]["precision"] == 0.4
    assert result["metrics"]["byK"]["3"]["passageReciprocalRank"] == 1


@pytest.mark.parametrize("labelled", [False, True])
def test_empty_successful_search_has_zero_coverage_and_respects_label_availability(labelled):
    query_case = case()
    if labelled:
        query_case["relevanceJudgments"] = []
    else:
        query_case.pop("relevanceJudgments")
    result = evaluate(query_case, rows=[])
    assert result["resultCount"] == 0
    assert result["retrievedTopK"] == []
    for metric in result["metrics"]["byK"].values():
        assert metric["sourceHit"] == 0
        assert metric["literalPhraseCoverage"] == 0
        assert metric["precision"] == (0 if labelled else None)
        assert metric["passageReciprocalRank"] == (0 if labelled else None)


def test_normalized_duplicate_reference_phrases_count_once_with_original_indices():
    query_case = case()
    query_case["expectedAnswerSpans"] = ["30 seconds", " 30  SECONDS ", "jitter"]
    result = evaluate(query_case)
    assert result["retrievedTopK"][1]["matchedPhraseIndices"] == [0]
    assert result["retrievedTopK"][2]["matchedPhraseIndices"] == [2]
    assert result["metrics"]["byK"]["3"]["literalPhraseCoverage"] == 1


def test_phrase_fragments_do_not_match_across_passage_boundaries():
    query_case = case()
    query_case["expectedAnswerSpans"] = ["30 seconds jitter"]
    result = evaluate(query_case)
    assert result["metrics"]["byK"]["5"]["literalPhraseCoverage"] == 0
    result = evaluate(rows=[passage("c2", "WAIT 30\nSECONDS."), passage("c3", "JITTER!")])
    assert result["metrics"]["byK"]["3"]["literalPhraseCoverage"] == 1


def test_macro_averages_exclude_inspection_cases_and_expose_missing_labels():
    scored = evaluate()
    discovery_case = case()
    discovery_case["caseId"] = "discovery"
    discovery_case["expectedSourceIds"] = []
    discovery_case.pop("relevanceJudgments")
    discovery = evaluate(discovery_case, rows=[passage("c1", "30 seconds")])
    negative = case()
    negative.update({"caseId": "negative", "expectedOutcome": "insufficient_evidence"})
    for field in ("expectedSourceIds", "expectedChunkIds", "expectedCitations", "expectedAnswerSpans"):
        negative[field] = []
    inspection = evaluate(negative)
    assert "metrics" not in inspection
    summary = summarize_results([scored, discovery, inspection])
    assert summary["totalCases"] == 3
    assert summary["answerCaseCount"] == 2
    assert summary["insufficientEvidenceCaseCount"] == 1
    metrics = summary["qualityMetrics"]["byK"]["5"]
    assert metrics["sourceHit"] == {"score": 1, "scoredCaseCount": 1, "unscoredCaseCount": 1}
    assert metrics["precision"] == {"score": 0.4, "scoredCaseCount": 1, "unscoredCaseCount": 1}
    assert metrics["passageMRR"]["score"] == 0.5
    assert metrics["literalPhraseCoverage"]["score"] == 0.75


@pytest.mark.parametrize("bad_labels", [
    [{"sourceId": "runbook", "chunkId": "c1", "relevant": "yes"}],
    [{"sourceId": "", "chunkId": "c1", "relevant": True}],
    [{"sourceId": "runbook", "chunkId": "c1", "relevant": True}] * 2,
    "not-a-list",
])
def test_invalid_relevance_judgments_are_rejected(bad_labels):
    query_case = case()
    query_case["relevanceJudgments"] = bad_labels
    with pytest.raises(ValueError):
        validate_cases({"cases": [query_case]})


def test_abc_regression_finds_owner_at_rank_three_without_generation():
    query_case = case()
    owner = "John, Head (Analytics & Modelling Branch), Division a"
    query_case.update({
        "caseId": "maintenance-plan-owner", "question": "Who is the System Owner for ABC?",
        "standaloneRetrievalQuery": "ABC system owner", "expectedSourceIds": ["maintenance-plan"],
        "expectedAnswerSpans": [owner],
    })
    query_case.pop("relevanceJudgments")
    rows = [passage(str(i), text, source="maintenance-plan") for i, text in enumerate([
        "System Owner (ABC), ICA", "(abc)", f"Update System Owner to {owner}",
        f"Update System Owner to {owner}", "ABC HIGH-LEVEL ARCHITECTURE ABC API endpoints",
    ], 1)]
    service = Retrieval(rows)
    result = evaluate_case(service, query_case, scope_id="default-team")
    assert len(service.calls) == 1
    assert result["retrievalQuery"] == "ABC system owner"
    assert len(result["retrievedTopK"]) == 5
    assert [row["rank"] for row in result["retrievedTopK"]] == [1, 2, 3, 4, 5]
    metrics = result["metrics"]["byK"]
    assert metrics["1"]["sourceHit"] == 1
    assert metrics["1"]["literalPhraseCoverage"] == 0
    assert metrics["3"]["literalPhraseCoverage"] == metrics["5"]["literalPhraseCoverage"] == 1
    assert all(metric["precision"] is None for metric in metrics.values())

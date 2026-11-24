"""Retrieval-plus-context contracts using only offline services and fixed passages."""

import importlib
import json
from types import SimpleNamespace
from uuid import UUID

import pytest

try:
    from app.evaluation_test.evidence_rag import runner
except ModuleNotFoundError:
    from backend.app.evaluation_test.evidence_rag import runner

PACKAGE = runner.__package__
APP = PACKAGE.split(".evaluation_test")[0]


def passage(index, text="pool limit", **kwargs):
    return {"sourceId": "source-1", "chunkId": str(UUID(int=index)),
            "text": text, "citation": f"incident / {index}", **kwargs}


def case(**kwargs):
    return {"caseId": "recovery", "question": "What fixed the incident?",
            "expectedOutcome": "answer", "systemIds": ["payments"], "filters": {},
            "conversationHistory": [], "expectedSourceIds": [], "expectedChunkIds": [],
            "expectedCitations": [], "expectedAnswerSpans": ["pool limit", "restart workers"], **kwargs}


class Search:
    settings = SimpleNamespace(evidence_search_backend="postgres", ai_embedding_model="test",
                               ai_embedding_dimensions=2, evidence_reranker_enabled=True,
                               evidence_reranker_model="test-ranker", ai_model_api_key="secret",
                               evidence_reranker_url="https://private.invalid", opensearch_url="")

    def __init__(self, rows):
        self.rows, self.calls = rows, []

    def search_with_backend(self, **kwargs):
        self.calls.append(kwargs)
        return self.rows, "postgres"


class Context:
    def __init__(self, children=None, parent=None, fail=()):
        self.children, self.parent, self.fail, self.calls = children or [], parent, fail, []

    def get_context(self, **kwargs):
        self.calls.append(kwargs)
        if kwargs["chunk_id"] in self.fail:
            raise RuntimeError("context unavailable")
        return {"results": self.children, "parent": self.parent, "truncated": True}


def run(tmp_path, rows, context=None, cases=None, **kwargs):
    path = tmp_path / "cases.json"
    path.write_text(json.dumps({"datasetName": "offline", "cases": cases or [case()]}))
    search = Search(rows)
    report = runner.run_evaluation(case_path=path, retrieval_service=search,
                                   context_service=context or Context(), **kwargs)
    return report, search


def test_one_search_top_three_distinct_anchors_and_separate_baseline(tmp_path):
    context = Context([passage(9, "restart workers", textTruncated=True)])
    rows = [passage(1), passage(1), passage(2), passage(3), passage(4)]
    report, search = run(tmp_path, rows, context)
    result = report["results"][0]
    expansion = result["contextExpansion"]
    assert len(search.calls) == 1
    assert context.calls == [{"chunk_id": passage(i)["chunkId"], "scope_id": "default-team", "window": 1}
                             for i in (1, 2, 3)]
    assert len(result["retrievedTopK"]) == 5
    assert result["phraseCoverage"] == 0.5
    assert result["firstCompleteAnswerRank"] is None
    assert result["metricsByK"]["10"]["answerHitAtK"] == 0
    assert expansion["expandedCoverage"] == 1
    assert expansion["coverageGain"] == 0.5
    assert expansion["firstCompleteExpansionStep"] == 1
    assert result["expandedPassages"] == [{"sourceId": "source-1", "chunkId": passage(9)["chunkId"], "text": "restart workers"}]


def test_parent_only_matches_never_score_and_whole_phrases_stay_separate(tmp_path):
    context = Context([passage(2, "restart"), passage(3, "workers")],
                      parent={"text": "restart workers", "parentId": "p", "textTruncated": True})
    report, _ = run(tmp_path, [passage(1, "POOL  LIMIT")], context,
                    cases=[case(expectedAnswerSpans=["pool limit", "POOL  LIMIT", "restart workers"])])
    expansion = report["results"][0]["contextExpansion"]
    assert expansion["expandedCoverage"] == 0.5
    assert expansion["expandedHit"] is False
    assert "Parent (diagnostic only)" not in runner.format_console_report(report)
    assert [row["text"] for row in report["results"][0]["expandedPassages"]] == ["restart", "workers"]


def test_expand_even_after_initial_hit_and_preserve_rank_diagnostics(tmp_path):
    row = passage(1, "pool limit restart workers", retrievalDiagnostics={"reranker": "applied"})
    context = Context()
    report, _ = run(tmp_path, [row], context)
    result = report["results"][0]
    assert len(context.calls) == 1
    assert result["contextExpansion"]["firstCompleteExpansionStep"] is None
    assert set(result["retrievedTopK"][0]) == {"sourceId", "chunkId", "text"}
    settings = report["runContext"]
    assert settings["settings"]["evidence_reranker_enabled"] is True
    assert "secret" not in json.dumps(settings) and "private.invalid" not in json.dumps(settings)
    assert len(settings["caseFileSha256"]) == 64


def test_partial_expansion_preserves_search_and_excludes_expanded_average(tmp_path):
    context = Context([passage(9, "restart workers")], fail=[passage(1)["chunkId"]])
    report, _ = run(tmp_path, [passage(1), passage(2)], context)
    result = report["results"][0]
    assert result["status"] == "completed" and result["phraseCoverage"] == 0.5
    assert result["contextExpansion"]["expandedCoverage"] == 1
    assert len(context.calls) == 2
    summary = report["summary"]["contextExpansion"]
    assert summary["executionErrorCount"] == 1
    assert summary["scoredCaseCount"] == 0
    assert summary["expandedCoverage"] is None


@pytest.mark.parametrize("rows,anchors,negative", [([], 3, False), ([passage(1)], 0, False),
                                                   ([passage(1)], 3, True)])
def test_empty_disabled_and_negative_cases_never_expand(tmp_path, rows, anchors, negative):
    context = Context()
    cases = [case(expectedOutcome="insufficient_evidence", expectedAnswerSpans=[])] if negative else None
    report, _ = run(tmp_path, rows, context, cases=cases, context_anchors=anchors)
    assert context.calls == []
    if negative or not anchors:
        assert "contextExpansion" not in report["results"][0]
    else:
        assert report["summary"]["contextExpansion"]["expandedHitRate"] == 0


@pytest.mark.parametrize("children", [[], [passage(9, "restart workers", sourceId="other")],
                                      [passage(9, "restart workers", citation="")]])
def test_missing_or_invalid_context_cannot_award_coverage(tmp_path, children):
    report, _ = run(tmp_path, [passage(1)], Context(children))
    expansion = report["results"][0]["contextExpansion"]
    assert expansion["expandedCoverage"] == 0.5
    assert expansion["errorCount"] == (0 if not children else 1)


@pytest.mark.parametrize("anchors,window", [(-1, 1), (11, 1), (3, -1), (3, 3), (True, 1)])
def test_invalid_policy_rejected_before_search(tmp_path, anchors, window):
    with pytest.raises(ValueError):
        run(tmp_path, [], context_anchors=anchors, context_window=window)


def test_compact_keeps_baseline_miss_and_small_expansion_outcome(tmp_path):
    report, _ = run(tmp_path, [passage(1)], Context([passage(9, "restart workers")]), verbose=False)
    result = report["results"][0]
    assert result["status"] == "miss" and result["contextExpansion"]["expandedHit"] is True
    assert "steps" not in result["contextExpansion"]
    assert "Context expansion" in runner.format_console_report(report)


@pytest.mark.parametrize("fail,exit_code", [(False, 0), (True, 1)])
def test_focused_cli_detailed_default_and_no_judge(tmp_path, monkeypatch, fail, exit_code):
    path, destination = tmp_path / "cases.json", tmp_path / "reports" / "run.json"
    path.write_text(json.dumps({"cases": [case()]}))
    search = Search([passage(1)])
    context = Context(fail=[passage(1)["chunkId"]] if fail else [])
    original = runner.run_evaluation
    monkeypatch.setattr(runner, "run_evaluation", lambda **kw: original(
        retrieval_service=search, context_service=context, **kw))
    runtime = importlib.import_module(PACKAGE + ".relevance.runtime")
    monkeypatch.setattr(runtime, "create_relevance_judge", lambda *a: pytest.fail("Judge constructed"))
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_CASES", str(path))
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_REPORT", str(destination))
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_AI_JUDGE", "0")
    monkeypatch.delenv("EVIDENCE_RAG_EVALUATION_VERBOSE", raising=False)
    monkeypatch.delenv("EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS", raising=False)
    assert runner.main() == exit_code
    report = json.loads(destination.read_text())
    assert report["reportVersion"] == 24 and report["reportDetail"] == "detailed"
    assert "aiJudge" not in report
    assert not list(destination.parent.glob("*judge*"))


def test_lightweight_factory_constructs_no_text_graph_or_ingestion_clients(monkeypatch):
    config = importlib.import_module(APP + ".core.config")
    clients = importlib.import_module(APP + ".services.ai_model")
    evidence = importlib.import_module(APP + ".services.evidence.service")
    factory = importlib.import_module(PACKAGE + ".retrieval")
    def forbidden(*args, **kwargs):
        pytest.fail("Non-retrieval client was constructed")
    monkeypatch.setattr(config, "get_settings", lambda: SimpleNamespace(
        evidence_retrieval_default_limit=5, ai_embedding_dimensions=2))
    monkeypatch.setattr(clients, "AIEmbeddingClient", lambda: object())
    monkeypatch.setattr(clients, "AITextClient", forbidden)
    monkeypatch.setattr(evidence, "EvidenceService", forbidden)
    monkeypatch.setattr(evidence, "Neo4jGraphRepository", forbidden)
    monkeypatch.setattr(evidence, "IngestionPipelineService", forbidden, raising=False)
    adapter = factory.create_document_retrieval_service()
    assert adapter.retrieval.embedding_dimensions == 2


def test_context_failures_do_not_stop_later_cases(tmp_path):
    class FailOnce(Context):
        def get_context(self, **kwargs):
            if not self.calls:
                self.calls.append(kwargs)
                raise RuntimeError("temporary read failure")
            return super().get_context(**kwargs)
    context = FailOnce([passage(9, "restart workers")])
    report, search = run(tmp_path, [passage(1)], context,
                         cases=[case(), case(caseId="second")])
    assert len(search.calls) == 2
    summary = report["summary"]["contextExpansion"]
    assert summary["scoredCaseCount"] == 1 and summary["unscoredCaseCount"] == 1
    assert summary["expandedHitRate"] == 1
    assert report["results"][0]["contextExpansion"]["status"] == "partial"
    assert report["results"][1]["contextExpansion"]["status"] == "completed"


def test_production_context_preserves_scope_parent_window_and_truncation(monkeypatch):
    repository_module = importlib.import_module(APP + ".repositories.evidence_repository")
    context_module = importlib.import_module(APP + ".services.evidence.context")
    repository = repository_module.EvidenceRepository()
    calls = []
    def empty_context(query, arguments):
        calls.append(arguments)
        # Authorization and parent boundaries remain owned by production SQL.
        assert "source.scope_id = %(scope_id)s" in query
        assert "source.status = 'active'" in query
        assert "chunk.parent_id = anchor.parent_id" in query
        assert "left(chunk.chunk_text, 8000)" in query
        assert "LIMIT 5" in query
        return []
    monkeypatch.setattr(repository, "_rows", empty_context)
    monkeypatch.setattr(repository, "passage_parent", lambda *a: pytest.fail("Parent read without visible anchor"))
    result = context_module.EvidenceContextService(repository).get_context(
        chunk_id=passage(1)["chunkId"], scope_id="restricted-team", window=1)
    assert calls == [{"chunk_id": UUID(int=1), "scope_id": "restricted-team", "window": 1}]
    assert result["results"] == [] and result["parent"] is None


@pytest.mark.parametrize("value", ["-1", "11", "invalid"])
def test_cli_rejects_invalid_expansion_configuration_before_search(tmp_path, monkeypatch, value):
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS", value)
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_AI_JUDGE", "0")
    monkeypatch.setattr(runner, "_create_retrieval_service", lambda: pytest.fail("Search constructed"))
    assert runner.main() == 1


@pytest.mark.parametrize("verbose,error", [("1", False), ("0", False), ("1", True)])
def test_stdout_json_has_no_logs_or_container_report_writes(tmp_path, monkeypatch, capsys, verbose, error):
    report = {"summary": {"executionErrorCount": int(error)},
              "results": [{"caseId": "bad", "status": "error", "error": "offline"}] if error else []}
    def noisy_run(**kwargs):
        print("embedding diagnostic")
        assert kwargs["verbose"] is (verbose == "1")
        return report
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_REPORT", "-")
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_AI_JUDGE", "0")
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_VERBOSE", verbose)
    monkeypatch.setattr(runner, "run_evaluation", noisy_run)
    monkeypatch.setattr(runner, "write_report", lambda *a: pytest.fail("Container report write"))
    assert runner.main() == int(error)
    output = capsys.readouterr()
    assert json.loads(output.out) == report
    assert "embedding diagnostic" in output.err
    assert ("ERROR bad" in output.err) is error


def test_stdout_json_rejects_judge_artifacts_before_client_construction(monkeypatch, capsys):
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_REPORT", "-")
    monkeypatch.setenv("EVIDENCE_RAG_EVALUATION_AI_JUDGE", "1")
    monkeypatch.setattr(runner, "run_evaluation", lambda **kw: pytest.fail("Retrieval started"))
    assert runner.main() == 1
    output = capsys.readouterr()
    assert output.out == "" and "AI_JUDGE=0" in output.err

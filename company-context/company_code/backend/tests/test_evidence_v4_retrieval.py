"""V4 ranking experiments preserve authorization, citations, and fallback behavior."""

import json
from types import SimpleNamespace
from uuid import uuid4

import pytest

from backend.app.core.config import Settings
from backend.app.services.evidence.retrieval import EvidenceRetrievalService
from backend.app.services.evidence.retrieval_intent import EvidenceRetrievalIntent
from backend.app.services.evidence.reranking import EvidenceReranker


def settings(**overrides):
    values = dict(evidence_search_backend="postgres", opensearch_url="", ai_embedding_dimensions=2,
                  evidence_ranking_method="rrf", evidence_exact_match_boost_enabled=True,
                  evidence_reranker_enabled=False, evidence_reranker_candidate_limit=20,
                  evidence_reranker_url="https://rerank.example.test/score", evidence_reranker_api_key="",
                  evidence_reranker_model="test-model", evidence_reranker_max_chars=100,
                  evidence_reranker_timeout_seconds=0.5)
    return SimpleNamespace(**{**values, **overrides})


def row(text, semantic=0.8, lexical=1, **overrides):
    return {"id": uuid4(), "source_id": uuid4(), "chunk_text": text, "metadata": {},
            "citation_label": "runbook p. 2", "semantic_score": semantic,
            "lexical_score": lexical, **overrides}


class Embeddings:
    def embed_text(self, *_args):
        return [0.1, 0.2]


def service(monkeypatch, rows, **overrides):
    monkeypatch.setattr("backend.app.services.evidence.retrieval.get_settings", lambda: settings(**overrides))

    class Repository:
        def search_hybrid_chunks(self, **kwargs):
            self.kwargs = kwargs
            return rows

    return EvidenceRetrievalService(Repository(), Embeddings(), embedding_dimensions=2)


def test_intent_normalizes_systems_and_does_not_infer_lifecycle_filters():
    intent = EvidenceRetrievalIntent.build('Use "Gateway" retry.timeout for INC-42 version 2.3 on 2026-11-02',
                                          [" payment-api ", "payment-api"], {"documentType": "runbook"})
    assert intent.system_ids == ("payment-api",)
    assert dict(intent.filters) == {"documentType": "runbook"}
    assert set(intent.exact_terms) == {"gateway", "retry.timeout", "inc-42", "2.3", "2026-11-02", "payment-api"}
    assert intent.matched_terms("INC-420 uses retry.timeout.extra") == []
    assert intent.matched_terms("INC-42: set retry.timeout = 3") == ["retry.timeout", "inc-42"]


@pytest.mark.parametrize("method", ["legacy", "rrf"])
def test_exact_match_improves_rank_with_citations_and_filters_intact(monkeypatch, method):
    other = row("Resolve E-1234 by restarting.", semantic=0.9, lexical=1.1)
    exact = row("Resolve E-123 by increasing the pool.")
    search = service(monkeypatch, [other, exact], evidence_ranking_method=method)
    result = search.search(query="Fix E-123", scope_id="team", system_ids=[" app "],
                           filters={"documentType": "runbook"}, limit=1)[0]
    assert result["chunkId"] == str(exact["id"])
    assert result["citation"] == exact["citation_label"]
    assert result["retrievalDiagnostics"]["exactMatches"] == ["e-123"]
    assert search.repository.kwargs["scope_id"] == "team"
    assert search.repository.kwargs["system_ids"] == ["app"]
    assert search.repository.kwargs["filters"] == {"documentType": "runbook"}


def test_disabled_boost_retains_legacy_order(monkeypatch):
    rows = [row("A semantically strong passage", semantic=0.9), row("Fix E-123", semantic=0.8)]
    search = service(monkeypatch, rows, evidence_ranking_method="legacy", evidence_exact_match_boost_enabled=False)
    results = search.search(query="E-123", scope_id="team")
    assert results[0]["chunkId"] == str(rows[0]["id"])
    assert all(item["retrievalDiagnostics"]["exactMatchBoost"] == 0 for item in results)


def test_exact_boost_cannot_revive_irrelevant_or_structural_chunks(monkeypatch):
    rows = [row("E-123", semantic=0.29, lexical=0), row("# E-123"),
            row("E-123", metadata={"headings": ["E-123"]})]
    assert service(monkeypatch, rows).search(query="E-123", scope_id="team") == []


def test_rrf_is_independent_of_raw_score_scale_and_input_order():
    rows = [row("First", id="a", semantic=0.9, lexical=1), row("Second", id="b", semantic=0.8, lexical=2)]
    fused = EvidenceRetrievalService._fuse_candidates(rows)
    scaled = EvidenceRetrievalService._fuse_candidates([{**r, "lexical_score": r["lexical_score"] * 1000} for r in reversed(rows)])
    assert {r["id"]: r["fusion_score"] for r in fused} == {r["id"]: r["fusion_score"] for r in scaled}
    assert fused[0]["fusion_score"] == pytest.approx(1 / 61 + 1 / 62)
    assert all("fusion_score" not in r for r in rows)


def test_reranker_receives_only_bounded_filtered_unique_passages(monkeypatch):
    rows = [row(f"Recovery instruction number {i}", id=f"{i:03d}") for i in range(45)]
    rows += [row("# Recovery"), {**rows[0], "id": uuid4()}]
    search = service(monkeypatch, rows, evidence_reranker_enabled=True)

    def score(_self, query, passages):
        assert query == "recovery"
        assert len(passages) == 20
        assert all(p["text"] != "# Recovery" for p in passages)
        assert len({p["text"] for p in passages}) == 20
        return list(range(20))

    monkeypatch.setattr(EvidenceReranker, "score", score)
    results = search.search(query="recovery", scope_id="team", limit=3)
    assert [r["text"] for r in results] == [f"Recovery instruction number {i}" for i in [19, 18, 17]]
    assert results[0]["retrievalDiagnostics"]["reranker"] == "applied"
    assert results[0]["retrievalDiagnostics"]["scoreMarginToNext"] == 1


def test_reranker_failure_preserves_deterministic_results_and_backend(monkeypatch):
    rows = [row("Resolve E-123."), row("Restart services.")]
    search = service(monkeypatch, rows, evidence_reranker_enabled=True)
    def fail(*_args):
        raise TimeoutError("offline")
    monkeypatch.setattr(EvidenceReranker, "score", fail)
    results = search.search(query="E-123", scope_id="team")
    assert results[0]["chunkId"] == str(rows[0]["id"])
    assert search.last_search_backend == "postgres"
    assert all(r["retrievalDiagnostics"]["reranker"] == "fallback" for r in results)


def test_opensearch_rejects_stale_candidates_before_reranking(monkeypatch):
    active, stale = row("Fix E-123."), row("Old E-123 procedure.")
    search = service(monkeypatch, [], evidence_search_backend="opensearch", evidence_reranker_enabled=True)
    class Index:
        def search_candidates(self, **kwargs):
            assert kwargs["system_ids"] == ["app"]
            return [{"id": str(r["id"]), "fusion_score": 0.03} for r in (active, stale)]
    monkeypatch.setattr("backend.app.services.evidence.retrieval.OpenSearchEvidenceIndex", lambda _: Index())
    def hydrate(**kwargs):
        assert kwargs["scope_id"] == "team"
        assert kwargs["filters"] == {"documentType": "runbook"}
        return [active]
    search.repository.active_chunks_by_ids = hydrate
    def score(_self, _query, passages):
        assert [p["chunkId"] for p in passages] == [str(active["id"])]
        return [0.9]
    monkeypatch.setattr(EvidenceReranker, "score", score)
    results = search.search(query="E-123", scope_id="team", system_ids=["app"], filters={"documentType": "runbook"})
    assert len(results) == 1
    assert search.last_search_backend == "opensearch"


def mock_response(monkeypatch, results, calls):
    class Response:
        def __enter__(self): return self
        def __exit__(self, *_args): pass
        def read(self, _limit): return json.dumps({"results": results}).encode()
    def request(req, **kwargs):
        calls.append((json.loads(req.data), kwargs))
        return Response()
    monkeypatch.setattr("backend.app.services.evidence.reranking.urlopen", request)


def test_http_reranker_bounds_text_timeout_and_maps_indices(monkeypatch):
    calls = []
    mock_response(monkeypatch, [{"index": 1, "relevance_score": 0.9}, {"index": 0, "relevance_score": 0.1}], calls)
    scores = EvidenceReranker(settings()).score("x" * 3000, [{"text": "y" * 500}, {"text": "second"}])
    assert scores == [0.1, 0.9]
    body, kwargs = calls[0]
    assert len(body["query"]) == 2000
    assert len(body["documents"][0]) == 100
    assert body["top_n"] == 2
    assert kwargs["timeout"] == 0.5


@pytest.mark.parametrize("results", [[], [{"index": 4, "relevance_score": 1}],
    [{"index": 0, "relevance_score": float("nan")}], [{"index": True, "relevance_score": 1}],
    [{"index": 0, "relevance_score": 1}, {"index": 0, "relevance_score": 2}]])
def test_http_reranker_rejects_incomplete_invalid_or_duplicate_scores(monkeypatch, results):
    mock_response(monkeypatch, results, [])
    with pytest.raises(ValueError):
        EvidenceReranker(settings()).score("recovery", [{"text": "Restart."}])


def test_http_reranker_rejects_credentials_over_plain_http():
    with pytest.raises(ValueError, match="HTTPS"):
        EvidenceReranker(settings(evidence_reranker_url="http://localhost/score", evidence_reranker_api_key="secret")).score("q", [])


def test_v4_experiments_default_off_and_configuration_is_bounded():
    configured = Settings(_env_file=None)
    assert configured.evidence_ranking_method == "legacy"
    assert not configured.evidence_exact_match_boost_enabled
    assert not configured.evidence_reranker_enabled
    with pytest.raises(ValueError):
        Settings(_env_file=None, EVIDENCE_RERANKER_CANDIDATE_LIMIT=100)

"""Offline checks for the optional OpenSearch evidence projection."""

from types import SimpleNamespace
from urllib.error import HTTPError
from uuid import uuid4

import pytest

from backend.app.services.evidence.opensearch_backfill import backfill
from backend.app.services.evidence.opensearch_trial import OpenSearchEvidenceIndex
from backend.app.services.evidence.retrieval import EvidenceRetrievalService


def settings(**overrides):
    values = {
        "opensearch_url": "https://search.example.test", "opensearch_evidence_index": "evidence-trial-v1",
        "opensearch_username": "", "opensearch_password": "", "opensearch_timeout_seconds": 5,
        "opensearch_ca_cert": "", "ai_embedding_dimensions": 2,
    }
    return SimpleNamespace(**{**values, **overrides})


def test_trial_index_uses_existing_chunk_id_and_rejects_wrong_dimensions(monkeypatch):
    index = OpenSearchEvidenceIndex(settings())
    calls = []
    monkeypatch.setattr(index, "_request", lambda *args, **kwargs: calls.append((args, kwargs)) or {"errors": False})
    chunk_id = uuid4()
    row = {
        "id": chunk_id, "source_id": uuid4(), "scope_id": "team-a", "system_ids": ["payment-api"],
        "document_type": "runbook", "chunk_text": "Restart the gateway.", "embedding": "[0.1,0.2]",
    }
    assert index.index_chunks([row]) == 1
    assert str(chunk_id) in calls[0][0][2]
    assert '"scopeId": "team-a"' in calls[0][0][2]
    with pytest.raises(ValueError, match="dimensions"):
        index.index_chunks([{**row, "embedding": "[0.1]"}])


def test_trial_mapping_matches_existing_embedding_dimensions(monkeypatch):
    index = OpenSearchEvidenceIndex(settings())
    calls = []

    def request(method, path, body=None):
        calls.append((method, path, body))
        if method == "HEAD":
            raise HTTPError(path, 404, "missing", {}, None)
        return {}

    monkeypatch.setattr(index, "_request", request)
    index.ensure_index()
    mapping = calls[1][2]["mappings"]["properties"]["embedding"]
    assert mapping["dimension"] == 2
    assert mapping["method"]["engine"] == "faiss"


def test_trial_search_filters_both_retrievers_and_fuses_ranks(monkeypatch):
    index = OpenSearchEvidenceIndex(settings())
    requests = []
    lexical = {"hits": {"hits": [{"_id": "a", "_score": 8}, {"_id": "b", "_score": 4}]}}
    semantic = {"hits": {"hits": [{"_id": "b", "_score": 0.9}, {"_id": "c", "_score": 0.8}]}}
    responses = iter([lexical, semantic])

    def request(_method, _path, body):
        requests.append(body)
        return next(responses)

    monkeypatch.setattr(index, "_request", request)
    results = index.search_candidates(query="gateway", embedding=[0.1, 0.2], scope_id="team-a",
                                      system_ids=["payment-api"], source_id=None,
                                      filters={"documentType": "runbook"}, limit=5)
    assert [row["id"] for row in results] == ["b", "a", "c"]
    assert requests[0]["query"]["bool"]["filter"][0] == {"term": {"scopeId": "team-a"}}
    assert requests[1]["query"]["knn"]["embedding"]["filter"]["bool"]["filter"] == requests[0]["query"]["bool"]["filter"]


def test_trial_results_are_hydrated_from_active_scoped_postgres_rows(monkeypatch):
    chunk_id = uuid4()
    parent_id = uuid4()
    source_id = uuid4()

    class Repository:
        def active_chunks_by_ids(self, **kwargs):
            assert kwargs["scope_id"] == "team-a"
            assert kwargs["ids"] == [chunk_id]
            return [{"id": chunk_id, "source_id": source_id, "parent_id": parent_id, "chunk_text": "Gateway owner is Ada.",
                     "citation_label": "runbook p. 2", "metadata": {"pageNumbers": [2]},
                     "system_ids": ["payment-api"], "document_type": "runbook"}]

    monkeypatch.setattr(OpenSearchEvidenceIndex, "search_candidates", lambda *_args, **_kwargs: [
        {"id": str(chunk_id), "semantic_score": 0.9, "lexical_score": 3.1, "fusion_score": 0.03},
    ])
    monkeypatch.setattr("backend.app.services.evidence.retrieval.get_settings", lambda: settings())
    service = EvidenceRetrievalService(Repository(), None, embedding_dimensions=2)
    result = service._search_opensearch("owner", [0.1, 0.2], "team-a", ["payment-api"], None, {}, 5)
    assert result[0]["chunkId"] == str(chunk_id)
    assert result[0]["parentId"] == str(parent_id)
    assert result[0]["citation"] == "runbook p. 2"
    assert result[0]["pageNumbers"] == [2]


def test_backfill_is_read_only_until_apply():
    chunk_id = uuid4()

    class Repository:
        def active_chunk_batch(self, *, after_id=None, **_kwargs):
            return [{"id": chunk_id}] if after_id is None else []

    class Index:
        def __init__(self):
            self.calls = []

        def ensure_index(self):
            self.calls.append("ensure")

        def index_chunks(self, rows):
            self.calls.append(rows)

    index = Index()
    assert backfill(repository=Repository(), index=index) == 1
    assert index.calls == []
    assert backfill(apply=True, repository=Repository(), index=index) == 1
    assert index.calls == ["ensure", [{"id": chunk_id}]]


def test_search_falls_back_to_postgres_when_opensearch_fails(monkeypatch):
    class Embeddings:
        def embed_text(self, *_args):
            return [0.1, 0.2]

    class Repository:
        def search_hybrid_chunks(self, **_kwargs):
            return [{"id": uuid4(), "source_id": uuid4(), "chunk_text": "Gateway restarted.",
                     "citation_label": "runbook p. 1", "metadata": {},
                     "semantic_score": 0.8, "lexical_score": 0.2}]

    monkeypatch.setattr("backend.app.services.evidence.retrieval.get_settings",
                        lambda: settings(evidence_search_backend="opensearch"))
    service = EvidenceRetrievalService(Repository(), Embeddings(), embedding_dimensions=2)
    monkeypatch.setattr(service, "_search_opensearch", lambda *_args: (_ for _ in ()).throw(RuntimeError("offline")))
    result = service.search(query="gateway", scope_id="team-a")
    assert len(result) == 1
    assert result[0]["citation"] == "runbook p. 1"


@pytest.mark.parametrize(
    ("backend", "url", "expected"),
    [
        ("auto", "https://search.example.test", "opensearch"),
        ("auto", "", "postgres"),
        ("postgres", "https://search.example.test", "postgres"),
    ],
)
def test_search_backend_selection(monkeypatch, backend, url, expected):
    class Embeddings:
        def embed_text(self, *_args):
            return [0.1, 0.2]

    class Repository:
        def search_hybrid_chunks(self, **_kwargs):
            calls.append("postgres")
            return []

    calls = []
    monkeypatch.setattr(
        "backend.app.services.evidence.retrieval.get_settings",
        lambda: settings(evidence_search_backend=backend, opensearch_url=url),
    )
    service = EvidenceRetrievalService(Repository(), Embeddings(), embedding_dimensions=2)
    monkeypatch.setattr(service, "_search_opensearch", lambda *_args: calls.append("opensearch") or [])
    assert service.search(query="gateway", scope_id="team-a") == []
    assert calls == [expected]

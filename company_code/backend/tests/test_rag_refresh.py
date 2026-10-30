"""Offline refresh contracts; run against the reconstructed R22-R29 company app."""

from contextlib import contextmanager
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError
from uuid import uuid4

import pytest

from app.repositories.evidence_refresh_repository import EvidenceRefreshRepository
from app.services.evidence.refresh import policy
from app.services.evidence.refresh.preparation import StoredDocumentPreparation
from app.services.evidence.refresh.projection import RefreshProjection
from app.services.evidence.refresh.service import RagRefreshService, vector


VERSIONS = {"extraction": "e1", "chunking": "c2", "embedding": "v1"}


def make_source(tmp_path):
    path = tmp_path / "original.txt"
    path.write_text("The service recovered after replacing the cable.", encoding="utf-8")
    return {"id": uuid4(), "scope_id": "default-team", "status": "active", "metadata": {},
            "storage_path": str(path), "checksum": hashlib.sha256(path.read_bytes()).hexdigest(),
            "original_filename": "incident.txt"}


def make_chunk(source, text="Old paragraph"):
    return {"id": uuid4(), "source_id": source["id"], "chunk_index": 0, "chunk_text": text,
            "citation_label": "incident.txt · item 1", "token_count": 3, "metadata": {},
            "embedding_provider": "configured", "embedding_model": "test", "embedding": "[0.5,0.5]"}


class FakeRepository:
    def __init__(self, source, chunks):
        self.source, self.data = deepcopy(source), deepcopy(chunks)
        self.committed = deepcopy((self.source, self.data))
        self.replacements = self.checkpoints = 0
        self.block_references = False

    def sources(self, scope, source_id=None):
        return [deepcopy(self.source)] if scope == self.source["scope_id"] and (source_id is None or source_id == self.source["id"]) else []

    @contextmanager
    def locked(self, source_id, scope):
        try:
            yield self, deepcopy(self.source)
            self.commit()
        except Exception:
            self.source, self.data = deepcopy(self.committed)
            raise

    def commit(self):
        self.committed = deepcopy((self.source, self.data))

    def chunks(self, connection, source_id):
        return deepcopy(self.data)

    def parents(self, connection, source_id):
        return []

    def assert_replaceable(self, connection, source, removed, *, lock=True):
        if removed and self.block_references:
            raise ValueError("Citation review required")

    def assert_dimensions(self, connection, dimensions):
        assert dimensions == 2

    def replace(self, connection, source, chunks, parents, state):
        self.replacements += 1
        self.data = deepcopy(chunks)
        self.checkpoint(connection, source["id"], state)

    def checkpoint(self, connection, source_id, state):
        self.checkpoints += 1
        self.source["metadata"]["ragRefresh"] = deepcopy(state)

    def projection_rows(self, connection, source_id):
        return self.data


class FakePreparation:
    def __init__(self, root):
        self.root = root
        self.calls = 0
        self.records = [{"text": "New complete paragraph", "token_count": 3, "metadata": {}}]

    def source_path(self, source):
        assert Path(source["storage_path"]).exists()

    def directory(self, source):
        return self.root / ".rag-refresh" / str(source["id"])

    def prepare(self, source, versions):
        self.calls += 1
        return deepcopy(self.records)

    def backup(self, source, chunks, parents):
        return "private-backup.json"


class FakeProjection:
    count = 1
    fail = False
    calls = 0

    def inspect(self, source):
        return self.count

    def replace(self, source, rows):
        self.calls += 1
        if self.fail:
            raise RuntimeError("projection failure")
        self.count = len(rows)


@pytest.fixture
def harness(tmp_path, monkeypatch):
    monkeypatch.setattr("app.services.evidence.refresh.service.versions", lambda _: VERSIONS.copy())
    source = make_source(tmp_path)
    repository = FakeRepository(source, [make_chunk(source)])
    preparation = FakePreparation(tmp_path)
    projection = FakeProjection()
    model = SimpleNamespace(calls=0)

    def embed(text, purpose):
        model.calls += 1
        return [0.2, 0.8]

    model.embed_text = embed
    settings = SimpleNamespace(ai_embedding_dimensions=2, ai_embedding_model="test")
    service = RagRefreshService(settings, repository, preparation, projection, lambda: model)
    return SimpleNamespace(service=service, repo=repository, prep=preparation, projection=projection, model=model, source=source)


def test_dry_run_no_models_writes_or_conversion(harness, tmp_path):
    h = harness
    output = []
    assert h.service.run(scope_id="default-team", emit=output.append) == 0
    assert json.loads(output[0])["action"] == "rechunk"
    assert h.prep.calls == h.model.calls == h.repo.replacements == h.repo.checkpoints == 0
    assert not (tmp_path / ".rag-refresh").exists()


def test_refresh_then_repeat_is_noop(harness):
    h = harness
    assert h.service.run(scope_id="default-team", apply=True) == 0
    assert h.prep.calls == h.model.calls == h.repo.replacements == 1
    assert h.repo.source["id"] == h.source["id"]
    assert h.repo.source["metadata"]["ragRefresh"]["projectionPending"] is False
    assert h.service.run(scope_id="default-team", apply=True) == 0
    assert h.prep.calls == h.model.calls == h.repo.replacements == 1


def test_projection_failure_resumes_without_rechunk_or_reembed(harness):
    h = harness
    h.projection.fail = True
    assert h.service.run(scope_id="default-team", apply=True) == 1
    assert h.repo.source["metadata"]["ragRefresh"]["projectionPending"] is True
    assert h.repo.data[0]["chunk_text"] == "New complete paragraph"
    h.projection.fail = False
    assert h.service.run(scope_id="default-team", apply=True) == 0
    assert h.prep.calls == h.model.calls == h.repo.replacements == 1


def test_embedding_failure_preserves_old_data_and_resumes_cached_chunks(harness):
    h = harness
    original = deepcopy(h.repo.data)
    h.prep.records.append({"text": "Second paragraph", "token_count": 2, "metadata": {}})
    def embed(text, purpose):
        h.model.calls += 1
        if text.startswith("Second"):
            raise RuntimeError("model unavailable")
        return [0.2, 0.8]
    h.model.embed_text = embed
    assert h.service.run(scope_id="default-team", apply=True) == 1
    assert h.repo.data == original
    assert h.repo.source["metadata"] == {}
    h.model.embed_text = lambda *args: [0.4, 0.6]
    assert h.service.run(scope_id="default-team", apply=True) == 0
    assert h.repo.data[0]["embedding"] == [0.2, 0.8]
    assert h.repo.data[1]["embedding"] == [0.4, 0.6]


def test_missing_index_repaired_without_model_calls(harness):
    h = harness
    h.service.run(scope_id="default-team", apply=True)
    h.projection.count = -1
    assert h.service.run(scope_id="default-team", apply=True) == 0
    assert h.model.calls == h.prep.calls == 1
    assert h.projection.count == 1


def test_explicit_reindex_does_not_invent_chunking_version(harness):
    h = harness
    Path(h.source["storage_path"]).unlink()
    assert h.service.run(scope_id="default-team", apply=True, reindex=True) == 0
    assert "versions" not in h.repo.source["metadata"]["ragRefresh"]
    assert h.model.calls == h.prep.calls == 0


def test_reembed_keeps_ids_and_does_not_convert(harness):
    h = harness
    h.repo.source["metadata"]["ragRefresh"] = {"versions": {**VERSIONS, "embedding": "old"}}
    h.repo.commit()
    chunk_id = h.repo.data[0]["id"]
    assert h.service.run(scope_id="default-team", apply=True) == 0
    assert h.repo.data[0]["id"] == chunk_id
    assert h.prep.calls == 0 and h.model.calls == 1


def test_matching_chunk_retains_citation_and_vector(harness):
    h = harness
    h.repo.source["metadata"]["ragRefresh"] = {"versions": {**VERSIONS, "chunking": "old"}}
    h.repo.commit()
    h.prep.records[0]["text"] = h.repo.data[0]["chunk_text"]
    before = deepcopy(h.repo.data[0])
    h.service.run(scope_id="default-team", apply=True)
    assert h.repo.data[0]["id"] == before["id"]
    assert h.repo.data[0]["citation_label"] == before["citation_label"]
    assert h.model.calls == 0


def test_reference_blocker_prevents_embedding_and_replacement(harness):
    h = harness
    h.repo.block_references = True
    assert h.service.run(scope_id="default-team", apply=True) == 1
    assert h.repo.replacements == h.model.calls == 0
    assert h.repo.data[0]["chunk_text"] == "Old paragraph"


def test_scope_source_validation(harness):
    h = harness
    with pytest.raises(ValueError, match="No active"):
        h.service.run(scope_id="another-team", source_id=h.source["id"], apply=True)
    assert h.repo.replacements == 0


@pytest.mark.parametrize("value", [None, "[1]", [1, float("nan")], [float("inf"), 1]])
def test_bad_vectors_rejected(value):
    with pytest.raises(ValueError):
        vector(value, 2)


def test_version_decisions():
    source = {"metadata": {"ragRefresh": {"versions": VERSIONS}}}
    assert policy.action_for(source, VERSIONS) == "unchanged"
    assert policy.action_for(source, {**VERSIONS, "embedding": "v2"}) == "reembed"
    assert policy.action_for(source, {**VERSIONS, "chunking": "c3"}) == "rechunk"
    assert policy.action_for(source, VERSIONS, reindex=True) == "reindex"


def test_reviewed_section_mapping_uses_provenance_not_new_ids():
    source = {"metadata": {"selectedSectionIds": ["section-1"]}}
    old = {"sections": [{"sectionId": "section-1", "metadata": {"provenance": [{"elementRef": "#/texts/4"}]}}]}
    wanted = {"text": "Fact", "metadata": {"sectionId": "section-9", "provenance": [{"elementRef": "#/texts/4"}]}}
    other = {"text": "Other", "metadata": {"sectionId": "section-1", "provenance": [{"elementRef": "#/texts/8"}]}}
    assert policy.select_reviewed_chunks({"chunks": [other, wanted]}, source, old) == [wanted]
    wanted["metadata"]["provenance"].append({"elementRef": "#/texts/8"})
    with pytest.raises(ValueError, match="crosses"):
        policy.select_reviewed_chunks({"chunks": [wanted]}, source, old)


def test_stored_original_checksum_and_boundary(tmp_path):
    source = make_source(tmp_path)
    settings = SimpleNamespace(evidence_upload_dir=str(tmp_path), evidence_chunk_token_target=150, evidence_chunk_token_overlap=20)
    prep = StoredDocumentPreparation(settings)
    assert prep.source_path(source).is_file()
    Path(source["storage_path"]).write_text("changed", encoding="utf-8")
    with pytest.raises(ValueError, match="checksum"):
        prep.source_path(source)
    settings.evidence_upload_dir = str(tmp_path / "different-root")
    with pytest.raises(ValueError, match="outside"):
        prep.source_path(source)


class IndexDouble:
    index = "evidence-chunks-v1"
    dimensions = 2
    def __init__(self):
        self.calls = []
        self.missing = False
        self.cleanup_failed = False
    def _request(self, method, path, body=None):
        self.calls.append((method, path, body))
        if path.endswith("_mapping"):
            if self.missing:
                raise HTTPError(path, 404, "missing", {}, None)
            return {self.index: {"mappings": {"properties": {"embedding": {"dimension": 2}}}}}
        if path.endswith("_count"):
            return {"count": 1}
        return {"failures": ["conflict"] if self.cleanup_failed else []}
    def ensure_index(self):
        self.calls.append(("ensure", None, None))
    def index_chunks(self, rows):
        self.calls.append(("bulk", None, rows))


def test_projection_scopes_cleanup_after_bulk(tmp_path):
    projection = object.__new__(RefreshProjection)
    projection.index = IndexDouble()
    source = make_source(tmp_path)
    chunk = make_chunk(source)
    projection.replace(source, [chunk])
    calls = projection.index.calls
    cleanup = next(c for c in calls if "delete_by_query" in (c[1] or ""))
    assert calls.index(cleanup) > next(i for i,c in enumerate(calls) if c[0] == "bulk")
    query = cleanup[2]["query"]["bool"]
    assert {"term": {"sourceId": str(source["id"])}} in query["filter"]
    assert {"term": {"scopeId": "default-team"}} in query["filter"]
    assert query["must_not"] == [{"ids": {"values": [str(chunk["id"])]}}]
    projection.index.cleanup_failed = True
    with pytest.raises(RuntimeError, match="incomplete"):
        projection.replace(source, [chunk])


def test_projection_missing_index_is_read_only(tmp_path):
    projection = object.__new__(RefreshProjection)
    projection.index = IndexDouble()
    projection.index.missing = True
    assert projection.inspect(make_source(tmp_path)) == -1
    assert len(projection.index.calls) == 1


class SqlRecorder:
    def __init__(self, link=None, promotion=None):
        self.calls, self.link, self.promotion = [], link, promotion
        self.current = ""
    def execute(self, sql, params=()):
        self.calls.append((sql, params))
        self.current = sql
        return self
    def fetchall(self):
        return []
    def fetchone(self):
        return self.link if "long_term_memory_evidence_links" in self.current else self.promotion


@pytest.mark.parametrize("link,promotion", [(True, None), (None, True)])
def test_repository_blocks_persisted_or_pending_citations(tmp_path, link, promotion):
    connection = SqlRecorder(link, promotion)
    with pytest.raises(ValueError, match="memory/promotion"):
        EvidenceRefreshRepository.assert_replaceable(connection, make_source(tmp_path), [uuid4()])
    assert any("FOR UPDATE" in sql for sql, _ in connection.calls)
    assert not any("DELETE" in sql for sql, _ in connection.calls)


def test_repository_replacement_is_source_scoped_and_keeps_associations(tmp_path):
    connection = SqlRecorder()
    source = make_source(tmp_path)
    chunk = make_chunk(source)
    chunk["embedding"] = [0.2, 0.8]
    EvidenceRefreshRepository.replace(connection, source, [chunk], [], {"projectionPending": True})
    statements = [sql for sql, _ in connection.calls]
    assert all("source_id = %s" in sql for sql in statements if sql.startswith("DELETE"))
    assert not any("evidence_source_systems" in sql or "TRUNCATE" in sql for sql in statements)
    assert any("ON CONFLICT (id) DO UPDATE" in sql for sql in statements)


def test_failed_database_swap_rolls_back_and_does_not_publish(harness, monkeypatch):
    h = harness
    before = deepcopy(h.repo.data)
    original_replace = h.repo.replace
    def failed_replace(*args):
        original_replace(*args)
        raise RuntimeError("constraint failed")
    monkeypatch.setattr(h.repo, "replace", failed_replace)
    assert h.service.run(scope_id="default-team", apply=True) == 1
    assert h.repo.data == before
    assert h.repo.source["metadata"] == {}
    assert h.projection.calls == 0


def test_reference_check_repeated_immediately_before_swap(harness, monkeypatch):
    h = harness
    calls = []
    def check(connection, source, removed, *, lock=True):
        calls.append(lock)
        if lock:
            raise ValueError("New reference arrived")
    monkeypatch.setattr(h.repo, "assert_replaceable", check)
    assert h.service.run(scope_id="default-team", apply=True) == 1
    assert calls == [False, True]
    assert h.repo.replacements == h.projection.calls == 0


def conversion_settings(tmp_path):
    return SimpleNamespace(evidence_upload_dir=str(tmp_path), evidence_chunk_token_target=150,
        evidence_chunk_token_overlap=20, evidence_conversion_engine="docling", docling_backend="http",
        docling_http_runtime="temporary", docling_version="2.92", docling_python_version="2.92",
        docling_ocr_languages=["en"], docling_max_pages=200, docling_num_threads=2,
        ai_embedding_model="test", ai_embedding_dimensions=2, ai_model_base_url="https://example.invalid")


def test_raw_conversion_reused_across_chunking_versions(tmp_path, monkeypatch):
    source = make_source(tmp_path)
    source["original_filename"] = "incident.md"
    path = Path(source["storage_path"])
    renamed = path.with_suffix(".md")
    path.rename(renamed)
    source["storage_path"] = str(renamed)
    raw = {"body": {"children": [{"$ref": "#/texts/0"}]}, "texts": [
        {"self_ref": "#/texts/0", "label": "text", "text": "Service recovery was confirmed after replacing the cable."}]}
    calls = []
    class Converter:
        def __init__(self, settings):
            pass
        def convert(self, path, filename):
            calls.append(filename)
            return raw
    monkeypatch.setattr("app.services.evidence.refresh.preparation.DoclingClient", Converter)
    preparation = StoredDocumentPreparation(conversion_settings(tmp_path))
    first = preparation.prepare(source, VERSIONS)
    second = preparation.prepare(source, {**VERSIONS, "chunking": "new"})
    assert first == second and len(calls) == 1
    preparation.prepare(source, {**VERSIONS, "extraction": "new"})
    assert len(calls) == 2


def test_fingerprints_separate_embedding_and_chunk_settings(tmp_path):
    settings = conversion_settings(tmp_path)
    before = policy.versions(settings)
    settings.ai_model_base_url = "https://different.invalid"
    changed = policy.versions(settings)
    assert changed["embedding"] != before["embedding"]
    assert changed["chunking"] == before["chunking"]
    assert changed["extraction"] == before["extraction"]
    settings.evidence_chunk_token_target += 10
    changed_again = policy.versions(settings)
    assert changed_again["chunking"] != changed["chunking"]
    assert changed_again["embedding"] == changed["embedding"]


def test_changed_element_text_blocks_reviewed_selection():
    raw = {"texts": [{"self_ref": "#/texts/0", "text": "A different fact"}]}
    old = {"sections": [{"sectionId": "section-1", "text": "Original fact", "metadata": {
        "provenance": [{"elementRef": "#/texts/0"}]}}]}
    with pytest.raises(ValueError, match="content/provenance"):
        StoredDocumentPreparation._validate_selection(raw, old, ["section-1"])


def test_projection_wrong_dimensions_rejected_before_write(tmp_path):
    projection = object.__new__(RefreshProjection)
    projection.index = IndexDouble()
    projection.index.dimensions = 3
    with pytest.raises(ValueError, match="dimensions"):
        projection.inspect(make_source(tmp_path))
    assert all(call[0] == "GET" for call in projection.index.calls)


def test_saved_document_review_invalidates_refresh_and_then_stabilizes():
    from app.services.evidence.document_review import review_digest
    source = {"metadata": {"documentReviews": {"document": {"status": "reviewed", "items": []}},
                           "ragRefresh": {"versions": VERSIONS}}}
    assert policy.action_for(source, VERSIONS) == "rechunk"
    assert policy.action_for(source, VERSIONS, reindex=True) == "reindex"
    source["metadata"]["ragRefresh"]["documentReviewDigest"] = review_digest(source)
    assert policy.action_for(source, VERSIONS) == "unchanged"
    source["metadata"]["documentReviews"]["document"]["documentSubtype"] = "faq"
    assert policy.action_for(source, VERSIONS) == "rechunk"

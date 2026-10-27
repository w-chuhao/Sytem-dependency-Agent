"""Parent passages keep retrieval precise while preserving bounded context."""

from uuid import uuid4

from backend.app.repositories.evidence_repository import EvidenceRepository
from backend.app.services.evidence.chunk_hierarchy import EvidenceChunkHierarchy
from backend.app.services.evidence.context import EvidenceContextService
from backend.app.services.evidence.parent_backfill import backfill


def test_parent_groups_never_cross_sections_or_pages_and_skip_document_profiles():
    source_id = uuid4()
    chunks = [
        {"chunk_text": "Document profile", "metadata": {"chunkType": "document_profile"}},
        {"chunk_text": "First mitigation step", "metadata": {"sectionId": "section-1", "pageNumbers": [2]}},
        {"chunk_text": "Second mitigation step", "metadata": {"sectionId": "section-1", "pageNumbers": [2]}},
        {"chunk_text": "Incident root cause", "metadata": {"sectionId": "section-2", "pageNumbers": [3]}},
        {"chunk_text": "Appendix page one", "metadata": {"pageNumbers": [4]}},
        {"chunk_text": "Appendix page two", "metadata": {"pageNumbers": [5]}},
    ]
    parents = EvidenceChunkHierarchy().build(source_id, chunks)
    assert len(parents) == 4
    assert "parent_id" not in chunks[0]
    assert chunks[1]["parent_id"] == chunks[2]["parent_id"]
    assert chunks[2]["parent_id"] != chunks[3]["parent_id"]
    assert chunks[4]["parent_id"] != chunks[5]["parent_id"]
    assert parents[0]["parent_text"] == "First mitigation step\n\nSecond mitigation step"
    assert [parent["id"] for parent in parents] == [
        parent["id"] for parent in EvidenceChunkHierarchy().build(source_id, [dict(chunk) for chunk in chunks])
    ]


def test_long_section_splits_into_bounded_parents():
    chunks = [{"chunk_text": "a" * 1000, "metadata": {"sectionId": "one"}} for _ in range(3)]
    parents = EvidenceChunkHierarchy().build(uuid4(), chunks)
    assert len(parents) == 2
    assert all(len(parent["parent_text"]) <= EvidenceChunkHierarchy.MAX_PARENT_CHARS for parent in parents)


def test_context_exposes_parent_text_and_cited_children_only():
    child_id, parent_id, source_id = uuid4(), uuid4(), uuid4()

    class Repository:
        def passage_context(self, *_args):
            return [{"id": child_id, "source_id": source_id, "parent_id": parent_id,
                     "chunk_index": 1, "chunk_text": "Restart payment API", "citation_label": "Runbook p. 2",
                     "metadata": {}, "text_truncated": False}]

        def passage_parent(self, *_args):
            return {"id": parent_id, "parent_text": "Mitigation steps\nRestart payment API",
                    "metadata": {"sectionId": "section-1"}, "text_truncated": False}

    result = EvidenceContextService(Repository()).get_context(chunk_id=str(child_id), scope_id="team-a")
    assert result["parent"]["parentId"] == str(parent_id)
    assert result["parent"]["text"].startswith("Mitigation steps")
    assert result["results"][0]["citation"] == "Runbook p. 2"
    assert result["results"][0]["parentId"] == str(parent_id)


def test_parent_lookup_requires_active_source_and_matching_scope():
    class Repository(EvidenceRepository):
        def __init__(self):
            pass

        def _row(self, sql, params):
            self.sql, self.params = sql, params
            return None

    repository = Repository()
    chunk_id = uuid4()
    assert repository.passage_parent(chunk_id, "team-a") is None
    assert "source.scope_id = %s" in repository.sql
    assert "source.status = 'active'" in repository.sql
    assert "parent.source_id = source.id" in repository.sql
    assert repository.params == (chunk_id, "team-a")


def test_legacy_backfill_is_read_only_until_apply():
    source_id = uuid4()

    class Repository:
        def __init__(self):
            self.calls = []

        def sources_missing_chunk_parents(self, *, after_id=None):
            return [{"id": source_id}] if after_id is None else []

        def chunks_for_hierarchy(self, _source_id):
            return [{"id": uuid4(), "source_id": source_id, "chunk_index": 0,
                     "chunk_text": "Mitigation step", "metadata": {"sectionId": "one"}}]

        def insert_chunk_parents(self, parents):
            self.calls.append(("parents", parents))

        def assign_chunk_parents(self, chunks):
            self.calls.append(("children", chunks))

    repository = Repository()
    assert backfill(repository=repository) == (1, 1)
    assert repository.calls == []
    assert backfill(repository=repository, apply=True) == (1, 1)
    assert [call[0] for call in repository.calls] == ["parents", "children"]
    assert repository.calls[0][1][0]["id"] == repository.calls[1][1][0]["parent_id"]

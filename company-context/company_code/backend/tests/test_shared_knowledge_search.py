"""Contracts for shared document and active-memory retrieval."""

from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from uuid import uuid4

from backend.app.services.ai_agent.knowledge_intent import requires_knowledge_search
from backend.app.services.ai_agent.langgraph_workflow.nodes import LangGraphWorkflowNodeMixin
from backend.app.services.knowledge.service import KnowledgeSearchService
from backend.app.services.memory.long_term.search_projection import OpenSearchMemoryIndex, backfill_memories, project_memory


def test_memory_backfill_imports_in_fresh_process():
    """Catch cycles hidden by the import order of the pytest process."""
    backend_dir = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, "-c", "import app.services.memory.long_term.opensearch_backfill"],
        cwd=backend_dir, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr


def settings(**overrides):
    values = {"opensearch_url": "https://search.example.test", "opensearch_evidence_index": "evidence-chunks-v1",
              "opensearch_memory_index": "memory-chunks-v1", "opensearch_username": "", "opensearch_password": "",
              "opensearch_timeout_seconds": 5, "opensearch_ca_cert": "", "ai_embedding_dimensions": 2,
              "evidence_search_backend": "opensearch"}
    return SimpleNamespace(**{**values, **overrides})


def test_memory_index_uses_stable_chunk_id_and_scoped_queries(monkeypatch):
    index = OpenSearchMemoryIndex(settings())
    calls = []
    monkeypatch.setattr(index, "_request", lambda *args, **kwargs: calls.append((args, kwargs)) or
                        ({"hits": {"hits": []}} if args[1].endswith("/_search") else {"errors": False}))
    chunk_id, memory_id = uuid4(), uuid4()
    assert index.index_chunks([{"id": chunk_id, "memory_id": memory_id, "scope_id": "team-a",
                                "system_ids": ["AUTH"], "chunk_text": "Previous outage",
                                "embedding": "[0.1,0.2]"}]) == 1
    assert str(chunk_id) in calls[0][0][2]
    assert str(memory_id) in calls[0][0][2]
    index.search_candidates(query="outage", embedding=[0.1, 0.2], scope_id="team-a",
                            system_ids=["AUTH"], limit=5)
    assert calls[1][0][2]["query"]["bool"]["filter"] == [
        {"term": {"scopeId": "team-a"}}, {"terms": {"systemIds": ["AUTH"]}}]


def test_shared_search_checks_memory_in_postgres_and_keeps_document_citation(monkeypatch):
    chunk_id, memory_id = uuid4(), uuid4()
    doc = {"chunkId": str(uuid4()), "sourceId": str(uuid4()), "citation": "report p. 2", "text": "Document fact"}

    class Evidence:
        def search_with_backend(self, **kwargs):
            return [doc], "opensearch"

    class Repository:
        def active_chunks_by_ids(self, ids, scope_id, system_ids):
            assert ids == [chunk_id] and scope_id == "team-a"
            return [{"chunk_id": chunk_id, "chunk_text": "Reviewed finding", "id": memory_id,
                     "scope_id": scope_id, "status": "active", "details": {"admission": {"review": {"version": "reviewed-learning-v1", "approved": True}}}, "title": "Finding", "summary": "Reviewed finding",
                     "evidence_references": [{"sourceId": doc["sourceId"]}]}]

    monkeypatch.setattr("backend.app.services.knowledge.service.get_settings", lambda: settings())
    monkeypatch.setattr(OpenSearchMemoryIndex, "search_candidates", lambda *_args, **_kwargs: [{"id": str(chunk_id)}])
    service = KnowledgeSearchService(Evidence(), Repository(), SimpleNamespace(embed_text=lambda *_: [0.1, 0.2]))
    result = service.search(query="finding", scope_id="team-a", limit=5)
    assert [item["type"] for item in result["results"]] == ["evidence_chunk", "long_term_memory"]
    assert result["results"][0]["citation"] == "report p. 2"
    assert result["results"][1]["memoryId"] == str(memory_id)


def test_memory_source_reference_is_rechecked_against_active_document():
    source_id = uuid4()

    class EvidenceRepository:
        def active_sources_by_ids(self, ids, scope_id):
            assert ids == [source_id] and scope_id == "team-a"
            return [{"id": source_id, "original_filename": "incident.pdf"}]

    service = object.__new__(KnowledgeSearchService)
    service.evidence_repository = EvidenceRepository()
    memories = [{"evidenceReferences": [{"type": "evidence_source", "sourceId": str(source_id)}]}]
    service._check_memory_references(memories, "team-a")
    assert memories[0]["evidenceReferences"][0]["citation"] == "incident.pdf"


def test_empty_opensearch_memory_result_does_not_use_postgres_fallback(monkeypatch):
    class Evidence:
        def search_with_backend(self, **kwargs):
            return [], "opensearch"

    class Repository:
        def active_chunks_by_ids(self, ids, scope_id, system_ids):
            assert ids == []
            return []

        def search_memories(self, *_args, **_kwargs):
            raise AssertionError("Successful empty OpenSearch search must remain empty")

    monkeypatch.setattr("backend.app.services.knowledge.service.get_settings", lambda: settings())
    monkeypatch.setattr(OpenSearchMemoryIndex, "search_candidates", lambda *_args, **_kwargs: [])
    service = KnowledgeSearchService(Evidence(), Repository(), SimpleNamespace(embed_text=lambda *_: [0.1, 0.2]))
    assert service.search(query="unknown", scope_id="team-a")["results"] == []


def test_backfill_only_reads_active_projection_rows_and_is_repeatable():
    rows = [{"id": uuid4()}]

    class Repository:
        def active_chunk_rows(self, *, after_id=None):
            return rows if after_id is None else []

    class Index:
        def __init__(self):
            self.indexed = 0

        def ensure_index(self):
            pass

        def index_chunks(self, items):
            self.indexed += len(items)

        def reconcile_inactive(self, _repository):
            pass

    index = Index()
    assert backfill_memories(Repository(), index, apply=True) == 1
    assert backfill_memories(Repository(), index, apply=True) == 1
    assert index.indexed == 2


def test_activation_and_deactivation_update_the_projection(monkeypatch):
    memory_id = uuid4()
    actions = []

    class Index:
        def __init__(self, _settings):
            pass

        def ensure_index(self):
            actions.append("ensure")

        def index_chunks(self, rows):
            actions.append(("index", len(rows)))

        def delete_memory(self, found_id):
            actions.append(("delete", found_id))

    class Repository:
        def active_chunk_rows(self, *, memory_id):
            return [{"id": uuid4()}]

    monkeypatch.setattr("backend.app.services.memory.long_term.search_projection.get_settings", lambda: settings())
    monkeypatch.setattr("backend.app.services.memory.long_term.search_projection.OpenSearchMemoryIndex", Index)
    project_memory(Repository(), memory_id, "active")
    project_memory(Repository(), memory_id, "rejected")
    assert actions == ["ensure", ("index", 1), ("delete", memory_id)]


def test_opensearch_error_falls_back_to_postgres_memory(monkeypatch):
    class Evidence:
        def search_with_backend(self, **kwargs):
            return [], "postgres"

    class Repository:
        def search_memories(self, *args, **kwargs):
            return [{"id": uuid4(), "summary": "Earlier repair", "status": "active", "details": {"admission": {"review": {"version": "reviewed-learning-v1", "approved": True}}}}]

    def fail_search(*_args, **_kwargs):
        raise RuntimeError("index unavailable")

    monkeypatch.setattr("backend.app.services.knowledge.service.get_settings", lambda: settings())
    monkeypatch.setattr(OpenSearchMemoryIndex, "search_candidates", fail_search)
    service = KnowledgeSearchService(Evidence(), Repository(), SimpleNamespace(embed_text=lambda *_: [0.1, 0.2]))
    response = service.search(query="repair", scope_id="team-a")
    assert response["results"][0]["type"] == "long_term_memory"
    assert response["retrievalDiagnostics"]["memoryBackend"] == "postgres"
    assert response["retrievalDiagnostics"]["memoryFallbackReason"] == "opensearch_error"


def test_knowledge_intent_preserves_graph_only_questions():
    assert requires_knowledge_search("Find the previous incident report for AUTH")
    assert requires_knowledge_search("Who owns AUTH?")
    assert requires_knowledge_search("Which systems were named in the prior incident report?")
    assert requires_knowledge_search("What is AUTH's purpose?")
    assert not requires_knowledge_search("Which systems are downstream of AUTH?")


def test_chat_prepares_required_search_before_model_choice():
    node = object.__new__(LangGraphWorkflowNodeMixin)
    node.tool_map = {"searchKnowledge": object()}
    prepared = node._prepare_request_node({"question": "What did the prior incident report say?"})
    assert prepared["status"] == "tool_call"
    assert prepared["nextAction"]["tool"] == "searchKnowledge"
    assert prepared["nextAction"]["args"]["query"] == "What did the prior incident report say?"
    graph_only = node._prepare_request_node({"question": "Which systems are downstream of AUTH?"})
    assert graph_only.get("nextAction") is None

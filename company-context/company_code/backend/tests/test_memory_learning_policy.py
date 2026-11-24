"""Admission, human review, recall isolation and bounded original-source checks."""

from copy import deepcopy
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException

from backend.app.api.evidence_routes import promote_source
from backend.app.services.memory.long_term.admission import MemoryAdmissionService, POLICY_VERSION, eligible
from backend.app.services.memory.long_term.source_evidence import MemorySourceEvidenceService
from backend.app.services.memory.ingestion.pipeline import IngestionPipelineService


def learning(count=2, kind="cross_case_learning"):
    memory_type = {"cross_case_learning": "investigation_summary", "recurring_pattern": "failure_pattern",
                   "undocumented_outcome": "resolution_note"}[kind]
    return {"memoryType": memory_type, "title": "Pool exhaustion under sustained load", "summary": "Conditional pool saturation finding; check workload first.",
            "systemIds": ["PAY"], "confidence": .9,
            "details": {"admission": {"candidateKind": kind, "noveltyRationale": "Across cases, saturation tracked workload rather than host.",
                "conditions": "Sustained queue growth and exhausted connections", "uncertainties": "Other causes remain possible.",
                "userStatement": "PAY recovered after rollback", "reportedOutcome": "PAY recovered", "action": "rollback",
                "cases": [{"incidentKey": f"INC-{index}", "incidentDate": "2026-11-01", "references": [
                    {"sourceId": str(uuid4()), "chunkId": str(uuid4()), "quote": f"Case {index}: connections exhausted."}]} for index in range(count)]}}}


class Originals:
    def __init__(self, proposal):
        self.rows = [{"id": UUID(ref["chunkId"]), "source_id": UUID(ref["sourceId"]), "source_checksum": "v1",
                      "chunk_text": f"Original text. {ref['quote']} Full report.", "citation_label": "Report p. 2", "chunk_index": index}
                     for index, case in enumerate(proposal["details"]["admission"]["cases"]) for ref in case["references"]]
        self.queries = []

    def active_chunks_by_ids(self, *, ids, scope_id, **kwargs):
        self.queries.append((ids, scope_id))
        return [row for row in self.rows if row["id"] in ids] if scope_id == "team-a" else []

    def passage_context(self, chunk_id, scope_id, window):
        assert window == 0
        return self.active_chunks_by_ids(ids=[chunk_id], scope_id=scope_id)

    def passage_parent(self, *args):
        return None


def prepared(count=2, kind="cross_case_learning"):
    proposal = learning(count, kind)
    originals = Originals(proposal)
    service = MemoryAdmissionService(originals)
    result = service.prepare(proposal, scope_id="team-a", question="PAY recovered after rollback",
        event_id=str(uuid4()), session_id=str(uuid4()), available_chunk_ids={str(row["id"]) for row in originals.rows})
    return result, originals, service


def row(proposal, **overrides):
    return {"id": uuid4(), "memory_type": proposal["memoryType"], "summary": proposal["summary"],
            "details": deepcopy(proposal["details"]), "status": "pending_review", **overrides}


CONFIRMED = {"noveltyConfirmed": True, "sourcesConfirmed": True, "distinctIncidentsConfirmed": True, "outcomeConfirmed": True}


@pytest.mark.parametrize("kind,count", [("cross_case_learning", 1), ("recurring_pattern", 2)])
def test_incident_minima_cannot_be_satisfied_by_repeated_sessions(kind, count):
    proposal = learning(count, kind)
    with pytest.raises(ValueError, match="distinct incident"):
        MemoryAdmissionService(Originals(proposal)).prepare(proposal, scope_id="team-a")


def test_admission_retains_original_quotes_and_does_not_trust_model_approval():
    proposal = learning()
    proposal["details"]["admission"]["review"] = {"version": POLICY_VERSION, "approved": True}
    original = deepcopy(proposal)
    sources = Originals(proposal)
    service = MemoryAdmissionService(sources)
    result = service.prepare(proposal, scope_id="team-a", available_chunk_ids={str(r["id"]) for r in sources.rows})
    assert proposal == original
    assert "review" not in result["details"]["admission"]
    assert all(ref["quote"] in result["sourceText"] and ref["citation"] == "Report p. 2" for ref in result["evidenceReferences"])
    assert not eligible(result)


@pytest.mark.parametrize("change", ["wrong_scope", "missing", "quote", "not_retrieved", "repeated_passage"])
def test_admission_blocks_invalid_original_support(change):
    proposal = learning()
    sources = Originals(proposal)
    ids = {str(r["id"]) for r in sources.rows}
    if change == "missing": sources.rows.pop()
    if change == "quote": sources.rows[0]["chunk_text"] = "Unrelated original."
    if change == "not_retrieved": ids = set()
    if change == "repeated_passage": proposal["details"]["admission"]["cases"][1]["references"] = deepcopy(proposal["details"]["admission"]["cases"][0]["references"])
    with pytest.raises(ValueError):
        MemoryAdmissionService(sources).prepare(proposal, scope_id="team-b" if change == "wrong_scope" else "team-a", available_chunk_ids=ids)


def test_outcome_requires_exact_current_statement_and_server_attribution():
    proposal = learning(0, "undocumented_outcome")
    service = MemoryAdmissionService(Originals(proposal))
    with pytest.raises(ValueError, match="current user's statement"):
        service.prepare(proposal, scope_id="team-a", question="What happened?")
    result = service.prepare(proposal, scope_id="team-a", question="PAY recovered after rollback", event_id="event-a", session_id="session-a")
    assert result["evidenceReferences"][0]["eventId"] == "event-a"
    assert result["sourceText"] == "PAY recovered after rollback"
    details = service.review(row(result), CONFIRMED, "reviewer", "team-a")
    assert eligible({"details": details})
    assert details["admission"]["review"]["reviewedBy"] == "reviewer"


def test_review_requires_human_confirmations_and_rechecks_originals():
    proposal, sources, service = prepared()
    memory = row(proposal)
    for key in ("noveltyConfirmed", "sourcesConfirmed", "distinctIncidentsConfirmed"):
        with pytest.raises(ValueError, match="Confirm"):
            service.review(memory, {**CONFIRMED, key: False}, "reviewer", "team-a")
    details = service.review(memory, CONFIRMED, "reviewer", "team-a")
    assert eligible({"details": details}) and "review" not in memory["details"]["admission"]
    sources.rows[0]["source_checksum"] = "changed"
    with pytest.raises(ValueError, match="changed"):
        service.review(memory, CONFIRMED, "reviewer", "team-a")
    with pytest.raises(ValueError, match="Legacy"):
        service.review({"details": {}}, CONFIRMED, "reviewer", "team-a")


def test_pipeline_never_activates_candidates_and_rejects_document_promotions():
    service = IngestionPipelineService.__new__(IngestionPipelineService)
    for status in ("passed", "warning"):
        assert service._memory_status_for_evaluation({"status": status}) == "pending_review"
    assert service._memory_status_for_evaluation({"status": "failed"}) == "rejected"
    service.memory_service = SimpleNamespace(_required_user_id=lambda v: v, _normalize_scope_id=lambda v: v)
    with pytest.raises(ValueError, match="promotion is retired"):
        service.enqueue_proposal("user", {"details": {"promotionSourceId": "source"}})


def test_retired_promotion_route_never_calls_service():
    with pytest.raises(HTTPException) as error:
        promote_source("source")
    assert error.value.status_code == 410


def test_source_lookup_checks_current_run_ids_scope_and_cache():
    proposal, sources, reviewer = prepared()
    memory = row(proposal, status="active")
    memory["details"] = reviewer.review(memory, CONFIRMED, "reviewer", "team-a")
    memory_id = str(memory["id"])
    repo = SimpleNamespace(get_memory=lambda _id, scope: memory if scope == "team-a" else None)
    service = MemorySourceEvidenceService(repo, sources)
    cache, anchors = {}, set()
    with pytest.raises(ValueError, match="actually recalled"):
        service.resolve(memory_ids=[memory_id], allowed_ids=set(), scope_id="team-a", cache=cache, used_anchors=anchors)
    result = service.resolve(memory_ids=[memory_id], allowed_ids={memory_id}, scope_id="team-a", cache=cache, used_anchors=anchors)
    assert result["count"] == 2 and result["sourceOutcomes"][0]["status"] == "available"
    count = len(sources.queries)
    assert service.resolve(memory_ids=[memory_id], allowed_ids={memory_id}, scope_id="team-a", cache=cache, used_anchors=anchors) == result
    assert len(sources.queries) == count
    blocked = service.resolve(memory_ids=[memory_id], allowed_ids={memory_id}, scope_id="team-b", cache={}, used_anchors=set())
    assert not blocked["results"] and blocked["sourceOutcomes"][0]["status"] == "unavailable"


def test_source_lookup_caps_six_anchors_and_preserves_missing_support():
    proposal, sources, reviewer = prepared(6, "recurring_pattern")
    memory = row(proposal, status="active")
    memory["details"] = reviewer.review(memory, CONFIRMED, "reviewer", "team-a")
    service = MemorySourceEvidenceService(SimpleNamespace(get_memory=lambda *a: memory), sources)
    ids = {str(memory["id"])}
    result = service.resolve(memory_ids=list(ids), allowed_ids=ids, scope_id="team-a", cache={}, used_anchors={"already-used"})
    assert result["count"] == 5
    assert result["sourceOutcomes"][0]["status"] == "partial"
    sources.rows.clear()
    result = service.resolve(memory_ids=list(ids), allowed_ids=ids, scope_id="team-a", cache={}, used_anchors=set())
    assert result["count"] == 0 and "attributed summary-level" in result["coverage"]


def test_legacy_and_preferences_cannot_self_admit():
    proposal = learning()
    proposal["memoryType"] = "durable_preference"
    with pytest.raises(ValueError, match="candidateKind"):
        MemoryAdmissionService(Originals(proposal)).prepare(proposal, scope_id="team-a")


def test_retired_http_route_does_not_initialize_providers():
    from fastapi.testclient import TestClient
    from backend.app.main import create_app
    response = TestClient(create_app()).post("/api/evidence/sources/arbitrary/promote", json={"confidence": 99})
    assert response.status_code == 410  # including stale/invalid payloads


def test_original_source_tool_limits_calls_and_rejects_arbitrary_document_ids(monkeypatch):
    from backend.app.services.ai_agent.run_context import AgentRunContext
    from backend.app.services.ai_agent.tools.evidence_search import EvidenceSearchToolProvider
    current = AgentRunContext(None, None, "Question", session_state={"scopeId": "team-a"})
    tool = next(item for item in EvidenceSearchToolProvider().build_tools(current) if item.name == "getMemorySourceEvidence")
    monkeypatch.setattr(MemorySourceEvidenceService, "resolve", lambda *a, **k: {"results": [], "sourceOutcomes": []})
    args = {"memoryIds": [str(uuid4())]}
    tool.invoke(args)
    tool.invoke(args)
    with pytest.raises(ValueError, match="two-call"):
        tool.invoke(args)
    expand = next(item for item in EvidenceSearchToolProvider().build_tools(current) if item.name == "getEvidenceContext")
    with pytest.raises(ValueError, match="returned by evidence retrieval"):
        expand.invoke({"chunkId": str(uuid4())})


def test_recall_filters_legacy_rows_and_enforces_two_before_online_evaluation():
    from backend.app.services.memory.long_term.retrieval.service import LongTermMemoryRecallService
    approved = {"admission": {"review": {"version": POLICY_VERSION, "approved": True}}}
    records = [{"id": uuid4(), "details": {}}] + [{"id": uuid4(), "details": approved} for _ in range(3)]
    evaluated = []
    gate = SimpleNamespace(evaluate=lambda rows, *args: evaluated.extend(rows) or rows)
    service = LongTermMemoryRecallService(SimpleNamespace(list_memories=lambda *a, **k: records), None, None, gate, SimpleNamespace())
    result = service.recall("", limit=10)
    assert len(result) == 2 and len(evaluated) == 2
    assert all(eligible(item) for item in result)


def test_document_slots_and_results_survive_memory_channel_failure():
    from backend.app.services.knowledge.service import KnowledgeSearchService
    documents = [{"chunkId": str(uuid4()), "text": "Original fact"} for _ in range(5)]
    calls = []
    def search_documents(**kwargs):
        calls.append("documents")
        return documents[:kwargs["limit"]], "postgres"
    service = KnowledgeSearchService(SimpleNamespace(search_with_backend=search_documents), SimpleNamespace(), SimpleNamespace())
    service._search_memories = lambda *args: calls.append("memories") or [{"memoryId": str(uuid4())} for _ in range(2)]
    service._check_memory_references = lambda *args: None
    result = service.search(query="Fact", scope_id="team-a", limit=5)
    assert calls == ["documents", "memories"]
    assert sum(item["type"] == "evidence_chunk" for item in result["results"]) == 3
    def fail(*args):
        raise RuntimeError("Memory unavailable")
    service._search_memories = fail
    result = service.search(query="Fact", scope_id="team-a", limit=5)
    assert len(result["results"]) == 5
    assert result["retrievalDiagnostics"]["memoryStatus"] == "failed"
    assert result["retrievalDiagnostics"]["documentStatus"] == "success"


def test_sql_eligibility_applies_to_all_recall_and_projection_paths():
    from backend.app.repositories.long_term_memory_repository import LongTermMemoryRepository
    from backend.app.repositories.ingestion_pipeline_repository import IngestionPipelineRepository
    class Connection:
        def __init__(self): self.sql = []
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def execute(self, query, params): self.sql.append(query); return self
        def fetchall(self): return []
    connection = Connection()
    repository = LongTermMemoryRepository(lambda: connection)
    repository.list_memories("team-a")
    repository.search_memories("team-a", [0.1])
    repository.active_chunks_by_ids([uuid4()], "team-a")
    repository.active_chunk_rows()
    repository.active_chunk_ids([uuid4()])
    pipeline = IngestionPipelineRepository(lambda: connection)
    pipeline.search_chunks("team-a", [0.1])
    selects = [query for query in connection.sql if "FROM long_term_memor" in query]
    assert len(selects) >= 6
    for query in selects:
        assert POLICY_VERSION in query and "'approved' = 'true'" in query
    pipeline.search_chunks("team-a", [0.1], memory_statuses=["pending_evaluation"])
    assert POLICY_VERSION not in connection.sql[-1]  # evaluation may inspect its own pending candidate


def test_approval_writes_trusted_marker_and_checks_duplicate_and_race(monkeypatch):
    from backend.app.services.memory.long_term import service as module
    proposal, sources, reviewer = prepared()
    memory = row(proposal)
    saved = []
    repository = SimpleNamespace(get_memory=lambda *a: memory, candidate_exists=lambda *a, **k: False,
        approve_reviewed_memory=lambda _id, scope, version, details: saved.append(details) or {**memory, "details": details, "status": "active"})
    service = module.LongTermMemoryService.__new__(module.LongTermMemoryService)
    service.repository = repository
    service.write_guard = SimpleNamespace(validate=lambda *a: SimpleNamespace(allowed=True))
    monkeypatch.setattr(module, "MemoryAdmissionService", lambda: reviewer)
    monkeypatch.setattr(module, "project_memory", lambda *a: None)
    assert eligible(service.approve_pending_memory("reviewer", str(memory["id"]), "team-a", CONFIRMED))
    assert saved[0]["admission"]["review"]["approved"] is True
    repository.candidate_exists = lambda *a, **k: True
    with pytest.raises(ValueError, match="duplicate"):
        service.approve_pending_memory("reviewer", str(memory["id"]), "team-a", CONFIRMED)
    repository.candidate_exists = lambda *a, **k: False
    repository.approve_reviewed_memory = lambda *a: None
    with pytest.raises(ValueError, match="status changed"):
        service.approve_pending_memory("reviewer", str(memory["id"]), "team-a", CONFIRMED)


def test_repeated_tool_searches_retain_only_two_memories_for_one_question():
    from backend.app.services.ai_agent.run_context import AgentRunContext
    current = AgentRunContext(None, None, "Question")
    first, second, third = [{"memoryId": str(uuid4())} for _ in range(3)]
    assert current.retain_memories([first, second]) == [first, second]
    assert current.retain_memories([second, third]) == [second]
    assert current.long_term_memory_references == [first, second]


def test_review_can_supersede_only_an_outcome_with_an_active_scoped_source(monkeypatch):
    from backend.app.services.memory.long_term import service as module
    proposal, _, _ = prepared(0, "undocumented_outcome")
    memory = row(proposal, status="active")
    source_id = str(uuid4())
    repository = SimpleNamespace(get_memory=lambda *a: memory,
        supersede_memory=lambda *a: {**memory, "status": "superseded"})
    service = module.LongTermMemoryService.__new__(module.LongTermMemoryService)
    service.repository = repository
    evidence = SimpleNamespace(active_sources_by_ids=lambda ids, scope: [{"id": ids[0]}] if scope == "team-a" else [])
    monkeypatch.setattr(module, "MemoryAdmissionService", lambda: SimpleNamespace(evidence_repository=evidence))
    monkeypatch.setattr(module, "project_memory", lambda *a: None)
    assert service.supersede_documented_memory("reviewer", str(memory["id"]), source_id, "team-a")["status"] == "superseded"
    with pytest.raises(ValueError, match="current team"):
        service.supersede_documented_memory("reviewer", str(memory["id"]), source_id, "team-b")


def test_exact_provenance_links_distinguish_passages_with_identical_citations():
    source_id = str(uuid4())
    refs = [{"type": "evidence_chunk", "sourceId": source_id, "chunkId": str(uuid4()), "citation": "Report p. 2"} for _ in range(2)]
    links = []
    service = IngestionPipelineService.__new__(IngestionPipelineService)
    service.evidence_repository = SimpleNamespace(insert_memory_evidence_links=links.extend)
    service._link_original_evidence(uuid4(), {}, {"evidenceReferences": refs}, [])
    assert len(links) == 2 and len({item["citation_label"] for item in links}) == 2
    assert {str(item["chunk_id"]) for item in links} == {ref["chunkId"] for ref in refs}

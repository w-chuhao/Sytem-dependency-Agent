"""Offline V5 regressions for follow-up retrieval and bounded gap recovery."""

import json

import pytest

from backend.app.services.ai_agent import DependencyGraphToolProvider, LangGraphInvestigationAgentRunner
from backend.app.services.ai_agent.conversation_retrieval import prepare_retrieval_context
from backend.app.services.ai_agent.evidence_sufficiency import validate_sufficiency
from backend.app.services.ai_agent.tools.evidence_search import SearchEvidenceArgs
from backend.app.services.ai_agent.tools.tool_provider_base import make_structured_tool
from backend.tests.test_ai_agent_pipeline import (
    SequenceClient, SequenceVerifier, StubGraphService, StubResolver,
    approved_verification, reasoning_answer,
)


class DocumentTools:
    def __init__(self, fail=False):
        self.queries = []
        self.fail = fail

    def build_tools(self):
        def search(query: str, systemIds=None, sourceId=None, filters=None, limit=5):
            self.queries.append(query)
            if self.fail:
                raise RuntimeError("Search unavailable")
            return {"results": [{"chunkId": "chunk-1", "text": "Restart the worker.", "citation": "Runbook p1"}], "count": 1}

        return [make_structured_tool(search, "searchUploadedEvidence", "Search documents.", SearchEvidenceArgs)]


def draft(answered=None, missing=None, lookup=None):
    return json.dumps({"type": "answer_draft", "status": "ok", "answer": "Supported partial answer.",
                       "evidenceSufficiency": {
                           "sufficient": not missing and not lookup,
                           "answeredParts": answered or [], "missingParts": missing or [],
                           "nextTools": [lookup] if lookup else [],
                       }})


def part(text, source, *steps):
    return {"part": text, "source": source, "evidenceSteps": list(steps)}


def call(tool, args=None):
    return json.dumps({"type": "tool_call", "tool": tool, "args": args or {}})


def run(responses, question="List systems", documents=None, history=None, session_state=None, **kwargs):
    agent = SequenceClient(responses)
    writer = SequenceClient([reasoning_answer("Supported facts; missing evidence is disclosed.")])
    verifier = SequenceVerifier([approved_verification()])
    runner = LangGraphInvestigationAgentRunner(
        tool_providers=[DependencyGraphToolProvider(), documents or DocumentTools()],
        ai_agent_client=agent, reasoning_client=writer, verifier=verifier, **kwargs,
    )
    result = runner.run(question, history or [], StubGraphService(), StubResolver(), session_state=session_state)
    return result, agent, writer, verifier


def test_explicit_followup_preserves_current_question_and_uses_only_recent_user_context():
    question = "How was it resolved?"
    history = [{"role": "user", "message": "What happened to AUTH-SVC?"},
               {"role": "assistant", "answer": "UNSUPPORTED ASSISTANT CLAIM"}]
    context = prepare_retrieval_context(question, history, {"lastResultSet": {"systemIds": ["AUTH-SVC"]}})
    assert context["originalQuestion"] == question
    assert "AUTH-SVC" in context["query"]
    assert "UNSUPPORTED" not in context["query"]
    assert context["systemIds"] == ["AUTH-SVC"]


@pytest.mark.parametrize("question", ["Who owns PAYMENTS-SVC?", "New topic: how was it resolved?", "What about PAYMENTS-SVC?"])
def test_new_subject_does_not_inherit_old_systems_or_filters(question):
    context = prepare_retrieval_context(question, [{"role": "user", "message": "AUTH-SVC incident"}],
                                        {"lastResultSet": {"systemIds": ["AUTH-SVC"]}, "sourceId": "old-source"})
    assert context["query"] == question
    assert context["systemIds"] == []


def test_followup_without_user_history_keeps_original_query():
    assert prepare_retrieval_context("How was it fixed?", [{"role": "assistant", "answer": "AUTH-SVC"}], {})["query"] == "How was it fixed?"


def test_retrieval_context_is_bounded():
    context = prepare_retrieval_context("How was it resolved? " + "x" * 3000,
                                        [{"role": "user", "message": "y" * 4000}],
                                        {"lastResultSet": {"systemIds": ["s" * 300] * 100}})
    assert len(context["query"]) <= 2000
    assert len(context["systemIds"]) <= 5


def test_followup_query_reaches_document_tool_and_is_auditable():
    documents = DocumentTools()
    question = "How was it resolved?"
    result, agent, _, _ = run([
        call("searchUploadedEvidence", {"query": question}),
        draft([part("Previous resolution", "document", 1)]),
    ], question=question, documents=documents,
        history=[{"role": "user", "message": "AUTH-SVC incident"}])
    assert result["status"] == "ok"
    assert documents.queries == [result["retrievalContext"]["query"]]
    assert "AUTH-SVC" in documents.queries[0]
    assert result["retrievalContext"]["originalQuestion"] == question
    assert question in agent.prompts[0][1]


def test_missing_procedure_dispatches_document_lookup_then_answers_both_parts():
    documents = DocumentTools()
    result, _, writer, verifier = run([
        call("listSystems"),
        draft([part("Inventory", "graph", 1)], ["Recovery procedure"],
              {"tool": "searchUploadedEvidence", "args": {"query": "AUTH-SVC recovery procedure"}}),
        draft([part("Inventory", "graph", 1), part("Recovery procedure", "document", 2)]),
    ], question="List systems and their recovery procedure", documents=documents)
    assert [item["tool"] for item in result["toolTrace"]] == ["listSystems", "searchUploadedEvidence"]
    assert result["evidenceSufficiency"]["sufficient"] is True
    assert len(writer.prompts) == len(verifier.inputs) == 1
    assert verifier.inputs[0]["evidenceSufficiency"]["sufficient"] is True


def test_document_claim_cannot_establish_graph_coverage_and_graph_lookup_recovers():
    result, _, _, _ = run([
        call("searchUploadedEvidence", {"query": "AUTH-SVC inventory report"}),
        draft([part("Current inventory", "graph", 1)], ["Current inventory"], {"tool": "listSystems"}),
        draft([part("Current inventory", "graph", 2)]),
    ])
    first = next(item for item in result["orchestrationTrace"] if item["stage"] == "evidence_sufficiency")
    assert first["sufficient"] is False
    assert first["answeredParts"] == []
    assert first["missingParts"] == ["Current inventory"]
    assert [item["tool"] for item in result["toolTrace"]] == ["searchUploadedEvidence", "listSystems"]


def test_failed_search_remains_missing_and_identical_retry_is_not_executed():
    documents = DocumentTools(fail=True)
    lookup = {"tool": "searchUploadedEvidence", "args": {"query": "recovery"}}
    result, _, writer, _ = run([
        call("searchUploadedEvidence", {"query": "recovery"}),
        draft([part("Recovery", "document", 1)], ["Recovery"], lookup),
    ], documents=documents)
    assert len(documents.queries) == 1
    assessment = result["evidenceSufficiency"]
    assert assessment["sufficient"] is False
    assert assessment["sourceFailures"][0]["errorType"] == "tool_runtime_error"
    assert "Recovery" in writer.prompts[0][1]


@pytest.mark.parametrize("lookup", [
    {"tool": "deleteSystems", "args": {}},
    {"tool": "proposeSessionMemoryUpdate", "args": {}},
])
def test_gap_recovery_never_executes_unknown_or_write_tools(lookup):
    result, _, _, _ = run([call("listSystems"), draft([part("Inventory", "graph", 1)], ["Missing fact"], lookup)])
    assert [item["tool"] for item in result["toolTrace"]] == ["listSystems"]
    assert result["evidenceSufficiency"]["sufficient"] is False


def test_sufficiency_lookups_stop_at_two_and_writer_receives_remaining_gaps():
    result, _, writer, _ = run([
        call("listSystems"),
        draft([], ["A"], {"tool": "searchUploadedEvidence", "args": {"query": "A"}}),
        draft([], ["B"], {"tool": "searchUploadedEvidence", "args": {"query": "B"}}),
        draft([], ["C"], {"tool": "searchUploadedEvidence", "args": {"query": "C"}}),
    ])
    assert len(result["toolTrace"]) == 3
    assert result["evidenceSufficiency"]["missingParts"] == ["C"]
    package = json.loads(writer.prompts[0][1].split("Context package (JSON):\n", 1)[1])
    assert package["required"]["evidenceSufficiency"]["missingParts"] == ["C"]


def test_global_tool_budget_still_bounds_sufficiency_recovery():
    result, _, writer, _ = run([
        call("listSystems"),
        draft([], ["Procedure"], {"tool": "searchUploadedEvidence", "args": {"query": "procedure"}}),
    ], max_steps=2)
    assert len(result["toolTrace"]) == 1
    assert result["status"] == "ok"
    assert result["evidenceSufficiency"]["missingParts"] == ["Procedure"]
    assert writer.prompts


def test_malformed_assessment_reaches_writer_as_explicit_gap():
    result, _, writer, _ = run([
        call("listSystems"),
        json.dumps({"type": "answer_draft", "answer": "Draft", "evidenceSufficiency": {"sufficient": "garbage"}}),
    ])
    assert result["evidenceSufficiency"]["sufficient"] is False
    assert "assessment was invalid" in writer.prompts[0][1]


def test_unknown_steps_and_capability_discovery_do_not_count_as_evidence():
    assessment = validate_sufficiency({"sufficient": True,
        "answeredParts": [part("Topology", "graph", 99), part("Procedure", "document", 1)],
        "missingParts": [], "nextTools": []},
        [{"step": 1, "tool": "describeDataCapabilities", "status": "ok"}])
    assert assessment["answeredParts"] == []
    assert assessment["missingParts"] == ["Topology", "Procedure"]
    assert assessment["sufficient"] is False


@pytest.mark.parametrize("source,result", [
    ("document", {"results": []}),
    ("document", {"results": [{"type": "long_term_memory"}]}),
    ("memory", {"results": [{"type": "evidence_chunk"}]}),
])
def test_shared_search_requires_actual_content_of_the_claimed_category(source, result):
    assessment = validate_sufficiency({"sufficient": True,
        "answeredParts": [part("Requested fact", source, 1)]},
        [{"step": 1, "tool": "searchKnowledge", "status": "ok", "result": result}])
    assert assessment["sufficient"] is False
    assert assessment["missingParts"] == ["Requested fact"]


def test_successful_empty_search_is_missing_evidence_without_source_failure():
    assessment = validate_sufficiency({"sufficient": False,
        "missingParts": ["No matching passage returned for this query"]},
        [{"step": 1, "tool": "searchUploadedEvidence", "status": "ok", "result": {"results": []}}])
    assert assessment["sourceFailures"] == []
    assert assessment["missingParts"]


def test_missing_assessment_is_unassessed_and_still_verified():
    result, _, _, verifier = run([call("listSystems"), json.dumps({"type": "answer_draft", "answer": "Inventory"})])
    assert result["evidenceSufficiency"]["status"] == "not_provided"
    assert result["evidenceSufficiency"]["sufficient"] is False
    assert len(verifier.inputs) == 1


def test_derived_followup_query_does_not_change_explicit_source_and_system_filters():
    result, _, _, _ = run([
        call("searchUploadedEvidence", {"query": "How was it resolved?", "systemIds": ["AUTH-SVC"],
                                       "sourceId": "selected-source", "filters": {"documentType": "runbook"}}),
        draft([part("Resolution", "document", 1)]),
    ], question="How was it resolved?", history=[{"role": "user", "message": "AUTH-SVC failure"}])
    args = result["toolTrace"][0]["args"]
    assert args["systemIds"] == ["AUTH-SVC"]
    assert args["sourceId"] == "selected-source"
    assert args["filters"] == {"documentType": "runbook"}


def test_backend_required_shared_search_uses_derived_followup_query():
    from backend.app.services.ai_agent.langgraph_workflow.nodes import LangGraphWorkflowNodeMixin

    node = LangGraphWorkflowNodeMixin()
    node.tool_map = {"searchKnowledge": object()}
    state = node._prepare_request_node({"question": "How was it resolved?",
                                       "history": [{"role": "user", "message": "AUTH-SVC incident"}]})
    assert state["nextAction"]["tool"] == "searchKnowledge"
    assert "AUTH-SVC" in state["nextAction"]["args"]["query"]


def test_followup_duplicate_check_uses_the_query_that_will_execute():
    question = "How was it resolved?"
    result, _, _, _ = run([
        call("searchUploadedEvidence", {"query": question}),
        draft([], ["More resolution details"], {"tool": "searchUploadedEvidence", "args": {"query": question}}),
    ], question=question, history=[{"role": "user", "message": "AUTH-SVC incident"}])
    assert len(result["toolTrace"]) == 1

"""Agent-selected source combinations and verifier recovery using real tool schemas."""

import json
from uuid import uuid4

import pytest

from backend.app.services.ai_agent import LangGraphInvestigationAgentRunner
from backend.app.services.ai_agent.run_context import AgentRunContext
from backend.app.services.ai_agent.langgraph_workflow.nodes import LangGraphWorkflowNodeMixin
from backend.app.services.evidence import EvidenceService
from backend.app.services.operational_data.service import OperationalDataService
from backend.tests.test_ai_agent_pipeline import SequenceClient, SequenceVerifier, StubResolver, approved_verification


class Graph:
    def list_systems(self):
        return ["ABC", "DEF"]

    def get_system_by_id(self, system_id):
        return {"systemId": system_id, "name": system_id, "systemType": "internal"}

    def list_affected_systems(self, system_id):
        assert system_id == "ABC"
        return ["DEF"]


def call(tool, **args):
    return json.dumps({"type": "tool_call", "tool": tool, "args": args, "reason": "Gather requested facts."})


def draft(text):
    return json.dumps({"type": "answer_draft", "status": "ok", "answer": text})


def answer(text):
    return json.dumps({"type": "final_answer", "status": "ok", "answer": text, "aiExplanation": "", "followUpSuggestions": []})


@pytest.fixture
def document_search(monkeypatch):
    requests = []
    def search(_self, **kwargs):
        requests.append(kwargs)
        return [{"chunkId": str(uuid4()), "sourceId": str(uuid4()), "text": "The documented process is a reviewed weekly maintenance check.",
                 "citation": "[Manual p2]", "systemIds": ["ABC"]}]
    monkeypatch.setattr(EvidenceService, "search", search)
    return requests


def runner(actions, answers, verifier=None):
    return LangGraphInvestigationAgentRunner(ai_agent_client=SequenceClient(actions), reasoning_client=SequenceClient(answers),
                                             verifier=verifier or SequenceVerifier([approved_verification()]))


@pytest.mark.parametrize("question", ["How does the review process work?", "What is documented about ABC maintenance?"])
def test_document_questions_can_finish_without_graph_or_memory(question, document_search):
    agent = runner([call("searchUploadedEvidence", query=question), draft("Weekly checks [Manual p2].")],
                   [answer("A reviewed weekly maintenance check is documented [Manual p2].")])
    result = agent.run(question, [], Graph(), StubResolver(), session_state={"scopeId": "team-a"})
    assert [t["tool"] for t in result["toolTrace"]] == ["searchUploadedEvidence"]
    assert document_search[0]["scope_id"] == "team-a"
    assert result["references"][0]["citation"] == "[Manual p2]"
    assert result["verification"]["status"] == "approved"


def test_graph_only_question_does_not_force_other_sources(document_search):
    agent = runner([call("countSystems"), draft("Two systems.")], [answer("Two systems.")])
    result = agent.run("How many systems?", [], Graph(), StubResolver())
    assert [t["tool"] for t in result["toolTrace"]] == ["countSystems"]
    assert document_search == []


def test_discovery_then_aggregate_uses_nested_tool_schema(monkeypatch):
    class Repository:
        def query(self, query, scope_id):
            assert query.aggregation.operation == "count" and query.aggregation.groupBy == ["stage"]
            assert query.filters[0].value == "failed" and scope_id == "team-a"
            return [{"stage": "extraction", "value": 160}], ["stage", "value"]
    monkeypatch.setattr("backend.app.services.operational_data.service.OperationalDataRepository", Repository)
    agent = runner([call("describeDataCapabilities"),
                    call("queryOperationalData", dataset="ingestion_jobs", filters=[{"field": "status", "value": "failed"}],
                         aggregation={"operation": "count", "groupBy": ["stage"]}), draft("160 extraction jobs failed.")],
                   [answer("160 extraction jobs failed.")])
    result = agent.run("Count failed jobs by stage", [], Graph(), StubResolver(), session_state={"scopeId": "team-a"})
    assert [t["tool"] for t in result["toolTrace"]] == ["describeDataCapabilities", "queryOperationalData"]
    assert result["toolTrace"][-1]["result"]["aggregationScope"] == "all_matching_records"
    assert all(e["tool"] != "describeDataCapabilities" for e in result["evidence"])
    description = next(t for t in agent.available_tools if t["name"] == "queryOperationalData")
    assert "Aggregation" in description["$defs"]
    assert description["additionalProperties"] is False


def test_graph_result_ids_feed_operational_query(monkeypatch):
    requests = []
    def query(_self, **args):
        requests.append(args)
        return {"dataset": "events", "rows": [{"id": "event-1", "systemId": "DEF", "message": "Restart recorded"}],
                "count": 1, "hasMore": False, "scopeId": args["scope_id"]}
    monkeypatch.setattr(OperationalDataService, "query", query)
    agent = runner([call("listAffectedSystems", systemId="ABC"),
                    call("queryOperationalData", dataset="events", filters=[{"field": "systemId", "operator": "in", "value": ["DEF"]}]),
                    draft("DEF depends on ABC and has a recorded restart.")], [answer("DEF has a recorded restart.")])
    result = agent.run("Show events for systems affected by ABC", [], Graph(), StubResolver(), session_state={"scopeId": "team-a"})
    assert [t["tool"] for t in result["toolTrace"]] == ["listAffectedSystems", "queryOperationalData"]
    assert result["data"] == ["DEF"]  # Preserve graph selection/inspection payload.
    assert requests[0]["filters"][0].value == ["DEF"]
    assert "Restart recorded" in agent.reasoning_client.prompts[0][1]


def test_verifier_recovers_premature_unavailability_with_another_source(document_search):
    verifier = SequenceVerifier([
        {"status": "needs_more_evidence", "issues": ["Graph fields cannot answer the requested process."],
         "evidenceRequests": ["Search documents for the review process."]}, approved_verification(),
    ])
    agent = runner([call("getSystemById", systemId="ABC"), draft("The graph has no review process field."),
                    call("searchUploadedEvidence", query="ABC review process"), draft("Weekly checks [Manual p2].")],
                   [answer("The graph does not record the process."), answer("Weekly checks [Manual p2].")], verifier)
    result = agent.run("What is ABC's review process?", [], Graph(), StubResolver())
    assert result["answer"] == "Weekly checks [Manual p2]."
    assert len(verifier.inputs) == 2
    assert any(t["name"] == "searchUploadedEvidence" for t in verifier.inputs[0]["availableTools"])
    assert "Search documents for the review process." in agent.ai_agent_client.prompts[2][1]


def test_invalid_field_is_a_capability_error_and_agent_can_correct_it(monkeypatch):
    calls = []
    def query(_self, **args):
        calls.append(args)
        return {"dataset": "events", "rows": [], "count": 0, "hasMore": False}
    monkeypatch.setattr(OperationalDataService, "query", query)
    agent = runner([call("queryOperationalData", dataset="events", select=["unknownField"]),
                    call("describeDataCapabilities"), call("queryOperationalData", dataset="events", select=["message"]),
                    draft("No events matched.")], [answer("No events matched in the searched scope.")])
    result = agent.run("Find recorded events", [], Graph(), StubResolver())
    assert result["toolTrace"][0]["errorType"] == "invalid_tool_args"
    assert len(calls) == 1
    assert len(agent.verifier.inputs[0]["toolTrace"]) == 1


def test_modified_graph_query_is_not_suppressed_as_duplicate():
    context = AgentRunContext(None, None, "Inspect ABC")
    context.tool_trace = [{"tool": "queryDependencyGraph", "status": "ok", "args": {"startSystemId": "ABC", "maxDepth": 1}}]
    nodes = LangGraphWorkflowNodeMixin()
    assert not nodes._is_duplicate_successful_graph_tool_call(context, "queryDependencyGraph", {"startSystemId": "ABC", "maxDepth": 2})
    assert nodes._is_duplicate_successful_graph_tool_call(context, "queryDependencyGraph", {"startSystemId": "ABC", "maxDepth": 1})


@pytest.fixture(autouse=True)
def isolate_shared_search_preparation(monkeypatch):
    """Tool-schema units isolate shared preparation, covered by shared-search tests."""
    monkeypatch.setattr(
        "backend.app.services.ai_agent.langgraph_workflow.nodes.requires_knowledge_search",
        lambda question: False,
    )

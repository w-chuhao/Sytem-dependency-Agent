"""Context contracts: byte bounds, provenance, verification, and session isolation."""

from copy import deepcopy
import json
from types import SimpleNamespace

import pytest

from backend.app.core.config import Settings
from backend.app.services.ai_context import (
    ContextAssembler, ContextBudgetExceeded, ContextBudgetPolicy,
    current_diagnostics, diagnostic_scope, missing_writer_support,
)
from backend.app.services.ai_context.policy import Utf8Counter
from backend.app.services.ai_model import GraphExplanationService
from backend.app.services.graph import GraphChatAnswerVerifier
from backend.app.services.graph_chat.response_builders import GraphChatResponseFactory
from backend.app.services.graph_chat import GraphChatService
from backend.app.services.memory import GraphChatMemoryCoordinator
from backend.app.services.memory.short_term.session_memory import PostgresSessionService
from backend.tests.test_ai_agent_pipeline import (
    SequenceClient, StubGraphService, StubResolver, reasoning_answer, approved_verification,
)
from backend.app.services.ai_agent import DependencyGraphToolProvider, LangGraphInvestigationAgentRunner
from backend.tests.test_graph_chat_memory_coordinator import StubSessionService


def package(prompt):
    return json.loads(prompt.split("Context package (JSON):\n", 1)[1])


@pytest.mark.parametrize("text", ["English " * 4000, "中文证据😀" * 4000, 'quotes "\\\n' * 4000], ids=["english", "unicode", "json-escaping"])
def test_complete_serialized_prompt_fits_exact_utf8_limit(text):
    context = {"history": [{"role": "user", "message": text}],
               "toolTrace": [{"step": 1, "tool": "searchUploadedEvidence", "status": "ok", "result": {
                   "results": [{"chunkId": "c1", "sourceId": "s1", "citation": "Runbook p1", "text": text}], "count": 1}}]}
    original = deepcopy(context)
    first = ContextAssembler().assemble("writer", "Instructions", "Question", context, policy=ContextBudgetPolicy(4200))
    second = ContextAssembler().assemble("writer", "Instructions", "Question", context, policy=ContextBudgetPolicy(4200))
    assert len(first.prompt.encode("utf-8")) <= 4200
    assert first.diagnostics["finalBytes"] == len(first.prompt.encode("utf-8"))
    assert first.prompt == second.prompt
    assert first.manifest == second.manifest
    assert package(first.prompt)["question"] == "Question"
    assert context == original


def test_canonical_document_and_graph_results_are_not_repeated():
    passage = {"chunkId": "c", "sourceId": "s", "text": "Distinct source prose", "citation": "Report p2"}
    graph = {"nodes": [{"id": "A"}, {"id": "B"}], "edges": [{"id": "AB", "from": "A", "to": "B", "propagate": False}]}
    trace = [{"step": 1, "tool": "searchUploadedEvidence", "status": "ok", "result": {"results": [passage]}},
             {"step": 2, "tool": "getDownstreamGraph", "status": "ok", "result": graph}]
    assembled = ContextAssembler().assemble("writer", "", "A", {
        "graphData": graph, "toolTrace": trace,
        "evidence": [{"step": 1, "tool": "searchUploadedEvidence", "status": "ok", "summary": {"results": [passage]}}],
        "references": [{"chunkId": "c", "sourceId": "s", "citation": "Report p2"}],
    })
    assert assembled.prompt.count("Distinct source prose") == 1
    entries = package(assembled.prompt)["sections"]["current_evidence"]
    assert len([item for item in entries if item["id"] == "graphData"]) == 1
    assert next(item["data"] for item in entries if item["id"] == "graphData")["edges"] == graph["edges"]


def test_reduced_graph_has_complete_rows_and_preserves_direction_and_coverage():
    graph = {"nodes": [{"id": f"system-{i}", "name": "Long name " * 15} for i in range(200)],
             "edges": [{"id": f"edge-{i}", "from": f"system-{i}", "to": f"system-{i+1}", "propagate": False} for i in range(199)],
             "hasMore": True, "nextOffset": 200, "sourceTimestamp": "2026-11-19"}
    result = ContextAssembler().assemble("writer", "", "impact", {"graphData": graph}, policy=ContextBudgetPolicy(7000))
    supplied = package(result.prompt)["sections"]["current_evidence"][0]["data"]
    ids = {node["id"] for node in supplied["nodes"]}
    assert 0 < len(supplied["nodes"]) < 200
    assert supplied["hasMore"] and supplied["nextOffset"] == 200
    assert supplied["sourceTimestamp"] == "2026-11-19"
    for edge in supplied["edges"]:
        assert edge in graph["edges"]
        assert edge["from"] in ids and edge["to"] in ids
        assert edge["propagate"] is False
    for key in ("nodes", "edges"):
        counts = supplied["contextCoverage"][key]
        assert counts["returned"] == counts["included"] + counts["omitted"]
        assert counts["included"] == len(supplied[key])
    assert result.manifest["records"][0]["shortened"]


def test_passages_are_verbatim_prefixes_with_citations_and_atomic_memory_details():
    passage = {"chunkId": "c", "sourceId": "s", "citation": "Report p1", "sourceTimestamp": "2026-01-01", "text": "Useful evidence. " * 1000}
    memory = {"memoryId": "m", "summary": "Historical outage", "details": {"cause": "Queue overload", "resolution": "Restart workers"},
              "sourceTimestamp": "2025-01-01", "retrievalEvaluation": {"status": "unverified"}, "evidenceReferences": [{"citation": "Incident p4"}]}
    result = ContextAssembler().assemble("writer", "", "what happened?", {
        "graphData": {"results": [passage]}, "memoryReferences": [memory]}, policy=ContextBudgetPolicy(5000))
    sections = package(result.prompt)["sections"]
    doc = next(item["data"] for item in sections["current_evidence"] if item["id"] == "chunkId:c")
    assert passage["text"].startswith(doc["text"]) and doc["text"]
    assert doc["citation"] == passage["citation"]
    assert doc["sourceTimestamp"] == passage["sourceTimestamp"]
    assert "contextTruncation" in doc
    assert sections["historical_memory"][0]["data"] == memory
    assert missing_writer_support(result.manifest, result.manifest) == []


def test_recent_followup_and_explicit_system_priority_survive_bounded_history():
    result = ContextAssembler().assemble("agent", "", "What about its upstream?", {
        "history": [{"role": "user", "message": "old " * 800}, {"role": "user", "message": "Inspect CURRENT-SVC"},
                    {"role": "assistant", "answer": "CURRENT-SVC selected", "params": {"systemId": "CURRENT-SVC"}}],
        "sessionState": {"selectedSystems": ["CURRENT-SVC"], "visitedSystemIds": ["OLD-SVC"], "recentContext": ["Inspect CURRENT-SVC"]},
        "graphData": {"systemId": "CURRENT-SVC", "status": "current"},
    }, policy=ContextBudgetPolicy(6000, history_bytes=500))
    data = package(result.prompt)
    turns = data["sections"]["conversation"]
    assert turns[-2]["data"]["message"] == "Inspect CURRENT-SVC"
    assert turns[-1]["data"]["params"]["systemId"] == "CURRENT-SVC"
    assert data["sections"]["current_evidence"][0]["data"]["systemId"] == "CURRENT-SVC"
    assert "session hints are continuity aids, not current evidence" in result.prompt


def test_failed_lookup_is_distinct_from_successful_empty_results_and_proposals():
    result = ContextAssembler().assemble("writer", "", "history?", {"toolTrace": [
        {"tool": "searchUploadedEvidence", "step": 1, "status": "error", "errorType": "timeout", "result": {"secret": "not evidence"}},
        {"tool": "listSystems", "step": 2, "status": "ok", "result": []},
        {"tool": "proposeLongTermMemory", "step": 3, "status": "ok", "result": {"summary": "unaccepted proposal"}},
    ]})
    data = package(result.prompt)["sections"]
    assert data["tool_failures"][0]["data"]["errorType"] == "timeout"
    assert data["current_evidence"][0]["data"] == []
    assert "unaccepted proposal" not in result.prompt
    assert "not evidence" not in result.prompt


def test_mandatory_question_schemas_and_complete_verifier_answer_are_never_cut():
    assembler = ContextAssembler()
    required = {"availableTools": [{"name": "tool", "schema": "x" * 6000}]}
    with diagnostic_scope():
        with pytest.raises(ContextBudgetExceeded):
            assembler.assemble("agent", "safety", "完整问题", required=required, policy=ContextBudgetPolicy(3000))
        assert current_diagnostics()[0]["status"] == "context_budget_exceeded"
    client = SequenceClient([])
    verifier = GraphChatAnswerVerifier(model_client=client)
    result = verifier.verify({"question": "Q" * 200000, "answer": "never cut this answer"})
    assert result["status"] == "unverified" and client.prompts == []
    normal = package(verifier._build_prompt({"question": "Q", "answer": "Full answer", "aiExplanation": "Full explanation"}))
    assert normal["required"]["answer"] == "Full answer"
    assert normal["required"]["aiExplanation"] == "Full explanation"


def test_verifier_never_approves_when_writer_support_is_missing():
    evidence = {"memoryReferences": [{"memoryId": "m", "summary": "Previous cause", "details": {"cause": "overload"}}]}
    writer = ContextAssembler().assemble("writer", "", "Q", evidence)
    client = SequenceClient([json.dumps(approved_verification())])
    verifier = GraphChatAnswerVerifier(model_client=client)
    result = verifier.verify({"question": "Q", "answer": "Historical cause was overload.", "writerManifest": writer.manifest})
    assert result["status"] == "unverified"
    assert client.prompts == []


def test_diagnostics_are_content_free_sequenced_and_do_not_leak_between_requests(capsys):
    with diagnostic_scope():
        ContextAssembler().assemble("agent", "private instructions", "private question", {"graphData": {"systemId": "A", "text": "private source"}})
        with diagnostic_scope():
            ContextAssembler().assemble("fallback", "", "private followup")
        saved = current_diagnostics()
        assert [item["callSequence"] for item in saved] == [1, 2]
        assert "private" not in json.dumps(saved)
        assert "systemId:A" in json.dumps(saved)
    assert current_diagnostics() == []
    logs = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert [item["event"] for item in logs] == ["ai_context_assembly", "ai_context_assembly"]
    assert "private" not in json.dumps(logs)


def test_saved_session_metadata_is_separate_from_display_and_history():
    sessions = StubSessionService()
    coordinator = GraphChatMemoryCoordinator(session_service=sessions)
    context = coordinator.prepare("user", "", "Q")
    with diagnostic_scope():
        ContextAssembler().assemble("writer", "", "Q")
        result = coordinator.finalize(context, "Q", {"answer": "Answer", "toolTrace": [], "data": ["A"]})
    payload = sessions.events[-1]["payload"]
    assert payload["contextDiagnostics"][0]["stage"] == "writer"
    assert "contextDiagnostics" not in result and "contextDiagnostics" not in payload["response"]
    repository = SimpleNamespace(load_recent_message_events=lambda *_args: [{"event_type": "assistant_message", "role": "assistant", "content": "Answer", "payload": payload}])
    history = PostgresSessionService(repository=repository).load_recent_history(context["sessionId"])
    assert history[0]["answer"] == "Answer"
    assert "contextDiagnostics" not in json.dumps(history)


def test_fallback_generation_obeys_budget_and_skips_oversized_mandatory_input(monkeypatch):
    monkeypatch.setattr("backend.app.services.ai_context.policy.get_settings", lambda: Settings(_env_file=None, ai_context_fallback_max_bytes=7000))
    client = SequenceClient(["supported fallback"])
    factory = GraphChatResponseFactory(model_client=client)
    assert factory.synthesize_safe_query_failure_answer("Q", [{"role": "user", "message": "old " * 10000}], "timeout") == "supported fallback"
    assert len(client.prompts[0][1].encode("utf-8")) <= 7000
    factory.synthesize_safe_query_failure_answer("Q" * 9000, [], "timeout")
    assert len(client.prompts) == 1
    explanation = GraphExplanationService(model_client=SequenceClient(["explanation"]))
    assert explanation.explain_tool_result({"question": "Q", "graphData": [{"systemId": "A"}]}) == "explanation"
    assert len(explanation.model_client.prompts[0][1].encode("utf-8")) <= 7000
    explanation.explain_tool_result({"question": "Q" * 9000})
    assert len(explanation.model_client.prompts) == 1


def test_real_staged_pipeline_passes_writer_manifest_to_verifier(monkeypatch):
    monkeypatch.setattr("backend.app.services.ai_context.policy.get_settings", lambda: Settings(_env_file=None))
    agent = SequenceClient([
        '{"type":"tool_call","tool":"listSystems","args":{},"reason":"Inspect"}',
        '{"type":"answer_draft","answer":"Two systems."}',
    ])
    writer = SequenceClient([reasoning_answer("Two systems.")])
    verifier_client = SequenceClient([json.dumps(approved_verification())])
    runner = LangGraphInvestigationAgentRunner(tool_providers=[DependencyGraphToolProvider()], ai_agent_client=agent,
        reasoning_client=writer, verifier=GraphChatAnswerVerifier(model_client=verifier_client))
    result = runner.run("List systems", [], StubGraphService(), StubResolver())
    assert result["status"] == "ok"
    verifier_package = package(verifier_client.prompts[0][1])
    assert verifier_package["required"]["writerManifest"]["records"]
    for client, limit in ((agent, 65536), (writer, 98304), (verifier_client, 131072)):
        assert client.prompts
        assert all(Utf8Counter().count(prompt) <= limit for _, prompt in client.prompts)


def test_oversized_agent_input_routes_to_existing_safe_fallback():
    agent = SequenceClient([])
    runner = LangGraphInvestigationAgentRunner(tool_providers=[DependencyGraphToolProvider()], ai_agent_client=agent,
        reasoning_client=SequenceClient([]), verifier=GraphChatAnswerVerifier(model_client=SequenceClient([])))
    result = runner.run("Q" * 100000, [], StubGraphService(), StubResolver())
    assert result["_fallbackRequired"] and result["status"] == "unsupported"
    assert "context_budget_exceeded" in result["orchestrationTrace"][0]["reason"]
    assert agent.prompts == []


def test_explicit_source_priority_and_evidence_reserve_prevent_history_crowding():
    passages = [{"chunkId": f"chunk-{i}", "sourceId": "source-1", "text": "Source evidence " * 1000} for i in range(5)]
    result = ContextAssembler().assemble("agent", "", "Use chunk-4", {
        "graphData": {"results": passages},
        "history": [{"role": "user", "message": "History " * 1000}],
        "memoryReferences": [{"memoryId": "m", "summary": "Old memory " * 1000}],
    }, policy=ContextBudgetPolicy(5000))
    evidence = package(result.prompt)["sections"]["current_evidence"]
    assert evidence[0]["id"] == "chunkId:chunk-4"
    assert evidence[0]["data"]["text"]
    assert result.diagnostics["sections"]["historical_memory"]["omitted"] == 1


def test_long_identifiers_are_omitted_atomically_and_row_omissions_are_identified():
    huge_id = "system-" + "long-identifier" * 1000
    result = ContextAssembler().assemble("writer", "", "Q", {
        "graphData": {"rows": [{"systemId": huge_id, "value": 1}]},
    }, policy=ContextBudgetPolicy(3000))
    assert huge_id not in result.prompt
    decision = result.diagnostics["records"][0]
    assert decision["includedSourceIds"] == []
    assert f"systemId:{huge_id}" in decision["omittedSourceIds"]
    assert package(result.prompt)["coverage"]["current_evidence"]["omitted"] == 1


def test_prompt_limit_is_inclusive_and_counts_required_json_escaping():
    assembler = ContextAssembler()
    initial = assembler.assemble("agent", "Rules", 'Question "\\\n😀', required={"schemas": {"field": "中文"}})
    exact = initial.diagnostics["finalBytes"]
    assert assembler.assemble("agent", "Rules", 'Question "\\\n😀', required={"schemas": {"field": "中文"}},
                              policy=ContextBudgetPolicy(exact)).prompt == initial.prompt
    with pytest.raises(ContextBudgetExceeded):
        assembler.assemble("agent", "Rules", 'Question "\\\n😀', required={"schemas": {"field": "中文"}},
                           policy=ContextBudgetPolicy(exact - 1))


def test_chat_scope_saves_failed_investigation_diagnostics_with_deterministic_failure():
    class FailingRunner:
        def run(self, question, *_args, **_kwargs):
            ContextAssembler().assemble("agent", "", question)
            raise RuntimeError("Pipeline unavailable")

    class RoutedService(GraphChatService):
        def _classify_route(self, *_args):
            return {"route": "graph_query", "confidence": 1, "reason": "test"}

    sessions = StubSessionService()
    coordinator = GraphChatMemoryCoordinator(session_service=sessions)
    client = SequenceClient(["Unable to retrieve current evidence."])
    service = RoutedService(graph_service=StubGraphService(), agent_runner=FailingRunner(),
                            memory_coordinator=coordinator, response_factory=GraphChatResponseFactory(model_client=client))
    result = service.answer_graph_query("Investigate this issue", user_id="user")
    diagnostics = sessions.events[-1]["payload"]["contextDiagnostics"]
    assert [(item["stage"], item["callSequence"]) for item in diagnostics] == [("agent", 1)]
    assert "contextDiagnostics" not in result
    assert "writerManifest" not in result
    assert result["answer"]
    assert client.prompts == []  # company routing returns a deterministic unavailable response
    assert current_diagnostics() == []


def test_expanded_passage_replaces_shorter_copy_without_losing_citation():
    context = {"toolTrace": [
        {"step": 1, "tool": "searchUploadedEvidence", "result": {"results": [{"chunkId": "c", "text": "Short", "citation": "Runbook p2"}]}},
        {"step": 2, "tool": "getEvidenceContext", "result": {"results": [{"chunkId": "c", "text": "Short plus neighboring source context."}]}},
    ]}
    result = ContextAssembler().assemble("writer", "", "Q", context)
    passages = [entry for entry in package(result.prompt)["sections"]["current_evidence"] if entry["id"] == "chunkId:c"]
    assert len(passages) == 1
    assert passages[0]["data"]["text"] == "Short plus neighboring source context."
    assert passages[0]["data"]["citation"] == "Runbook p2"

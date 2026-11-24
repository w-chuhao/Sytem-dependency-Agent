"""Synthetic regressions for interpreting findings across document/memory sources.

Scripted models check context delivery and verifier corrections, not live model
compliance with the writing guidance.
"""

import json

import pytest

from backend.app.services.ai_agent import DependencyGraphToolProvider, LangGraphInvestigationAgentRunner
from backend.app.services.ai_agent.run_context import get_current_run_context
from backend.app.services.ai_agent.tools.evidence_search import SearchEvidenceArgs
from backend.app.services.ai_agent.tools.tool_provider_base import make_structured_tool
from backend.app.services.ai_model import GraphExplanationService
from backend.app.services.graph import GraphChatAnswerVerifier
from backend.app.services.shared.constants import ANSWER_EXPLANATION_RULES
from backend.tests.test_ai_agent_pipeline import SequenceClient, StubGraphService, StubResolver


INCIDENT_TEXT = (
    "The prior AUTH-SVC incident involved a saturated worker pool and delayed requests. "
    "Restarting workers restored processing. The report does not establish current service health."
)
OVERVIEW = "During the prior AUTH-SVC incident, worker saturation delayed requests; restarting workers restored processing. [Incident report p2]"
EXPLANATION = (
    "Worker saturation can leave requests waiting even when the service remains reachable. "
    "The earlier recovery makes worker availability a relevant check for matching symptoms, "
    "but it does not establish the cause of a new incident. [Incident report p2]"
)


def prompt_package(prompt):
    return json.loads(prompt.split("Context package (JSON):\n", 1)[1])


class IncidentTools:
    def __init__(self, with_memory=False):
        self.with_memory = with_memory

    def build_tools(self):
        def search(query, systemIds=None, sourceId=None, filters=None, limit=5):
            if self.with_memory:
                get_current_run_context().long_term_memory_references.append({
                    "memoryId": "memory-1", "memoryType": "resolution_note", "title": "Prior worker recovery",
                    "summary": "Restarting workers restored prior processing.", "systemIds": ["AUTH-SVC"],
                    "sourceTimestamp": "2026-01-01", "details": {"resolution": "Restarted workers"},
                    "evidenceReferences": [{"citation": "Incident report p2"}],
                })
            return {"results": [{"chunkId": "incident-chunk-1", "sourceId": "incident-source-1",
                                  "citation": "Incident report p2", "text": INCIDENT_TEXT}], "count": 1}

        return [make_structured_tool(search, "searchUploadedEvidence", "Search incident reports.", SearchEvidenceArgs)]


@pytest.mark.parametrize("with_memory", [False, True], ids=["incident-document-only", "document-and-memory"])
def test_document_history_reaches_writer_and_verifier_and_contradictory_explanation_can_be_revised(with_memory):
    agent = SequenceClient([
        json.dumps({"type": "tool_call", "tool": "searchUploadedEvidence", "args": {"query": "Prior AUTH-SVC incident"}}),
        json.dumps({"type": "answer_draft", "answer": OVERVIEW, "evidenceSufficiency": {
            "sufficient": True, "answeredParts": [{"part": "Prior incident and recovery", "source": "document", "evidenceSteps": [1]}],
            "missingParts": [], "nextTools": [],
        }}),
    ])
    writer = SequenceClient([json.dumps({"type": "final_answer", "status": "ok", "answer": OVERVIEW,
        "aiExplanation": "No historical memory was retrieved for this query.", "followUpSuggestions": []})])
    judge = SequenceClient([json.dumps({"status": "revised", "issues": ["Explanation contradicts incident document."],
        "correctedAnswer": "", "correctedAiExplanation": EXPLANATION, "evidenceRequests": [], "confidence": 1})])
    runner = LangGraphInvestigationAgentRunner(tool_providers=[DependencyGraphToolProvider(), IncidentTools(with_memory)],
        ai_agent_client=agent, reasoning_client=writer, verifier=GraphChatAnswerVerifier(model_client=judge))

    result = runner.run("Explain the prior AUTH-SVC incident and its recovery", [], StubGraphService(), StubResolver())

    assert result["status"] == "ok"
    assert result["answer"] == OVERVIEW
    assert result["aiExplanation"] == EXPLANATION
    assert bool(result["memoryReferences"]) is with_memory
    assert [item["tool"] for item in result["toolTrace"]] == ["searchUploadedEvidence"]
    for client in (writer, judge):
        assert len(client.prompts) == 1
        prompt = client.prompts[0][1]
        package = prompt_package(prompt)
        assert bool(package["sections"]["historical_memory"]) is with_memory
        passages = [item["data"] for item in package["sections"]["current_evidence"] if item["id"] == "chunkId:incident-chunk-1"]
        assert passages[0]["text"] == INCIDENT_TEXT
        assert passages[0]["citation"] == "Incident report p2"
        assert all(rule in prompt for rule in ANSWER_EXPLANATION_RULES)
    assert all(rule in agent.prompts[0][1] for rule in ANSWER_EXPLANATION_RULES)


def test_fallback_explanation_uses_the_same_answer_interpretation_contract():
    client = SequenceClient([EXPLANATION])
    service = GraphExplanationService(model_client=client)
    result = service.explain_tool_result({"question": "Explain the implications", "graphData": {
        "nodes": [{"id": "AUTH-SVC"}, {"id": "PAYMENTS-SVC"}],
        "edges": [{"id": "dependency-1", "from": "AUTH-SVC", "to": "PAYMENTS-SVC", "propagate": False}],
    }})
    assert result == EXPLANATION
    assert all(rule in client.prompts[0][1] for rule in ANSWER_EXPLANATION_RULES)
    assert "concrete recommendations only" not in client.prompts[0][1]

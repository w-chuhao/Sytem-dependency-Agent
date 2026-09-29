"""Focused tests for the staged AI agent, reasoning, and verifier pipeline."""

from types import SimpleNamespace

from backend.app.core.config import Settings
from backend.app.services.ai_agent import DependencyGraphToolProvider, LangGraphInvestigationAgentRunner
from backend.app.services.ai_agent.constants import INVESTIGATION_AGENT_PROMPT, REASONING_MODEL_PROMPT
from backend.app.services.ai_agent.run_context import AgentRunContext, reset_current_run_context, set_current_run_context
from backend.app.services.ai_model import AIAgentClient
from backend.app.services.graph import GraphChatAnswerVerifier
from backend.app.services.graph_chat import GraphChatService


class SequenceClient:
    """Return deterministic structured responses while recording prompts."""

    def __init__(self, responses, model="test-model"):
        self.responses = list(responses)
        self.prompts = []
        self.model = model

    def generate_text(self, prompt, purpose="generation"):
        self.prompts.append((purpose, prompt))
        if not self.responses:
            raise AssertionError("No response configured.")
        return self.responses.pop(0)


class SequenceVerifier:
    """Return deterministic verifier outcomes while recording inputs."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.inputs = []

    def verify(self, input_data):
        self.inputs.append(input_data)
        if not self.responses:
            raise AssertionError("No verifier response configured.")
        return self.responses.pop(0)


class StubGraphService:
    def list_systems(self):
        return ["AUTH-SVC", "PAYMENTS-SVC"]


class StubResolver:
    def resolve(self, _question, raw_system_id):
        return {"status": "resolved", "resolvedSystemId": raw_system_id, "candidates": []}


def approved_verification():
    return {
        "status": "approved",
        "model": "verifier-model",
        "issues": [],
        "correctedAnswer": "",
        "evidenceRequests": [],
        "confidence": 1,
        "originalAnswerChanged": False,
    }


def reasoning_answer(answer="There are 2 systems."):
    return (
        '{"type":"final_answer","status":"ok","message":"Investigation complete.",'
        f'"answer":"{answer}","aiExplanation":"The countSystems tool returned 2.",'
        '"followUpSuggestions":[]}'
    )


def test_settings_load_ai_agent_independently(monkeypatch):
    monkeypatch.setenv("AI_AGENT", "agent-model")
    monkeypatch.setenv("AI_AGENT_API_KEY", "agent-key")
    monkeypatch.setenv("AI_AGENT_BASE_URL", "https://agent.example/v1")
    monkeypatch.setenv("AI_MODEL_NAME", "reasoning-model")

    settings = Settings(_env_file=None)

    assert settings.ai_agent == "agent-model"
    assert settings.ai_agent_api_key == "agent-key"
    assert settings.ai_agent_base_url == "https://agent.example/v1"
    assert settings.ai_model_name == "reasoning-model"


def test_ai_agent_client_uses_its_own_openai_compatible_configuration():
    request = {}

    class Completions:
        def create(self, **kwargs):
            request.update(kwargs)
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content='{"type":"answer_draft"}'))]
            )

    client = AIAgentClient(max_retries=0)
    client.settings = SimpleNamespace(
        ai_agent="agent-model",
        ai_agent_api_key="agent-key",
        ai_agent_base_url="https://agent.example/v1",
    )
    client.model = "agent-model"
    client._client = SimpleNamespace(chat=SimpleNamespace(completions=Completions()))

    result = client.generate_text("choose a tool")

    assert result == '{"type":"answer_draft"}'
    assert request["model"] == "agent-model"
    assert request["messages"] == [{"role": "user", "content": "choose a tool"}]
    assert request["response_format"] == {"type": "json_object"}


def test_staged_pipeline_separates_tool_selection_reasoning_and_verification():
    ai_agent = SequenceClient(
        [
            '{"type":"tool_call","tool":"countSystems","args":{},"reason":"Count systems."}',
            '{"type":"answer_draft","status":"ok","message":"Draft ready.","answer":"Two systems found.","followUpSuggestions":[]}',
        ],
        model="agent-model",
    )
    reasoning = SequenceClient([reasoning_answer()], model="reasoning-model")
    verifier = SequenceVerifier([approved_verification()])
    runner = LangGraphInvestigationAgentRunner(
        tool_providers=[DependencyGraphToolProvider()],
        ai_agent_client=ai_agent,
        reasoning_client=reasoning,
        verifier=verifier,
    )

    result = runner.run("How many systems?", [], StubGraphService(), StubResolver())

    assert result["answer"] == "There are 2 systems."
    assert result["aiExplanation"] == "The countSystems tool returned 2."
    assert result["verification"]["status"] == "approved"
    assert [item["tool"] for item in result["toolTrace"]] == ["countSystems"]
    assert "Available tools" in ai_agent.prompts[0][1]
    assert "AI agent draft" in reasoning.prompts[0][1]
    assert verifier.inputs[0]["answer"] == "There are 2 systems."
    assert [item["tool"] for item in verifier.inputs[0]["toolTrace"]] == ["countSystems"]


def test_verifier_can_request_more_evidence_before_approval():
    ai_agent = SequenceClient(
        [
            '{"type":"tool_call","tool":"countSystems","args":{},"reason":"Count systems."}',
            '{"type":"answer_draft","status":"ok","message":"Draft ready.","answer":"Two systems found.","followUpSuggestions":[]}',
            '{"type":"tool_call","tool":"listSystems","args":{},"reason":"Name the systems requested by the verifier."}',
            '{"type":"answer_draft","status":"ok","message":"Draft ready.","answer":"AUTH-SVC and PAYMENTS-SVC are registered.","followUpSuggestions":[]}',
        ]
    )
    reasoning = SequenceClient(
        [reasoning_answer(), reasoning_answer("AUTH-SVC and PAYMENTS-SVC are registered.")]
    )
    verifier = SequenceVerifier(
        [
            {
                "status": "needs_more_evidence",
                "issues": ["System names are missing."],
                "correctedAnswer": "",
                "evidenceRequests": ["List the registered system IDs."],
                "confidence": 0.4,
            },
            approved_verification(),
        ]
    )
    runner = LangGraphInvestigationAgentRunner(
        tool_providers=[DependencyGraphToolProvider()],
        ai_agent_client=ai_agent,
        reasoning_client=reasoning,
        verifier=verifier,
    )

    result = runner.run("How many systems?", [], StubGraphService(), StubResolver())

    assert result["status"] == "ok"
    assert result["answer"] == "AUTH-SVC and PAYMENTS-SVC are registered."
    assert [item["tool"] for item in result["toolTrace"]] == ["countSystems", "listSystems"]
    assert "List the registered system IDs." in ai_agent.prompts[2][1]
    assert len(reasoning.prompts) == 2
    assert len(verifier.inputs) == 2


def test_review_budget_marks_pipeline_for_safe_fallback():
    agent_responses = []
    for _ in range(3):
        agent_responses.extend(
            [
                '{"type":"tool_call","tool":"countSystems","args":{},"reason":"Gather requested evidence."}',
                '{"type":"answer_draft","status":"ok","message":"Draft ready.","answer":"Two systems found.","followUpSuggestions":[]}',
            ]
        )
    verifier_response = {
        "status": "needs_more_evidence",
        "issues": ["More evidence requested."],
        "correctedAnswer": "",
        "evidenceRequests": ["Run another bounded check."],
        "confidence": 0.2,
    }
    runner = LangGraphInvestigationAgentRunner(
        tool_providers=[DependencyGraphToolProvider()],
        ai_agent_client=SequenceClient(agent_responses),
        reasoning_client=SequenceClient([reasoning_answer()] * 3),
        verifier=SequenceVerifier([verifier_response] * 3),
    )

    result = runner.run("How many systems?", [], StubGraphService(), StubResolver())

    assert result["status"] == "unsupported"
    assert result["_fallbackRequired"] is True
    assert len([item for item in result["orchestrationTrace"] if item["stage"] == "verifier"]) == 3


def test_tool_budget_stops_before_an_unbounded_ai_agent_loop():
    runner = LangGraphInvestigationAgentRunner(
        tool_providers=[DependencyGraphToolProvider()],
        ai_agent_client=SequenceClient(
            [
                '{"type":"tool_call","tool":"countSystems","args":{},"reason":"First check."}',
                '{"type":"tool_call","tool":"listSystems","args":{},"reason":"Second check."}',
            ]
        ),
        reasoning_client=SequenceClient([]),
        verifier=SequenceVerifier([]),
        max_steps=2,
    )

    result = runner.run("How many systems?", [], StubGraphService(), StubResolver())

    assert result["status"] == "unsupported"
    assert result["_fallbackRequired"] is True
    assert [item["tool"] for item in result["toolTrace"]] == ["countSystems", "listSystems"]


def test_verifier_revision_becomes_the_final_answer():
    verifier_response = {
        **approved_verification(),
        "status": "revised",
        "correctedAnswer": "There are exactly 2 registered systems.",
        "originalAnswerChanged": True,
    }
    runner = LangGraphInvestigationAgentRunner(
        tool_providers=[DependencyGraphToolProvider()],
        ai_agent_client=SequenceClient(
            [
                '{"type":"tool_call","tool":"countSystems","args":{},"reason":"Count systems."}',
                '{"type":"answer_draft","status":"ok","message":"Draft ready.","answer":"Several systems exist.","followUpSuggestions":[]}',
            ]
        ),
        reasoning_client=SequenceClient([reasoning_answer("Several systems exist.")]),
        verifier=SequenceVerifier([verifier_response]),
    )

    result = runner.run("How many systems?", [], StubGraphService(), StubResolver())

    assert result["answer"] == "There are exactly 2 registered systems."
    assert result["verification"]["status"] == "revised"


def test_unverified_answer_requires_safe_fallback():
    runner = LangGraphInvestigationAgentRunner(
        tool_providers=[DependencyGraphToolProvider()],
        ai_agent_client=SequenceClient(
            [
                '{"type":"tool_call","tool":"countSystems","args":{},"reason":"Count systems."}',
                '{"type":"answer_draft","status":"ok","message":"Draft ready.","answer":"Two systems found.","followUpSuggestions":[]}',
            ]
        ),
        reasoning_client=SequenceClient([reasoning_answer()]),
        verifier=SequenceVerifier(
            [{"status": "unverified", "issues": ["Verifier unavailable."], "evidenceRequests": []}]
        ),
    )

    result = runner.run("How many systems?", [], StubGraphService(), StubResolver())

    assert result["status"] == "unsupported"
    assert result["_fallbackRequired"] is True
    assert result["verification"]["status"] == "unverified"


def test_chat_service_uses_direct_fallback_and_preserves_audit_trace():
    class FallbackRunner:
        def run(self, *_args, **_kwargs):
            return {
                "status": "unsupported",
                "intent": "graphToolAgent",
                "message": "AI agent unavailable.",
                "answer": "AI agent unavailable.",
                "data": None,
                "toolTrace": [
                    {
                        "step": 1,
                        "tool": "searchUploadedEvidence",
                        "args": {},
                        "status": "error",
                        "errorType": "tool_runtime_error",
                        "result": {},
                    }
                ],
                "evidence": [],
                "references": [],
                "orchestrationTrace": [{"stage": "pipeline", "status": "error"}],
                "_fallbackRequired": True,
            }

    class RoutedService(GraphChatService):
        def _classify_route(self, *_args, **_kwargs):
            return {"route": "graph_query", "confidence": 1, "reason": "test"}

    service = RoutedService(graph_service=StubGraphService(), agent_runner=FallbackRunner())

    result = service.answer_graph_query("How many systems?", [])

    assert result["status"] == "ok"
    assert result["answer"] == "You have 2 systems currently registered in the inventory."
    assert [item["step"] for item in result["toolTrace"]] == [1, 2]
    assert [item["tool"] for item in result["toolTrace"]] == ["searchUploadedEvidence", "countSystems"]
    assert result["orchestrationTrace"] == [{"stage": "pipeline", "status": "error"}]


def test_verifier_normalizes_structured_evidence_requests():
    verifier = GraphChatAnswerVerifier(model_client=SequenceClient([
        '{"status":"needs_more_evidence","issues":["Missing names."],'
        '"correctedAnswer":"","evidenceRequests":["List system IDs."],"confidence":0.3}'
    ]))

    result = verifier.verify({"question": "Which systems?", "answer": "Two.", "toolTrace": []})

    assert result["status"] == "needs_more_evidence"
    assert result["evidenceRequests"] == ["List system IDs."]


def test_detailed_report_contract_and_full_memory_reach_reasoning_prompt():
    runner = LangGraphInvestigationAgentRunner(
        tool_providers=[DependencyGraphToolProvider()],
        ai_agent_client=SequenceClient([]),
        reasoning_client=SequenceClient([]),
        verifier=SequenceVerifier([]),
    )
    context = AgentRunContext(
        graph_service=StubGraphService(),
        resolver=StubResolver(),
        question="What happens if AUTH-SVC goes down?",
    )
    context.primary_tool_data = {"rows": [{"systemId": "PAYMENTS-SVC"}], "rowCount": 1}
    context.long_term_memory_references = [{
        "title": "Prior authentication outage",
        "memoryType": "failure_pattern",
        "summary": "A prior outage affected payments.",
        "sourceTimestamp": "2026-08-01T00:00:00Z",
        "matchReason": "semantic_match",
        "details": {"resolution": "Restarted workers"},
        "evidenceReferences": [{"citation": "incident-report.pdf p. 4"}],
    }]
    token = set_current_run_context(context)
    try:
        prompt = runner._build_reasoning_prompt({
            "question": context.question,
            "answerDraft": {"answer": "One downstream system."},
            "evidence": [{"status": "ok", "summary": {"rowCount": 1}}],
            "references": [{"citation": "dependency-report.pdf p. 2"}],
            "toolTrace": [{"status": "ok", "tool": "listAffectedSystems"}],
        })
    finally:
        reset_current_run_context(token)

    assert "Prior authentication outage" in prompt
    assert "Restarted workers" in prompt
    assert "incident-report.pdf p. 4" in prompt
    assert "PAYMENTS-SVC" in prompt
    assert "Impact Analysis Summary" in REASONING_MODEL_PROMPT
    assert "Key Observations" in REASONING_MODEL_PROMPT
    assert "Recommended Next Steps" in REASONING_MODEL_PROMPT
    assert "include it under Recommended Next Steps as a candidate to try again" in REASONING_MODEL_PROMPT
    assert "validating present conditions, runbook requirements, and operational approval" in REASONING_MODEL_PROMPT
    assert "carry that resolution into the candidate next steps" in INVESTIGATION_AGENT_PROMPT
    assert "never present a historical fix as guaranteed" in INVESTIGATION_AGENT_PROMPT
    assert "frontend already labels answer as Summary" in REASONING_MODEL_PROMPT
    assert "complete evidence brief" in INVESTIGATION_AGENT_PROMPT


def test_verifier_can_revise_explanation_without_rewriting_summary():
    verifier = GraphChatAnswerVerifier(model_client=SequenceClient([
        '{"status":"revised","issues":["Missing next steps."],"correctedAnswer":"",'
        '"correctedAiExplanation":"Impact Analysis Summary: AUTH-SVC\\n\\nKey Observations\\n- Two systems.\\n\\nRecommended Next Steps\\n- Inspect PAYMENTS-SVC.",'
        '"evidenceRequests":[],"confidence":0.9}'
    ]))
    result = verifier.verify({
        "question": "What is affected?",
        "answer": "Two systems may be affected.",
        "aiExplanation": "Too short.",
        "toolTrace": [],
    })
    assert result["status"] == "revised"
    assert result["correctedAnswer"] == ""
    assert "Recommended Next Steps" in result["correctedAiExplanation"]
    assert result["originalAnswerChanged"] is False
    assert result["originalExplanationChanged"] is True

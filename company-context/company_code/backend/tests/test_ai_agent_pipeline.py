"""Focused tests for the staged AI agent, reasoning, and verifier pipeline."""

from types import SimpleNamespace

import pytest

from backend.app.core.config import Settings
from backend.app.services.ai_agent import DependencyGraphToolProvider, LangGraphInvestigationAgentRunner
from backend.app.services.ai_agent.constants import INVESTIGATION_AGENT_PROMPT, REASONING_MODEL_PROMPT
from backend.app.services.ai_agent.run_context import AgentRunContext, reset_current_run_context, set_current_run_context
from backend.app.services.ai_model import AIAgentClient
from backend.app.services.graph import GraphChatAnswerVerifier
from backend.app.services.graph_chat import GraphChatService


class SequenceClient:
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
    def __init__(self, responses):
        self.responses = list(responses)
        self.inputs = []

    def verify(self, input_data):
        self.inputs.append(input_data)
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


def test_ai_agent_client_uses_openai_compatible_chat_completions(monkeypatch):
    monkeypatch.setenv("AI_AGENT", "agent-model")
    monkeypatch.setenv("AI_AGENT_API_KEY", "agent-key")
    monkeypatch.setenv("AI_AGENT_BASE_URL", "https://agent.example/v1")
    from backend.app.core.config import get_settings
    get_settings.cache_clear()
    request = {}

    class Completions:
        def create(self, **kwargs):
            request.update(kwargs)
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content='{"type":"answer_draft"}'))]
            )

    client = AIAgentClient(max_retries=0)
    client._client = SimpleNamespace(chat=SimpleNamespace(completions=Completions()))
    result = client.generate_text("choose a tool")
    assert result == '{"type":"answer_draft"}'
    assert request["model"] == "agent-model"
    assert request["messages"][-1] == {"role": "user", "content": "choose a tool"}
    assert request["response_format"] == {"type": "json_object"}
    get_settings.cache_clear()


@pytest.mark.parametrize(
    ("status_code", "message"),
    [(401, "rejected the API key"), (429, "rate limit"), (503, "temporarily unavailable")],
)
def test_ai_agent_client_normalizes_provider_failures(monkeypatch, status_code, message):
    monkeypatch.setenv("AI_AGENT", "agent-model")
    monkeypatch.setenv("AI_AGENT_API_KEY", "agent-key")
    monkeypatch.setenv("AI_AGENT_BASE_URL", "https://agent.example/v1")
    from backend.app.core.config import get_settings
    get_settings.cache_clear()

    class ProviderError(Exception):
        def __init__(self):
            self.status_code = status_code

    class Completions:
        def create(self, **_kwargs):
            raise ProviderError()

    client = AIAgentClient(max_retries=0)
    client._client = SimpleNamespace(chat=SimpleNamespace(completions=Completions()))
    with pytest.raises(RuntimeError, match=message):
        client.generate_text("choose a tool")
    get_settings.cache_clear()


def test_staged_pipeline_separates_tool_selection_reasoning_and_verification():
    ai_agent = SequenceClient([
        '{"type":"tool_call","tool":"countSystems","args":{},"reason":"Count systems."}',
        '{"type":"answer_draft","status":"ok","message":"Draft ready.","answer":"Two systems found.","followUpSuggestions":[]}',
    ], model="agent-model")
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
    assert result["verification"]["status"] == "approved"
    assert [item["tool"] for item in verifier.inputs[0]["toolTrace"]] == ["countSystems"]
    assert "Available tools" in ai_agent.prompts[0][1]
    assert "AI agent draft" in reasoning.prompts[0][1]


def test_verifier_can_request_more_evidence_before_approval():
    ai_agent = SequenceClient([
        '{"type":"tool_call","tool":"countSystems","args":{},"reason":"Count systems."}',
        '{"type":"answer_draft","status":"ok","message":"Draft ready.","answer":"Two systems found.","followUpSuggestions":[]}',
        '{"type":"tool_call","tool":"listSystems","args":{},"reason":"List systems."}',
        '{"type":"answer_draft","status":"ok","message":"Draft ready.","answer":"Names found.","followUpSuggestions":[]}',
    ])
    verifier = SequenceVerifier([
        {"status": "needs_more_evidence", "issues": ["Names missing."], "correctedAnswer": "", "evidenceRequests": ["List system IDs."], "confidence": 0.4},
        approved_verification(),
    ])
    runner = LangGraphInvestigationAgentRunner(
        tool_providers=[DependencyGraphToolProvider()],
        ai_agent_client=ai_agent,
        reasoning_client=SequenceClient([reasoning_answer(), reasoning_answer("AUTH-SVC and PAYMENTS-SVC are registered.")]),
        verifier=verifier,
    )
    result = runner.run("How many systems?", [], StubGraphService(), StubResolver())
    assert result["answer"] == "AUTH-SVC and PAYMENTS-SVC are registered."
    assert [item["tool"] for item in result["toolTrace"]] == ["countSystems", "listSystems"]
    assert "List system IDs." in ai_agent.prompts[2][1]


def test_tool_and_review_budgets_are_bounded():
    tool_limited = LangGraphInvestigationAgentRunner(
        tool_providers=[DependencyGraphToolProvider()],
        ai_agent_client=SequenceClient([
            '{"type":"tool_call","tool":"countSystems","args":{},"reason":"First."}',
            '{"type":"tool_call","tool":"listSystems","args":{},"reason":"Second."}',
        ]),
        reasoning_client=SequenceClient([]),
        verifier=SequenceVerifier([]),
        max_steps=2,
    ).run("How many systems?", [], StubGraphService(), StubResolver())
    assert tool_limited["_fallbackRequired"] is True
    assert [item["tool"] for item in tool_limited["toolTrace"]] == ["countSystems", "listSystems"]

    responses = []
    for _ in range(3):
        responses.extend([
            '{"type":"tool_call","tool":"countSystems","args":{},"reason":"Check."}',
            '{"type":"answer_draft","status":"ok","message":"Draft.","answer":"Two.","followUpSuggestions":[]}',
        ])
    more = {"status": "needs_more_evidence", "issues": ["More."], "correctedAnswer": "", "evidenceRequests": ["Check again."], "confidence": 0.2}
    review_limited = LangGraphInvestigationAgentRunner(
        tool_providers=[DependencyGraphToolProvider()],
        ai_agent_client=SequenceClient(responses),
        reasoning_client=SequenceClient([reasoning_answer()] * 3),
        verifier=SequenceVerifier([more] * 3),
    ).run("How many systems?", [], StubGraphService(), StubResolver())
    assert review_limited["_fallbackRequired"] is True
    assert len([item for item in review_limited["orchestrationTrace"] if item["stage"] == "verifier"]) == 3


def test_chat_service_uses_direct_fallback_and_preserves_trace():
    class FallbackRunner:
        def run(self, *_args, **_kwargs):
            return {
                "status": "unsupported", "answer": "AI agent unavailable.", "data": None,
                "toolTrace": [{"step": 1, "tool": "searchUploadedEvidence", "args": {}, "status": "error", "result": {}}],
                "evidence": [], "references": [],
                "orchestrationTrace": [{"stage": "pipeline", "status": "error"}],
                "_fallbackRequired": True,
            }

    class RoutedService(GraphChatService):
        def _classify_route(self, *_args, **_kwargs):
            return {"route": "graph_query", "confidence": 1, "reason": "test"}

    result = RoutedService(graph_service=StubGraphService(), agent_runner=FallbackRunner()).answer_graph_query("How many systems?", [])
    assert result["status"] == "ok"
    assert [item["tool"] for item in result["toolTrace"]] == ["searchUploadedEvidence", "countSystems"]
    assert result["orchestrationTrace"] == [{"stage": "pipeline", "status": "error"}]


def test_verifier_normalizes_structured_evidence_requests():
    verifier = GraphChatAnswerVerifier(model_client=SequenceClient([
        '{"status":"needs_more_evidence","issues":["Missing names."],"correctedAnswer":"","evidenceRequests":["List system IDs."],"confidence":0.3}'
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
    # R5/R6 preserve evidence while the browser owns headings and result lists.
    assert "answer as the overview" in REASONING_MODEL_PROMPT
    assert "aiExplanation is not limited to recommendations" in REASONING_MODEL_PROMPT
    assert "must not duplicate the structured result list" in REASONING_MODEL_PROMPT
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

"""Tests for graph chat service behavior."""

import sys
from types import ModuleType

import pytest

# Repository-root tests import backend.app, while the production image copies
# only app/ to /app. Retain the canonical import path in both test locations.
try:
    import backend.app  # type: ignore[import-not-found]
except ModuleNotFoundError:
    import app as runtime_app

    runtime_backend = ModuleType("backend")
    runtime_backend.__path__ = []
    runtime_backend.app = runtime_app
    sys.modules["backend"] = runtime_backend
    sys.modules["backend.app"] = runtime_app

from backend.app.services.graph_chat import GraphChatService, GraphIntentClassifier, GraphToolRoutingPolicy
from backend.app.services.graph_chat.follow_up import ShortTermContextSelector


@pytest.fixture(autouse=True)
def isolate_session_context_selection(monkeypatch):
    """These routing/tool tests isolate the separately tested context selector."""
    monkeypatch.setattr(
        ShortTermContextSelector, "select",
        lambda self, question, available: {"required": True, "status": "stub"},
    )

@pytest.fixture(autouse=True)
def isolate_shared_search_preparation(monkeypatch):
    """Keep tool-loop units independent of R23 preparation, covered by shared-search tests."""
    monkeypatch.setattr(
        "backend.app.services.ai_agent.langgraph_workflow.nodes.requires_knowledge_search",
        lambda question: False,
    )


from backend.app.services.graph import GraphChatAnswerVerifier
from backend.app.services.graph.graph_chat_support import extract_json
from backend.app.services.ai_model import AITextClient
from backend.app.services.memory import GraphChatMemoryCoordinator
from backend.app.services.ai_agent import (
    DEPENDENCY_GRAPH_TOOL_METADATA,
    DependencyGraphToolProvider,
    GRAPH_TOOL_METADATA,
    AgentRunContext,
    INVESTIGATION_AGENT_PROMPT,
    LONG_TERM_MEMORY_TOOL_METADATA,
    LangGraphInvestigationAgentRunner,
    SHORT_TERM_MEMORY_TOOL_METADATA,
    SessionMemoryToolProvider,
    ShortTermMemoryToolProvider,
    reset_current_run_context,
    set_current_run_context,
)
from backend.app.services.ai_agent.langgraph_workflow.nodes import LangGraphWorkflowNodeMixin


@pytest.fixture(autouse=True)
def prevent_unit_tests_from_calling_the_live_router(monkeypatch):
    """Keep default GraphChatService collaborators offline and deterministic."""
    def offline_generate_text(_client, _prompt, purpose="generation"):
        if purpose == "graph intent classification":
            return (
                '{"route":"graph_query","confidence":1.0,'
                '"reason":"Offline unit-test route.","possibleGraphIntent":"unknown"}'
            )
        raise AssertionError(f"Unexpected live AITextClient request in unit test: {purpose}")

    monkeypatch.setattr(AITextClient, "generate_text", offline_generate_text)


def test_extract_json_accepts_model_prose_before_a_final_answer():
    """A valid final answer remains usable when the gateway adds prose."""
    parsed = extract_json(
        'I have completed the investigation. {"type":"final_answer","status":"ok",'
        '"message":"Impact found.","answer":"xxx affects nine systems."}'
    )

    assert parsed["type"] == "final_answer"
    assert parsed["answer"] == "xxx affects nine systems."


def test_extract_json_accepts_a_fenced_tool_call_after_model_prose():
    """Markdown wrapping must not turn a safe, schema-checked tool call into a retry."""
    parsed = extract_json(
        "I will resolve the named system first.\n"
        "```json\n"
        '{"type":"tool_call","tool":"resolveSystemReference","args":{"rawSystemId":"xxx"}}\n'
        "```"
    )

    assert parsed["type"] == "tool_call"
    assert parsed["args"] == {"rawSystemId": "xxx"}


# Provides a test double used to isolate behavior in this test module.
class StubGraphService:
    # Returns deterministic systems for inventory-routing tests.
    """Test double for stub graph service scenarios."""
    def list_systems(self):
        """Return systems."""
        return ["AUTH-SVC", "PAYMENTS-SVC", "ORDERS-SVC"]

    # Returns one system with properties for closest-tool loop tests.
    def get_system_by_id(self, system_id):
        """Return system by id."""
        return {"systemId": system_id, "properties": {"systemType": "Internal"}}

    # Returns likely system IDs for deterministic resolver tests.
    def list_system_candidates(self, raw_system_id, _limit=40):
        """Return system candidates."""
        if str(raw_system_id).lower() == "payment gateway":
            return ["payment-gateway"]
        return self.list_systems()

    # Returns deterministic system types for direct tool tests.
    def list_system_types(self):
        """Return system types."""
        return ["External", "Internal"]

    # Returns full graph metadata for closest-tool loop tests.
    def get_full_graph(self):
        """Return full graph."""
        return {
            "nodes": [
                {"id": "AUTH-SVC", "properties": {"systemType": "Internal"}},
                {"id": "PAYMENTS-SVC", "properties": {"systemType": "External"}},
            ],
            "edges": [],
        }

    # Returns a deterministic affected-system list for service tests.
    def list_affected_systems(self, system_id):
        """Return affected systems."""
        return {
            "AUTH-SVC": ["PAYMENTS-SVC"],
            "payment-app": ["order-app", "order-web", "payment-web", "reporting-app"],
            "payment-gateway": ["order-app", "order-web", "payment-app", "payment-web"],
        }.get(system_id, [])

    def list_root_causes(self, system_id):
        """Return root causes."""
        return {
            "payment-app": [{"systemId": "payment-gateway", "depth": 1}],
            "AUTH-SVC": [{"systemId": "PAYMENTS-SVC", "depth": 1}],
        }.get(system_id, [])

    # Groups a previous result set by stored system type for follow-up tests.
    def group_systems_by_type(self, system_ids):
        """Perform group systems by type."""
        groups = {"External": [], "Internal": []}
        for system_id in system_ids:
            system_type = "External" if system_id == "PAYMENTS-SVC" else "Internal"
            groups[system_type].append(system_id)
        return {
            "groups": [
                {"systemType": system_type, "systems": systems, "count": len(systems)}
                for system_type, systems in groups.items()
                if systems
            ],
            "count": len(system_ids),
            "missingSystemIds": [],
        }

    # Groups a previous result set by stored tier for follow-up tests.
    def group_systems_by_tier(self, system_ids):
        """Perform group systems by tier."""
        return {
            "groups": [
                {"tier": "app", "systems": list(system_ids), "count": len(system_ids)},
            ],
            "count": len(system_ids),
            "missingSystemIds": [],
        }

    # Groups a previous result set by stored component kind for follow-up tests.
    def group_systems_by_component_kind(self, system_ids):
        """Perform group systems by component kind."""
        return {
            "groups": [
                {"componentKind": "service", "systems": list(system_ids), "count": len(system_ids)},
            ],
            "count": len(system_ids),
            "missingSystemIds": [],
        }

    # Groups a previous result set by stored owner domain for follow-up tests.
    def group_systems_by_owner_domain(self, system_ids):
        """Perform group systems by owner domain."""
        return {
            "groups": [
                {"ownerDomain": "payment", "systems": list(system_ids), "count": len(system_ids)},
            ],
            "count": len(system_ids),
            "missingSystemIds": [],
        }


# Provides a test double used to isolate behavior in this test module.
class StubAgentRunner:
    """Test double for stub agent runner scenarios."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.question = None
        self.history = None
        self.kwargs = None

    # Returns a deterministic graph-agent response for chat-service tests.
    def run(self, question, history, graph_service, _resolver, **kwargs):
        """Perform run."""
        self.question = question
        self.history = history
        self.kwargs = kwargs
        data = graph_service.list_affected_systems("AUTH-SVC")
        return {
            "status": "ok",
            "intent": "graphToolAgent",
            "message": "Answered via read-only graph agent.",
            "answer": "AUTH-SVC affects PAYMENTS-SVC.",
            "data": data,
            "toolTrace": [
                {
                    "step": 1,
                    "tool": "listAffectedSystems",
                    "args": {"systemId": "AUTH-SVC"},
                    "reason": "Selected by LangGraph tool loop.",
                    "result": {"kind": "array", "count": 1, "sample": data},
                }
            ],
            "followUpSuggestions": ["Show system AUTH-SVC."],
        }


class ResolutionUpdateAgentRunner:
    """Test support class for resolution update agent runner cases."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.question = None
        self.history = None
        self.kwargs = None

    def run(self, question, history, _graph_service, _resolver, **kwargs):
        """Perform run."""
        self.question = question
        self.history = history
        self.kwargs = kwargs
        return {
            "status": "ok",
            "intent": "graphToolAgent",
            "message": "Captured incident resolution through the graph workflow.",
            "answer": "payment-app resolution noted: restarted the app and database after runtime errors.",
            "data": {"systemId": "payment-app", "resolution": "restart app and database"},
            "toolTrace": [
                {
                    "step": 1,
                    "tool": "getSystemById",
                    "args": {"systemId": "payment-app"},
                    "reason": "Ground the current session system before storing resolution context.",
                    "result": {"systemId": "payment-app"},
                }
            ],
            "longTermMemoryProposals": [
                {
                    "memoryType": "resolution_note",
                    "title": "payment-app runtime error recovery",
                    "summary": "payment-app was recovered by restarting the app and database after runtime errors.",
                    "details": {
                        "resolution": "Restart app and database.",
                        "observedSignals": "Runtime errors.",
                    },
                    "systemIds": ["payment-app"],
                    "confidence": 0.9,
                    "evidenceReferences": [{"type": "tool_call", "tool": "getSystemById"}],
                }
            ],
            "followUpSuggestions": [],
        }


# Provides an in-memory test double for durable session behavior.
class StubSessionService:
    """Test double for stub session service scenarios."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.events = []
        self.calls = []
        self.state = {"currentGoal": None, "visitedSystemIds": []}

    def get_or_create_session(self, user_id, session_id=None):
        """Return or create session."""
        self.calls.append("get_or_create_session")
        self.user_id = user_id
        self.requested_session_id = session_id
        return {"id": session_id or "11111111-1111-1111-1111-111111111111", "user_id": user_id}

    def delete_expired_sessions(self):
        """Perform delete expired sessions."""
        self.calls.append("delete_expired_sessions")
        self.deleted_expired_sessions = True
        return 0

    def update_title_if_empty(self, session_id, title):
        """Update title if empty."""
        self.calls.append("update_title_if_empty")
        self.title_update = (session_id, title)

    def load_recent_history(self, _session_id, limit=12):
        """Load recent history."""
        self.calls.append("load_recent_history")
        return [{"role": "user", "message": "previous question"}]

    def get_state(self, _session_id):
        """Return state."""
        self.calls.append("get_state")
        return self.state

    def append_event(self, session_id, event_type, role=None, content=None, payload=None):
        """Perform append event."""
        self.calls.append(f"append_event:{event_type}")
        self.events.append(
            {
                "session_id": session_id,
                "event_type": event_type,
                "role": role,
                "content": content,
                "payload": payload or {},
            }
        )
        return self.events[-1]

    def update_state(self, _session_id, updates):
        """Update state."""
        self.calls.append("update_state")
        self.state = updates
        return updates


# Provides deterministic long-term memory recall without calling an embedding provider.
class StubLongTermMemoryService:
    """Test double for stub long term memory service scenarios."""
    def __init__(self, memories=None):
        """Internal helper for initialize the instance."""
        self.memories = [
            {
                "type": "long_term_memory",
                "memoryId": "memory-1",
                "memoryType": "failure_pattern",
                "title": "Payment gateway Redis pool exhaustion",
                "summary": "Previous payment gateway outage was fixed by rolling back concurrency and flushing stale Redis clients.",
                "systemIds": ["AUTH-SVC"],
                "confidence": 0.92,
                "evidenceReferences": [],
                "similarity": 0.88,
                "createdAt": "2026-06-29T00:00:00+00:00",
                "updatedAt": "2026-06-29T00:00:00+00:00",
            }
        ] if memories is None else memories
        self.requests = []

    def recall_memories(self, user_id, query, memory_type="", system_ids=None, limit=5):
        """Perform recall memories."""
        self.requests.append((user_id, query, memory_type, system_ids or [], limit))
        return self.memories


class StubIngestionPipelineService:
    """Test double for stub ingestion pipeline service scenarios."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.requests = []

    def enqueue_many(self, user_id, proposals, source_session_id=None, source_event_ids=None, scope_id="default-team"):
        """Perform enqueue many."""
        self.requests.append((user_id, proposals, source_session_id, source_event_ids or [], scope_id))
        return [
            {
                "type": "long_term_memory_ingestion_job",
                "jobId": f"job-{index}",
                "memoryType": proposal["memoryType"],
                "title": proposal["title"],
                "scopeId": scope_id,
            }
            for index, proposal in enumerate(proposals, start=1)
        ]


# Provides a deterministic one-tool lookup response for verifier policy tests.
class SimpleLookupAgentRunner:
    """Test support class for simple lookup agent runner cases."""
    def run(self, _question, _history, _graph_service, _resolver, **_kwargs):
        """Perform run."""
        return {
            "status": "ok",
            "intent": "graphToolAgent",
            "message": "Answered via read-only graph agent.",
            "answer": "AUTH-SVC is an Internal system.",
            "data": {"systemId": "AUTH-SVC", "properties": {"systemType": "Internal"}},
            "toolTrace": [
                {
                    "step": 1,
                    "tool": "getSystemById",
                    "args": {"systemId": "AUTH-SVC"},
                    "reason": "Selected by LangGraph tool loop.",
                    "result": {"systemId": "AUTH-SVC", "properties": {"systemType": "Internal"}},
                }
            ],
            "followUpSuggestions": [],
        }


# Provides a one-tool answer with causal wording that should still be verified.
class RiskyWordingAgentRunner:
    """Test support class for risky wording agent runner cases."""
    def run(self, _question, _history, _graph_service, _resolver, **_kwargs):
        """Perform run."""
        return {
            "status": "ok",
            "intent": "graphToolAgent",
            "message": "Answered via read-only graph agent.",
            "answer": "AUTH-SVC likely has impact because PAYMENTS-SVC is downstream.",
            "data": {"systemId": "AUTH-SVC", "properties": {"systemType": "Internal"}},
            "toolTrace": [
                {
                    "step": 1,
                    "tool": "getSystemById",
                    "args": {"systemId": "AUTH-SVC"},
                    "reason": "Selected by LangGraph tool loop.",
                    "result": {"systemId": "AUTH-SVC", "properties": {"systemType": "Internal"}},
                }
            ],
            "followUpSuggestions": [],
        }


class RecallOnlyAgentRunner:
    """Test support class for recall only agent runner cases."""
    def run(self, _question, _history, _graph_service, _resolver, **_kwargs):
        """Perform run."""
        return {
            "status": "ok",
            "intent": "graphToolAgent",
            "message": "Answered via recalled memory.",
            "answer": "Prior memory says auth-app had a validation import issue.",
            "data": [
                {
                    "type": "long_term_memory",
                    "title": "Validation Inconsistency in Dependency Imports",
                    "similarity": 0.67,
                }
            ],
            "toolTrace": [
                {
                    "step": 1,
                    "tool": "resolveSystemReference",
                    "args": {"rawSystemId": "auth-app"},
                    "result": {"status": "resolved", "resolvedSystemId": "auth-app"},
                },
                {
                    "step": 2,
                    "tool": "recallLongTermMemory",
                    "args": {"systemIds": ["auth-app"]},
                    "result": {"kind": "array", "count": 1},
                },
            ],
            "memoryReferences": [],
            "followUpSuggestions": [],
        }


# Provides an agent runner that fails so fallback direct tools can be tested.
class FailingAgentRunner:
    """Test support class for failing agent runner cases."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.question = None

    def run(self, question, _history, _graph_service, _resolver, **_kwargs):
        """Perform run."""
        self.question = question
        raise RuntimeError("agent unavailable")


# Provides deterministic product-fallback text for generic chat tests.
class StubModelClient:
    """Test double for stub model client scenarios."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.prompts = []

    def generate_text(self, prompt, purpose="generation"):
        """Perform generate text."""
        self.prompts.append((purpose, prompt))
        return "Hello. Ask me about systems, dependencies, impact, or root causes."


# Provides deterministic classifier output before product fallback text.
class ClassifierThenFallbackModelClient:
    """Test support class for classifier then fallback model client cases."""
    def __init__(self, classifier_response):
        """Internal helper for initialize the instance."""
        self.classifier_response = classifier_response
        self.prompts = []

    def generate_text(self, prompt, purpose="generation"):
        """Perform generate text."""
        self.prompts.append((purpose, prompt))
        if purpose == "graph intent classification":
            return self.classifier_response
        return "This is a general product answer."


class PurposeModelClient:
    """Test support class for purpose model client cases."""
    def __init__(self, responses_by_purpose):
        """Internal helper for initialize the instance."""
        self.responses_by_purpose = dict(responses_by_purpose)
        self.prompts = []

    def generate_text(self, prompt, purpose="generation"):
        """Perform generate text."""
        self.prompts.append((purpose, prompt))
        response = self.responses_by_purpose.get(purpose)
        if response is None:
            raise AssertionError(f"No response configured for purpose {purpose}.")
        return response


def test_graph_answer_verifier_receives_historical_memory_evidence():
    """Allow memory-supported incident facts while keeping graph truth separate."""
    model_client = PurposeModelClient(
        {
            "graph answer verification": (
                '{"status":"approved","issues":[],"correctedAnswer":"","confidence":0.9}'
            )
        }
    )
    verifier = GraphChatAnswerVerifier(model_client=model_client)

    verification = verifier.verify(
        {
            "question": "What happened in the previous checkout outage?",
            "answer": "In the 2026-06-29 incident, payment-api 504s caused checkout-api timeouts. The team increased the payment connection pool.",
            "toolTrace": [{"tool": "getSystemById", "status": "ok", "result": {"systemId": "checkout-api"}}],
            "graphData": {"systemId": "checkout-api"},
            "memoryReferences": [
                {
                    "memoryId": "memory-1",
                    "title": "Checkout timeout incident",
                    "summary": "A prior checkout outage followed payment-api 504s.",
                    "sourceTimestamp": "2026-06-29T10:00:00+00:00",
                    "evidenceReferences": [{"source": "incident-2026-06-29"}],
                    "details": {
                        "likelyCause": "payment-api returned 504 responses",
                        "resolution": "increased the payment connection pool",
                    },
                }
            ],
        }
    )

    assert verification["status"] == "approved"
    prompt = model_client.prompts[0][1]
    assert "historically scoped claim may use a recalled memory" in prompt
    assert "payment-api returned 504 responses" in prompt
    assert "increased the payment connection pool" in prompt


# Provides deterministic graph-agent model decisions for LangGraph loop tests.
class SequenceModelClient:
    """Test support class for sequence model client cases."""
    def __init__(self, responses):
        """Internal helper for initialize the instance."""
        self.responses = list(responses)
        self.prompts = []
        self.model = "test-model"

    def generate_text(self, prompt, purpose="generation"):
        """Perform generate text."""
        self.prompts.append((purpose, prompt))
        if not self.responses:
            raise AssertionError("No model response configured.")
        return self.responses.pop(0)


# Provides a test double used to isolate behavior in this test module.
class StubVerifier:
    """Test double for stub verifier scenarios."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.input = None

    # Returns a deterministic verifier response for chat-service tests.
    def verify(self, input_data):
        """Perform verify."""
        self.input = input_data
        return {
            "status": "approved",
            "model": "verifier-model",
            "issues": [],
            "correctedAnswer": "",
            "confidence": 1,
            "originalAnswerChanged": False,
        }

    # Applies verifier metadata to a fake chat result.
    def apply_to_result(self, agent_result, verification):
        """Perform apply to result."""
        return {**agent_result, "verification": verification}


# Provides a test double used to isolate behavior in this test module.
class StubExplanationService:
    # Returns a deterministic explanation for route tests.
    """Test double for stub explanation service scenarios."""
    def explain_tool_result(self, context):
        """Perform explain tool result."""
        assert context["queryMode"] == "impact-analysis"
        if context["graphData"] == ["PAYMENTS-SVC"]:
            assert context["toolTrace"][0]["tool"] == "listAffectedSystems"
            return "PAYMENTS-SVC is downstream of AUTH-SVC."
        return "The explanation follows the current tool result."


# Verifies that graph chat service runs tool loop and verifier.
def test_routing_policy_recognizes_operational_evidence_questions():
    policy = GraphToolRoutingPolicy()

    assert policy.has_evidence_intent("Tell me more about mitigation actions")
    assert policy.has_evidence_intent("What does the maintenance report recommend?")
    assert not policy.has_evidence_intent("Hello there")


def test_graph_chat_service_runs_tool_loop_and_verifier():
    """Verify graph chat service runs tool loop and verifier."""
    agent_runner = StubAgentRunner()
    verifier = StubVerifier()
    service = GraphChatService(
        graph_service=StubGraphService(),
        verifier=verifier,
        explanation_service=StubExplanationService(),
        agent_runner=agent_runner,
    )

    result = service.answer_graph_query("What systems are affected by AUTH-SVC?", [])

    assert result["status"] == "ok"
    assert result["answer"] == "AUTH-SVC affects PAYMENTS-SVC."
    assert result["data"] == ["PAYMENTS-SVC"]
    assert result["toolTrace"][0]["tool"] == "listAffectedSystems"
    assert result["aiExplanation"] == "PAYMENTS-SVC is downstream of AUTH-SVC."
    assert result["verification"]["status"] == "approved"
    assert verifier.input["graphData"] == ["PAYMENTS-SVC"]
    assert agent_runner.question == "What systems are affected by AUTH-SVC?"
    assert agent_runner.history == []


def test_graph_chat_service_preserves_intentionally_empty_explanation():
    """A concise tool answer should not acquire a second, templated explanation."""
    class ConciseAgentRunner(StubAgentRunner):
        def run(self, question, history, graph_service, resolver, **kwargs):
            return {
                **super().run(question, history, graph_service, resolver, **kwargs),
                "aiExplanation": "",
            }

    class TrackingExplanationService(StubExplanationService):
        def __init__(self):
            self.calls = 0

        def explain_tool_result(self, context):
            self.calls += 1
            return super().explain_tool_result(context)

    explanation_service = TrackingExplanationService()
    service = GraphChatService(
        graph_service=StubGraphService(),
        verifier=StubVerifier(),
        explanation_service=explanation_service,
        agent_runner=ConciseAgentRunner(),
    )

    result = service.answer_graph_query("What systems are directly affected by AUTH-SVC?", [])

    assert result["answer"] == "AUTH-SVC affects PAYMENTS-SVC."
    assert result["aiExplanation"] == ""
    assert explanation_service.calls == 0


# Verifies that durable memory loads session history/state and persists turn events.
def test_graph_chat_service_uses_durable_session_memory():
    """Verify graph chat service uses durable session memory."""
    agent_runner = StubAgentRunner()
    session_service = StubSessionService()
    service = GraphChatService(
        graph_service=StubGraphService(),
        verifier=StubVerifier(),
        explanation_service=StubExplanationService(),
        agent_runner=agent_runner,
        session_service=session_service,
        long_term_memory_service=StubLongTermMemoryService([]),
    )

    result = service.answer_graph_query(
        "What systems are affected by AUTH-SVC?",
        [],
        user_id="local-user-1",
        session_id="11111111-1111-1111-1111-111111111111",
    )

    assert result["sessionId"] == "11111111-1111-1111-1111-111111111111"
    assert result["userId"] == "local-user-1"
    assert result["memoryReferences"] == []
    assert agent_runner.history == [
        {
            "role": "user",
            "message": "previous question",
            "answer": "",
            "intent": None,
            "params": {"systemId": None, "protocol": None, "systemType": None},
        }
    ]
    assert [event["event_type"] for event in session_service.events] == [
        "user_message",
        "tool_call",
        "state_update",
        "assistant_message",
    ]
    assert session_service.events[-1]["payload"]["response"]["answer"] == "AUTH-SVC affects PAYMENTS-SVC."
    assert session_service.state["currentGoal"] is None

def test_graph_chat_service_does_not_apply_default_grouping_without_explicit_tool_call():
    """Verify graph chat service does not apply default grouping without explicit tool call."""
    model_client = SequenceModelClient(
        [
            (
                '{"type":"tool_call","tool":"listAffectedSystems",'
                '"args":{"systemId":"payment-gateway"},"reason":"Find affected systems."}'
            ),
            (
                '{"type":"final_answer","status":"ok","message":"Answered via read-only graph agent.",'
                '"answer":"payment-gateway affects order-app, order-web, payment-app, and payment-web.",'
                '"followUpSuggestions":[],"intent":"graphToolAgent"}'
            ),
        ]
    )
    agent_runner = LangGraphInvestigationAgentRunner(model_client=model_client)
    session_service = StubSessionService()
    service = GraphChatService(
        graph_service=StubGraphService(),
        verifier=StubVerifier(),
        explanation_service=StubExplanationService(),
        agent_runner=agent_runner,
        session_service=session_service,
        long_term_memory_service=StubLongTermMemoryService([]),
    )

    result = service.answer_graph_query(
        "what will happen if payment gateway is down",
        [],
        user_id="local-user-1",
        session_id="11111111-1111-1111-1111-111111111111",
    )

    assert result["data"] == ["order-app", "order-web", "payment-app", "payment-web"]
    assert [item["tool"] for item in result["toolTrace"]] == ["listAffectedSystems"]
    assert result["memoryReferences"] == []


# Verifies that simple exact lookup answers avoid the extra verifier model call.
def test_graph_chat_service_skips_verifier_for_simple_lookup():
    """Verify graph chat service skips verifier for simple lookup."""
    verifier = StubVerifier()
    service = GraphChatService(
        graph_service=StubGraphService(),
        verifier=verifier,
        explanation_service=StubExplanationService(),
        agent_runner=SimpleLookupAgentRunner(),
    )

    result = service.answer_graph_query("Show system AUTH-SVC.", [])

    assert result["status"] == "ok"
    assert result["toolTrace"][0]["tool"] == "getSystemById"
    assert "verification" not in result
    assert verifier.input is None


def test_graph_chat_service_verifies_recalled_memory_with_graph_evidence():
    """Verify one final verifier sees advisory memory and authoritative graph evidence."""
    verifier = StubVerifier()
    service = GraphChatService(
        graph_service=StubGraphService(),
        verifier=verifier,
        explanation_service=StubExplanationService(),
        agent_runner=StubAgentRunner(),
    )
    agent_result = StubAgentRunner().run("What systems are affected by AUTH-SVC?", [], StubGraphService(), None)
    agent_result["memoryReferences"] = [
        {"memoryId": "memory-1", "title": "AUTH-SVC incident", "summary": "Historical advisory note."}
    ]

    result = service._verify_graph_agent_result("What systems are affected by AUTH-SVC?", agent_result)

    assert result["verification"]["status"] == "approved"
    assert verifier.input["graphData"] == ["PAYMENTS-SVC"]
    assert verifier.input["memoryReferences"][0]["memoryId"] == "memory-1"


# Verifies that risky causal wording still gets verifier coverage.
def test_graph_chat_service_verifies_risky_wording():
    """Verify graph chat service verifies risky wording."""
    verifier = StubVerifier()
    service = GraphChatService(
        graph_service=StubGraphService(),
        verifier=verifier,
        explanation_service=StubExplanationService(),
        agent_runner=RiskyWordingAgentRunner(),
    )

    result = service.answer_graph_query("What is the impact of AUTH-SVC?", [])

    assert result["verification"]["status"] == "approved"
    assert verifier.input["answer"] == "AUTH-SVC likely has impact because PAYMENTS-SVC is downstream."


def test_graph_chat_service_skips_verifier_for_memory_only_evidence():
    """Verify graph chat service skips verifier for memory only evidence."""
    verifier = StubVerifier()
    service = GraphChatService(
        graph_service=StubGraphService(),
        verifier=verifier,
        explanation_service=StubExplanationService(),
        agent_runner=RecallOnlyAgentRunner(),
    )

    result = service.answer_graph_query("auth-app was down", [])

    assert "verification" not in result
    assert verifier.input is None


# Verifies that the model, rather than a keyword bypass, selects generic chat.
def test_graph_chat_service_uses_ai_route_for_greeting():
    """Verify graph chat service uses an AI-selected generic route for greetings."""
    agent_runner = StubAgentRunner()
    model_client = ClassifierThenFallbackModelClient(
        '{"route":"generic_chat","confidence":0.99,"reason":"Greeting.","possibleGraphIntent":"unknown"}'
    )
    session_service = StubSessionService()
    service = GraphChatService(
        graph_service=StubGraphService(),
        model_client=model_client,
        verifier=StubVerifier(),
        explanation_service=StubExplanationService(),
        agent_runner=agent_runner,
        session_service=session_service,
    )

    result = service.answer_graph_query("hi", [], user_id="local-user-1")

    assert result["intent"] == "genericChat"
    assert result["answer"] == "This is a general product answer."
    assert result["data"] is None
    assert result["toolTrace"] == []
    assert result["sessionId"] == "11111111-1111-1111-1111-111111111111"
    assert "sessionState" in result
    assert agent_runner.question is None
    assert [item[0] for item in model_client.prompts] == ["graph intent classification", "product fallback"]
    assert session_service.calls[:5] == [
        "delete_expired_sessions",
        "get_or_create_session",
        "update_title_if_empty",
        "get_state",
        "load_recent_history",
    ]
    assert [event["event_type"] for event in session_service.events] == [
        "user_message", "state_update", "assistant_message",
    ]


# Verifies that blocked write requests do not create sessions or persist transcript/state.
def test_graph_chat_service_skips_memory_for_blocked_write_request():
    """Verify graph chat service skips memory for blocked write request."""
    agent_runner = StubAgentRunner()
    session_service = StubSessionService()
    service = GraphChatService(
        graph_service=StubGraphService(),
        verifier=StubVerifier(),
        explanation_service=StubExplanationService(),
        agent_runner=agent_runner,
        session_service=session_service,
        long_term_memory_service=StubLongTermMemoryService([]),
    )

    result = service.answer_graph_query("delete the graph node AUTH-SVC", [], user_id="local-user-1")

    assert result["intent"] == "blockedWriteOperation"
    assert "sessionId" not in result
    assert "sessionState" not in result
    assert agent_runner.question is None
    assert session_service.calls == []
    assert session_service.events == []


# Verifies that agent failures use the bounded deterministic graph fallback.
def test_graph_chat_service_uses_direct_count_fallback_after_agent_failure():
    """Verify model failure can fall back without giving the reasoning model tools."""
    agent_runner = FailingAgentRunner()
    model_client = ClassifierThenFallbackModelClient(
        '{"route":"graph_query","confidence":0.99,"reason":"Inventory question.","possibleGraphIntent":"inventory"}'
    )
    service = GraphChatService(
        graph_service=StubGraphService(),
        model_client=model_client,
        verifier=StubVerifier(),
        explanation_service=StubExplanationService(),
        agent_runner=agent_runner,
    )

    result = service.answer_graph_query("how many systems do i have in total", [])

    assert result["intent"] == "graphToolAgent"
    assert result["status"] == "ok"
    assert result["data"] == {"count": 3, "label": "systems"}
    assert [item["tool"] for item in result["toolTrace"]] == ["countSystems"]
    assert agent_runner.question == "how many systems do i have in total"
    assert [item[0] for item in model_client.prompts] == ["graph intent classification"]


# Verifies the deterministic fallback remains limited to registered read-only tools.
def test_graph_chat_service_uses_direct_system_type_fallback():
    """Verify a safe inventory request can use the direct registered-tool path."""
    agent_runner = FailingAgentRunner()
    model_client = ClassifierThenFallbackModelClient(
        '{"route":"graph_query","confidence":0.99,"reason":"Inventory question.","possibleGraphIntent":"inventory"}'
    )
    service = GraphChatService(
        graph_service=StubGraphService(),
        model_client=model_client,
        verifier=StubVerifier(),
        explanation_service=StubExplanationService(),
        agent_runner=agent_runner,
    )

    result = service.answer_graph_query("what types of systems do I have", [])

    assert result["intent"] == "graphToolAgent"
    assert result["status"] == "ok"
    assert [item["tool"] for item in result["toolTrace"]] == ["listSystemTypes"]
    assert agent_runner.question == "what types of systems do I have"
    assert [item[0] for item in model_client.prompts] == ["graph intent classification"]


# Verifies that impact wording routes to graph tools even when the system name is natural language.
def test_graph_chat_service_routes_human_named_system_impact_question_to_graph_tools():
    """Verify graph chat service routes human named system impact question to graph tools."""
    agent_runner = StubAgentRunner()
    model_client = ClassifierThenFallbackModelClient(
        '{"route":"graph_query","confidence":0.96,"reason":"Impact investigation.","possibleGraphIntent":"impact_analysis"}'
    )
    service = GraphChatService(
        graph_service=StubGraphService(),
        model_client=model_client,
        verifier=StubVerifier(),
        explanation_service=StubExplanationService(),
        agent_runner=agent_runner,
    )

    result = service.answer_graph_query("what will happen if exam soft is down", [])

    assert result["intent"] == "graphToolAgent"
    assert result["data"] == ["PAYMENTS-SVC"]
    assert agent_runner.question == "what will happen if exam soft is down"
    assert [item[0] for item in model_client.prompts] == ["graph intent classification"]


# Verifies stale prior-turn system IDs are blocked unless grounded in the current turn.
def test_graph_chat_service_blocks_stale_system_id_and_recovers_with_current_resolution():
    """Verify graph chat service blocks stale system id and recovers with current resolution."""
    model_client = SequenceModelClient(
        [
            (
                '{"type":"tool_call","tool":"listAffectedSystems",'
                '"args":{"systemId":"AUTH-SVC"},"reason":"Incorrectly reuse prior selected system."}'
            ),
            (
                '{"type":"tool_call","tool":"resolveSystemReference",'
                '"args":{"rawSystemId":"payment gateway"},"reason":"Resolve the system from the current question."}'
            ),
            (
                '{"type":"tool_call","tool":"listAffectedSystems",'
                '"args":{"systemId":"payment-gateway"},"reason":"Find affected systems for the current resolved system."}'
            ),
            (
                '{"type":"final_answer","status":"ok","message":"Answered via read-only graph agent.",'
                '"answer":"payment-gateway affects order-app, order-web, payment-app, and payment-web.",'
                '"followUpSuggestions":[],"intent":"graphToolAgent"}'
            ),
        ]
    )
    agent_runner = LangGraphInvestigationAgentRunner(model_client=model_client)
    session_service = StubSessionService()
    session_service.state = {
        "currentGoal": "What happens if AUTH-SVC is down?",
        "lastResultSet": {
            "sourceTool": "listAffectedSystems",
            "resultType": "systems",
            "systemIds": ["PAYMENTS-SVC"],
            "count": 1,
            "createdFromQuestion": "What happens if AUTH-SVC is down?",
        },
    }
    service = GraphChatService(
        graph_service=StubGraphService(),
        verifier=StubVerifier(),
        explanation_service=StubExplanationService(),
        agent_runner=agent_runner,
        session_service=session_service,
        long_term_memory_service=StubLongTermMemoryService([]),
    )

    result = service.answer_graph_query(
        "what will happen if payment gateway is down",
        [],
        user_id="local-user-1",
        session_id="11111111-1111-1111-1111-111111111111",
    )

    assert result["status"] == "ok"
    assert result["data"] == ["order-app", "order-web", "payment-app", "payment-web"]
    assert [item["tool"] for item in result["toolTrace"]] == [
        "listAffectedSystems",
        "resolveSystemReference",
        "listAffectedSystems",
    ]
    assert result["toolTrace"][0]["status"] == "error"
    assert result["toolTrace"][0]["errorType"] == "stale_or_ungrounded_system_id"
    assert result["toolTrace"][-1]["args"] == {"systemId": "payment-gateway"}
    assert "payment-gateway" in result["answer"]


# Verifies that ambiguous phrasing can be routed into graph tools by the LLM classifier.
def test_graph_chat_service_uses_llm_classifier_for_ambiguous_graph_prompt():
    """Verify graph chat service uses llm classifier for ambiguous graph prompt."""
    agent_runner = StubAgentRunner()
    model_client = ClassifierThenFallbackModelClient(
        '{"route":"graph_query","confidence":0.92,"reason":"Asks what is hit when a service dies.","possibleGraphIntent":"impact_analysis"}'
    )
    service = GraphChatService(
        graph_service=StubGraphService(),
        model_client=model_client,
        verifier=StubVerifier(),
        explanation_service=StubExplanationService(),
        agent_runner=agent_runner,
    )

    result = service.answer_graph_query("if auth dies, who gets hit?", [])

    assert result["intent"] == "graphToolAgent"
    assert result["data"] == ["PAYMENTS-SVC"]
    assert agent_runner.question == "if auth dies, who gets hit?"
    assert model_client.prompts[0][0] == "graph intent classification"


def test_graph_chat_service_passes_incident_frame_to_graph_agent():
    """Keep a capability separate from the affected system during graph routing."""
    agent_runner = StubAgentRunner()
    model_client = ClassifierThenFallbackModelClient(
        '{"route":"graph_query","confidence":0.96,"reason":"Reports an outage.",'
        '"possibleGraphIntent":"impact_analysis","incidentFrame":{'
        '"affectedSystemReference":"customer app","affectedCapability":"login",'
        '"symptoms":["down"],"requestedInvestigation":"impact","confidence":0.94}}'
    )
    service = GraphChatService(
        graph_service=StubGraphService(),
        model_client=model_client,
        verifier=StubVerifier(),
        explanation_service=StubExplanationService(),
        agent_runner=agent_runner,
    )

    result = service.answer_graph_query("customer app login is down", [])

    assert result["routeDecision"]["incidentFrame"] == {
        "affectedSystemReference": "customer app",
        "affectedCapability": "login",
        "symptoms": ["down"],
        "requestedInvestigation": "impact",
        "confidence": 0.94,
    }
    assert agent_runner.kwargs["incident_frame"] == result["routeDecision"]["incidentFrame"]


def test_graph_intent_classifier_normalizes_incident_frame_output():
    """Bound optional incident-frame fields returned by the routing model."""
    model_client = ClassifierThenFallbackModelClient(
        '{"route":"graph_query","confidence":2,"reason":"Incident report.",'
        '"possibleGraphIntent":"impact_analysis","incidentFrame":{'
        '"affectedSystemReference":"  customer   app ","affectedCapability":" login ",'
        '"symptoms":[" down ",{"invalid":true}],"requestedInvestigation":"invalid",'
        '"confidence":-1}}'
    )

    result = GraphIntentClassifier(model_client).classify("customer app login is down", [])

    assert result["confidence"] == 1
    assert result["incidentFrame"] == {
        "affectedSystemReference": "customer app",
        "affectedCapability": "login",
        "symptoms": ["down"],
        "requestedInvestigation": "status",
        "confidence": 0,
    }
    assert "Do not invent a system, capability, symptom, cause, or remediation" in model_client.prompts[0][1]


# Verifies that the LLM classifier can keep unrelated prompts out of graph tools.
def test_graph_chat_service_uses_llm_classifier_for_ambiguous_generic_prompt():
    """Verify graph chat service uses llm classifier for ambiguous generic prompt."""
    agent_runner = StubAgentRunner()
    model_client = ClassifierThenFallbackModelClient(
        '{"route":"generic_chat","confidence":0.88,"reason":"Not asking about graph data.","possibleGraphIntent":"unknown"}'
    )
    session_service = StubSessionService()
    service = GraphChatService(
        graph_service=StubGraphService(),
        model_client=model_client,
        verifier=StubVerifier(),
        explanation_service=StubExplanationService(),
        agent_runner=agent_runner,
        session_service=session_service,
    )

    result = service.answer_graph_query("tell me about the app", [], user_id="local-user-1")

    assert result["intent"] == "genericChat"
    assert result["data"] is None
    assert result["toolTrace"] == []
    assert result["routeDecision"]["route"] == "generic_chat"
    assert result["sessionId"] == "11111111-1111-1111-1111-111111111111"
    assert "sessionState" in result
    assert agent_runner.question is None
    assert [item[0] for item in model_client.prompts] == [
        "graph intent classification",
        "product fallback",
    ]
    assert session_service.calls[:5] == [
        "delete_expired_sessions",
        "get_or_create_session",
        "update_title_if_empty",
        "get_state",
        "load_recent_history",
    ]
    assert [event["event_type"] for event in session_service.events] == [
        "user_message", "state_update", "assistant_message",
    ]


def test_graph_chat_service_classifier_receives_session_state():
    """Verify graph chat service classifier receives session state."""
    agent_runner = StubAgentRunner()
    model_client = ClassifierThenFallbackModelClient(
        '{"route":"generic_chat","confidence":0.88,"reason":"Not asking about graph data.","possibleGraphIntent":"unknown"}'
    )
    session_service = StubSessionService()
    session_service.state = {
        "selectedSystems": ["payment-app"],
        "lastResultSet": {"systemIds": ["payment-app"]},
    }
    service = GraphChatService(
        graph_service=StubGraphService(),
        model_client=model_client,
        verifier=StubVerifier(),
        explanation_service=StubExplanationService(),
        agent_runner=agent_runner,
        session_service=session_service,
    )

    service.answer_graph_query("tell me about this", [], user_id="local-user-1")

    classifier_prompt = model_client.prompts[0][1]
    assert "Session state:" in classifier_prompt
    assert "payment-app" in classifier_prompt


def test_graph_chat_service_routes_resolution_followup_to_memory_workflow():
    """Verify graph chat service routes resolution followup to memory workflow."""
    agent_runner = ResolutionUpdateAgentRunner()
    model_client = ClassifierThenFallbackModelClient(
        '{"route":"graph_query","confidence":0.86,"reason":"Resolution update.","possibleGraphIntent":"resolution_update"}'
    )
    session_service = StubSessionService()
    session_service.state = {
        "selectedSystems": ["payment-app"],
        "lastResultSet": {"systemIds": ["payment-app"]},
    }
    pipeline_service = StubIngestionPipelineService()
    memory_coordinator = GraphChatMemoryCoordinator(
        session_service=session_service,
        long_term_memory_service=StubLongTermMemoryService([]),
        ingestion_pipeline_service=pipeline_service,
    )
    service = GraphChatService(
        graph_service=StubGraphService(),
        model_client=model_client,
        verifier=StubVerifier(),
        explanation_service=StubExplanationService(),
        agent_runner=agent_runner,
        memory_coordinator=memory_coordinator,
    )

    result = service.answer_graph_query(
        "i fixed it by restarting the app and the database, it was down because of runtime errors",
        [],
        user_id="local-user-1",
        session_id="11111111-1111-1111-1111-111111111111",
    )

    assert result["intent"] == "graphToolAgent"
    assert result["routeDecision"]["route"] == "graph_query"
    assert result["routeDecision"]["possibleGraphIntent"] == "resolution_update"
    assert agent_runner.question.startswith("i fixed it")
    assert agent_runner.kwargs["session_state"]["selectedSystems"] == ["payment-app"]
    assert pipeline_service.requests[0][0] == "local-user-1"
    assert pipeline_service.requests[0][1][0]["memoryType"] == "resolution_note"
    assert pipeline_service.requests[0][1][0]["systemIds"] == ["payment-app"]
    assert result["memoryReferences"][0]["memoryType"] == "resolution_note"


def test_graph_chat_service_routes_historic_incident_report_to_memory_curation():
    """Verify graph chat service routes historic incident report to memory curation."""
    model_client = PurposeModelClient(
        {
            "graph intent classification": (
                '{"route":"memory_curation","confidence":0.81,"reason":"Manual report submission.",'
                '"possibleGraphIntent":"memory_curation"}'
            ),
            "memory curation extraction": (
                '{"shouldStore":true,"reason":"Historic incident report with reusable resolution.",'
                '"proposal":{"memoryType":"resolution_note",'
                '"title":"payment-app Redis pool exhaustion recovery",'
                '"summary":"payment-app recovered after Redis pool exhaustion by rolling back concurrency and flushing stale clients.",'
                '"confidence":0.86,'
                '"systemIds":["payment-app","redis-cache"],'
                '"details":{"likelyCause":"Redis pool exhaustion","impact":"payment checkout errors",'
                '"resolution":"Rolled back concurrency and flushed stale Redis clients.",'
                '"observedSignals":"Checkout errors and Redis pool exhaustion."}}}'
            ),
        }
    )
    session_service = StubSessionService()
    pipeline_service = StubIngestionPipelineService()
    memory_coordinator = GraphChatMemoryCoordinator(
        session_service=session_service,
        long_term_memory_service=StubLongTermMemoryService([]),
        ingestion_pipeline_service=pipeline_service,
    )
    service = GraphChatService(
        graph_service=StubGraphService(),
        model_client=model_client,
        verifier=StubVerifier(),
        explanation_service=StubExplanationService(),
        agent_runner=StubAgentRunner(),
        memory_coordinator=memory_coordinator,
    )

    result = service.answer_graph_query(
        "store this incident report: payment-app had checkout errors because Redis pools were exhausted. "
        "It recovered after rolling back concurrency and flushing stale Redis clients.",
        [],
        user_id="local-user-1",
        session_id="11111111-1111-1111-1111-111111111111",
    )

    queued_proposal = pipeline_service.requests[0][1][0]
    assert result["intent"] == "memoryCuration"
    assert result["routeDecision"]["route"] == "memory_curation"
    assert queued_proposal["memoryType"] == "resolution_note"
    assert queued_proposal["systemIds"] == ["payment-app", "redis-cache"]
    assert queued_proposal["evidenceReferences"][0]["type"] == "manual_incident_report"
    assert "store this incident report" in queued_proposal["sourceText"]
    assert result["memoryWriteResults"][0]["accepted"] is True
    assert [item[0] for item in model_client.prompts] == [
        "graph intent classification",
        "memory curation extraction",
    ]


def test_graph_chat_service_accepts_classifier_memory_curation_route():
    """Verify graph chat service accepts classifier memory curation route."""
    model_client = PurposeModelClient(
        {
            "graph intent classification": (
                '{"route":"memory_curation","confidence":0.9,"reason":"Historic report.",'
                '"possibleGraphIntent":"memory_curation"}'
            ),
            "memory curation extraction": (
                '{"shouldStore":true,"reason":"Reusable failure pattern.",'
                '"proposal":{"memoryType":"failure_pattern",'
                '"title":"checkout-api timeout after payment-api 504s",'
                '"summary":"checkout-api timeout incidents can follow payment-api 504 spikes; verify payment-api before debugging checkout.",'
                '"confidence":0.88,'
                '"systemIds":["checkout-api","payment-api"],'
                '"details":{"likelyCause":"payment-api 504 spike","impact":"checkout-api timeouts",'
                '"dependencyPath":"payment-api -> checkout-api","observedSignals":"payment-api 504s and checkout-api timeouts"}}}'
            ),
        }
    )
    pipeline_service = StubIngestionPipelineService()
    memory_coordinator = GraphChatMemoryCoordinator(
        session_service=StubSessionService(),
        long_term_memory_service=StubLongTermMemoryService([]),
        ingestion_pipeline_service=pipeline_service,
    )
    service = GraphChatService(
        graph_service=StubGraphService(),
        model_client=model_client,
        verifier=StubVerifier(),
        explanation_service=StubExplanationService(),
        agent_runner=StubAgentRunner(),
        memory_coordinator=memory_coordinator,
    )

    result = service.answer_graph_query(
        "Please capture this historical outage: checkout-api timed out after payment-api returned 504s.",
        [],
        user_id="local-user-1",
    )

    assert result["routeDecision"]["route"] == "memory_curation"
    assert pipeline_service.requests[0][1][0]["memoryType"] == "failure_pattern"
    assert pipeline_service.requests[0][1][0]["systemIds"] == ["checkout-api", "payment-api"]


def test_graph_chat_service_routes_memory_lookup_to_graph_agent_not_curation():
    """Verify graph chat service routes memory lookup to graph agent not curation."""
    agent_runner = StubAgentRunner()
    model_client = ClassifierThenFallbackModelClient(
        '{"route":"graph_query","confidence":0.82,"reason":"Requests stored memory.",'
        '"possibleGraphIntent":"memory_retrieval"}'
    )
    pipeline_service = StubIngestionPipelineService()
    memory_coordinator = GraphChatMemoryCoordinator(
        session_service=StubSessionService(),
        long_term_memory_service=StubLongTermMemoryService([]),
        ingestion_pipeline_service=pipeline_service,
    )
    service = GraphChatService(
        graph_service=StubGraphService(),
        model_client=model_client,
        verifier=StubVerifier(),
        explanation_service=StubExplanationService(),
        agent_runner=agent_runner,
        memory_coordinator=memory_coordinator,
    )

    result = service.answer_graph_query(
        "Look up stored memory about pricing app.",
        [],
        user_id="local-user-1",
        session_id="11111111-1111-1111-1111-111111111111",
    )

    assert result["intent"] == "graphToolAgent"
    assert result["routeDecision"]["route"] == "graph_query"
    assert result["routeDecision"]["possibleGraphIntent"] == "memory_retrieval"
    assert agent_runner.question == "Look up stored memory about pricing app."
    assert all(not request[1] for request in pipeline_service.requests)
    assert [item[0] for item in model_client.prompts] == ["graph intent classification"]


def test_graph_chat_service_routes_do_we_remember_question_to_graph_agent():
    """Verify graph chat service routes do we remember question to graph agent."""
    agent_runner = StubAgentRunner()
    model_client = ClassifierThenFallbackModelClient(
        '{"route":"graph_query","confidence":0.8,"reason":"Requests prior memory.",'
        '"possibleGraphIntent":"memory_retrieval"}'
    )
    service = GraphChatService(
        graph_service=StubGraphService(),
        model_client=model_client,
        verifier=StubVerifier(),
        explanation_service=StubExplanationService(),
        agent_runner=agent_runner,
    )

    result = service.answer_graph_query("Do we remember any prior issue involving pricing app?", [])

    assert result["intent"] == "graphToolAgent"
    assert result["routeDecision"]["route"] == "graph_query"
    assert result["routeDecision"]["possibleGraphIntent"] == "memory_retrieval"
    assert agent_runner.question == "Do we remember any prior issue involving pricing app?"


# Verifies graph-related clarification still persists because it can inform the next turn.
def test_graph_chat_service_persists_graph_related_clarification():
    """Verify graph chat service persists graph related clarification."""
    agent_runner = StubAgentRunner()
    model_client = ClassifierThenFallbackModelClient(
        '{"route":"needs_clarification","confidence":0.82,"reason":"Missing system id.","possibleGraphIntent":"impact_analysis"}'
    )
    session_service = StubSessionService()
    service = GraphChatService(
        graph_service=StubGraphService(),
        model_client=model_client,
        verifier=StubVerifier(),
        explanation_service=StubExplanationService(),
        agent_runner=agent_runner,
        session_service=session_service,
    )

    result = service.answer_graph_query("what about that one?", [], user_id="local-user-1")

    assert result["status"] == "needs_clarification"
    assert result["routeDecision"]["route"] == "needs_clarification"
    assert result["sessionId"] == "11111111-1111-1111-1111-111111111111"
    assert "sessionState" in result
    assert [event["event_type"] for event in session_service.events] == [
        "user_message",
        "state_update",
        "assistant_message",
    ]
    assert agent_runner.question is None


# Verifies unsupported non-graph requests do not create sessions or persist state.
def test_graph_chat_service_skips_memory_for_unsupported_non_graph_prompt():
    """Verify graph chat service skips memory for unsupported non graph prompt."""
    agent_runner = StubAgentRunner()
    model_client = ClassifierThenFallbackModelClient(
        '{"route":"unsupported","confidence":0.91,"reason":"Outside graph scope.","possibleGraphIntent":"unknown"}'
    )
    session_service = StubSessionService()
    service = GraphChatService(
        graph_service=StubGraphService(),
        model_client=model_client,
        verifier=StubVerifier(),
        explanation_service=StubExplanationService(),
        agent_runner=agent_runner,
        session_service=session_service,
    )

    result = service.answer_graph_query("write a poem about lunch", [], user_id="local-user-1")

    assert result["status"] == "unsupported"
    assert result["routeDecision"]["route"] == "unsupported"
    assert "sessionId" not in result
    assert "sessionState" not in result
    assert agent_runner.question is None
    assert session_service.calls == [
        "delete_expired_sessions",
        "get_or_create_session",
        "update_title_if_empty",
        "get_state",
        "load_recent_history",
    ]
    assert session_service.events == []


# Verifies that graph tools are exposed through the provider.
def test_graph_tool_provider_registers_graph_tools():
    """Verify graph tool provider registers graph tools."""
    context = AgentRunContext(
        graph_service=StubGraphService(),
        resolver=None,
        question="What systems are affected by AUTH-SVC?",
    )
    tools = LangGraphInvestigationAgentRunner(model_client=SequenceModelClient([])).tools

    tool_names = {tool.name for tool in tools}

    assert "listAffectedSystems" in tool_names
    assert "getFullGraph" in tool_names
    assert "queryDependencyGraph" in tool_names
    assert "queryOperationalData" in tool_names
    assert "recallUserPreferences" not in tool_names
    assert "saveUserPreference" not in tool_names
    assert "recallLongTermMemory" in tool_names
    assert "proposeLongTermMemory" in tool_names


# Verifies static metadata exists for the current graph tool surface.
def test_graph_tool_metadata_registers_current_tools():
    """Verify graph tool metadata registers current tools."""
    assert GRAPH_TOOL_METADATA["listAffectedSystems"].domain == "graph"
    assert GRAPH_TOOL_METADATA["queryOperationalData"].domain == "evidence"
    assert GRAPH_TOOL_METADATA["queryOperationalData"].mode == "read_only"
    assert GRAPH_TOOL_METADATA["listAffectedSystems"].mode == "read_only"
    assert GRAPH_TOOL_METADATA["listAffectedSystems"].requires_resolved_system is True
    assert GRAPH_TOOL_METADATA["groupSystemsByType"].mode == "read_only"
    assert GRAPH_TOOL_METADATA["groupSystemsByType"].requires_resolved_system is False
    assert "groupSystemsByTier" not in GRAPH_TOOL_METADATA
    assert "groupSystemsByComponentKind" not in GRAPH_TOOL_METADATA
    assert "groupSystemsByOwnerDomain" not in GRAPH_TOOL_METADATA
    assert GRAPH_TOOL_METADATA["queryDependencyGraph"].mode == "read_only"
    assert GRAPH_TOOL_METADATA["queryDependencyGraph"].requires_resolved_system is True
    assert GRAPH_TOOL_METADATA["countSystems"].requires_resolved_system is False
    assert "recallUserPreferences" not in GRAPH_TOOL_METADATA
    assert "saveUserPreference" not in GRAPH_TOOL_METADATA
    assert GRAPH_TOOL_METADATA["recallLongTermMemory"].mode == "read_only"
    assert GRAPH_TOOL_METADATA["proposeLongTermMemory"].mode == "memory_proposal"
    assert DEPENDENCY_GRAPH_TOOL_METADATA["listAffectedSystems"] == GRAPH_TOOL_METADATA["listAffectedSystems"]
    assert SHORT_TERM_MEMORY_TOOL_METADATA["proposeSessionMemoryUpdate"] == GRAPH_TOOL_METADATA["proposeSessionMemoryUpdate"]
    assert LONG_TERM_MEMORY_TOOL_METADATA["proposeLongTermMemory"] == GRAPH_TOOL_METADATA["proposeLongTermMemory"]


def test_memory_tool_provider_aliases_keep_old_import_names():
    """Verify memory tool provider aliases keep old import names."""
    assert SessionMemoryToolProvider is ShortTermMemoryToolProvider


# Verifies the dependency graph provider exposes the previous-result grouping tool.
def test_dependency_graph_tool_provider_registers_grouping_tool():
    """Verify dependency graph tool provider registers grouping tool."""
    tool_names = {tool.name for tool in DependencyGraphToolProvider().build_tools()}

    assert "groupSystemsByType" in tool_names
    assert "groupSystemsByTier" not in tool_names
    assert "groupSystemsByComponentKind" not in tool_names
    assert "groupSystemsByOwnerDomain" not in tool_names


# Verifies the explicit LangGraph loop records a multi-step tool trace.
def test_langgraph_agent_runs_multi_step_tool_loop():
    """Verify langgraph agent runs multi step tool loop."""
    model_client = SequenceModelClient(
        [
            '{"type":"tool_call","tool":"resolveSystemReference","args":{"rawSystemId":"auth"},"reason":"Resolve approximate system."}',
            '{"type":"tool_call","tool":"listAffectedSystems","args":{"systemId":"AUTH-SVC"},"reason":"Find downstream systems."}',
            '{"type":"final_answer","status":"ok","message":"Answered via read-only graph agent.","answer":"AUTH-SVC affects PAYMENTS-SVC.","followUpSuggestions":["Show AUTH-SVC."],"intent":"graphToolAgent"}',
        ]
    )
    runner = LangGraphInvestigationAgentRunner(model_client=model_client)

    result = runner.run("What is affected by auth?", [], StubGraphService(), resolver_stub())

    assert result["status"] == "ok"
    assert result["answer"] == "AUTH-SVC affects PAYMENTS-SVC."
    assert result["data"] == ["PAYMENTS-SVC"]
    assert [item["tool"] for item in result["toolTrace"]] == ["resolveSystemReference", "listAffectedSystems"]
    assert [item["status"] for item in result["toolTrace"]] == ["ok", "ok"]
    assert all(item["errorType"] is None for item in result["toolTrace"])
    assert all(isinstance(item["durationMs"], int) for item in result["toolTrace"])
    assert [item["tool"] for item in result["evidence"]] == ["resolveSystemReference", "listAffectedSystems"]
    assert [item["status"] for item in result["evidence"]] == ["ok", "ok"]
    assert result["references"] == []
    assert len(model_client.prompts) == 3


def test_langgraph_agent_uses_model_selected_long_term_memory_after_system_resolution():
    """Verify the model can select long-term memory after resolving a system."""
    model_client = SequenceModelClient(
        [
            '{"type":"tool_call","tool":"resolveSystemReference","args":{"rawSystemId":"auth"},"reason":"Resolve approximate system."}',
            '{"type":"tool_call","tool":"recallLongTermMemory","args":{"query":"What is affected if auth is down?","systemIds":["AUTH-SVC"],"limit":5},"reason":"Check relevant prior memory."}',
            '{"type":"tool_call","tool":"listAffectedSystems","args":{"systemId":"AUTH-SVC"},"reason":"Find downstream systems."}',
            '{"type":"final_answer","status":"ok","message":"Answered via read-only graph agent.","answer":"AUTH-SVC affects PAYMENTS-SVC. Prior memory says to check Redis pools.","followUpSuggestions":[],"intent":"graphToolAgent"}',
        ]
    )
    long_term_memory_service = StubLongTermMemoryService()
    runner = LangGraphInvestigationAgentRunner(model_client=model_client)

    result = runner.run(
        "What is affected if auth is down?",
        [],
        StubGraphService(),
        resolver_stub(),
        user_id="local-user-1",
        long_term_memory_service=long_term_memory_service,
    )

    assert [item["tool"] for item in result["toolTrace"]] == [
        "resolveSystemReference",
        "recallLongTermMemory",
        "listAffectedSystems",
    ]
    assert result["toolTrace"][1]["args"] == {
        "query": "What is affected if auth is down?",
        "systemIds": ["AUTH-SVC"],
        "limit": 5,
    }
    assert result["evidence"][1]["source"] == "long_term_memory"
    assert result["memoryReferences"] == long_term_memory_service.memories
    assert long_term_memory_service.requests == [
        ("local-user-1", "What is affected if auth is down?", "", ["AUTH-SVC"], 5)
    ]
    assert result["data"] == ["PAYMENTS-SVC"]


def test_langgraph_agent_uses_model_selected_long_term_memory_after_graph_check():
    """Verify the model can select long-term memory after graph context."""
    model_client = SequenceModelClient(
        [
            '{"type":"tool_call","tool":"listAffectedSystems","args":{"systemId":"payment-app"},"reason":"Find downstream systems."}',
            '{"type":"tool_call","tool":"recallLongTermMemory","args":{"query":"payment app is down","systemIds":["payment-app"],"limit":5},"reason":"Check relevant prior memory."}',
            '{"type":"final_answer","status":"ok","message":"Answered via read-only graph agent.","answer":"payment-app affects order-app, order-web, payment-web, and reporting-app. Prior memory notes gateway latency correlation.","followUpSuggestions":[],"intent":"graphToolAgent"}',
        ]
    )
    memories = [
        {
            "type": "long_term_memory",
            "memoryType": "investigation_summary",
            "title": "Payment app latency correlation with payment gateway",
            "summary": "Observed payment app slowdowns coinciding with intermittent payment gateway latency.",
            "systemIds": ["payment-app", "payment-gateway"],
            "confidence": 0.76,
            "matchReason": "system_id_match",
        }
    ]
    long_term_memory_service = StubLongTermMemoryService(memories)
    runner = LangGraphInvestigationAgentRunner(model_client=model_client)

    result = runner.run(
        "payment app is down",
        [],
        StubGraphService(),
        payment_app_resolver_stub(),
        user_id="local-user-1",
        long_term_memory_service=long_term_memory_service,
    )

    assert [item["tool"] for item in result["toolTrace"]] == [
        "listAffectedSystems",
        "recallLongTermMemory",
    ]
    assert result["toolTrace"][1]["args"] == {
        "query": "payment app is down",
        "systemIds": ["payment-app"],
        "limit": 5,
    }
    assert result["data"] == ["order-app", "order-web", "payment-web", "reporting-app"]
    assert result["memoryReferences"] == memories
    assert long_term_memory_service.requests == [
        ("local-user-1", "payment app is down", "", ["payment-app"], 5)
    ]


def test_langgraph_agent_can_select_memory_and_graph_tools_for_incident_answer():
    """Verify the model selects the evidence sequence for an incident answer."""
    model_client = SequenceModelClient(
        [
            (
                '{"type":"tool_call","tool":"resolveSystemReference",'
                '"args":{"rawSystemId":"payment gateway"},"reason":"Resolve the current system."}'
            ),
            (
                '{"type":"tool_call","tool":"recallLongTermMemory",'
                '"args":{"query":"payment gateway is down","systemIds":["payment-gateway"],"limit":5},'
                '"reason":"Check relevant prior memory."}'
            ),
            (
                '{"type":"tool_call","tool":"listAffectedSystems",'
                '"args":{"systemId":"payment-gateway"},"reason":"Check current impact."}'
            ),
            (
                '{"type":"final_answer","status":"ok","message":"Answered with graph and memory.",'
                '"answer":"Current graph data shows payment-gateway affects order-app, order-web, payment-app, and payment-web. Prior memory adds a known timeout failure pattern.",'
                '"followUpSuggestions":[],"intent":"graphToolAgent"}'
            ),
        ]
    )
    long_term_memory_service = StubLongTermMemoryService(
        [
            {
                "type": "long_term_memory",
                "memoryType": "failure_pattern",
                "title": "Payment gateway timeout induced transaction failure",
                "summary": "payment-app transactions may fail when payment-gateway times out.",
                "systemIds": ["payment-gateway", "payment-app"],
                "confidence": 0.9,
            }
        ]
    )
    runner = LangGraphInvestigationAgentRunner(model_client=model_client)

    result = runner.run(
        "payment gateway is down",
        [],
        StubGraphService(),
        payment_gateway_resolver_stub(),
        user_id="local-user-1",
        long_term_memory_service=long_term_memory_service,
    )

    assert [item["tool"] for item in result["toolTrace"]] == [
        "resolveSystemReference",
        "recallLongTermMemory",
        "listAffectedSystems",
    ]
    assert result["toolTrace"][-1]["args"] == {"systemId": "payment-gateway"}
    assert result["data"] == ["order-app", "order-web", "payment-app", "payment-web"]
    assert result["memoryReferences"][0]["title"] == "Payment gateway timeout induced transaction failure"
    assert "Current graph data" in result["answer"]


def test_langgraph_agent_suppresses_duplicate_current_graph_check():
    """Verify langgraph agent suppresses duplicate current graph check."""
    model_client = SequenceModelClient(
        [
            '{"type":"tool_call","tool":"listAffectedSystems","args":{"systemId":"payment-app"},"reason":"Find downstream systems."}',
            '{"type":"tool_call","tool":"listAffectedSystems","args":{"systemId":"payment-app"},"reason":"Repeat downstream systems."}',
            '{"type":"final_answer","status":"ok","message":"Answered via read-only graph agent.","answer":"payment-app affects order-app, order-web, payment-web, and reporting-app.","followUpSuggestions":[],"intent":"graphToolAgent"}',
        ]
    )
    runner = LangGraphInvestigationAgentRunner(model_client=model_client)

    result = runner.run(
        "payment app is down",
        [],
        StubGraphService(),
        payment_app_resolver_stub(),
    )

    assert [item["tool"] for item in result["toolTrace"]] == ["listAffectedSystems"]
    assert result["data"] == ["order-app", "order-web", "payment-web", "reporting-app"]
    assert len(model_client.prompts) == 3


def test_langgraph_agent_can_select_memory_and_root_cause_tools():
    """Verify the model selects the evidence sequence for a root-cause answer."""
    model_client = SequenceModelClient(
        [
            (
                '{"type":"tool_call","tool":"resolveSystemReference",'
                '"args":{"rawSystemId":"payment app"},"reason":"Resolve the current system."}'
            ),
            (
                '{"type":"tool_call","tool":"recallLongTermMemory",'
                '"args":{"query":"why is payment app failing","systemIds":["payment-app"],"limit":5},'
                '"reason":"Check relevant prior memory."}'
            ),
            (
                '{"type":"tool_call","tool":"listRootCauses",'
                '"args":{"systemId":"payment-app"},"reason":"Check current root-cause candidates."}'
            ),
            (
                '{"type":"final_answer","status":"ok","message":"Answered with graph and memory.",'
                '"answer":"Current graph data lists payment-gateway as an upstream root-cause candidate for payment-app. Prior memory is advisory context.",'
                '"followUpSuggestions":[],"intent":"graphToolAgent"}'
            ),
        ]
    )
    runner = LangGraphInvestigationAgentRunner(model_client=model_client)

    result = runner.run(
        "why is payment app failing",
        [],
        StubGraphService(),
        payment_app_resolver_stub(),
        user_id="local-user-1",
        long_term_memory_service=StubLongTermMemoryService([]),
    )

    assert [item["tool"] for item in result["toolTrace"]] == [
        "resolveSystemReference",
        "recallLongTermMemory",
        "listRootCauses",
    ]
    assert result["toolTrace"][-1]["args"] == {"systemId": "payment-app"}
    assert result["data"] == [{"systemId": "payment-gateway", "depth": 1}]


def test_langgraph_agent_allows_memory_lookup_without_forced_dependency_check():
    """Verify langgraph agent allows memory lookup without forced dependency check."""
    model_client = SequenceModelClient(
        [
            (
                '{"type":"tool_call","tool":"recallLongTermMemory",'
                '"args":{"query":"Look up stored memory about pricing app.","systemIds":["pricing-app"]},'
                '"reason":"Search existing long-term memory."}'
            ),
            (
                '{"type":"final_answer","status":"ok","message":"Answered from memory.",'
                '"answer":"Stored memory says pricing app can show stale prices during pricing db replication lag.",'
                '"followUpSuggestions":[],"intent":"graphToolAgent"}'
            ),
        ]
    )
    runner = LangGraphInvestigationAgentRunner(model_client=model_client)

    result = runner.run(
        "Look up stored memory about pricing app.",
        [],
        StubGraphService(),
        resolver_stub(),
        user_id="local-user-1",
        long_term_memory_service=StubLongTermMemoryService(),
    )

    assert [item["tool"] for item in result["toolTrace"]] == ["recallLongTermMemory"]
    assert result["data"][0]["type"] == "long_term_memory"


# Verifies result data preserves the main graph result when later tools fetch details.
def test_langgraph_agent_keeps_primary_graph_result_data():
    """Verify langgraph agent keeps primary graph result data."""
    model_client = SequenceModelClient(
        [
            '{"type":"tool_call","tool":"listAffectedSystems","args":{"systemId":"AUTH-SVC"},"reason":"Find affected systems."}',
            '{"type":"tool_call","tool":"getSystemById","args":{"systemId":"PAYMENTS-SVC"},"reason":"Inspect one affected system."}',
            '{"type":"final_answer","status":"ok","message":"Answered via read-only graph agent.","answer":"AUTH-SVC affects PAYMENTS-SVC.","followUpSuggestions":[],"intent":"graphToolAgent"}',
        ]
    )
    runner = LangGraphInvestigationAgentRunner(model_client=model_client)

    result = runner.run("What is affected by AUTH-SVC?", [], StubGraphService(), resolver_stub())

    assert [item["tool"] for item in result["toolTrace"]] == ["listAffectedSystems", "getSystemById"]
    assert result["data"] == ["PAYMENTS-SVC"]


# Verifies that one runner can serve multiple requests without rebuilding its workflow.
def test_langgraph_agent_reuses_compiled_graph_between_runs():
    """Verify langgraph agent reuses compiled graph between runs."""
    model_client = SequenceModelClient(
        [
            '{"type":"tool_call","tool":"countSystems","args":{},"reason":"Count systems."}',
            '{"type":"final_answer","status":"ok","message":"Answered via read-only graph agent.","answer":"There are 3 systems.","followUpSuggestions":[],"intent":"graphToolAgent"}',
            '{"type":"tool_call","tool":"listAffectedSystems","args":{"systemId":"AUTH-SVC"},"reason":"Find affected systems."}',
            '{"type":"final_answer","status":"ok","message":"Answered via read-only graph agent.","answer":"AUTH-SVC affects PAYMENTS-SVC.","followUpSuggestions":[],"intent":"graphToolAgent"}',
        ]
    )
    runner = LangGraphInvestigationAgentRunner(model_client=model_client)
    compiled_graph = runner.graph
    tool_map = runner.tool_map

    first = runner.run("How many systems?", [], StubGraphService(), resolver_stub())
    second = runner.run("What is affected by AUTH-SVC?", [], StubGraphService(), resolver_stub())

    assert runner.graph is compiled_graph
    assert runner.tool_map is tool_map
    assert first["data"] == {"count": 3, "label": "systems"}
    assert second["data"] == ["PAYMENTS-SVC"]


# Verifies closest-tool derivation can be driven by the model through the explicit loop.
def test_langgraph_agent_supports_closest_tool_flow():
    """Verify langgraph agent supports closest tool flow."""
    model_client = SequenceModelClient(
        [
            '{"type":"tool_call","tool":"getFullGraph","args":{},"reason":"Need graph-wide node metadata."}',
            '{"type":"final_answer","status":"ok","message":"Answered via read-only graph agent.","answer":"The graph includes Internal and External system types.","followUpSuggestions":[],"intent":"graphToolAgent"}',
        ]
    )
    runner = LangGraphInvestigationAgentRunner(model_client=model_client)

    result = runner.run("What types of systems do I have?", [], StubGraphService(), resolver_stub())

    assert result["status"] == "ok"
    assert result["toolTrace"][0]["tool"] == "getFullGraph"
    assert result["data"]["nodes"][0]["properties"]["systemType"] == "Internal"
    assert "Internal and External" in result["answer"]


# Verifies follow-up questions can reuse the previous result set from session state.
def test_langgraph_agent_groups_previous_result_set_from_session_state():
    """Verify langgraph agent groups previous result set from session state."""
    model_client = SequenceModelClient(
        [
            '{"type":"tool_call","tool":"groupSystemsByType","args":{},"reason":"Group the previous systems by type."}',
            '{"type":"final_answer","status":"ok","message":"Answered via read-only graph agent.","answer":"PAYMENTS-SVC is External and AUTH-SVC is Internal.","followUpSuggestions":[],"intent":"graphToolAgent"}',
        ]
    )
    runner = LangGraphInvestigationAgentRunner(model_client=model_client)

    result = runner.run(
        "Split them by internal and external",
        [],
        StubGraphService(),
        resolver_stub(),
        session_state={
            "lastResultSet": {
                "sourceTool": "listAffectedSystems",
                "resultType": "systems",
                "systemIds": ["PAYMENTS-SVC", "AUTH-SVC"],
                "count": 2,
                "createdFromQuestion": "What systems are affected by AUTH-SVC?",
            }
        },
    )

    assert result["toolTrace"][0]["tool"] == "groupSystemsByType"
    assert result["toolTrace"][0]["args"] == {}
    assert result["data"] == {
        "groups": [
            {"systemType": "External", "systems": ["PAYMENTS-SVC"], "count": 1},
            {"systemType": "Internal", "systems": ["AUTH-SVC"], "count": 1},
        ],
        "count": 2,
        "missingSystemIds": [],
    }


def test_langgraph_agent_blocks_stale_grouping_for_new_outage_prompt():
    """Verify langgraph agent blocks stale grouping for new outage prompt."""
    model_client = SequenceModelClient(
        [
            (
                '{"type":"tool_call","tool":"groupSystemsByType",'
                '"args":{"systemIds":["order-app","payment-app"]},'
                '"reason":"Incorrectly group previous result set."}'
            ),
            (
                '{"type":"tool_call","tool":"resolveSystemReference",'
                '"args":{"rawSystemId":"payment gateway"},"reason":"Resolve current outage system."}'
            ),
            (
                '{"type":"tool_call","tool":"listAffectedSystems",'
                '"args":{"systemId":"payment-gateway"},"reason":"Find current downstream impact."}'
            ),
            (
                '{"type":"final_answer","status":"ok","message":"Answered via read-only graph agent.",'
                '"answer":"payment-gateway affects order-app, order-web, payment-app, and payment-web.",'
                '"followUpSuggestions":[],"intent":"graphToolAgent"}'
            ),
        ]
    )
    runner = LangGraphInvestigationAgentRunner(model_client=model_client)

    result = runner.run(
        "payment gateway is down",
        [],
        StubGraphService(),
        payment_gateway_resolver_stub(),
        session_state={
            "lastResultSet": {
                "sourceTool": "listAffectedSystems",
                "resultType": "systems",
                "systemIds": ["order-app", "payment-app"],
                "count": 2,
            }
        },
    )

    assert [item["tool"] for item in result["toolTrace"]] == [
        "groupSystemsByType",
        "resolveSystemReference",
        "listAffectedSystems",
    ]
    assert result["toolTrace"][0]["status"] == "error"
    assert result["toolTrace"][0]["errorType"] == "stale_or_ungrounded_system_id"
    assert result["toolTrace"][1]["result"]["resolvedSystemId"] == "payment-gateway"
    assert result["data"] == ["order-app", "order-web", "payment-app", "payment-web"]


def test_langgraph_agent_exposes_session_memory_proposal_tool():
    """Verify langgraph agent exposes session memory proposal tool."""
    runner = LangGraphInvestigationAgentRunner(model_client=SequenceModelClient([]))

    assert "proposeSessionMemoryUpdate" in runner.tool_map
    assert GRAPH_TOOL_METADATA["proposeSessionMemoryUpdate"].mode == "memory_proposal"


def test_langgraph_agent_records_session_memory_proposal_without_graph_mutation():
    """Verify langgraph agent records session memory proposal without graph mutation."""
    model_client = SequenceModelClient(
        [
            (
                '{"type":"tool_call","tool":"proposeSessionMemoryUpdate",'
                '"args":{"conversationType":"graph_task","memoryType":"session_goal",'
                '"text":"Find downstream impact for AUTH-SVC.",'
                '"confidence":0.9,"entities":{"direction":"downstream"},"reason":"Capture the graph task."},'
                '"reason":"Capture compact session memory."}'
            ),
            (
                '{"type":"tool_call","tool":"listAffectedSystems",'
                '"args":{"systemId":"AUTH-SVC"},"reason":"Find affected systems."}'
            ),
            (
                '{"type":"final_answer","status":"ok","message":"Answered via read-only graph agent.",'
                '"answer":"AUTH-SVC affects PAYMENTS-SVC.","followUpSuggestions":[],"intent":"graphToolAgent"}'
            ),
        ]
    )
    runner = LangGraphInvestigationAgentRunner(model_client=model_client)

    result = runner.run("What is impacted by AUTH-SVC?", [], StubGraphService(), resolver_stub())

    assert [item["tool"] for item in result["toolTrace"]] == [
        "proposeSessionMemoryUpdate",
        "listAffectedSystems",
    ]
    assert result["memoryProposals"] == [
        {
            "memoryType": "session_goal",
            "conversationType": "graph_task",
            "text": "Find downstream impact for AUTH-SVC.",
            "confidence": 0.9,
            "entities": {"direction": "downstream"},
            "reason": "Capture the graph task.",
        }
    ]
    assert result["data"] == ["PAYMENTS-SVC"]


def test_langgraph_agent_does_not_surface_proposal_as_graph_data():
    """Verify langgraph agent does not surface proposal as graph data."""
    model_client = SequenceModelClient(
        [
            (
                '{"type":"tool_call","tool":"proposeSessionMemoryUpdate",'
                '"args":{"conversationType":"graph_task","memoryType":"session_goal",'
                '"text":"Find downstream impact for AUTH-SVC.",'
                '"confidence":0.9,"entities":{"direction":"downstream"}},'
                '"reason":"Capture compact session memory."}'
            ),
            (
                '{"type":"final_answer","status":"ok","message":"Answered via read-only graph agent.",'
                '"answer":"I captured the session goal.","followUpSuggestions":[],"intent":"graphToolAgent"}'
            ),
        ]
    )
    runner = LangGraphInvestigationAgentRunner(model_client=model_client)

    result = runner.run("Remember this graph goal.", [], StubGraphService(), resolver_stub())

    assert result["data"] is None
    assert result["memoryProposals"][0]["memoryType"] == "session_goal"


# Verifies the generalized workflow prompt carries future-ready state fields.
def test_investigation_agent_prompt_includes_workflow_state():
    """Verify investigation agent prompt includes workflow state."""
    runner = LangGraphInvestigationAgentRunner(model_client=SequenceModelClient([]))

    prompt = runner._build_step_prompt(
        {
            "question": "What is affected by AUTH-SVC?",
            "history": [],
            "intent": "graph_query",
            "plan": [],
            "evidence": [],
            "references": [],
            "availableTools": [],
            "toolTrace": [],
            "stepCount": 0,
            "maxSteps": 5,
        }
    )

    assert "Workflow intent: graph_query" in prompt
    assert "Current plan:" in prompt
    assert "Evidence gathered:" in prompt
    assert "References gathered:" in prompt


def test_investigation_agent_prompt_uses_memory_tool_only_for_useful_memory():
    """Verify investigation agent prompt uses memory tool only for useful memory."""
    assert "call it only when the current turn contains useful same-session memory" in INVESTIGATION_AGENT_PROMPT
    assert "For small_talk or unsupported messages, do not call proposeSessionMemoryUpdate" in INVESTIGATION_AGENT_PROMPT
    assert "backend persists only validated proposals plus factual tool execution state" in INVESTIGATION_AGENT_PROMPT
    assert "default_result_grouping=internal_external" not in INVESTIGATION_AGENT_PROMPT
    assert "proposeLongTermMemory is advisory only" in INVESTIGATION_AGENT_PROMPT
    assert "always include memoryType, title, summary, numeric confidence between 0.0 and 1.0" in INVESTIGATION_AGENT_PROMPT
    assert "backend validation may reject low-confidence proposals" in INVESTIGATION_AGENT_PROMPT
    assert "Do not store raw logs, raw metrics" in INVESTIGATION_AGENT_PROMPT
    assert "Memory-aware investigation flow:" in INVESTIGATION_AGENT_PROMPT
    assert "use it when the user asks whether we have seen a similar issue before" in INVESTIGATION_AGENT_PROMPT


# Verifies max-step protection returns unsupported with preserved tool trace.
def test_langgraph_agent_stops_at_max_steps_with_trace():
    """Verify langgraph agent stops at max steps with trace."""
    model_client = SequenceModelClient(
        [
            '{"type":"tool_call","tool":"countSystems","args":{},"reason":"Count systems."}',
        ]
    )
    runner = LangGraphInvestigationAgentRunner(model_client=model_client, max_steps=1)

    result = runner.run("How many systems?", [], StubGraphService(), resolver_stub())

    assert result["status"] == "unsupported"
    assert result["toolTrace"][0]["tool"] == "countSystems"
    assert result["data"] == {"count": 3, "label": "systems"}


# Verifies invalid tool names fail safely without running arbitrary operations.
def test_langgraph_agent_rejects_invalid_tool_name():
    """Verify langgraph agent rejects invalid tool name."""
    model_client = SequenceModelClient(
        [
            '{"type":"tool_call","tool":"deleteEverything","args":{},"reason":"Bad tool."}',
        ]
    )
    runner = LangGraphInvestigationAgentRunner(model_client=model_client)

    result = runner.run("Delete graph?", [], StubGraphService(), resolver_stub())

    assert result["status"] == "unsupported"
    assert result["toolTrace"][0]["tool"] == "deleteEverything"
    assert result["toolTrace"][0]["status"] == "error"
    assert result["toolTrace"][0]["errorType"] == "invalid_tool_name"
    assert result["toolTrace"][0]["result"]["status"] == "invalid_tool_name"
    assert "Unsupported graph agent tool" in result["answer"]


# Verifies invalid tool arguments are recorded safely and do not execute arbitrary fallback logic.
def test_langgraph_agent_records_invalid_tool_args_safely():
    """Verify langgraph agent records invalid tool args safely."""
    model_client = SequenceModelClient(
        [
            '{"type":"tool_call","tool":"listAffectedSystems","args":{},"reason":"Missing required system id."}',
        ]
    )
    runner = LangGraphInvestigationAgentRunner(model_client=model_client, max_steps=1)

    result = runner.run("What is affected?", [], StubGraphService(), resolver_stub())

    assert result["status"] == "unsupported"
    assert result["toolTrace"][0]["tool"] == "listAffectedSystems"
    assert result["toolTrace"][0]["status"] == "error"
    assert result["toolTrace"][0]["errorType"] == "invalid_tool_args"
    assert result["toolTrace"][0]["result"]["status"] == "invalid_tool_args"
    assert result["data"]["status"] == "invalid_tool_args"


# Verifies blank system IDs are rejected before graph tool execution.
def test_langgraph_agent_rejects_blank_system_id_before_tool_execution():
    """Verify langgraph agent rejects blank system id before tool execution."""
    model_client = SequenceModelClient(
        [
            '{"type":"tool_call","tool":"listAffectedSystems","args":{"systemId":"   "},"reason":"Find affected systems."}',
        ]
    )
    runner = LangGraphInvestigationAgentRunner(model_client=model_client)

    result = runner.run("What is affected?", [], StubGraphService(), resolver_stub())

    assert result["status"] == "unsupported"
    assert result["toolTrace"][0]["tool"] == "listAffectedSystems"
    assert result["toolTrace"][0]["status"] == "error"
    assert result["toolTrace"][0]["errorType"] == "missing_required_resolution"
    assert result["toolTrace"][0]["result"]["status"] == "missing_required_resolution"
    assert result["data"]["status"] == "missing_required_resolution"


# Verifies unresolved references stop the agent before it queries the closest candidate.
def test_langgraph_agent_stops_when_system_reference_is_not_found():
    """Verify langgraph agent stops when system reference is not found."""
    class NotFoundResolver:
        """Test support class for not found resolver cases."""
        def resolve(self, question, raw_system_id):
            """Perform resolve."""
            return {
                "status": "not_found",
                "message": "System 'auth svc' was not found in the graph. The closest known system is 'HELIOS_AUTH'.",
                "resolvedSystemId": None,
                "closestSystemId": "HELIOS_AUTH",
                "candidates": [
                    {
                        "systemId": "HELIOS_AUTH",
                        "score": 28,
                        "reasons": ["Token overlap 1/2"],
                        "suggestedQuestion": question.replace(raw_system_id, "HELIOS_AUTH"),
                    }
                ],
            }

    model_client = SequenceModelClient(
        [
            '{"type":"tool_call","tool":"resolveSystemReference","args":{"rawSystemId":"auth svc"},"reason":"Resolve approximate system."}',
        ]
    )
    runner = LangGraphInvestigationAgentRunner(model_client=model_client)

    result = runner.run("is auth svc a system in this database?", [], StubGraphService(), NotFoundResolver())

    assert result["status"] == "needs_clarification"
    assert "auth svc" in result["answer"]
    assert "HELIOS_AUTH" in result["answer"]
    assert result["data"]["status"] == "not_found"
    assert result["candidates"][0]["systemId"] == "HELIOS_AUTH"
    assert [item["tool"] for item in result["toolTrace"]] == ["resolveSystemReference"]
    assert len(model_client.prompts) == 1


def test_langgraph_agent_resolves_incident_system_without_capability_suffix():
    """Resolve the affected system while retaining capability context in the prompt."""
    class RecordingResolver:
        def __init__(self):
            self.raw_system_ids = []

        def resolve(self, _question, raw_system_id):
            self.raw_system_ids.append(raw_system_id)
            return {
                "status": "resolved",
                "resolvedSystemId": "customer-app",
                "candidates": [],
            }

    resolver = RecordingResolver()
    model_client = SequenceModelClient(
        [
            '{"type":"tool_call","tool":"resolveSystemReference",'
            '"args":{"rawSystemId":"customer app login"},"reason":"Resolve affected system."}',
            '{"type":"tool_call","tool":"listAffectedSystems",'
            '"args":{"systemId":"customer-app"},"reason":"Check current impact."}',
            '{"type":"final_answer","status":"ok","message":"Investigation complete.",'
            '"answer":"The login capability is reported down on customer-app; no feature-level graph evidence is available.",'
            '"followUpSuggestions":[],"intent":"graphToolAgent"}',
        ]
    )
    runner = LangGraphInvestigationAgentRunner(model_client=model_client)

    result = runner.run(
        "customer app login is down",
        [],
        StubGraphService(),
        resolver,
        incident_frame={
            "affectedSystemReference": "customer app",
            "affectedCapability": "login",
            "symptoms": ["down"],
            "requestedInvestigation": "impact",
            "confidence": 0.94,
        },
    )

    assert result["status"] == "ok"
    assert resolver.raw_system_ids == ["customer app"]
    assert result["toolTrace"][0]["args"] == {"rawSystemId": "customer app"}
    assert result["toolTrace"][1]["args"] == {"systemId": "customer-app"}
    assert '"affectedCapability": "login"' in model_client.prompts[0][1]


# Verifies that LangGraph is instructed to use closest tools and derive grounded answers.
def test_langgraph_prompt_includes_text_summary_for_hidden_raw_data():
    """Verify langgraph prompt includes text summary for hidden raw data."""
    assert "UI does not show raw result payloads" in INVESTIGATION_AGENT_PROMPT
    assert "source -> target" in INVESTIGATION_AGENT_PROMPT
    assert "first 10 systems/edges" in INVESTIGATION_AGENT_PROMPT


def resolver_stub():
    """Perform resolver stub."""
    class ResolverStub:
        """Test support class for resolver stub cases."""
        def resolve(self, _question, _raw_system_id):
            """Perform resolve."""
            return {"status": "resolved", "resolvedSystemId": "AUTH-SVC", "candidates": []}

    return ResolverStub()


def payment_gateway_resolver_stub():
    """Perform payment gateway resolver stub."""
    class ResolverStub:
        """Test support class for resolver stub cases."""
        def resolve(self, _question, _raw_system_id):
            """Perform resolve."""
            return {"status": "resolved", "resolvedSystemId": "payment-gateway", "candidates": []}

    return ResolverStub()


def payment_app_resolver_stub():
    """Perform payment app resolver stub."""
    class ResolverStub:
        """Test support class for resolver stub cases."""
        def resolve(self, _question, _raw_system_id):
            """Perform resolve."""
            return {"status": "resolved", "resolvedSystemId": "payment-app", "candidates": []}

    return ResolverStub()


def test_graph_intent_classifier_retries_invalid_output_before_accepting_route():
    """The AI router gets one initial attempt and three retries for invalid JSON."""
    model_client = SequenceModelClient(
        [
            "not json",
            "[]",
            '{"route":"invalid","confidence":1}',
            '{"route":"graph_query","confidence":0.9,"reason":"Document question.","possibleGraphIntent":"operational_evidence"}',
        ]
    )

    decision = GraphIntentClassifier(model_client).classify("Who prepared the maintenance plan?", [])

    assert decision["route"] == "graph_query"
    assert decision["routingAttempts"] == 4
    assert len(decision["routingRetryReasons"]) == 3


def test_graph_intent_classifier_returns_transparent_failure_after_all_retries():
    """Invalid router output must not degrade into keyword or generic fallback routing."""
    decision = GraphIntentClassifier(SequenceModelClient(["not json"] * 4)).classify("What is XXX?", [])

    assert decision["route"] == "unsupported"
    assert decision["routingFailure"] is True
    assert decision["routingAttempts"] == 4


def test_graph_intent_classifier_does_not_expose_invalid_model_output_in_diagnostics():
    """Routing diagnostics classify malformed output without returning its contents."""
    invalid_output = "internal model content must not be returned"
    decision = GraphIntentClassifier(SequenceModelClient([invalid_output] * 4)).classify("What is XXX?", [])

    assert decision["routingRetryReasons"] == [
        "The routing model response did not contain a valid JSON object."
    ] * 4
    assert invalid_output not in str(decision)


def test_langgraph_ai_agent_malformed_output_is_raised_for_safe_fallback():
    """Malformed AI_AGENT output is handled by the runner fallback boundary."""
    class AgentNode(LangGraphWorkflowNodeMixin):
        ai_agent_client = SequenceModelClient(["private malformed output"])
        legacy_single_model = False

        def _build_step_prompt(self, _state):
            return "offline test prompt"

    with pytest.raises(ValueError):
        AgentNode()._ai_agent_node({"question": "Who prepared the plan?", "stepCount": 0})


def test_langgraph_ai_agent_invalid_action_requests_safe_fallback():
    """A valid JSON object with no supported action cannot enter the tool path."""
    class AgentNode(LangGraphWorkflowNodeMixin):
        ai_agent_client = SequenceModelClient(['{"type":"unknown","secret":"private"}'])
        legacy_single_model = False

        def _build_step_prompt(self, _state):
            return "offline test prompt"

    state = AgentNode()._ai_agent_node({"question": "What is XXX?", "stepCount": 0})

    assert state["status"] == "unsupported"
    assert state["fallbackRequired"] is True
    assert "AI_AGENT" in state["reason"]
    assert "nextAction" not in state
    assert "private" not in str(state)


def test_ai_router_sends_supplied_investigation_questions_to_agent():
    """The supplied document and graph questions are all decided by the AI route."""
    questions = [
        "Who prepared the XXX maintenance plan?",
        "What is the system objective of XXX?",
        "What is the root cause of the 21 August 2021 XXX outage?",
        "What will happen if XXX is down?",
    ]
    for question in questions:
        agent_runner = StubAgentRunner()
        service = GraphChatService(
            graph_service=StubGraphService(),
            model_client=ClassifierThenFallbackModelClient(
                '{"route":"graph_query","confidence":0.95,"reason":"Investigation request.","possibleGraphIntent":"unknown"}'
            ),
            verifier=StubVerifier(),
            explanation_service=StubExplanationService(),
            agent_runner=agent_runner,
        )

        result = service.answer_graph_query(question, [])

        assert result["intent"] == "graphToolAgent"
        assert agent_runner.question == question


def test_investigation_prompt_allows_model_selected_evidence_search():
    """The prompt guides evidence use without a backend-forced first tool."""
    assert "Use searchUploadedEvidence for questions about uploaded reports" in INVESTIGATION_AGENT_PROMPT
    assert "Choose tools by the requested fact and supported fields" in INVESTIGATION_AGENT_PROMPT
    assert "required first tool" not in INVESTIGATION_AGENT_PROMPT
    assert "A system name in an evidence chunk alone is not a reason to query the graph" in INVESTIGATION_AGENT_PROMPT


def test_evidence_search_trace_uses_knowledge_base_source():
    """Evidence retrieval should remain distinguishable from Neo4j graph results."""
    class EvidenceTraceSource(LangGraphWorkflowNodeMixin):
        pass

    metadata = type("Metadata", (), {"domain": "evidence", "mode": "read_only", "risk": "low"})()
    assert EvidenceTraceSource()._tool_trace_source("searchUploadedEvidence", metadata) == "evidence"


def test_saved_generic_turn_is_available_to_next_memory_curation():
    session_service = StubSessionService()
    session_service.state["recentContext"] = [f"Selected system: SVC-{i}." for i in range(6)]
    session_service.load_recent_history = lambda *_: [
        {"role": event["role"], "message": event["content"]}
        for event in session_service.events
        if event["event_type"] in {"user_message", "assistant_message"}
    ]
    service = GraphChatService(
        graph_service=StubGraphService(),
        model_client=StubModelClient(),
        session_service=session_service,
    )
    route = {"route": "generic_chat", "confidence": 1}
    service._classify_route = lambda *_: route
    incident = "AUTH-SVC recovered after restarting its database connection pool."
    first = service.answer_graph_query(incident, user_id="local-user")

    class CurationProbe:
        def curate(self, question, history, resolver):
            self.history = history
            return {"status": "ok", "answer": "Prepared for validation."}

    probe = CurationProbe()
    service.memory_curation_service = probe
    route = {"route": "memory_curation", "confidence": 1}
    second = service.answer_graph_query(
        "Save this resolution to long-term memory.",
        user_id="local-user",
        session_id=first["sessionId"],
    )

    assert second["sessionId"] == first["sessionId"]
    assert any(turn["message"] == incident for turn in probe.history)
    assert probe.history[-1]["role"] == "assistant"

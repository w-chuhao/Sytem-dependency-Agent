"""Model-selected context retrieval without phrase-based routing overrides."""

import json
import pytest

from backend.app.services.graph_chat.follow_up import ShortTermContextSelector
from backend.app.services.graph_chat import GraphChatService


class Model:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def generate_text(self, prompt, purpose):
        self.calls.append((prompt, purpose))
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


@pytest.mark.parametrize("question", [
    "what to do next", "Where does that leave us?", "Could the same fix help here?",
    "Y ahora, que hacemos?", "下一步怎么办？", "Save the recovery we just discussed",
])
def test_model_can_request_context_for_any_wording(question):
    model = Model('{"requiresContext": true}')
    result = ShortTermContextSelector(model).select(question, True)
    assert result == {"required": True, "status": "model"}
    assert question in json.loads(model.calls[0][0].split("Current message: ")[1])
    assert model.calls[0][1] == "session context selection"


def test_same_question_can_be_independent_when_model_decides_false():
    selector = ShortTermContextSelector(Model('{"requiresContext": false}'))
    assert selector.select("what to do next", True)["required"] is False


def test_no_previous_session_skips_selection_call():
    model = Model(RuntimeError("must not be called"))
    assert ShortTermContextSelector(model).select("hello", False) == {"required": False, "status": "unavailable"}
    assert model.calls == []


@pytest.mark.parametrize("response", ["invalid", "{}", '{"requiresContext":"false"}', '{"requiresContext":1}', RuntimeError("offline")])
def test_failed_selection_preserves_context_without_forcing_a_route(response):
    assert ShortTermContextSelector(Model(response)).select("continue", True) == {"required": True, "status": "fallback"}


HISTORY = [
    {"role": "user", "message": "what will happen if aps is down"},
    {"role": "assistant", "intent": "graphToolAgent", "answer": "APS failure can affect its downstream systems."},
]
STATE = {"selectedSystems": ["aps"]}


class Memory:
    def __init__(self):
        self.calls = []

    def prepare(self, user, session, question):
        self.calls.append(("readShortTermMemory", user, session))
        self.events.append("readShortTermMemory")
        return {"sessionId": session, "history": HISTORY, "sessionState": STATE}

    def open_session(self, user, session, question):
        self.calls.append(("openSession", user, session))
        self.events.append("openSession")
        return {"sessionId": session}

    def finalize(self, context, question, response):
        return {**response, "sessionId": context["sessionId"]}


@pytest.mark.parametrize("required", [True, False])
@pytest.mark.parametrize("question", ["what to do next", "Where does that leave us?"])
def test_selection_controls_memory_read_before_routing(required, question):
    memory = Memory()
    events = []
    memory.events = events

    class RoutingModel:
        def generate_text(self, prompt, purpose):
            events.append(purpose)
            if purpose == "session context selection":
                assert "APS failure" not in prompt
                return json.dumps({"requiresContext": required, "sessionId": "another-users-session"})
            assert purpose == "graph intent classification"
            assert ("APS failure" in prompt) == required
            return json.dumps({"route": "graph_query" if required else "generic_chat", "confidence": 0.99})

    service = GraphChatService(model_client=RoutingModel(), memory_coordinator=memory)
    captured = {}

    def investigate(question, history, context, frame):
        captured.update(question=question, history=history, state=context.get("sessionState", {}))
        return {"status": "ok", "intent": "graphToolAgent", "answer": "Review the APS recovery procedure."}

    service._run_graph_tool_agent = investigate
    service._verify_graph_agent_result = lambda question, result: result
    service._build_non_graph_response = lambda *args: {"status": "ok", "intent": "genericChat", "answer": "Independent answer", "routeDecision": args[2]}
    result = service.answer_graph_query(question, user_id="user", session_id="session-aps")

    assert events == ["session context selection", "readShortTermMemory" if required else "openSession", "graph intent classification"]
    assert memory.calls == [("readShortTermMemory" if required else "openSession", "user", "session-aps")]
    assert result["routeDecision"]["sessionContext"] == {"required": required, "status": "model"}
    if required:
        assert captured["history"] == HISTORY
        assert captured["state"]["selectedSystems"] == ["aps"]
        assert captured["question"] == question
    else:
        assert captured == {}

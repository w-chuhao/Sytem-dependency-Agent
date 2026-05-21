from backend.app.services.graph_chat_service import GraphChatService


# Provides a test double used to isolate behavior in this test module.
class StubGraphService:
    # Returns a deterministic affected-system list for service tests.
    def list_affected_systems(self, system_id):
        assert system_id == "AUTH-SVC"
        return ["PAYMENTS-SVC"]


# Provides a test double used to isolate behavior in this test module.
class StubModelClient:
    # Initializes the test double with local state.
    def __init__(self):
        self.prompts = []

    # Returns the next configured model response for chat-service tests.
    def generate_text(self, prompt, purpose="generation"):
        self.prompts.append((purpose, prompt))
        if purpose == "graph tool agent step 1":
            return """
            {
              "type": "tool_call",
              "tool": "listAffectedSystems",
              "args": { "systemId": "AUTH-SVC" },
              "reason": "The user asked for downstream affected systems."
            }
            """
        if purpose == "graph tool agent step 2":
            return """
            {
              "type": "final_answer",
              "status": "ok",
              "message": "Answered via read-only graph agent.",
              "answer": "AUTH-SVC affects PAYMENTS-SVC.",
              "followUpSuggestions": ["Show system AUTH-SVC."]
            }
            """
        return ""


# Provides a test double used to isolate behavior in this test module.
class StubVerifier:
    # Initializes the test double with local state.
    def __init__(self):
        self.input = None

    # Returns a deterministic verifier response for chat-service tests.
    def verify(self, input_data):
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
        return {**agent_result, "verification": verification}


# Provides a test double used to isolate behavior in this test module.
class StubExplanationService:
    # Returns a deterministic explanation for route tests.
    def explain_graph_context(self, context):
        assert context["queryMode"] == "impact-analysis"
        return "PAYMENTS-SVC is downstream of AUTH-SVC."


# Verifies that graph chat service runs tool loop and verifier.
def test_graph_chat_service_runs_tool_loop_and_verifier():
    model_client = StubModelClient()
    verifier = StubVerifier()
    service = GraphChatService(
        graph_service=StubGraphService(),
        model_client=model_client,
        verifier=verifier,
        explanation_service=StubExplanationService(),
    )

    result = service.answer_graph_query("What systems are affected by AUTH-SVC?", [])

    assert result["status"] == "ok"
    assert result["answer"] == "AUTH-SVC affects PAYMENTS-SVC."
    assert result["data"] == ["PAYMENTS-SVC"]
    assert result["toolTrace"][0]["tool"] == "listAffectedSystems"
    assert result["aiExplanation"] == "PAYMENTS-SVC is downstream of AUTH-SVC."
    assert result["verification"]["status"] == "approved"
    assert verifier.input["graphData"] == ["PAYMENTS-SVC"]
    assert [purpose for purpose, _prompt in model_client.prompts] == [
        "graph tool agent step 1",
        "graph tool agent step 2",
    ]

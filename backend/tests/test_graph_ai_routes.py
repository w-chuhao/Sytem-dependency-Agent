from fastapi.testclient import TestClient

from backend.app.api.graph_ai_routes import (
    get_graph_chat_service,
    get_graph_explanation_service,
)
from backend.app.main import create_app


# Provides a test double used to isolate behavior in this test module.
class StubExplanationService:
    def __init__(self):
        self.context = None

    # Returns a deterministic explanation for route tests.
    def explain_graph_context(self, context):
        self.context = context
        return "Explanation text."


# Provides a test double used to isolate behavior in this test module.
class StubChatService:
    def __init__(self):
        self.question = None
        self.history = None

    # Returns a deterministic graph-chat response for route tests.
    def answer_graph_query(self, question, history, user_id="", session_id=""):
        self.question = question
        self.history = history
        self.user_id = user_id
        self.session_id = session_id
        return {
            "status": "ok",
            "intent": "graphToolAgent",
            "message": "done",
            "answer": "Answer text.",
            "data": [],
            "toolTrace": [],
            "followUpSuggestions": [],
        }


# Builds a FastAPI test client with route dependencies overridden.
def make_client(explanation_service=None, chat_service=None):
    app = create_app()
    if explanation_service:
        app.dependency_overrides[get_graph_explanation_service] = lambda: explanation_service
    if chat_service:
        app.dependency_overrides[get_graph_chat_service] = lambda: chat_service
    return TestClient(app)


# Verifies that explain route returns text.
def test_explain_route_returns_text():
    service = StubExplanationService()
    client = make_client(explanation_service=service)

    response = client.post("/api/ai/explain", json={"queryMode": "impact-analysis"})

    assert response.status_code == 200
    assert response.json() == {"text": "Explanation text."}
    assert service.context["queryMode"] == "impact-analysis"


# Verifies that explain route rejects missing query mode.
def test_explain_route_rejects_missing_query_mode():
    client = make_client(explanation_service=StubExplanationService())

    response = client.post("/api/ai/explain", json={"queryMode": ""})

    assert response.status_code == 400
    assert response.json() == {"error": "queryMode is required."}


# Verifies that query graph route returns chat result.
def test_query_graph_route_returns_chat_result():
    service = StubChatService()
    client = make_client(chat_service=service)

    response = client.post(
        "/api/ai/query-graph",
        json={
            "userId": "local-user-1",
            "sessionId": "11111111-1111-1111-1111-111111111111",
            "question": "List systems.",
            "history": [{"role": "user", "message": "Hi"}],
        },
    )

    assert response.status_code == 200
    assert response.json()["answer"] == "Answer text."
    assert service.question == "List systems."
    assert service.history == [{"role": "user", "message": "Hi"}]
    assert service.user_id == "local-user-1"
    assert service.session_id == "11111111-1111-1111-1111-111111111111"


# Verifies that query graph route rejects missing question.
def test_query_graph_route_rejects_missing_question():
    client = make_client(chat_service=StubChatService())

    response = client.post("/api/ai/query-graph", json={"question": ""})

    assert response.status_code == 400
    assert response.json() == {"error": "question is required."}


# Verifies that production dependencies reuse service instances between requests.
def test_ai_route_dependencies_are_cached():
    get_graph_explanation_service.cache_clear()
    get_graph_chat_service.cache_clear()

    explanation_service = get_graph_explanation_service()
    chat_service = get_graph_chat_service()

    assert get_graph_explanation_service() is explanation_service
    assert get_graph_chat_service() is chat_service

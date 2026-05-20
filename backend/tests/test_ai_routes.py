from fastapi.testclient import TestClient

from backend.app.api.ai_routes import (
    get_graph_chat_service,
    get_graph_explanation_service,
)
from backend.app.main import create_app


class StubExplanationService:
    def __init__(self):
        self.context = None

    def explain_graph_context(self, context):
        self.context = context
        return "Explanation text."


class StubChatService:
    def __init__(self):
        self.question = None
        self.history = None

    def answer_graph_query(self, question, history):
        self.question = question
        self.history = history
        return {
            "status": "ok",
            "intent": "graphToolAgent",
            "message": "done",
            "answer": "Answer text.",
            "data": [],
            "toolTrace": [],
            "followUpSuggestions": [],
        }


def make_client(explanation_service=None, chat_service=None):
    app = create_app()
    if explanation_service:
        app.dependency_overrides[get_graph_explanation_service] = lambda: explanation_service
    if chat_service:
        app.dependency_overrides[get_graph_chat_service] = lambda: chat_service
    return TestClient(app)


def test_explain_route_returns_text():
    service = StubExplanationService()
    client = make_client(explanation_service=service)

    response = client.post("/api/ai/explain", json={"queryMode": "impact-analysis"})

    assert response.status_code == 200
    assert response.json() == {"text": "Explanation text."}
    assert service.context["queryMode"] == "impact-analysis"


def test_explain_route_rejects_missing_query_mode():
    client = make_client(explanation_service=StubExplanationService())

    response = client.post("/api/ai/explain", json={"queryMode": ""})

    assert response.status_code == 400
    assert response.json() == {"error": "queryMode is required."}


def test_query_graph_route_returns_chat_result():
    service = StubChatService()
    client = make_client(chat_service=service)

    response = client.post(
        "/api/ai/query-graph",
        json={"question": "List systems.", "history": [{"role": "user", "message": "Hi"}]},
    )

    assert response.status_code == 200
    assert response.json()["answer"] == "Answer text."
    assert service.question == "List systems."
    assert service.history == [{"role": "user", "message": "Hi"}]


def test_query_graph_route_rejects_missing_question():
    client = make_client(chat_service=StubChatService())

    response = client.post("/api/ai/query-graph", json={"question": ""})

    assert response.status_code == 400
    assert response.json() == {"error": "question is required."}

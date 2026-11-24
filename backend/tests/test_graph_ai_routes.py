"""Tests for graph ai routes behavior."""

from fastapi.testclient import TestClient

from backend.app.api.graph_ai_routes import (
    get_graph_chat_concurrency_controller,
    get_graph_chat_service,
    get_graph_explanation_service,
    get_long_term_memory_service,
    get_session_service,
)
from backend.app.main import create_app
from backend.app.services.shared.concurrency import GlobalConcurrencyTimeoutError, SessionLockTimeoutError


# Provides a test double used to isolate behavior in this test module.
class StubExplanationService:
    """Test double for stub explanation service scenarios."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.context = None

    # Returns a deterministic explanation for route tests.
    def explain_graph_context(self, context):
        """Perform explain graph context."""
        self.context = context
        return "Explanation text."


# Provides a test double used to isolate behavior in this test module.
class StubChatService:
    """Test double for stub chat service scenarios."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.question = None
        self.history = None

    # Returns a deterministic graph-chat response for route tests.
    def answer_graph_query(self, question, history, user_id="", session_id=""):
        """Perform answer graph query."""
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


# Provides a route-level concurrency double for graph-chat tests.
class StubConcurrencyController:
    """Test double for stub concurrency controller scenarios."""
    def __init__(self, error=None):
        """Internal helper for initialize the instance."""
        self.error = error
        self.request = None

    def run(self, user_id, session_id, action):
        """Perform run."""
        self.request = (user_id, session_id)
        if self.error:
            raise self.error
        return action()


# Provides a durable session service double for chat-session route tests.
class StubSessionService:
    """Test double for stub session service scenarios."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.deleted = False

    def delete_expired_sessions(self):
        """Perform delete expired sessions."""
        self.deleted = True
        return 0

    def list_sessions(self, user_id, limit=30):
        """Return sessions."""
        self.list_request = (user_id, limit)
        return [
            {
                "sessionId": "11111111-1111-1111-1111-111111111111",
                "title": "List systems",
                "createdAt": "2026-06-12T08:00:00+00:00",
                "updatedAt": "2026-06-12T09:00:00+00:00",
            }
        ]

    def load_frontend_history_for_user(self, user_id, session_id):
        """Load frontend history for user."""
        self.history_request = (user_id, session_id)
        return [{"role": "user", "message": "List systems"}]


# Provides a long-term memory service double for review route tests.
class StubLongTermMemoryService:
    """Test double for stub long term memory service scenarios."""
    def __init__(self, error=None):
        """Internal helper for initialize the instance."""
        self.error = error
        self.request = None

    def list_pending_review_memories(self, user_id, memory_type="", limit=30):
        """Return pending review memories."""
        self.request = ("list", user_id, memory_type, limit)
        if self.error:
            raise self.error
        return [
            {
                "type": "long_term_memory",
                "memoryId": "11111111-1111-1111-1111-111111111111",
                "memoryType": "failure_pattern",
                "title": "Checkout timeout",
                "status": "pending_review",
            }
        ]

    def get_memory_for_review(self, user_id, memory_id):
        """Return memory for review."""
        self.request = ("get", user_id, memory_id)
        if self.error:
            raise self.error
        return {
            "type": "long_term_memory",
            "memoryId": memory_id,
            "status": "pending_review",
        }

    def approve_pending_memory(self, user_id, memory_id, confirmations=None):
        """Perform approve pending memory."""
        self.request = ("approve", user_id, memory_id)
        if self.error:
            raise self.error
        return {
            "type": "long_term_memory",
            "memoryId": memory_id,
            "status": "active",
        }

    def reject_pending_memory(self, user_id, memory_id):
        """Perform reject pending memory."""
        self.request = ("reject", user_id, memory_id)
        if self.error:
            raise self.error
        return {
            "type": "long_term_memory",
            "memoryId": memory_id,
            "status": "rejected",
        }


# Builds a FastAPI test client with route dependencies overridden.
def make_client(
    explanation_service=None,
    chat_service=None,
    session_service=None,
    concurrency_controller=None,
    long_term_memory_service=None,
):
    """Perform make client."""
    app = create_app()
    if explanation_service:
        app.dependency_overrides[get_graph_explanation_service] = lambda: explanation_service
    if chat_service:
        app.dependency_overrides[get_graph_chat_service] = lambda: chat_service
    if session_service:
        app.dependency_overrides[get_session_service] = lambda: session_service
    if concurrency_controller:
        app.dependency_overrides[get_graph_chat_concurrency_controller] = lambda: concurrency_controller
    if long_term_memory_service:
        app.dependency_overrides[get_long_term_memory_service] = lambda: long_term_memory_service
    return TestClient(app)


# Verifies that explain route returns text.
def test_explain_route_returns_text():
    """Verify explain route returns text."""
    service = StubExplanationService()
    client = make_client(explanation_service=service)

    response = client.post("/api/ai/explain", json={"queryMode": "impact-analysis"})

    assert response.status_code == 200
    assert response.json() == {"text": "Explanation text."}
    assert service.context["queryMode"] == "impact-analysis"


# Verifies that explain route rejects missing query mode.
def test_explain_route_rejects_missing_query_mode():
    """Verify explain route rejects missing query mode."""
    client = make_client(explanation_service=StubExplanationService())

    response = client.post("/api/ai/explain", json={"queryMode": ""})

    assert response.status_code == 400
    assert response.json() == {"error": "queryMode is required."}


# Verifies that query graph route returns chat result.
def test_query_graph_route_returns_chat_result():
    """Verify query graph route returns chat result."""
    service = StubChatService()
    concurrency = StubConcurrencyController()
    client = make_client(chat_service=service, concurrency_controller=concurrency)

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
    assert concurrency.request == ("local-user-1", "11111111-1111-1111-1111-111111111111")


# Verifies that query graph route rejects missing question.
def test_query_graph_route_rejects_missing_question():
    """Verify query graph route rejects missing question."""
    client = make_client(chat_service=StubChatService())

    response = client.post("/api/ai/query-graph", json={"question": ""})

    assert response.status_code == 400
    assert response.json() == {"error": "question is required."}


# Verifies that the graph-chat route reports a busy session as a conflict.
def test_query_graph_route_returns_conflict_when_session_is_busy():
    """Verify query graph route returns conflict when session is busy."""
    client = make_client(
        chat_service=StubChatService(),
        concurrency_controller=StubConcurrencyController(SessionLockTimeoutError("This chat session is already processing another request.")),
    )

    response = client.post(
        "/api/ai/query-graph",
        json={"userId": "local-user-1", "sessionId": "session-1", "question": "List systems."},
    )

    assert response.status_code == 409
    assert response.json() == {"error": "This chat session is already processing another request."}


# Verifies that the graph-chat route reports global capacity pressure.
def test_query_graph_route_returns_rate_limit_when_graph_chat_capacity_is_full():
    """Verify query graph route returns rate limit when graph chat capacity is full."""
    client = make_client(
        chat_service=StubChatService(),
        concurrency_controller=StubConcurrencyController(GlobalConcurrencyTimeoutError("Too many graph-chat requests are running. Try again shortly.")),
    )

    response = client.post(
        "/api/ai/query-graph",
        json={"userId": "local-user-1", "sessionId": "session-1", "question": "List systems."},
    )

    assert response.status_code == 429
    assert response.json() == {"error": "Too many graph-chat requests are running. Try again shortly."}


# Verifies that chat-session list route returns active sessions for one user.
def test_chat_sessions_route_lists_sessions():
    """Verify chat sessions route lists sessions."""
    service = StubSessionService()
    client = make_client(session_service=service)

    response = client.get("/api/ai/chat-sessions", params={"userId": "local-user-1", "limit": 10})

    assert response.status_code == 200
    assert response.json()[0]["title"] == "List systems"
    assert service.deleted is True
    assert service.list_request == ("local-user-1", 10)


# Verifies that chat-session history route returns visible stored history.
def test_chat_session_history_route_returns_history():
    """Verify chat session history route returns history."""
    service = StubSessionService()
    client = make_client(session_service=service)

    response = client.get(
        "/api/ai/chat-sessions/11111111-1111-1111-1111-111111111111/history",
        params={"userId": "local-user-1"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "sessionId": "11111111-1111-1111-1111-111111111111",
        "history": [{"role": "user", "message": "List systems"}],
    }
    assert service.deleted is True
    assert service.history_request == ("local-user-1", "11111111-1111-1111-1111-111111111111")


# Verifies that the memory review queue route returns pending memories.
def test_pending_review_memories_route_lists_queue():
    """Verify pending review memories route lists queue."""
    service = StubLongTermMemoryService()
    client = make_client(long_term_memory_service=service)

    response = client.get(
        "/api/ai/memories/pending-review",
        params={"userId": "local-user-1", "memoryType": "failure_pattern", "limit": 5},
    )

    assert response.status_code == 200
    assert response.json()[0]["status"] == "pending_review"
    assert service.request == ("list", "local-user-1", "failure_pattern", 5)


# Verifies that users can approve a pending-review memory through the API.
def test_approve_pending_memory_route_activates_memory():
    """Verify approve pending memory route activates memory."""
    service = StubLongTermMemoryService()
    client = make_client(long_term_memory_service=service)

    response = client.post(
        "/api/ai/memories/11111111-1111-1111-1111-111111111111/approve",
        json={"userId": "local-user-1"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "active"
    assert service.request == ("approve", "local-user-1", "11111111-1111-1111-1111-111111111111")


# Verifies that users can reject a pending-review memory through the API.
def test_reject_pending_memory_route_rejects_memory():
    """Verify reject pending memory route rejects memory."""
    service = StubLongTermMemoryService()
    client = make_client(long_term_memory_service=service)

    response = client.post(
        "/api/ai/memories/11111111-1111-1111-1111-111111111111/reject",
        json={"userId": "local-user-1"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "rejected"
    assert service.request == ("reject", "local-user-1", "11111111-1111-1111-1111-111111111111")


# Verifies that production dependencies reuse service instances between requests.
def test_ai_route_dependencies_are_cached():
    """Verify ai route dependencies are cached."""
    get_graph_explanation_service.cache_clear()
    get_graph_chat_service.cache_clear()
    get_long_term_memory_service.cache_clear()
    get_session_service.cache_clear()
    get_graph_chat_concurrency_controller.cache_clear()

    explanation_service = get_graph_explanation_service()
    chat_service = get_graph_chat_service()
    long_term_memory_service = get_long_term_memory_service()
    session_service = get_session_service()
    concurrency_controller = get_graph_chat_concurrency_controller()

    assert get_graph_explanation_service() is explanation_service
    assert get_graph_chat_service() is chat_service
    assert get_long_term_memory_service() is long_term_memory_service
    assert get_session_service() is session_service
    assert get_graph_chat_concurrency_controller() is concurrency_controller
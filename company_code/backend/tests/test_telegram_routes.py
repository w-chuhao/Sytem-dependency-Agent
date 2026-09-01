"""Tests for telegram routes behavior."""

from fastapi.testclient import TestClient

from backend.app.api.telegram_routes import get_telegram_service
from backend.app.main import create_app


# Provides a route-level Telegram service double.
class StubTelegramService:
    """Test double for stub telegram service scenarios."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.update = None

    def handle_update(self, update):
        """Handle update."""
        self.update = update
        return {"status": "ok", "sent": True}


# Builds a FastAPI test client with Telegram dependency overridden.
def make_client(service):
    """Perform make client."""
    app = create_app()
    app.dependency_overrides[get_telegram_service] = lambda: service
    return TestClient(app)


# Verifies that the webhook delegates update handling to the service layer.
def test_telegram_webhook_delegates_to_service():
    """Verify telegram webhook delegates to service."""
    service = StubTelegramService()
    client = make_client(service)

    response = client.post("/api/telegram/webhook", json={"message": {"text": "List systems"}})

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "sent": True}
    assert service.update == {"message": {"text": "List systems"}}
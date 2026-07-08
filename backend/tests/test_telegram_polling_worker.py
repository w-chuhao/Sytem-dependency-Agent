"""Tests for telegram polling worker behavior."""

from backend.app.services.telegram import TelegramPollingWorker


# Provides deterministic polling responses.
class StubTelegramClient:
    """Test double for stub telegram client scenarios."""
    is_configured = True

    def __init__(self):
        """Internal helper for initialize the instance."""
        self.offsets = []
        self.deleted_webhook = False

    def delete_webhook(self):
        """Perform delete webhook."""
        self.deleted_webhook = True
        return {"ok": True}

    def get_updates(self, offset=None, timeout=25):
        """Return updates."""
        self.offsets.append((offset, timeout))
        return [
            {"update_id": 10, "message": {"text": "first", "chat": {"id": 1}}},
            {"update_id": 11, "message": {"text": "second", "chat": {"id": 1}}},
        ]


# Captures updates passed to the shared Telegram service.
class StubTelegramService:
    """Test double for stub telegram service scenarios."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.updates = []

    def handle_update(self, update):
        """Handle update."""
        self.updates.append(update)
        return {"status": "ok", "updateId": update["update_id"]}


# Verifies that polling forwards updates and advances the update offset.
def test_polling_worker_handles_updates_and_advances_offset():
    """Verify polling worker handles updates and advances offset."""
    client = StubTelegramClient()
    service = StubTelegramService()
    worker = TelegramPollingWorker(client, service, poll_timeout_seconds=7)

    result = worker.poll_once()

    assert result == [
        {"status": "ok", "updateId": 10},
        {"status": "ok", "updateId": 11},
    ]
    assert client.offsets == [(None, 7)]
    assert worker.next_update_id == 12
    assert [update["update_id"] for update in service.updates] == [10, 11]


# Verifies that polling fails fast when the bot token is not configured.
def test_polling_worker_rejects_missing_token():
    """Verify polling worker rejects missing token."""
    class UnconfiguredClient(StubTelegramClient):
        """Test support class for unconfigured client cases."""
        is_configured = False

    worker = TelegramPollingWorker(UnconfiguredClient(), StubTelegramService())

    try:
        worker.run_forever()
    except ValueError as error:
        assert "TELEGRAM_BOT_TOKEN" in str(error)
    else:
        raise AssertionError("Expected polling worker to reject a missing token.")
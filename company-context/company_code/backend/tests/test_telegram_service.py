"""Tests for telegram service behavior."""

from backend.app.services.telegram import TelegramBotClient
from backend.app.services.telegram.telegram_service import TelegramBotService, format_telegram_html


# Provides a deterministic graph-chat double for Telegram service tests.
class StubChatService:
    """Test double for stub chat service scenarios."""
    def __init__(self, events=None, answer="AUTH-SVC affects PAYMENTS-SVC.", response=None):
        """Internal helper for initialize the instance."""
        self.calls = []
        self.events = events if events is not None else []
        self.answer = answer
        self.response = response

    def answer_graph_query(self, question, history=None, user_id="", session_id=""):
        """Perform answer graph query."""
        self.events.append("answer_graph_query")
        self.calls.append(
            {
                "question": question,
                "history": history,
                "user_id": user_id,
                "session_id": session_id,
            }
        )
        if self.response is not None:
            return self.response
        return {"answer": self.answer}


# Captures outbound Telegram messages without calling Telegram.
class StubTelegramClient:
    """Test double for stub telegram client scenarios."""
    def __init__(self, events=None):
        """Internal helper for initialize the instance."""
        self.messages = []
        self.actions = []
        self.events = events if events is not None else []

    def send_message(self, chat_id, text, parse_mode=None):
        """Perform send message."""
        self.events.append("send_message")
        self.messages.append({"chat_id": chat_id, "text": text, "parse_mode": parse_mode})
        return {"ok": True}

    def send_chat_action(self, chat_id, action="typing"):
        """Perform send chat action."""
        self.events.append("send_chat_action")
        self.actions.append({"chat_id": chat_id, "action": action})
        return {"ok": True}


# Verifies that Telegram text messages are routed through graph chat.
def test_telegram_service_routes_text_message_to_graph_chat():
    """Verify telegram service routes text message to graph chat."""
    events = []
    chat_service = StubChatService(events)
    telegram_client = StubTelegramClient(events)
    service = TelegramBotService(chat_service=chat_service, telegram_client=telegram_client)

    result = service.handle_update(
        {
            "message": {
                "text": "What is affected if AUTH-SVC is down?",
                "chat": {"id": 12345},
                "from": {"id": 67890},
            }
        }
    )

    assert result["status"] == "ok"
    assert result["sent"] is True
    assert telegram_client.messages == [
        {"chat_id": 12345, "text": "<b>Summary</b>\nAUTH-SVC affects PAYMENTS-SVC.", "parse_mode": "HTML"}
    ]
    assert telegram_client.actions == [{"chat_id": 12345, "action": "typing"}]
    assert events == ["send_chat_action", "answer_graph_query", "send_message"]
    assert chat_service.calls[0]["question"] == "What is affected if AUTH-SVC is down?"
    assert chat_service.calls[0]["history"] == []
    assert chat_service.calls[0]["user_id"] == "telegram:67890"
    assert chat_service.calls[0]["session_id"]


# Verifies that Telegram command handling stays in the channel adapter.
def test_telegram_service_handles_start_command_without_graph_chat():
    """Verify telegram service handles start command without graph chat."""
    chat_service = StubChatService()
    telegram_client = StubTelegramClient()
    service = TelegramBotService(chat_service=chat_service, telegram_client=telegram_client)

    result = service.handle_update({"message": {"text": "/start", "chat": {"id": 12345}}})

    assert result["status"] == "ok"
    assert chat_service.calls == []
    assert telegram_client.actions == []
    assert telegram_client.messages[0]["parse_mode"] is None
    assert "system dependency question" in telegram_client.messages[0]["text"]


# Verifies that Telegram greetings do not create graph-chat sessions.
def test_telegram_service_handles_greeting_without_graph_chat():
    """Verify telegram service handles greeting without graph chat."""
    chat_service = StubChatService()
    telegram_client = StubTelegramClient()
    service = TelegramBotService(chat_service=chat_service, telegram_client=telegram_client)

    result = service.handle_update({"message": {"text": "hi", "chat": {"id": 12345}}})

    assert result["status"] == "ok"
    assert chat_service.calls == []
    assert telegram_client.actions == []
    assert telegram_client.messages == [
        {
            "chat_id": 12345,
            "text": "Hello. Ask me about systems, dependencies, impact, or root causes.",
            "parse_mode": None,
        }
    ]


# Verifies that non-text updates are ignored cleanly.
def test_telegram_service_ignores_update_without_text_message():
    """Verify telegram service ignores update without text message."""
    service = TelegramBotService(chat_service=StubChatService(), telegram_client=StubTelegramClient())

    result = service.handle_update({"callback_query": {"id": "abc"}})

    assert result == {"status": "ignored", "reason": "update has no text message"}


def test_telegram_service_formats_markdown_for_telegram_html():
    """Verify telegram service formats markdown for telegram html."""
    chat_service = StubChatService(
        answer=(
            "The `payment-app` may affect **order-app**.\n\n"
            "Check <logs> and & metrics.\n"
            "* **payment-web**"
        )
    )
    telegram_client = StubTelegramClient()
    service = TelegramBotService(chat_service=chat_service, telegram_client=telegram_client)

    service.handle_update({"message": {"text": "payment app is down", "chat": {"id": 12345}}})

    assert telegram_client.messages[0]["parse_mode"] == "HTML"
    assert telegram_client.messages[0]["text"] == (
        "<b>Summary</b>\n"
        "The <code>payment-app</code> may affect <b>order-app</b>.\n\n"
        "Check &lt;logs&gt; and &amp; metrics.\n"
        "* <b>payment-web</b>"
    )


def test_telegram_service_adds_full_affected_system_list():
    """Verify telegram service adds full affected system list."""
    chat_service = StubChatService(
        response={
            "answer": (
                "If `auth-db` goes down, 8 systems are identified as potentially affected: "
                "`auth-app`, `auth-web`, `customer-app`, `customer-web`, `order-app`, "
                "and others not fully listed here."
            ),
            "data": [
                "auth-app",
                "auth-web",
                "customer-app",
                "customer-web",
                "order-app",
                "order-worker",
                "payment-app",
                "payment-web",
            ],
            "toolTrace": [{"tool": "listAffectedSystems", "args": {"systemId": "auth-db"}}],
        }
    )
    telegram_client = StubTelegramClient()
    service = TelegramBotService(chat_service=chat_service, telegram_client=telegram_client)

    service.handle_update({"message": {"text": "auth-db down", "chat": {"id": 12345}}})

    assert telegram_client.messages[0]["text"] == (
        "<b>Summary</b>\n"
        "If <code>auth-db</code> goes down, 8 systems are identified as potentially affected: "
        "<code>auth-app</code>, <code>auth-web</code>, <code>customer-app</code>, "
        "<code>customer-web</code>, <code>order-app</code>; full list below.\n\n"
        "<b>Results</b>\n"
        "Affected systems (8):\n"
        "1. <code>auth-app</code>\n"
        "2. <code>auth-web</code>\n"
        "3. <code>customer-app</code>\n"
        "4. <code>customer-web</code>\n"
        "5. <code>order-app</code>\n"
        "6. <code>order-worker</code>\n"
        "7. <code>payment-app</code>\n"
        "8. <code>payment-web</code>"
    )


def test_telegram_service_reports_queued_long_term_memory():
    """Verify telegram service reports queued long term memory."""
    chat_service = StubChatService(
        response={
            "answer": "The auth-app resolution note was captured.",
            "memoryWriteResults": [
                {
                    "type": "long_term_memory",
                    "accepted": True,
                    "memoryType": "resolution_note",
                    "title": "Resolution of auth-app incident",
                    "jobId": "job-1",
                    "status": "queued",
                    "stage": "ingestion",
                    "systemIds": ["auth-app"],
                }
            ],
        }
    )
    telegram_client = StubTelegramClient()
    service = TelegramBotService(chat_service=chat_service, telegram_client=telegram_client)

    service.handle_update({"message": {"text": "remember auth-app resolution", "chat": {"id": 12345}}})

    assert telegram_client.messages[0]["text"] == (
        "<b>Summary</b>\n"
        "The auth-app resolution note was captured.\n\n"
        "Memory queued for indexing: <code>Resolution of auth-app incident</code>."
    )


def test_telegram_service_reports_rejected_long_term_memory():
    """Verify telegram service reports rejected long term memory."""
    chat_service = StubChatService(
        response={
            "answer": "The auth-app resolution note was captured.",
            "memoryWriteResults": [
                {
                    "type": "long_term_memory",
                    "accepted": False,
                    "memoryType": "resolution_note",
                    "title": "Resolution of auth-app incident",
                    "reason": "Long-term memory requires title and summary.",
                }
            ],
        }
    )
    telegram_client = StubTelegramClient()
    service = TelegramBotService(chat_service=chat_service, telegram_client=telegram_client)

    service.handle_update({"message": {"text": "remember auth-app resolution", "chat": {"id": 12345}}})

    assert telegram_client.messages[0]["text"] == (
        "<b>Summary</b>\n"
        "The auth-app resolution note was captured.\n\n"
        "Memory was proposed but not stored: Long-term memory requires title and summary."
    )


def test_telegram_service_removes_unconfirmed_memory_saved_claim():
    """Verify telegram service removes unconfirmed memory saved claim."""
    chat_service = StubChatService(
        response={
            "answer": (
                "I have documented the auth-app outage.\n\n"
                "This information has been saved to the shared team memory to assist with future troubleshooting."
            ),
            "toolTrace": [{"tool": "recallLongTermMemory"}],
        }
    )
    telegram_client = StubTelegramClient()
    service = TelegramBotService(chat_service=chat_service, telegram_client=telegram_client)

    service.handle_update({"message": {"text": "auth-app was down", "chat": {"id": 12345}}})

    assert telegram_client.messages[0]["text"] == "<b>Summary</b>\nI have documented the auth-app outage."


def test_telegram_service_formats_web_style_sections_for_graph_answer():
    """Verify telegram service formats web style sections for graph answer."""
    chat_service = StubChatService(
        response={
            "answer": (
                "The `payment-app` is currently affected and is impacting 2 downstream systems: "
                "`order-app` and `payment-web`."
            ),
            "data": ["order-app", "payment-web"],
            "toolTrace": [{"tool": "listAffectedSystems", "args": {"systemId": "payment-app"}}],
            "verification": {"status": "approved", "issues": [], "confidence": 0.93},
            "aiExplanation": (
                "Impact Analysis Summary: `payment-app`\n"
                "Check `payment-gateway` latency before declaring a root cause."
            ),
        }
    )
    telegram_client = StubTelegramClient()
    service = TelegramBotService(chat_service=chat_service, telegram_client=telegram_client)

    service.handle_update({"message": {"text": "payment-app is down", "chat": {"id": 12345}}})

    assert telegram_client.messages[0]["text"] == (
        "<b>Summary</b>\n"
        "The <code>payment-app</code> is currently affected and is impacting 2 downstream systems: "
        "<code>order-app</code> and <code>payment-web</code>.\n\n"
        "<b>Results</b>\n"
        "Affected systems (2):\n"
        "1. <code>order-app</code>\n"
        "2. <code>payment-web</code>\n\n"
        "<b>Verified</b>\n\n"
        "<b>AI explanation</b>\n"
        "Impact Analysis Summary: <code>payment-app</code>\n"
        "Check <code>payment-gateway</code> latency before declaring a root cause."
    )


def test_format_telegram_html_handles_mixed_inline_tokens_and_escaping():
    """Verify format telegram html handles mixed inline tokens and escaping."""
    assert format_telegram_html("`payment-app` -> **order-app** & <web>") == (
        "<code>payment-app</code> -&gt; <b>order-app</b> &amp; &lt;web&gt;"
    )


def test_format_telegram_html_converts_markdown_headings():
    """Verify format telegram html converts markdown headings."""
    assert format_telegram_html("### Operational Context\nCheck `payment-app` & gateway.") == (
        "<b>Operational Context</b>\n"
        "Check <code>payment-app</code> &amp; gateway."
    )


def test_telegram_client_sends_parse_mode_payload(monkeypatch):
    """Verify telegram client sends parse mode payload."""
    calls = []

    class StubResponse:
        """Test double for stub response scenarios."""
        def raise_for_status(self):
            """Perform raise for status."""
            return None

        def json(self):
            """Perform json."""
            return {"ok": True}

    def fake_post(url, json=None, timeout=None):
        """Perform fake post."""
        calls.append({"url": url, "json": json, "timeout": timeout})
        return StubResponse()

    monkeypatch.setattr("backend.app.services.telegram.telegram_client.httpx.post", fake_post)
    client = TelegramBotClient("token", api_base_url="https://telegram.test")

    result = client.send_message(12345, "<b>hello</b>", parse_mode="HTML")

    assert result == {"ok": True}
    assert calls == [
        {
            "url": "https://telegram.test/bottoken/sendMessage",
            "json": {
                "chat_id": 12345,
                "text": "<b>hello</b>",
                "disable_web_page_preview": True,
                "parse_mode": "HTML",
            },
            "timeout": 10,
        }
    ]


def test_telegram_client_sends_typing_action_payload(monkeypatch):
    """Verify telegram client sends typing action payload."""
    calls = []

    class StubResponse:
        """Test double for stub response scenarios."""
        def raise_for_status(self):
            """Perform raise for status."""
            return None

        def json(self):
            """Perform json."""
            return {"ok": True}

    def fake_post(url, json=None, timeout=None):
        """Perform fake post."""
        calls.append({"url": url, "json": json, "timeout": timeout})
        return StubResponse()

    monkeypatch.setattr("backend.app.services.telegram.telegram_client.httpx.post", fake_post)
    client = TelegramBotClient("token", api_base_url="https://telegram.test")

    result = client.send_chat_action(12345)

    assert result == {"ok": True}
    assert calls == [
        {
            "url": "https://telegram.test/bottoken/sendChatAction",
            "json": {"chat_id": 12345, "action": "typing"},
            "timeout": 10,
        }
    ]
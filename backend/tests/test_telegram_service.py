from backend.app.services.telegram import TelegramBotClient
from backend.app.services.telegram.telegram_service import TelegramBotService, format_telegram_html


# Provides a deterministic graph-chat double for Telegram service tests.
class StubChatService:
    def __init__(self, events=None, answer="AUTH-SVC affects PAYMENTS-SVC."):
        self.calls = []
        self.events = events if events is not None else []
        self.answer = answer

    def answer_graph_query(self, question, history=None, user_id="", session_id=""):
        self.events.append("answer_graph_query")
        self.calls.append(
            {
                "question": question,
                "history": history,
                "user_id": user_id,
                "session_id": session_id,
            }
        )
        return {"answer": self.answer}


# Captures outbound Telegram messages without calling Telegram.
class StubTelegramClient:
    def __init__(self, events=None):
        self.messages = []
        self.actions = []
        self.events = events if events is not None else []

    def send_message(self, chat_id, text, parse_mode=None):
        self.events.append("send_message")
        self.messages.append({"chat_id": chat_id, "text": text, "parse_mode": parse_mode})
        return {"ok": True}

    def send_chat_action(self, chat_id, action="typing"):
        self.events.append("send_chat_action")
        self.actions.append({"chat_id": chat_id, "action": action})
        return {"ok": True}


# Verifies that Telegram text messages are routed through graph chat.
def test_telegram_service_routes_text_message_to_graph_chat():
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
        {"chat_id": 12345, "text": "AUTH-SVC affects PAYMENTS-SVC.", "parse_mode": "HTML"}
    ]
    assert telegram_client.actions == [{"chat_id": 12345, "action": "typing"}]
    assert events == ["send_chat_action", "answer_graph_query", "send_message"]
    assert chat_service.calls[0]["question"] == "What is affected if AUTH-SVC is down?"
    assert chat_service.calls[0]["history"] == []
    assert chat_service.calls[0]["user_id"] == "telegram:67890"
    assert chat_service.calls[0]["session_id"]


# Verifies that Telegram command handling stays in the channel adapter.
def test_telegram_service_handles_start_command_without_graph_chat():
    chat_service = StubChatService()
    telegram_client = StubTelegramClient()
    service = TelegramBotService(chat_service=chat_service, telegram_client=telegram_client)

    result = service.handle_update({"message": {"text": "/start", "chat": {"id": 12345}}})

    assert result["status"] == "ok"
    assert chat_service.calls == []
    assert telegram_client.actions == []
    assert telegram_client.messages[0]["parse_mode"] is None
    assert "system dependency question" in telegram_client.messages[0]["text"]


# Verifies that non-text updates are ignored cleanly.
def test_telegram_service_ignores_update_without_text_message():
    service = TelegramBotService(chat_service=StubChatService(), telegram_client=StubTelegramClient())

    result = service.handle_update({"callback_query": {"id": "abc"}})

    assert result == {"status": "ignored", "reason": "update has no text message"}


def test_telegram_service_formats_markdown_for_telegram_html():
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
        "The <code>payment-app</code> may affect <b>order-app</b>.\n\n"
        "Check &lt;logs&gt; and &amp; metrics.\n"
        "* <b>payment-web</b>"
    )


def test_format_telegram_html_handles_mixed_inline_tokens_and_escaping():
    assert format_telegram_html("`payment-app` -> **order-app** & <web>") == (
        "<code>payment-app</code> -&gt; <b>order-app</b> &amp; &lt;web&gt;"
    )


def test_telegram_client_sends_parse_mode_payload(monkeypatch):
    calls = []

    class StubResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"ok": True}

    def fake_post(url, json=None, timeout=None):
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
    calls = []

    class StubResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"ok": True}

    def fake_post(url, json=None, timeout=None):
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

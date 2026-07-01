import re
from html import escape
from typing import Any
from uuid import NAMESPACE_URL, uuid5

from ..graph_chat import GraphChatService
from .telegram_client import TelegramBotClient


MAX_TELEGRAM_MESSAGE_LENGTH = 3900
TELEGRAM_PARSE_MODE = "HTML"


# Converts Telegram updates into existing graph-chat requests and replies.
class TelegramBotService:
    def __init__(
        self,
        chat_service: GraphChatService | None = None,
        telegram_client: TelegramBotClient | None = None,
    ):
        self.chat_service = chat_service or GraphChatService()
        self.telegram_client = telegram_client or TelegramBotClient()

    # Handles one Telegram webhook update.
    def handle_update(self, update: dict[str, Any]) -> dict[str, Any]:
        message = self._extract_message(update)
        if not message:
            return {"status": "ignored", "reason": "update has no text message"}

        text = str(message.get("text") or "").strip()
        chat_id = self._extract_chat_id(message)
        if not text or chat_id is None:
            return {"status": "ignored", "reason": "message has no chat id or text"}

        reply_text = self._build_command_reply(text)
        parse_mode = None
        if not reply_text:
            self.telegram_client.send_chat_action(chat_id, "typing")
            response = self.chat_service.answer_graph_query(
                text,
                history=[],
                user_id=self._build_user_id(message, chat_id),
                session_id=self._build_session_id(chat_id),
            )
            reply_text = self._format_chat_response(response)
            parse_mode = TELEGRAM_PARSE_MODE

        send_result = self.telegram_client.send_message(chat_id, reply_text, parse_mode=parse_mode)
        return {
            "status": "ok",
            "chatId": str(chat_id),
            "sent": bool(send_result.get("ok")),
            "sendResult": send_result,
        }

    def _extract_message(self, update: dict[str, Any]) -> dict[str, Any] | None:
        for key in ["message", "edited_message"]:
            value = update.get(key)
            if isinstance(value, dict) and str(value.get("text") or "").strip():
                return value
        return None

    def _extract_chat_id(self, message: dict[str, Any]) -> int | str | None:
        chat = message.get("chat")
        if not isinstance(chat, dict):
            return None
        chat_id = chat.get("id")
        return chat_id if chat_id is not None else None

    def _build_user_id(self, message: dict[str, Any], chat_id: int | str) -> str:
        sender = message.get("from") if isinstance(message.get("from"), dict) else {}
        sender_id = sender.get("id") or chat_id
        return f"telegram:{sender_id}"

    def _build_session_id(self, chat_id: int | str) -> str:
        return str(uuid5(NAMESPACE_URL, f"telegram-chat:{chat_id}"))

    def _build_command_reply(self, text: str) -> str:
        command = text.split()[0].lower()
        if command == "/start":
            return "Send me a system dependency question, for example: what is affected if AUTH-SVC is down?"
        if command == "/help":
            return "Ask dependency, impact, root-cause, or inventory questions. I will answer through the backend graph-chat workflow."
        return ""

    def _format_chat_response(self, response: dict[str, Any]) -> str:
        answer = str(response.get("answer") or response.get("message") or "").strip()
        if not answer:
            answer = "I could not produce an answer for that request."
        if len(answer) > MAX_TELEGRAM_MESSAGE_LENGTH:
            answer = answer[: MAX_TELEGRAM_MESSAGE_LENGTH - 3].rstrip() + "..."
        return format_telegram_html(answer)


def format_telegram_html(markdown: str) -> str:
    """Converts the small Markdown subset used by graph chat into Telegram-safe HTML."""
    text = str(markdown or "")
    parts = re.split(r"(`[^`\n]+`|\*\*[^*\n]+\*\*)", text)
    formatted = []
    for part in parts:
        if not part:
            continue
        if part.startswith("`") and part.endswith("`"):
            formatted.append(f"<code>{escape(part[1:-1])}</code>")
        elif part.startswith("**") and part.endswith("**"):
            formatted.append(f"<b>{escape(part[2:-2])}</b>")
        else:
            formatted.append(escape(part))
    return "".join(formatted)

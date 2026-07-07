import re
from html import escape
from typing import Any
from uuid import NAMESPACE_URL, uuid5

from ..graph_chat import GraphChatService
from .telegram_client import TelegramBotClient


MAX_TELEGRAM_MESSAGE_LENGTH = 3900
TELEGRAM_PARSE_MODE = "HTML"
SYSTEM_LIST_TOOLS = {"listAffectedSystems", "getSystemsByType", "listSystems"}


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
        answer = self._with_full_system_list(answer, response)
        answer = self._with_memory_write_status(answer, response)
        if len(answer) > MAX_TELEGRAM_MESSAGE_LENGTH:
            answer = answer[: MAX_TELEGRAM_MESSAGE_LENGTH - 3].rstrip() + "..."
        return format_telegram_html(answer)

    def _with_full_system_list(self, answer: str, response: dict[str, Any]) -> str:
        systems = self._system_list_from_response(response)
        if not systems:
            return answer

        normalized_answer = self._remove_incomplete_list_wording(answer)
        label = self._system_list_label(response)
        list_lines = [f"{index}. `{system_id}`" for index, system_id in enumerate(systems, start=1)]
        return f"{normalized_answer}\n\n{label} ({len(systems)}):\n" + "\n".join(list_lines)

    def _system_list_from_response(self, response: dict[str, Any]) -> list[str]:
        data = response.get("data")
        if not isinstance(data, list):
            return []
        if not self._has_system_list_tool(response):
            return []

        systems = []
        for item in data:
            system_id = str(item or "").strip()
            if system_id:
                systems.append(system_id)
        return list(dict.fromkeys(systems))

    def _has_system_list_tool(self, response: dict[str, Any]) -> bool:
        tool_trace = response.get("toolTrace")
        if not isinstance(tool_trace, list):
            return False
        return any(isinstance(item, dict) and item.get("tool") in SYSTEM_LIST_TOOLS for item in tool_trace)

    def _system_list_label(self, response: dict[str, Any]) -> str:
        tool_trace = response.get("toolTrace")
        if isinstance(tool_trace, list):
            for item in tool_trace:
                if isinstance(item, dict) and item.get("tool") == "listAffectedSystems":
                    return "Affected systems"
        return "Systems"

    def _remove_incomplete_list_wording(self, answer: str) -> str:
        return re.sub(
            r",?\s+and others not fully listed here",
            "; full list below",
            answer,
            flags=re.IGNORECASE,
        )

    def _with_memory_write_status(self, answer: str, response: dict[str, Any]) -> str:
        status_line = self._memory_write_status_line(response)
        if not status_line:
            return self._remove_unconfirmed_memory_write_claims(answer)
        return f"{answer}\n\n{status_line}"

    def _remove_unconfirmed_memory_write_claims(self, answer: str) -> str:
        return re.sub(
            r"\n*\s*This information has been saved to the shared team memory to assist with future troubleshooting\.?",
            "",
            str(answer or ""),
            flags=re.IGNORECASE,
        ).rstrip()

    def _memory_write_status_line(self, response: dict[str, Any]) -> str:
        write_results = response.get("memoryWriteResults")
        if isinstance(write_results, list):
            accepted = [item for item in write_results if isinstance(item, dict) and item.get("accepted")]
            rejected = [item for item in write_results if isinstance(item, dict) and not item.get("accepted")]
            if accepted:
                titles = self._memory_titles(accepted)
                return f"Memory queued for indexing: {', '.join(titles)}."
            if rejected:
                reason = str(rejected[0].get("reason") or "backend validation rejected the proposal").strip()
                return f"Memory was proposed but not stored: {reason}"

        queued_jobs = [
            item
            for item in response.get("memoryReferences") or []
            if isinstance(item, dict) and item.get("type") == "long_term_memory_job"
        ]
        if queued_jobs:
            titles = self._memory_titles(queued_jobs)
            return f"Memory queued for indexing: {', '.join(titles)}."
        return ""

    def _memory_titles(self, items: list[dict[str, Any]]) -> list[str]:
        titles = []
        for item in items:
            title = str(item.get("title") or item.get("memoryType") or "long-term memory").strip()
            if title:
                titles.append(f"`{title}`")
        return titles or ["`long-term memory`"]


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

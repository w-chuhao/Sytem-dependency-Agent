"""Service-layer logic for telegram service."""

import re
from html import escape
from typing import Any
from uuid import NAMESPACE_URL, uuid5

from ..graph_chat import GraphChatService, GraphToolRoutingPolicy
from .telegram_client import TelegramBotClient


MAX_TELEGRAM_MESSAGE_LENGTH = 3900
TELEGRAM_PARSE_MODE = "HTML"


# Converts Telegram updates into existing graph-chat requests and replies.
class TelegramBotService:
    """Encapsulates telegram bot service behavior."""
    def __init__(
        self,
        chat_service: GraphChatService | None = None,
        telegram_client: TelegramBotClient | None = None,
        routing_policy: GraphToolRoutingPolicy | None = None,
    ):
        """Internal helper for initialize the instance."""
        self.chat_service = chat_service or GraphChatService()
        self.telegram_client = telegram_client or TelegramBotClient()
        self.routing_policy = routing_policy or GraphToolRoutingPolicy()

    # Handles one Telegram webhook update.
    def handle_update(self, update: dict[str, Any]) -> dict[str, Any]:
        """Handle update."""
        message = self._extract_message(update)
        if not message:
            return {"status": "ignored", "reason": "update has no text message"}

        text = str(message.get("text") or "").strip()
        chat_id = self._extract_chat_id(message)
        if not text or chat_id is None:
            return {"status": "ignored", "reason": "message has no chat id or text"}

        reply_text = self._build_command_reply(text)
        parse_mode = None
        if not reply_text and self.routing_policy.has_generic_intent(text):
            reply_text = self._build_generic_reply()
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
        """Internal helper for extract message."""
        for key in ["message", "edited_message"]:
            value = update.get(key)
            if isinstance(value, dict) and str(value.get("text") or "").strip():
                return value
        return None

    def _extract_chat_id(self, message: dict[str, Any]) -> int | str | None:
        """Internal helper for extract chat id."""
        chat = message.get("chat")
        if not isinstance(chat, dict):
            return None
        chat_id = chat.get("id")
        return chat_id if chat_id is not None else None

    def _build_user_id(self, message: dict[str, Any], chat_id: int | str) -> str:
        """Internal helper for build user id."""
        sender = message.get("from") if isinstance(message.get("from"), dict) else {}
        sender_id = sender.get("id") or chat_id
        return f"telegram:{sender_id}"

    def _build_session_id(self, chat_id: int | str) -> str:
        """Internal helper for build session id."""
        return str(uuid5(NAMESPACE_URL, f"telegram-chat:{chat_id}"))

    def _build_command_reply(self, text: str) -> str:
        """Internal helper for build command reply."""
        command = text.split()[0].lower()
        if command == "/start":
            return "Send me a system dependency question, for example: what is affected if AUTH-SVC is down?"
        if command == "/help":
            return "Ask dependency, impact, root-cause, or inventory questions. I will answer through the backend graph-chat workflow."
        return ""

    def _build_generic_reply(self) -> str:
        """Internal helper for build generic reply."""
        return "Hello. Ask me about systems, dependencies, impact, or root causes."

    def _format_chat_response(self, response: dict[str, Any]) -> str:
        """Internal helper for format chat response."""
        answer = str(response.get("answer") or response.get("message") or "").strip()
        if not answer:
            answer = "I could not produce an answer for that request."
        answer = self._build_structured_chat_response(answer, response)
        answer = self._with_memory_write_status(answer, response)
        if len(answer) > MAX_TELEGRAM_MESSAGE_LENGTH:
            answer = answer[: MAX_TELEGRAM_MESSAGE_LENGTH - 3].rstrip() + "..."
        return format_telegram_html(answer)

    def _build_structured_chat_response(self, answer: str, response: dict[str, Any]) -> str:
        """Internal helper for build structured chat response."""
        summary = self._remove_unconfirmed_memory_write_claims(answer)
        result_section = self._format_result_section(response)
        if result_section:
            summary = self._remove_incomplete_list_wording(summary)

        sections = [self._format_section("Summary", summary)]
        if result_section:
            sections.append(self._format_section("Results", result_section))

        verification_section = self._format_verification_section(response)
        if verification_section:
            sections.append(verification_section)

        ai_explanation = str(response.get("aiExplanation") or "").strip()
        if ai_explanation:
            sections.append(self._format_section("AI explanation", ai_explanation))

        return "\n\n".join(section for section in sections if section.strip())

    def _format_section(self, title: str, body: str) -> str:
        """Internal helper for format section."""
        normalized_body = str(body or "").strip()
        if not normalized_body:
            return ""
        return f"**{title}**\n{normalized_body}"

    def _format_result_section(self, response: dict[str, Any]) -> str:
        """Internal helper for format result section."""
        data = response.get("data")
        if data is None:
            return ""

        if isinstance(data, list):
            if not data:
                return "No results returned."
            label = self._system_list_label(response)
            return self._format_numbered_values(label, data)

        if not isinstance(data, dict):
            return f"Result: `{data}`"

        if isinstance(data.get("nodes"), list):
            node_ids = [node.get("id") for node in data["nodes"] if isinstance(node, dict) and node.get("id")]
            if node_ids:
                return self._format_numbered_values("Systems", node_ids)

        if isinstance(data.get("edges"), list):
            return self._format_numbered_values("Edges", data["edges"])

        if isinstance(data.get("systems"), list):
            return self._format_numbered_values("Systems", data["systems"])

        count_items = [
            f"{self._humanize_key(key)}: `{value}`"
            for key, value in data.items()
            if isinstance(value, (int, float)) and not isinstance(value, bool)
        ]
        if count_items:
            return "\n".join(count_items)
        return ""

    def _format_numbered_values(self, label: str, values: list[Any]) -> str:
        """Internal helper for format numbered values."""
        lines = []
        for index, value in enumerate(values, start=1):
            rendered = self._format_result_value(value)
            if rendered:
                lines.append(f"{index}. {rendered}")
        if not lines:
            return ""
        return f"{label} ({len(lines)}):\n" + "\n".join(lines)

    def _format_result_value(self, value: Any) -> str:
        """Internal helper for format result value."""
        if isinstance(value, dict):
            edge_label = self._format_edge_label(value)
            if edge_label:
                return edge_label
            system_id = value.get("systemId") or value.get("id")
            if system_id:
                return f"`{system_id}`"
            return ""
        text = str(value or "").strip()
        return f"`{text}`" if text else ""

    def _format_edge_label(self, edge: dict[str, Any]) -> str:
        """Internal helper for format edge label."""
        source = edge.get("fromSystem") or edge.get("from") or edge.get("source")
        target = edge.get("toSystem") or edge.get("to") or edge.get("target")
        if not source or not target:
            return ""
        protocol = edge.get("protocol") or edge.get("relationshipType") or "AFFECTS"
        return f"`{source}` -> `{target}` via `{protocol}`"

    def _format_verification_section(self, response: dict[str, Any]) -> str:
        """Internal helper for format verification section."""
        verification = response.get("verification")
        if not isinstance(verification, dict):
            return ""

        status = str(verification.get("status") or "").strip()
        labels = {
            "approved": "Verified",
            "revised": "Revised by verifier",
            "unverified": "Verifier unavailable",
        }
        label = labels.get(status)
        if not label:
            return ""

        issues = verification.get("issues")
        issue_lines = []
        if isinstance(issues, list):
            issue_lines = [f"- {str(issue).strip()}" for issue in issues if str(issue).strip()]
        if not issue_lines:
            return f"**{label}**"
        return f"**{label}**\n" + "\n".join(issue_lines[:5])

    def _humanize_key(self, key: str) -> str:
        """Internal helper for humanize key."""
        normalized = re.sub(r"(?<!^)([A-Z])", r" \1", str(key or "")).replace("_", " ")
        return normalized.strip().capitalize() or "Result"

    def _system_list_label(self, response: dict[str, Any]) -> str:
        """Internal helper for system list label."""
        tool_trace = response.get("toolTrace")
        if isinstance(tool_trace, list):
            for item in tool_trace:
                if isinstance(item, dict) and item.get("tool") == "listAffectedSystems":
                    return "Affected systems"
        return "Systems"

    def _remove_incomplete_list_wording(self, answer: str) -> str:
        """Internal helper for remove incomplete list wording."""
        return re.sub(
            r",?\s+and others not fully listed here",
            "; full list below",
            answer,
            flags=re.IGNORECASE,
        )

    def _with_memory_write_status(self, answer: str, response: dict[str, Any]) -> str:
        """Internal helper for with memory write status."""
        status_line = self._memory_write_status_line(response)
        if not status_line:
            return self._remove_unconfirmed_memory_write_claims(answer)
        return f"{answer}\n\n{status_line}"

    def _remove_unconfirmed_memory_write_claims(self, answer: str) -> str:
        """Internal helper for remove unconfirmed memory write claims."""
        return re.sub(
            r"\n*\s*This information has been saved to the shared team memory to assist with future troubleshooting\.?",
            "",
            str(answer or ""),
            flags=re.IGNORECASE,
        ).rstrip()

    def _memory_write_status_line(self, response: dict[str, Any]) -> str:
        """Internal helper for memory write status line."""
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
        """Internal helper for memory titles."""
        titles = []
        for item in items:
            title = str(item.get("title") or item.get("memoryType") or "long-term memory").strip()
            if title:
                titles.append(f"`{title}`")
        return titles or ["`long-term memory`"]


def format_telegram_html(markdown: str) -> str:
    """Converts the small Markdown subset used by graph chat into Telegram-safe HTML."""
    text = str(markdown or "")
    return "\n".join(_format_telegram_html_line(line) for line in text.split("\n"))


def _format_telegram_html_line(line: str) -> str:
    """Internal helper for format telegram html line."""
    heading_match = re.match(r"^\s{0,3}#{1,6}\s+(.+?)\s*$", line)
    if heading_match:
        return f"<b>{_format_telegram_inline_html(heading_match.group(1))}</b>"
    return _format_telegram_inline_html(line)


def _format_telegram_inline_html(text: str) -> str:
    """Internal helper for format telegram inline html."""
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
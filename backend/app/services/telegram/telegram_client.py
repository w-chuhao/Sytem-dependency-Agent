"""Service-layer logic for telegram client."""

from typing import Any

import httpx


# Sends responses back to Telegram while keeping bot credentials out of routes.
class TelegramBotClient:
    """Encapsulates telegram bot client behavior."""
    def __init__(self, bot_token: str = "", api_base_url: str = "https://api.telegram.org"):
        """Internal helper for initialize the instance."""
        self.bot_token = str(bot_token or "").strip()
        self.api_base_url = api_base_url.rstrip("/")

    # Sends one Telegram message with optional Telegram parse mode.
    def send_message(self, chat_id: int | str, text: str, parse_mode: str | None = None) -> dict[str, Any]:
        """Perform send message."""
        if not self.is_configured:
            return {"ok": False, "skipped": True, "reason": "telegram bot token is not configured"}

        payload = {
            "chat_id": chat_id,
            "text": text,
            "disable_web_page_preview": True,
        }
        if parse_mode:
            payload["parse_mode"] = parse_mode

        response = httpx.post(
            f"{self.api_base_url}/bot{self.bot_token}/sendMessage",
            json=payload,
            timeout=10,
        )
        response.raise_for_status()
        return response.json()

    # Shows Telegram's native transient typing indicator while work is running.
    def send_chat_action(self, chat_id: int | str, action: str = "typing") -> dict[str, Any]:
        """Perform send chat action."""
        if not self.is_configured:
            return {"ok": False, "skipped": True, "reason": "telegram bot token is not configured"}

        response = httpx.post(
            f"{self.api_base_url}/bot{self.bot_token}/sendChatAction",
            json={
                "chat_id": chat_id,
                "action": action,
            },
            timeout=10,
        )
        response.raise_for_status()
        return response.json()

    # Removes any registered webhook so local polling can receive updates.
    def delete_webhook(self) -> dict[str, Any]:
        """Perform delete webhook."""
        if not self.is_configured:
            return {"ok": False, "skipped": True, "reason": "telegram bot token is not configured"}

        response = httpx.post(f"{self.api_base_url}/bot{self.bot_token}/deleteWebhook", timeout=10)
        response.raise_for_status()
        return response.json()

    # Fetches pending bot updates for local polling mode.
    def get_updates(self, offset: int | None = None, timeout: int = 25) -> list[dict[str, Any]]:
        """Return updates."""
        if not self.is_configured:
            return []

        payload: dict[str, Any] = {
            "timeout": max(1, int(timeout)),
            "allowed_updates": ["message", "edited_message"],
        }
        if offset is not None:
            payload["offset"] = offset

        response = httpx.post(
            f"{self.api_base_url}/bot{self.bot_token}/getUpdates",
            json=payload,
            timeout=max(5, int(timeout) + 5),
        )
        response.raise_for_status()
        body = response.json()
        if not body.get("ok"):
            return []
        result = body.get("result")
        return result if isinstance(result, list) else []

    @property
    def is_configured(self) -> bool:
        """Perform is configured."""
        return bool(self.bot_token and not self.bot_token.startswith("DUMMY_"))
"""Service-layer logic for telegram polling worker."""

import time
from typing import Any

from .telegram_client import TelegramBotClient
from .telegram_service import TelegramBotService


# Polls Telegram for local development without requiring a public webhook URL.
class TelegramPollingWorker:
    """Encapsulates telegram polling worker behavior."""
    def __init__(
        self,
        telegram_client: TelegramBotClient,
        telegram_service: TelegramBotService,
        poll_timeout_seconds: int = 25,
        retry_delay_seconds: int = 5,
    ):
        """Internal helper for initialize the instance."""
        self.telegram_client = telegram_client
        self.telegram_service = telegram_service
        self.poll_timeout_seconds = max(1, int(poll_timeout_seconds))
        self.retry_delay_seconds = max(1, int(retry_delay_seconds))
        self.next_update_id: int | None = None

    # Runs until interrupted by Ctrl+C or the process manager.
    def run_forever(self) -> None:
        """Perform run forever."""
        if not self.telegram_client.is_configured:
            raise ValueError("TELEGRAM_BOT_TOKEN must be set before polling can start.")

        self.telegram_client.delete_webhook()
        print("[TelegramPolling] started. Press Ctrl+C to stop.")
        while True:
            try:
                for update in self.poll_once():
                    print("[TelegramPolling] handled update:", update)
            except KeyboardInterrupt:
                print("[TelegramPolling] stopped.")
                return
            except Exception as error:
                print("[TelegramPolling] error:", str(error))
                time.sleep(self.retry_delay_seconds)

    # Handles one getUpdates request and returns compact processing results.
    def poll_once(self) -> list[dict[str, Any]]:
        """Perform poll once."""
        updates = self.telegram_client.get_updates(
            offset=self.next_update_id,
            timeout=self.poll_timeout_seconds,
        )
        results = []
        for update in updates:
            update_id = update.get("update_id")
            if isinstance(update_id, int):
                self.next_update_id = update_id + 1
            results.append(self.telegram_service.handle_update(update))
        return results
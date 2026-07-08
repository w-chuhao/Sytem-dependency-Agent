"""Application module for telegram polling."""

from .core.config import get_settings
from .services.graph_chat import GraphChatService
from .services.telegram import TelegramBotClient, TelegramBotService, TelegramPollingWorker


# Starts the local Telegram polling worker.
def main() -> None:
    """Perform main."""
    settings = get_settings()
    telegram_client = TelegramBotClient(settings.telegram_bot_token)
    telegram_service = TelegramBotService(
        chat_service=GraphChatService(),
        telegram_client=telegram_client,
    )
    TelegramPollingWorker(
        telegram_client=telegram_client,
        telegram_service=telegram_service,
    ).run_forever()


if __name__ == "__main__":
    main()
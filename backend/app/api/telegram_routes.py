from functools import lru_cache
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from ..core.config import get_settings
from ..services.graph_chat import GraphChatService
from ..services.telegram import TelegramBotClient, TelegramBotService


# Builds the Telegram webhook service dependency.
@lru_cache
def get_telegram_service() -> TelegramBotService:
    settings = get_settings()
    return TelegramBotService(
        chat_service=GraphChatService(),
        telegram_client=TelegramBotClient(settings.telegram_bot_token),
    )


router = APIRouter(prefix="/api/telegram")


# Receives Telegram webhook updates and delegates message handling to the service layer.
@router.post("/webhook")
def telegram_webhook(
    update: dict[str, Any],
    service: TelegramBotService = Depends(get_telegram_service),
) -> dict[str, Any]:
    if not isinstance(update, dict):
        raise HTTPException(status_code=400, detail="Telegram update payload is required.")

    try:
        return service.handle_update(update)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

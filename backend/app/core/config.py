from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[2]


# Holds runtime configuration loaded from environment variables.
class Settings(BaseSettings):
    neo4j_uri: str = ""
    neo4j_user: str = ""
    neo4j_password: str = ""
    postgres_dsn: str = ""
    port: int = 8000
    ai_model_api_key: str = Field(
        default="",
        validation_alias=AliasChoices("AI_MODEL_API_KEY", "GEMINI_API_KEY"),
    )
    ai_model_name: str = Field(
        default="gemini-3.1-flash-lite",
        validation_alias=AliasChoices("AI_MODEL_NAME", "GEMINI_MODEL"),
    )
    ai_verifier_model: str = Field(
        default="gemini-2.5-flash-lite",
        validation_alias=AliasChoices("AI_VERIFIER_MODEL", "GEMINI_VERIFIER_MODEL"),
    )
    ai_embedding_model: str = Field(
        default="text-embedding-004",
        validation_alias=AliasChoices("AI_EMBEDDING_MODEL", "GEMINI_EMBEDDING_MODEL"),
    )
    ai_embedding_dimensions: int = Field(default=768, validation_alias=AliasChoices("AI_EMBEDDING_DIMENSIONS"))
    telegram_bot_token: str = ""
    system_candidate_pool_limit: int = 40

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


# Returns the cached application settings instance.
@lru_cache
def get_settings() -> Settings:
    return Settings()

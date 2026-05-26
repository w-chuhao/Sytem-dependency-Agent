from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[2]


# Holds runtime configuration loaded from environment variables.
class Settings(BaseSettings):
    neo4j_uri: str = ""
    neo4j_user: str = ""
    neo4j_password: str = ""
    port: int = 8000
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.1-flash-lite"
    gemini_verifier_model: str = "gemini-2.5-flash-lite"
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

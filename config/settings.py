from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_env: Literal["development", "testing", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5-coder:7b"
    ollama_timeout_seconds: int = Field(default=180, ge=1, le=900)

    max_diff_chars: int = Field(default=30_000, ge=1_000, le=500_000)
    max_files_per_review: int = Field(default=50, ge=1, le=500)

    github_token: str | None = None
    github_owner: str | None = None
    github_repository: str | None = None

@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
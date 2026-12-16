from functools import lru_cache
from typing import Literal
from urllib.parse import urlparse

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # General application settings
    app_env: Literal["development", "testing", "production"] = "development"

    log_level: Literal[
        "DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"
    ] = "INFO"

    # Ollama configuration
    ollama_base_url: str = "http://localhost:11434"

    ollama_model: str = "qwen2.5-coder:7b"

    ollama_timeout_seconds: int = Field(
        default=180,
        ge=1,
        le=900,
    )

    # Pull request review limits
    max_diff_chars: int = Field(
        default=30_000,
        ge=1_000,
        le=500_000,
    )

    max_files_per_review: int = Field(
        default=50,
        ge=1,
        le=500,
    )

    # GitHub configuration
    github_token: str | None = None

    github_owner: str | None = None

    github_repository: str | None = None

    @field_validator("ollama_base_url")
    @classmethod
    def validate_ollama_base_url(cls, value: str) -> str:

        parsed = urlparse(value)

        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError(
                "ollama_base_url must be a valid HTTP or HTTPS URL"
            )

        return value.rstrip("/")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return one cached Settings instance for the application."""

    return Settings()
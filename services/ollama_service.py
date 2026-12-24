import logging
from typing import Any

import httpx

from config.settings import Settings, get_settings

logger = logging.getLogger(__name__)


class OllamaServiceError(Exception):
    """Raised when communication with Ollama fails."""


class OllamaService:
    """Handles communication with the local Ollama API."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self.client = httpx.AsyncClient(
            base_url=self.settings.ollama_base_url.rstrip("/"),
            timeout=self.settings.ollama_timeout_seconds,
        )

    async def close(self) -> None:
        """Close the HTTP client."""
        await self.client.aclose()

    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Send a prompt to Ollama and return its response."""

        payload = {
            "model": self.settings.ollama_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "format": "json",
            "stream": False,
            "options": {"temperature": 0.1},
        }

        try:
            response = await self.client.post("/api/chat", json=payload)
            response.raise_for_status()

            data: dict[str, Any] = response.json()
            content = data.get("message", {}).get("content")

            if not content:
                raise OllamaServiceError("Ollama returned an empty response.")

            logger.info(
                "Received response from Ollama using model %s",
                self.settings.ollama_model,
            )
            return content

        except httpx.TimeoutException as exc:
            raise OllamaServiceError("Ollama request timed out.") from exc
        except httpx.HTTPStatusError as exc:
            raise OllamaServiceError(
                f"Ollama returned HTTP {exc.response.status_code}."
            ) from exc
        except httpx.RequestError as exc:
            raise OllamaServiceError(
                f"Could not connect to Ollama: {exc}"
            ) from exc
        except ValueError as exc:
            raise OllamaServiceError("Ollama returned invalid JSON.") from exc
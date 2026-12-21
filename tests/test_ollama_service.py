
import httpx
import pytest
import respx

from config.settings import Settings
from services.ollama_service import OllamaService, OllamaServiceError


@pytest.fixture
def settings():
    return Settings(
        _env_file=None,
        app_env="testing",
        ollama_base_url="http://localhost:11434",
        ollama_model="qwen2.5-coder:7b",
        ollama_timeout_seconds=180,
    )


@pytest.mark.asyncio
@respx.mock
async def test_generate_returns_model_response(settings):
    route = respx.post("http://localhost:11434/api/chat").mock(
        return_value=httpx.Response(
            200,
            json={"message": {"role": "assistant", "content": '{"summary": "Looks good", "findings": []}'}},
        )
    )

    service = OllamaService(settings)
    try:
        result = await service.generate(
            system_prompt="You are a code reviewer.",
            user_prompt="Review this code.",
        )
        assert result == '{"summary": "Looks good", "findings": []}'
        assert route.called
    finally:
        await service.close()


@pytest.mark.asyncio
@respx.mock
async def test_generate_handles_connection_error(settings):
    respx.post("http://localhost:11434/api/chat").mock(
        side_effect=httpx.ConnectError("Connection refused")
    )

    service = OllamaService(settings)
    try:
        with pytest.raises(OllamaServiceError):
            await service.generate("System prompt", "User prompt")
    finally:
        await service.close()


@pytest.mark.asyncio
@respx.mock
async def test_generate_rejects_empty_response(settings):
    respx.post("http://localhost:11434/api/chat").mock(
        return_value=httpx.Response(200, json={"message": {"content": ""}})
    )

    service = OllamaService(settings)
    try:
        with pytest.raises(OllamaServiceError):
            await service.generate("System prompt", "User prompt")
    finally:
        await service.close()

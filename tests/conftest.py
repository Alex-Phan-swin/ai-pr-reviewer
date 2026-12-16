import pytest

from config.settings import Settings


@pytest.fixture
def test_settings() -> Settings:

    return Settings(
        app_env="testing",
        ollama_base_url="http://localhost:11434",
        ollama_model="qwen2.5-coder:7b",
    )

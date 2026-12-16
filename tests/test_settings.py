import pytest
from pydantic import ValidationError

from config.settings import Settings


def test_default_ollama_model():

    settings = Settings()

    assert settings.ollama_model == "qwen2.5-coder:7b"


def test_default_ollama_url():

    settings = Settings()

    assert settings.ollama_base_url == "http://localhost:11434"


def test_ollama_url_trailing_slash_is_removed():

    settings = Settings(
        ollama_base_url="http://localhost:11434/"
    )

    assert settings.ollama_base_url == "http://localhost:11434"


@pytest.mark.parametrize(
    "url",
    [
        "localhost:11434",
        "ftp://localhost:11434",
        "",
    ],
)
def test_invalid_ollama_url_is_rejected(url):

    with pytest.raises(ValidationError):

        Settings(ollama_base_url=url)


def test_timeout_must_be_within_configured_range():

    with pytest.raises(ValidationError):

        Settings(ollama_timeout_seconds=0)


def test_environment_must_be_supported():

    with pytest.raises(ValidationError):

        Settings(app_env="staging")
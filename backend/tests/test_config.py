"""Unit tests for FinAssist AI environment configuration."""

import pytest
from pydantic import ValidationError

from backend.app.core.config import Settings, get_settings


@pytest.fixture(autouse=True)
def isolate_environment(monkeypatch):
    """Prevent local environment variables from affecting tests."""

    for field_name in Settings.model_fields:
        monkeypatch.delenv(field_name.upper(), raising=False)
        monkeypatch.delenv(field_name.lower(), raising=False)

    get_settings.cache_clear()

    yield

    get_settings.cache_clear()


def test_default_application_settings():
    """Verify default application configuration."""

    settings = Settings(_env_file=None)

    assert settings.app_name == "FinAssist AI"
    assert settings.app_env == "development"
    assert settings.app_debug is False
    assert settings.log_level == "INFO"


def test_default_rag_settings():
    """Verify default RAG configuration."""

    settings = Settings(_env_file=None)

    assert settings.rag_top_k == 5
    assert settings.rag_chunk_size == 1000
    assert settings.rag_chunk_overlap == 200


def test_environment_variable_override(monkeypatch):
    """Verify environment variables override default settings."""

    monkeypatch.setenv("APP_NAME", "FinAssist AI Test")
    monkeypatch.setenv("APP_ENV", "testing")

    settings = Settings(_env_file=None)

    assert settings.app_name == "FinAssist AI Test"
    assert settings.app_env == "testing"


def test_invalid_application_environment():
    """Reject unsupported application environments."""

    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="invalid",
        )


@pytest.mark.parametrize("top_k", [0, -1, 21])
def test_invalid_rag_top_k(top_k):
    """Reject retrieval values outside the permitted range."""

    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            rag_top_k=top_k,
        )


def test_invalid_chunk_overlap():
    """Reject overlap equal to or greater than chunk size."""

    with pytest.raises(
        ValidationError,
        match="RAG chunk overlap must be smaller",
    ):
        Settings(
            _env_file=None,
            rag_chunk_size=1000,
            rag_chunk_overlap=1000,
        )


def test_production_debug_mode_is_rejected():
    """Prevent debug mode from being enabled in production."""

    with pytest.raises(
        ValidationError,
        match="Debug mode must be disabled",
    ):
        Settings(
            _env_file=None,
            app_env="production",
            app_debug=True,
        )


def test_api_key_is_masked():
    """Ensure sensitive API keys are masked in representations."""

    fake_key = "test-key-not-a-real-secret"

    settings = Settings(
        _env_file=None,
        azure_openai_api_key=fake_key,
    )

    assert settings.azure_openai_api_key is not None
    assert fake_key not in str(settings)
    assert fake_key not in repr(settings)
    assert (
        settings.azure_openai_api_key.get_secret_value()
        == fake_key
    )


def test_default_responsible_ai_settings():
    """Verify responsible AI settings are enabled by default."""

    settings = Settings(_env_file=None)

    assert settings.enable_content_filtering is True
    assert settings.enable_source_citations is True


def test_settings_are_cached(monkeypatch):
    """Verify the settings factory reuses its cached instance."""

    monkeypatch.setenv("APP_ENV", "testing")
    monkeypatch.setenv("APP_DEBUG", "false")
    monkeypatch.setenv("RAG_CHUNK_SIZE", "1000")
    monkeypatch.setenv("RAG_CHUNK_OVERLAP", "200")

    first = get_settings()
    second = get_settings()

    assert first is second
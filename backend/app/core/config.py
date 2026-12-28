"""Centralised environment configuration for FinAssist AI."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        env_ignore_empty=True,
    )

    # Application configuration
    app_name: str = "FinAssist AI"
    app_env: Literal[
        "development", "testing", "staging", "production"
    ] = "development"
    app_debug: bool = False
    log_level: Literal[
        "DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"
    ] = "INFO"

    # Azure OpenAI configuration
    azure_openai_endpoint: str | None = None
    azure_openai_api_key: SecretStr | None = None
    azure_openai_api_version: str | None = None
    azure_openai_chat_deployment: str | None = None
    azure_openai_embedding_deployment: str | None = None

    # Azure AI Search configuration
    azure_search_endpoint: str | None = None
    azure_search_api_key: SecretStr | None = None
    azure_search_index_name: str = "finassist-documents"

    # Azure Document Intelligence configuration
    azure_document_intelligence_endpoint: str | None = None
    azure_document_intelligence_api_key: SecretStr | None = None

    # Azure Storage configuration
    azure_storage_account_url: str | None = None
    azure_storage_container_name: str = "documents"

    # Retrieval-Augmented Generation configuration
    rag_top_k: int = Field(default=5, ge=1, le=20)
    rag_chunk_size: int = Field(default=1000, ge=100, le=10000)
    rag_chunk_overlap: int = Field(default=200, ge=0)

    # Responsible AI configuration
    enable_content_filtering: bool = True
    enable_source_citations: bool = True

    @model_validator(mode="after")
    def validate_configuration(self) -> "Settings":
        """Validate relationships between configuration values."""

        if self.rag_chunk_overlap >= self.rag_chunk_size:
            raise ValueError(
                "RAG chunk overlap must be smaller than chunk size."
            )

        if self.app_env == "production" and self.app_debug:
            raise ValueError(
                "Debug mode must be disabled in production."
            )

        return self


@lru_cache
def get_settings() -> Settings:
    """Return a cached application settings instance."""

    return Settings()
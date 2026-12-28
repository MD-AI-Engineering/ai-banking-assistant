
"""Dependency providers for the FinAssist AI API."""

from backend.app.services.assistant_service import AssistantService


def get_assistant_service() -> AssistantService:
    """Provide an assistant service instance."""

    return AssistantService()

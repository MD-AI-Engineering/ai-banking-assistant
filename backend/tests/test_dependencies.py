
"""Dependency injection tests for FinAssist AI."""

from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from backend.app.api.dependencies import get_assistant_service
from backend.app.main import app
from backend.app.schemas.assistant import QuestionRequest, QuestionResponse
from backend.app.services.assistant_service import AssistantService


@pytest.fixture
def mock_service():
    """Provide a mock assistant service."""

    service = Mock(spec=AssistantService)

    service.process_question.return_value = QuestionResponse(
        answer="Mock banking assistant response",
        sources=[],
    )

    return service


@pytest.fixture
def client(mock_service):
    """Provide a test client with an overridden dependency."""

    app.dependency_overrides[get_assistant_service] = (
        lambda: mock_service
    )

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(
            get_assistant_service,
            None,
        )


def test_dependency_returns_assistant_service():
    """Verify that the provider returns the correct service."""

    service = get_assistant_service()

    assert isinstance(service, AssistantService)


def test_dependency_creates_independent_instances():
    """Verify that separate provider calls create new instances."""

    first_service = get_assistant_service()
    second_service = get_assistant_service()

    assert first_service is not second_service


def test_api_uses_overridden_service(client):
    """Verify that the API uses the injected mock service."""

    response = client.post(
        "/ask",
        json={"question": "What is a savings account?"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "answer": "Mock banking assistant response",
        "sources": [],
    }


def test_api_passes_validated_request(client, mock_service):
    """Verify that the service receives a validated request."""

    client.post(
        "/ask",
        json={"question": "What is a credit card?"},
    )

    mock_service.process_question.assert_called_once_with(
        QuestionRequest(question="What is a credit card?")
    )


def test_api_passes_trimmed_question(client, mock_service):
    """Verify that whitespace is removed before processing."""

    response = client.post(
        "/ask",
        json={"question": "   What is a loan?   "},
    )

    assert response.status_code == 200

    mock_service.process_question.assert_called_once_with(
        QuestionRequest(question="What is a loan?")
    )


@pytest.mark.parametrize(
    "payload",
    [
        {"question": ""},
        {"question": "   "},
        {},
        {"question": 123},
        {"question": "Valid question", "admin": True},
    ],
)
def test_invalid_request_does_not_call_service(
    client,
    mock_service,
    payload,
):
    """Verify that invalid requests never execute business logic."""

    response = client.post("/ask", json=payload)

    assert response.status_code == 422
    mock_service.process_question.assert_not_called()


def test_health_endpoint_does_not_call_assistant(
    client,
    mock_service,
):
    """Verify that health checks do not execute assistant logic."""

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

    mock_service.process_question.assert_not_called()

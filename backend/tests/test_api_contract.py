
"""API contract tests for FinAssist AI."""

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.schemas.assistant import QuestionResponse
from backend.app.schemas.error import ErrorResponse


@pytest.fixture
def client():
    """Provide an application test client."""

    with TestClient(app) as test_client:
        yield test_client


def test_health_response_contract(client):
    """Verify the public health response contract."""

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_response_content_type(client):
    """Verify the health response media type."""

    response = client.get("/health")

    assert response.headers["content-type"] == "application/json"


def test_assistant_success_response_contract(client):
    """Verify the public assistant response structure."""

    response = client.post(
        "/ask",
        json={"question": "What is compound interest?"},
    )

    assert response.status_code == 200
    assert set(response.json()) == {"answer", "sources"}


def test_assistant_response_matches_schema(client):
    """Verify compatibility with the assistant response schema."""

    response = client.post(
        "/ask",
        json={"question": "What is a savings account?"},
    )

    assert response.status_code == 200

    validated = QuestionResponse.model_validate(response.json())

    assert validated.model_dump(mode="json") == response.json()


def test_assistant_response_content_type(client):
    """Verify the assistant response media type."""

    response = client.post(
        "/ask",
        json={"question": "What is a home loan?"},
    )

    assert response.headers["content-type"] == "application/json"


def test_assistant_answer_is_string(client):
    """Verify the answer field data type."""

    response = client.post(
        "/ask",
        json={"question": "What is a credit card?"},
    )

    assert response.status_code == 200
    assert isinstance(response.json()["answer"], str)
    assert response.json()["answer"]


def test_assistant_sources_are_list(client):
    """Verify the sources field data type."""

    response = client.post(
        "/ask",
        json={"question": "What is a fixed deposit?"},
    )

    assert response.status_code == 200
    assert isinstance(response.json()["sources"], list)


@pytest.mark.parametrize(
    "question",
    [
        "A",
        "What is compound interest?",
        "What is the meaning of interest?",
        "What is a savings account?",
        "Explain a fixed deposit.",
        "How does a home loan work?",
    ],
)
def test_valid_question_contract(client, question):
    """Verify the contract across valid questions."""

    response = client.post(
        "/ask",
        json={"question": question},
    )

    assert response.status_code == 200
    assert set(response.json()) == {"answer", "sources"}


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"question": ""},
        {"question": "   "},
        {"question": None},
        {"question": 123},
        {"question": True},
        {"question": []},
        {"question": {}},
        {"question": "Valid question", "admin": True},
    ],
)
def test_invalid_request_error_contract(client, payload):
    """Verify the standard validation error contract."""

    response = client.post("/ask", json=payload)

    assert response.status_code == 422

    validated = ErrorResponse.model_validate(response.json())

    assert validated.error.code == "VALIDATION_ERROR"
    assert validated.model_dump(mode="json") == response.json()


def test_error_response_content_type(client):
    """Verify the error response media type."""

    response = client.post("/ask", json={})

    assert response.status_code == 422
    assert response.headers["content-type"] == "application/json"


def test_not_found_response_contract(client):
    """Verify the missing resource response contract."""

    response = client.get("/nonexistent")

    assert response.status_code == 404

    validated = ErrorResponse.model_validate(response.json())

    assert validated.error.code == "RESOURCE_NOT_FOUND"


def test_method_not_allowed_response_contract(client):
    """Verify the unsupported method response contract."""

    response = client.get("/ask")

    assert response.status_code == 405
    assert response.headers["allow"] == "POST"

    validated = ErrorResponse.model_validate(response.json())

    assert validated.error.code == "METHOD_NOT_ALLOWED"


def test_application_recovers_after_invalid_request(client):
    """Verify that invalid requests do not disrupt valid requests."""

    invalid_response = client.post("/ask", json={})

    assert invalid_response.status_code == 422

    valid_response = client.post(
        "/ask",
        json={"question": "What is compound interest?"},
    )

    assert valid_response.status_code == 200
    assert set(valid_response.json()) == {"answer", "sources"}


def test_health_remains_available_after_api_errors(client):
    """Verify health availability following API errors."""

    assert client.get("/nonexistent").status_code == 404
    assert client.get("/ask").status_code == 405
    assert client.post("/ask", json={}).status_code == 422

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

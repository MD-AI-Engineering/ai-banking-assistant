
"""Integration tests for FinAssist AI exception handling."""

from unittest.mock import Mock

import pytest
from fastapi.exceptions import RequestValidationError
from fastapi.testclient import TestClient

from backend.app.api.dependencies import get_assistant_service
from backend.app.core.exception_handlers import (
    application_exception_handler,
    unexpected_exception_handler,
    validation_exception_handler,
)
from backend.app.core.exceptions import (
    BadRequestError,
    FinAssistError,
    RateLimitError,
    ResourceNotFoundError,
    ServiceUnavailableError,
)
from backend.app.main import app
from backend.app.schemas.assistant import QuestionResponse
from backend.app.services.assistant_service import AssistantService

VALID_REQUEST = {
    "question": "What is compound interest?",
}

VALIDATION_RESPONSE = {
    "error": {
        "code": "VALIDATION_ERROR",
        "message": "The request contains invalid information.",
    },
}

EXCEPTION_CASES = [
    (
        BadRequestError,
        400,
        "BAD_REQUEST",
        "The request could not be processed.",
    ),
    (
        ResourceNotFoundError,
        404,
        "RESOURCE_NOT_FOUND",
        "The requested resource was not found.",
    ),
    (
        RateLimitError,
        429,
        "RATE_LIMIT_EXCEEDED",
        "Too many requests. Please try again later.",
    ),
    (
        FinAssistError,
        500,
        "INTERNAL_SERVER_ERROR",
        "An unexpected application error occurred.",
    ),
    (
        ServiceUnavailableError,
        503,
        "SERVICE_UNAVAILABLE",
        "The service is temporarily unavailable.",
    ),
]


@pytest.fixture
def mock_service():
    """Provide a mocked assistant service."""

    service = Mock(spec=AssistantService)

    service.process_question.return_value = QuestionResponse(
        answer="Mock banking assistant response.",
        sources=[],
    )

    return service


@pytest.fixture
def client(mock_service):
    """Provide a test client with an overridden service."""

    previous_overrides = app.dependency_overrides.copy()

    app.dependency_overrides[get_assistant_service] = (
        lambda: mock_service
    )

    try:
        with TestClient(
            app,
            raise_server_exceptions=False,
        ) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous_overrides)


@pytest.mark.parametrize(
    "exception_class,handler",
    [
        (FinAssistError, application_exception_handler),
        (RequestValidationError, validation_exception_handler),
        (Exception, unexpected_exception_handler),
    ],
)
def test_exception_handler_registration(
    exception_class,
    handler,
):
    """Verify that the expected handlers are registered."""

    assert app.exception_handlers[exception_class] is handler


@pytest.mark.parametrize(
    "exception_class,status_code,error_code,message",
    EXCEPTION_CASES,
)
def test_application_exception_http_response(
    client,
    mock_service,
    exception_class,
    status_code,
    error_code,
    message,
):
    """Verify application exceptions through HTTP requests."""

    mock_service.process_question.side_effect = exception_class()

    response = client.post(
        "/ask",
        json=VALID_REQUEST,
    )

    assert response.status_code == status_code

    assert response.json() == {
        "error": {
            "code": error_code,
            "message": message,
        },
    }

    assert response.headers["content-type"] == "application/json"

    mock_service.process_question.assert_called_once()


@pytest.mark.parametrize(
    "payload",
    [
        {"question": ""},
        {},
        {"question": 123},
        {"question": "   "},
        {
            "question": "What is a savings account?",
            "private_data": "SYNTHETIC_SECRET_FOR_TESTING",
        },
    ],
)
def test_invalid_request_http_response(
    client,
    mock_service,
    payload,
):
    """Verify the standardised request validation response."""

    response = client.post(
        "/ask",
        json=payload,
    )

    assert response.status_code == 422
    assert response.json() == VALIDATION_RESPONSE

    mock_service.process_question.assert_not_called()


def test_malformed_json_http_response(
    client,
    mock_service,
):
    """Verify that malformed JSON is handled correctly."""

    response = client.post(
        "/ask",
        content='{"question":',
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422
    assert response.json() == VALIDATION_RESPONSE

    mock_service.process_question.assert_not_called()


@pytest.mark.parametrize(
    "exception_class",
    [
        RuntimeError,
        ValueError,
        TypeError,
        ConnectionError,
    ],
)
def test_unexpected_exception_http_response(
    client,
    mock_service,
    exception_class,
):
    """Verify controlled HTTP 500 responses."""

    mock_service.process_question.side_effect = exception_class(
        "SYNTHETIC_INTERNAL_FAILURE",
    )

    response = client.post(
        "/ask",
        json=VALID_REQUEST,
    )

    assert response.status_code == 500

    assert response.json() == {
        "error": {
            "code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected application error occurred.",
        },
    }

    assert "SYNTHETIC_INTERNAL_FAILURE" not in response.text


def test_successful_request_after_registration(
    client,
    mock_service,
):
    """Verify that successful requests remain unaffected."""

    response = client.post(
        "/ask",
        json=VALID_REQUEST,
    )

    assert response.status_code == 200

    assert response.json() == {
        "answer": "Mock banking assistant response.",
        "sources": [],
    }

    mock_service.process_question.assert_called_once()


def test_health_endpoint_after_service_failure(
    client,
    mock_service,
):
    """Verify that a service failure does not stop the API."""

    mock_service.process_question.side_effect = (
        ServiceUnavailableError()
    )

    failed_response = client.post(
        "/ask",
        json=VALID_REQUEST,
    )

    assert failed_response.status_code == 503

    health_response = client.get("/health")

    assert health_response.status_code == 200
    assert health_response.json() == {"status": "ok"}


def test_successful_request_after_service_failure(
    client,
    mock_service,
):
    """Verify recovery after a temporary service failure."""

    mock_service.process_question.side_effect = (
        ServiceUnavailableError()
    )

    failed_response = client.post(
        "/ask",
        json=VALID_REQUEST,
    )

    assert failed_response.status_code == 503

    mock_service.process_question.side_effect = None

    recovered_response = client.post(
        "/ask",
        json=VALID_REQUEST,
    )

    assert recovered_response.status_code == 200

    assert recovered_response.json() == {
        "answer": "Mock banking assistant response.",
        "sources": [],
    }

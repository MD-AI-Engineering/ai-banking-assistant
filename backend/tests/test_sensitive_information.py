
"""Security regression tests for sensitive information exposure."""

from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from backend.app.api.dependencies import get_assistant_service
from backend.app.core.exceptions import (
    BadRequestError,
    FinAssistError,
    RateLimitError,
    ResourceNotFoundError,
    ServiceUnavailableError,
)
from backend.app.main import app
from backend.app.services.assistant_service import AssistantService

VALID_REQUEST = {
    "question": "What is compound interest?",
}

SENSITIVE_VALUES = [
    "SYNTHETIC_AZURE_API_KEY_12345",
    "SYNTHETIC_ACCOUNT_NUMBER_987654321",
    "SYNTHETIC_CUSTOMER_ID_123456789",
    "SYNTHETIC_DATABASE_PASSWORD_123",
    "SYNTHETIC_BEARER_TOKEN_456",
    "SYNTHETIC_CUSTOMER_EMAIL@example.invalid",
    "C:/internal/synthetic/private/config.py",
    "SYNTHETIC_CONNECTION_STRING_789",
]

APPLICATION_EXCEPTIONS = [
    BadRequestError,
    ResourceNotFoundError,
    RateLimitError,
    FinAssistError,
    ServiceUnavailableError,
]


@pytest.fixture
def mock_service():
    """Provide a mocked assistant service."""

    return Mock(spec=AssistantService)


@pytest.fixture
def client(mock_service):
    """Provide a client with an overridden assistant service."""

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


@pytest.mark.parametrize("sensitive_value", SENSITIVE_VALUES)
def test_unexpected_exception_does_not_expose_sensitive_data(
    client,
    mock_service,
    sensitive_value,
):
    """Verify that unexpected failures hide confidential data."""

    mock_service.process_question.side_effect = RuntimeError(
        f"Internal failure: {sensitive_value}"
    )

    response = client.post(
        "/ask",
        json=VALID_REQUEST,
    )

    assert response.status_code == 500

    assert sensitive_value not in response.text

    assert response.json() == {
        "error": {
            "code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected application error occurred.",
        },
    }


@pytest.mark.parametrize(
    "exception_class",
    APPLICATION_EXCEPTIONS,
)
@pytest.mark.parametrize("sensitive_value", SENSITIVE_VALUES)
def test_application_exception_does_not_expose_sensitive_data(
    client,
    mock_service,
    exception_class,
    sensitive_value,
):
    """Verify that custom exceptions hide confidential details."""

    mock_service.process_question.side_effect = exception_class(
        f"Internal failure: {sensitive_value}"
    )

    response = client.post(
        "/ask",
        json=VALID_REQUEST,
    )

    assert response.status_code == exception_class.status_code

    assert sensitive_value not in response.text

    assert response.json() == {
        "error": {
            "code": exception_class.error_code,
            "message": exception_class.default_message,
        },
    }


@pytest.mark.parametrize("sensitive_value", SENSITIVE_VALUES)
def test_validation_error_does_not_expose_sensitive_data(
    client,
    mock_service,
    sensitive_value,
):
    """Verify that invalid request fields are not exposed."""

    response = client.post(
        "/ask",
        json={
            "question": "What is a savings account?",
            "private_data": sensitive_value,
        },
    )

    assert response.status_code == 422

    assert sensitive_value not in response.text
    assert "private_data" not in response.text

    assert response.json() == {
        "error": {
            "code": "VALIDATION_ERROR",
            "message": "The request contains invalid information.",
        },
    }

    mock_service.process_question.assert_not_called()


@pytest.mark.parametrize(
    "internal_detail",
    [
        "Traceback (most recent call last)",
        "RuntimeError",
        "File backend/app/services/assistant_service.py",
        "SYNTHETIC_INTERNAL_STACK_TRACE",
    ],
)
def test_internal_exception_details_are_not_exposed(
    client,
    mock_service,
    internal_detail,
):
    """Verify that internal exception details remain private."""

    mock_service.process_question.side_effect = RuntimeError(
        internal_detail
    )

    response = client.post(
        "/ask",
        json=VALID_REQUEST,
    )

    assert response.status_code == 500
    assert internal_detail not in response.text


def test_malformed_json_does_not_expose_sensitive_data(
    client,
    mock_service,
):
    """Verify that malformed request data is not returned."""

    sensitive_value = "SYNTHETIC_MALFORMED_REQUEST_SECRET"

    response = client.post(
        "/ask",
        content=f'{{"question": "{sensitive_value}"',
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422
    assert sensitive_value not in response.text

    assert response.json() == {
        "error": {
            "code": "VALIDATION_ERROR",
            "message": "The request contains invalid information.",
        },
    }

    mock_service.process_question.assert_not_called()


def test_sensitive_question_is_not_exposed_during_failure(
    client,
    mock_service,
):
    """Verify that a failed request does not expose its question."""

    sensitive_question = "SYNTHETIC_PRIVATE_CUSTOMER_QUESTION"

    mock_service.process_question.side_effect = RuntimeError(
        sensitive_question
    )

    response = client.post(
        "/ask",
        json={"question": sensitive_question},
    )

    assert response.status_code == 500
    assert sensitive_question not in response.text


def test_sensitive_data_is_not_exposed_in_response_headers(
    client,
    mock_service,
):
    """Verify that confidential details are absent from headers."""

    sensitive_value = "SYNTHETIC_PRIVATE_HEADER_SECRET"

    mock_service.process_question.side_effect = RuntimeError(
        sensitive_value
    )

    response = client.post(
        "/ask",
        json=VALID_REQUEST,
    )

    assert response.status_code == 500

    for name, value in response.headers.items():
        assert sensitive_value not in name
        assert sensitive_value not in value

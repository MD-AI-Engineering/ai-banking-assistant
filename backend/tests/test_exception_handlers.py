
"""Automated tests for FinAssist AI exception handlers."""

import asyncio
import json
from unittest.mock import patch

import pytest
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from backend.app.core.exception_handlers import (
    application_exception_handler,
    build_error_response,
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


@pytest.fixture
def request_context():
    """Provide a minimal HTTP request for handler testing."""

    return Request({"type": "http"})


EXCEPTION_CASES = [
    (
        FinAssistError,
        500,
        "INTERNAL_SERVER_ERROR",
        "An unexpected application error occurred.",
    ),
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
        ServiceUnavailableError,
        503,
        "SERVICE_UNAVAILABLE",
        "The service is temporarily unavailable.",
    ),
]


def test_build_error_response_type():
    """Verify that the builder returns a JSONResponse."""

    response = build_error_response(
        400,
        "BAD_REQUEST",
        "Invalid request.",
    )

    assert isinstance(response, JSONResponse)


@pytest.mark.parametrize(
    "status_code",
    [400, 404, 422, 429, 500, 503],
)
def test_build_error_response_status_code(status_code):
    """Verify that the supplied HTTP status is preserved."""

    response = build_error_response(
        status_code,
        "TEST_ERROR",
        "Test message.",
    )

    assert response.status_code == status_code


def test_build_error_response_json_structure():
    """Verify the standardised JSON response contract."""

    response = build_error_response(
        400,
        "BAD_REQUEST",
        "Invalid request.",
    )

    assert json.loads(response.body) == {
        "error": {
            "code": "BAD_REQUEST",
            "message": "Invalid request.",
        },
    }


def test_build_error_response_content_type():
    """Verify the JSON content type."""

    response = build_error_response(
        400,
        "BAD_REQUEST",
        "Invalid request.",
    )

    assert response.headers["content-type"] == "application/json"


def test_build_error_response_rejects_invalid_code():
    """Verify that the builder enforces schema validation."""

    with pytest.raises(ValidationError):
        build_error_response(
            400,
            "invalid_code",
            "Invalid request.",
        )


def test_build_error_response_rejects_empty_message():
    """Verify that empty error messages are rejected."""

    with pytest.raises(ValidationError):
        build_error_response(
            400,
            "BAD_REQUEST",
            "",
        )


@pytest.mark.parametrize(
    "exception_class,status_code,error_code,message",
    EXCEPTION_CASES,
)
def test_application_exception_response(
    request_context,
    exception_class,
    status_code,
    error_code,
    message,
):
    """Verify responses for every application exception."""

    response = asyncio.run(
        application_exception_handler(
            request_context,
            exception_class(),
        ),
    )

    assert response.status_code == status_code
    assert json.loads(response.body) == {
        "error": {
            "code": error_code,
            "message": message,
        },
    }


@pytest.mark.parametrize(
    "exception_class",
    [
        FinAssistError,
        BadRequestError,
        ResourceNotFoundError,
        RateLimitError,
        ServiceUnavailableError,
    ],
)
def test_application_exception_hides_custom_message(
    request_context,
    exception_class,
):
    """Verify that custom exception messages remain private."""

    sensitive_message = "SYNTHETIC_SECRET_FOR_TESTING"

    response = asyncio.run(
        application_exception_handler(
            request_context,
            exception_class(sensitive_message),
        ),
    )

    assert sensitive_message not in response.body.decode()

    assert (
        json.loads(response.body)["error"]["message"]
        == exception_class.default_message
    )


def test_application_exception_logging(request_context):
    """Verify controlled application exception logging."""

    with patch(
        "backend.app.core.exception_handlers.logger",
    ) as mock_logger:
        asyncio.run(
            application_exception_handler(
                request_context,
                ServiceUnavailableError(
                    "SYNTHETIC_SECRET_FOR_TESTING",
                ),
            ),
        )

    mock_logger.warning.assert_called_once_with(
        "Application exception handled: %s",
        "ServiceUnavailableError",
    )

    assert (
        "SYNTHETIC_SECRET_FOR_TESTING"
        not in str(mock_logger.mock_calls)
    )


def test_validation_exception_status_code(request_context):
    """Verify the HTTP validation error status."""

    response = asyncio.run(
        validation_exception_handler(
            request_context,
            RequestValidationError([]),
        ),
    )

    assert response.status_code == 422


def test_validation_exception_json_structure(request_context):
    """Verify the standardised validation error response."""

    response = asyncio.run(
        validation_exception_handler(
            request_context,
            RequestValidationError([]),
        ),
    )

    assert json.loads(response.body) == {
        "error": {
            "code": "VALIDATION_ERROR",
            "message": "The request contains invalid information.",
        },
    }


def test_validation_exception_hides_input(request_context):
    """Verify that invalid request data is not exposed."""

    sensitive_value = "SYNTHETIC_CUSTOMER_INFORMATION"

    exception = RequestValidationError(
        [
            {
                "type": "extra_forbidden",
                "loc": ("body", "private_data"),
                "msg": "Extra inputs are not permitted",
                "input": sensitive_value,
            },
        ],
        body={"private_data": sensitive_value},
    )

    response = asyncio.run(
        validation_exception_handler(
            request_context,
            exception,
        ),
    )

    assert sensitive_value not in response.body.decode()
    assert "private_data" not in response.body.decode()
    assert "detail" not in json.loads(response.body)


def test_validation_exception_logging(request_context):
    """Verify controlled request validation logging."""

    exception = RequestValidationError(
        [],
        body={"private_data": "SYNTHETIC_SECRET_FOR_TESTING"},
    )

    with patch(
        "backend.app.core.exception_handlers.logger",
    ) as mock_logger:
        asyncio.run(
            validation_exception_handler(
                request_context,
                exception,
            ),
        )

    mock_logger.warning.assert_called_once_with(
        "Request validation failed",
    )

    assert (
        "SYNTHETIC_SECRET_FOR_TESTING"
        not in str(mock_logger.mock_calls)
    )


@pytest.mark.parametrize(
    "exception_class",
    [RuntimeError, ValueError, TypeError, ConnectionError],
)
def test_unexpected_exception_status_code(
    request_context,
    exception_class,
):
    """Verify HTTP 500 responses for unexpected failures."""

    response = asyncio.run(
        unexpected_exception_handler(
            request_context,
            exception_class("Internal failure."),
        ),
    )

    assert response.status_code == 500


def test_unexpected_exception_json_structure(request_context):
    """Verify the standardised internal error response."""

    response = asyncio.run(
        unexpected_exception_handler(
            request_context,
            RuntimeError("Internal failure."),
        ),
    )

    assert json.loads(response.body) == {
        "error": {
            "code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected application error occurred.",
        },
    }


def test_unexpected_exception_hides_sensitive_message(
    request_context,
):
    """Verify that unexpected error details remain private."""

    sensitive_message = "SYNTHETIC_API_KEY_FOR_TESTING"

    response = asyncio.run(
        unexpected_exception_handler(
            request_context,
            RuntimeError(sensitive_message),
        ),
    )

    assert sensitive_message not in response.body.decode()
    assert "RuntimeError" not in response.body.decode()
    assert "traceback" not in json.loads(response.body)


def test_unexpected_exception_logging(request_context):
    """Verify controlled unexpected exception logging."""

    with patch(
        "backend.app.core.exception_handlers.logger",
    ) as mock_logger:
        asyncio.run(
            unexpected_exception_handler(
                request_context,
                RuntimeError("SYNTHETIC_SECRET_FOR_TESTING"),
            ),
        )

    mock_logger.error.assert_called_once_with(
        "Unexpected application exception: %s",
        "RuntimeError",
    )

    assert (
        "SYNTHETIC_SECRET_FOR_TESTING"
        not in str(mock_logger.mock_calls)
    )

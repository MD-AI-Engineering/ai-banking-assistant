
"""Automated tests for FinAssist AI error response schemas."""

import json

import pytest
from pydantic import ValidationError

from backend.app.core.exceptions import (
    BadRequestError,
    FinAssistError,
    RateLimitError,
    ResourceNotFoundError,
    ServiceUnavailableError,
)
from backend.app.schemas.error import ErrorDetail, ErrorResponse


def test_valid_error_detail():
    """Verify that valid error details are accepted."""

    error = ErrorDetail(
        code="BAD_REQUEST",
        message="Invalid request.",
    )

    assert error.code == "BAD_REQUEST"
    assert error.message == "Invalid request."


def test_error_detail_whitespace_is_removed():
    """Verify that surrounding whitespace is removed."""

    error = ErrorDetail(
        code="  BAD_REQUEST  ",
        message="  Invalid request.  ",
    )

    assert error.code == "BAD_REQUEST"
    assert error.message == "Invalid request."


@pytest.mark.parametrize(
    "code",
    [
        "BAD_REQUEST",
        "SERVICE_UNAVAILABLE",
        "ERROR_500",
        "VALIDATION_ERROR",
        "A",
    ],
)
def test_valid_error_codes(code):
    """Verify supported error identifier formats."""

    error = ErrorDetail(
        code=code,
        message="Test message.",
    )

    assert error.code == code


@pytest.mark.parametrize(
    "code",
    [
        "",
        "   ",
        "bad_request",
        "Bad Request",
        "500_ERROR",
        "ERROR-500",
        "ERROR@500",
    ],
)
def test_invalid_error_codes(code):
    """Verify that invalid error identifiers are rejected."""

    with pytest.raises(ValidationError):
        ErrorDetail(
            code=code,
            message="Test message.",
        )


@pytest.mark.parametrize(
    "message",
    ["", " ", "   ", "\n\t"],
)
def test_empty_error_messages_are_rejected(message):
    """Verify that empty error messages are rejected."""

    with pytest.raises(ValidationError):
        ErrorDetail(
            code="BAD_REQUEST",
            message=message,
        )


def test_error_code_at_maximum_length():
    """Verify the maximum permitted error code length."""

    code = "A" * 100

    error = ErrorDetail(
        code=code,
        message="Test message.",
    )

    assert len(error.code) == 100


def test_error_code_exceeds_maximum_length():
    """Verify that oversized error codes are rejected."""

    with pytest.raises(ValidationError):
        ErrorDetail(
            code="A" * 101,
            message="Test message.",
        )


def test_error_message_at_maximum_length():
    """Verify the maximum permitted message length."""

    error = ErrorDetail(
        code="BAD_REQUEST",
        message="A" * 500,
    )

    assert len(error.message) == 500


def test_error_message_exceeds_maximum_length():
    """Verify that oversized error messages are rejected."""

    with pytest.raises(ValidationError):
        ErrorDetail(
            code="BAD_REQUEST",
            message="A" * 501,
        )


@pytest.mark.parametrize(
    "value",
    [123, True, None, [], {}],
)
def test_invalid_error_code_types(value):
    """Verify strict string validation for error codes."""

    with pytest.raises(ValidationError):
        ErrorDetail(
            code=value,
            message="Test message.",
        )


@pytest.mark.parametrize(
    "value",
    [123, True, None, [], {}],
)
def test_invalid_error_message_types(value):
    """Verify strict string validation for error messages."""

    with pytest.raises(ValidationError):
        ErrorDetail(
            code="BAD_REQUEST",
            message=value,
        )


def test_missing_error_code():
    """Verify that the error code is required."""

    with pytest.raises(ValidationError):
        ErrorDetail(message="Test message.")


def test_missing_error_message():
    """Verify that the error message is required."""

    with pytest.raises(ValidationError):
        ErrorDetail(code="BAD_REQUEST")


def test_unexpected_error_detail_fields():
    """Verify that undeclared error detail fields are rejected."""

    with pytest.raises(ValidationError):
        ErrorDetail(
            code="BAD_REQUEST",
            message="Invalid request.",
            debug="Internal information.",
        )


def test_valid_error_response():
    """Verify the nested error response structure."""

    response = ErrorResponse(
        error=ErrorDetail(
            code="BAD_REQUEST",
            message="Invalid request.",
        ),
    )

    assert isinstance(response.error, ErrorDetail)
    assert response.error.code == "BAD_REQUEST"
    assert response.error.message == "Invalid request."


def test_error_response_from_dictionary():
    """Verify that nested dictionaries are validated."""

    response = ErrorResponse.model_validate(
        {
            "error": {
                "code": "BAD_REQUEST",
                "message": "Invalid request.",
            },
        },
    )

    assert isinstance(response.error, ErrorDetail)


def test_missing_error_detail():
    """Verify that the nested error object is required."""

    with pytest.raises(ValidationError):
        ErrorResponse.model_validate({})


def test_invalid_nested_error_detail():
    """Verify validation of nested error properties."""

    with pytest.raises(ValidationError):
        ErrorResponse.model_validate(
            {
                "error": {
                    "code": "invalid_code",
                    "message": "",
                },
            },
        )


def test_unexpected_error_response_fields():
    """Verify that undeclared response fields are rejected."""

    with pytest.raises(ValidationError):
        ErrorResponse(
            error=ErrorDetail(
                code="BAD_REQUEST",
                message="Invalid request.",
            ),
            traceback="Internal stack trace.",
        )


def test_error_response_serialization():
    """Verify the expected JSON response contract."""

    response = ErrorResponse(
        error=ErrorDetail(
            code="BAD_REQUEST",
            message="Invalid request.",
        ),
    )

    expected = {
        "error": {
            "code": "BAD_REQUEST",
            "message": "Invalid request.",
        },
    }

    assert response.model_dump() == expected
    assert json.loads(response.model_dump_json()) == expected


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
def test_custom_exception_schema_compatibility(exception_class):
    """Verify compatibility with custom application exceptions."""

    exception = exception_class()

    response = ErrorResponse(
        error=ErrorDetail(
            code=exception.error_code,
            message=exception.default_message,
        ),
    )

    assert response.error.code == exception.error_code
    assert response.error.message == exception.default_message


def test_controlled_message_excludes_sensitive_details():
    """Verify that controlled messages exclude custom details."""

    sensitive_message = "SYNTHETIC_SECRET_FOR_TESTING"

    exception = ServiceUnavailableError(sensitive_message)

    response = ErrorResponse(
        error=ErrorDetail(
            code=exception.error_code,
            message=exception.default_message,
        ),
    )

    assert sensitive_message not in response.model_dump_json()
    assert response.error.message == exception.default_message

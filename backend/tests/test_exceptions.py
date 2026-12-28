
"""Automated tests for FinAssist AI application exceptions."""

import pytest

from backend.app.core.exceptions import (
    BadRequestError,
    FinAssistError,
    RateLimitError,
    ResourceNotFoundError,
    ServiceUnavailableError,
)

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


@pytest.mark.parametrize(
    "exception_class,status_code,error_code,message",
    EXCEPTION_CASES,
)
def test_exception_default_properties(
    exception_class,
    status_code,
    error_code,
    message,
):
    """Verify the default properties of each exception."""

    error = exception_class()

    assert error.status_code == status_code
    assert error.error_code == error_code
    assert error.default_message == message
    assert error.message == message
    assert str(error) == message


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
def test_custom_exception_message(exception_class):
    """Verify that exceptions accept custom messages."""

    message = "Custom application error."
    error = exception_class(message)

    assert error.message == message
    assert str(error) == message


@pytest.mark.parametrize(
    "exception_class",
    [
        BadRequestError,
        ResourceNotFoundError,
        RateLimitError,
        ServiceUnavailableError,
    ],
)
def test_exception_inheritance(exception_class):
    """Verify inheritance from the base application exception."""

    assert issubclass(exception_class, FinAssistError)
    assert issubclass(exception_class, Exception)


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
def test_exception_can_be_raised_and_caught(exception_class):
    """Verify that exceptions can be caught by the base class."""

    with pytest.raises(FinAssistError) as exc_info:
        raise exception_class()

    assert isinstance(exc_info.value, exception_class)


def test_explicit_none_uses_default_message():
    """Verify that None falls back to the default message."""

    error = FinAssistError(None)

    assert error.message == FinAssistError.default_message


def test_exception_instances_are_independent():
    """Verify that custom messages do not affect other instances."""

    first_error = BadRequestError("First error.")
    second_error = BadRequestError("Second error.")
    default_error = BadRequestError()

    assert first_error.message == "First error."
    assert second_error.message == "Second error."
    assert default_error.message == BadRequestError.default_message


def test_exception_error_codes_are_unique():
    """Verify that each exception has a unique error identifier."""

    error_codes = [
        exception_class.error_code
        for exception_class, _, _, _ in EXCEPTION_CASES
    ]

    assert len(error_codes) == len(set(error_codes))

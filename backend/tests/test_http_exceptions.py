
"""Tests for framework-generated HTTP exception handling."""

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.app.core.exception_handlers import http_exception_handler
from backend.app.main import app

HTTP_ERROR_CASES = [
    (
        400,
        "BAD_REQUEST",
        "The request could not be processed.",
    ),
    (
        401,
        "UNAUTHORIZED",
        "Authentication is required.",
    ),
    (
        403,
        "FORBIDDEN",
        "Access to this resource is forbidden.",
    ),
    (
        404,
        "RESOURCE_NOT_FOUND",
        "The requested resource was not found.",
    ),
    (
        405,
        "METHOD_NOT_ALLOWED",
        "The HTTP method is not allowed for this resource.",
    ),
    (
        409,
        "CONFLICT",
        "The request conflicts with the current resource state.",
    ),
    (
        415,
        "UNSUPPORTED_MEDIA_TYPE",
        "The request media type is not supported.",
    ),
    (
        422,
        "VALIDATION_ERROR",
        "The request contains invalid information.",
    ),
    (
        429,
        "RATE_LIMIT_EXCEEDED",
        "Too many requests. Please try again later.",
    ),
    (
        500,
        "INTERNAL_SERVER_ERROR",
        "An unexpected application error occurred.",
    ),
    (
        503,
        "SERVICE_UNAVAILABLE",
        "The service is temporarily unavailable.",
    ),
]


@pytest.fixture
def client():
    """Provide a client for the FinAssist AI application."""

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def http_error_client():
    """Provide an isolated application for simulated HTTP errors."""

    test_app = FastAPI()

    test_app.add_exception_handler(
        StarletteHTTPException,
        http_exception_handler,
    )

    @test_app.get("/simulate/{status_code}")
    def simulate_error(status_code: int):
        """Raise a simulated framework exception."""

        raise HTTPException(
            status_code=status_code,
            detail="SYNTHETIC_INTERNAL_HTTP_ERROR",
        )

    @test_app.get("/authentication")
    def authentication_error():
        """Simulate an authentication challenge."""

        raise HTTPException(
            status_code=401,
            detail="SYNTHETIC_AUTHENTICATION_SECRET",
            headers={"WWW-Authenticate": "Bearer"},
        )

    @test_app.get("/rate-limit")
    def rate_limit_error():
        """Simulate a rate limit response."""

        raise HTTPException(
            status_code=429,
            detail="SYNTHETIC_RATE_LIMIT_SECRET",
            headers={"Retry-After": "60"},
        )

    with TestClient(test_app) as test_client:
        yield test_client


def test_http_exception_handler_registration():
    """Verify registration of the framework exception handler."""

    assert (
        app.exception_handlers[StarletteHTTPException]
        is http_exception_handler
    )


def test_nonexistent_endpoint(client):
    """Verify standardised routing errors."""

    response = client.get("/nonexistent")

    assert response.status_code == 404

    assert response.json() == {
        "error": {
            "code": "RESOURCE_NOT_FOUND",
            "message": "The requested resource was not found.",
        },
    }


def test_unsupported_http_method(client):
    """Verify standardised method errors."""

    response = client.get("/ask")

    assert response.status_code == 405

    assert response.json() == {
        "error": {
            "code": "METHOD_NOT_ALLOWED",
            "message": (
                "The HTTP method is not allowed for this resource."
            ),
        },
    }


def test_method_not_allowed_preserves_allow_header(client):
    """Verify that the supported HTTP method is preserved."""

    response = client.get("/ask")

    assert response.status_code == 405
    assert response.headers["allow"] == "POST"


@pytest.mark.parametrize(
    "status_code,error_code,message",
    HTTP_ERROR_CASES,
)
def test_mapped_http_exception_response(
    http_error_client,
    status_code,
    error_code,
    message,
):
    """Verify every explicitly mapped HTTP error."""

    response = http_error_client.get(
        f"/simulate/{status_code}"
    )

    assert response.status_code == status_code

    assert response.json() == {
        "error": {
            "code": error_code,
            "message": message,
        },
    }

    assert response.headers["content-type"] == "application/json"

    assert "SYNTHETIC_INTERNAL_HTTP_ERROR" not in response.text


@pytest.mark.parametrize(
    "status_code",
    [402, 406, 410, 418, 502, 504],
)
def test_unmapped_http_exception_response(
    http_error_client,
    status_code,
):
    """Verify the fallback response for unmapped errors."""

    response = http_error_client.get(
        f"/simulate/{status_code}"
    )

    assert response.status_code == status_code

    assert response.json() == {
        "error": {
            "code": "HTTP_ERROR",
            "message": "The HTTP request could not be completed.",
        },
    }

    assert "SYNTHETIC_INTERNAL_HTTP_ERROR" not in response.text


@pytest.mark.parametrize(
    "status_code",
    [204, 205, 304],
)
def test_http_status_without_response_body(
    http_error_client,
    status_code,
):
    """Verify that bodyless responses remain empty."""

    response = http_error_client.get(
        f"/simulate/{status_code}"
    )

    assert response.status_code == status_code
    assert response.content == b""


def test_authentication_header_is_preserved(
    http_error_client,
):
    """Verify preservation of authentication challenges."""

    response = http_error_client.get("/authentication")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"

    assert response.json()["error"]["code"] == "UNAUTHORIZED"

    assert (
        "SYNTHETIC_AUTHENTICATION_SECRET"
        not in response.text
    )


def test_retry_after_header_is_preserved(
    http_error_client,
):
    """Verify preservation of retry instructions."""

    response = http_error_client.get("/rate-limit")

    assert response.status_code == 429
    assert response.headers["retry-after"] == "60"

    assert (
        response.json()["error"]["code"]
        == "RATE_LIMIT_EXCEEDED"
    )

    assert "SYNTHETIC_RATE_LIMIT_SECRET" not in response.text


def test_health_endpoint_after_http_errors(client):
    """Verify that routing errors do not interrupt the API."""

    assert client.get("/nonexistent").status_code == 404
    assert client.get("/ask").status_code == 405

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_successful_assistant_request_after_http_errors(client):
    """Verify that the assistant remains operational."""

    assert client.get("/nonexistent").status_code == 404

    response = client.post(
        "/ask",
        json={"question": "What is compound interest?"},
    )

    assert response.status_code == 200

    assert response.json() == {
        "answer": "Echo: What is compound interest?",
        "sources": [],
    }


"""HTTP exception-header security tests for FinAssist AI."""

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.app.core.exception_handlers import (
    SAFE_HTTP_EXCEPTION_HEADERS,
    filter_http_exception_headers,
    http_exception_handler,
)


def test_header_allowlist():
    """Verify the explicitly approved headers."""

    assert SAFE_HTTP_EXCEPTION_HEADERS == frozenset(
        {
            "allow",
            "www-authenticate",
            "retry-after",
        }
    )


@pytest.mark.parametrize(
    "headers",
    [
        None,
        {},
    ],
)
def test_empty_headers(headers):
    """Verify that missing headers are handled safely."""

    assert filter_http_exception_headers(headers) == {}


@pytest.mark.parametrize(
    ("name", "value", "expected_name"),
    [
        ("Allow", "POST", "allow"),
        ("WWW-Authenticate", "Bearer", "www-authenticate"),
        ("Retry-After", "60", "retry-after"),
        ("ALLOW", "GET", "allow"),
        ("aLLoW", "POST", "allow"),
        ("retry-after", "120", "retry-after"),
    ],
)
def test_approved_headers(name, value, expected_name):
    """Verify approved headers are preserved case-insensitively."""

    result = filter_http_exception_headers(
        {name: value}
    )

    assert result == {expected_name: value}


@pytest.mark.parametrize(
    "name",
    [
        "X-Internal-Secret",
        "X-API-Key",
        "Authorization",
        "Set-Cookie",
        "Cookie",
        "Content-Type",
        "Content-Length",
        "Server",
        "X-Powered-By",
        "Transfer-Encoding",
        "Location",
        "Connection",
    ],
)
def test_unapproved_headers_are_blocked(name):
    """Verify that unapproved headers are discarded."""

    result = filter_http_exception_headers(
        {name: "SYNTHETIC_TEST_VALUE"}
    )

    assert result == {}


@pytest.mark.parametrize(
    "value",
    [
        "POST\r\nX-Injected: test",
        "POST\n",
        "POST\r",
        "POST\x00",
        "POST\t",
        "POST\x1f",
        "POST\x7f",
        "POST\x80",
        "POST\x9f",
        "POST\u0100",
        "POST\U0001f600",
    ],
)
def test_unsafe_header_values_are_rejected(value):
    """Verify control characters and unsupported values are blocked."""

    result = filter_http_exception_headers(
        {"Allow": value}
    )

    assert result == {}


@pytest.mark.parametrize(
    "value",
    [
        None,
        123,
        True,
        [],
        {},
        b"POST",
    ],
)
def test_non_string_header_values_are_rejected(value):
    """Verify that invalid header value types are discarded."""

    result = filter_http_exception_headers(
        {"Allow": value}
    )

    assert result == {}


def test_mixed_safe_and_unsafe_headers():
    """Verify safe headers survive while unsafe headers are removed."""

    headers = {
        "Allow": "POST",
        "Retry-After": "60",
        "WWW-Authenticate": "Bearer",
        "X-Internal-Secret": "SYNTHETIC_SECRET",
        "Content-Type": "text/html",
        "Set-Cookie": "synthetic=value",
    }

    result = filter_http_exception_headers(headers)

    assert result == {
        "allow": "POST",
        "retry-after": "60",
        "www-authenticate": "Bearer",
    }


def test_original_headers_are_not_modified():
    """Verify filtering does not mutate the supplied dictionary."""

    headers = {
        "Allow": "POST",
        "X-Internal-Secret": "SYNTHETIC_SECRET",
    }

    original = headers.copy()

    filter_http_exception_headers(headers)

    assert headers == original


def test_filtered_headers_are_independent():
    """Verify each filtering operation returns a new dictionary."""

    first = filter_http_exception_headers(
        {"Allow": "POST"}
    )

    second = filter_http_exception_headers(
        {"Allow": "POST"}
    )

    first["allow"] = "GET"

    assert second == {"allow": "POST"}


@pytest.fixture
def security_client():
    """Provide an isolated application for header security tests."""

    test_app = FastAPI()

    test_app.add_exception_handler(
        StarletteHTTPException,
        http_exception_handler,
    )

    @test_app.get("/unsafe-headers")
    def unsafe_headers():
        raise HTTPException(
            status_code=405,
            detail="SYNTHETIC_PRIVATE_DETAIL",
            headers={
                "Allow": "POST",
                "X-Internal-Secret": "SYNTHETIC_SECRET",
                "Content-Type": "text/html",
                "Content-Length": "999999",
                "Set-Cookie": "synthetic=value",
            },
        )

    @test_app.get("/unsafe-value")
    def unsafe_value():
        raise HTTPException(
            status_code=429,
            detail="Synthetic error",
            headers={
                "Retry-After": "60\r\nX-Injected: test",
            },
        )

    @test_app.get("/bodyless/{status_code}")
    def bodyless_response(status_code: int):
        raise HTTPException(
            status_code=status_code,
            headers={
                "X-Internal-Secret": "SYNTHETIC_SECRET",
                "Content-Type": "text/html",
                "Set-Cookie": "synthetic=value",
            },
        )

    with TestClient(test_app) as client:
        yield client


def test_http_response_preserves_approved_header(security_client):
    """Verify approved headers reach the client."""

    response = security_client.get("/unsafe-headers")

    assert response.status_code == 405
    assert response.headers["allow"] == "POST"


@pytest.mark.parametrize(
    "name",
    [
        "x-internal-secret",
        "set-cookie",
    ],
)
def test_http_response_blocks_unapproved_headers(
    security_client,
    name,
):
    """Verify unsafe headers do not reach the client."""

    response = security_client.get("/unsafe-headers")

    assert name not in response.headers


def test_http_response_preserves_json_content_type(security_client):
    """Verify exception headers cannot override JSON metadata."""

    response = security_client.get("/unsafe-headers")

    assert response.headers["content-type"] == "application/json"


def test_http_response_preserves_content_length(security_client):
    """Verify the response retains its actual content length."""

    response = security_client.get("/unsafe-headers")

    assert int(response.headers["content-length"]) == len(
        response.content
    )


def test_http_response_hides_sensitive_details(security_client):
    """Verify synthetic private information is not exposed."""

    response = security_client.get("/unsafe-headers")

    assert "SYNTHETIC_PRIVATE_DETAIL" not in response.text
    assert "SYNTHETIC_SECRET" not in str(response.headers)

    assert response.json() == {
        "error": {
            "code": "METHOD_NOT_ALLOWED",
            "message": "The HTTP method is not allowed for this resource.",
        }
    }


def test_http_response_rejects_unsafe_header_value(security_client):
    """Verify unsafe header values are removed before transmission."""

    response = security_client.get("/unsafe-value")

    assert response.status_code == 429
    assert "retry-after" not in response.headers
    assert "x-injected" not in response.headers


@pytest.mark.parametrize(
    "status_code",
    [
        204,
        205,
        304,
    ],
)
def test_bodyless_responses_filter_headers(
    security_client,
    status_code,
):
    """Verify bodyless responses also apply header filtering."""

    response = security_client.get(
        f"/bodyless/{status_code}"
    )

    assert response.status_code == status_code
    assert response.content == b""
    assert "x-internal-secret" not in response.headers
    assert "set-cookie" not in response.headers
    assert "content-type" not in response.headers

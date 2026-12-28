
"""Centralised exception handlers for FinAssist AI."""

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.app.core.exceptions import FinAssistError
from backend.app.core.logging import get_logger
from backend.app.schemas.error import ErrorDetail, ErrorResponse

logger = get_logger("exception_handlers")

SAFE_HTTP_EXCEPTION_HEADERS = frozenset(
    {
        "allow",
        "www-authenticate",
        "retry-after",
    }
)

HTTP_ERROR_MESSAGES = {
    400: (
        "BAD_REQUEST",
        "The request could not be processed.",
    ),
    401: (
        "UNAUTHORIZED",
        "Authentication is required.",
    ),
    403: (
        "FORBIDDEN",
        "Access to this resource is forbidden.",
    ),
    404: (
        "RESOURCE_NOT_FOUND",
        "The requested resource was not found.",
    ),
    405: (
        "METHOD_NOT_ALLOWED",
        "The HTTP method is not allowed for this resource.",
    ),
    409: (
        "CONFLICT",
        "The request conflicts with the current resource state.",
    ),
    415: (
        "UNSUPPORTED_MEDIA_TYPE",
        "The request media type is not supported.",
    ),
    422: (
        "VALIDATION_ERROR",
        "The request contains invalid information.",
    ),
    429: (
        "RATE_LIMIT_EXCEEDED",
        "Too many requests. Please try again later.",
    ),
    500: (
        "INTERNAL_SERVER_ERROR",
        "An unexpected application error occurred.",
    ),
    503: (
        "SERVICE_UNAVAILABLE",
        "The service is temporarily unavailable.",
    ),
}


def build_error_response(
    status_code: int,
    error_code: str,
    message: str,
) -> JSONResponse:
    """Construct a standardised JSON error response."""

    response = ErrorResponse(
        error=ErrorDetail(
            code=error_code,
            message=message,
        ),
    )

    return JSONResponse(
        status_code=status_code,
        content=response.model_dump(mode="json"),
    )


async def application_exception_handler(
    request: Request,
    exc: FinAssistError,
) -> JSONResponse:
    """Handle known FinAssist AI application exceptions."""

    logger.warning(
        "Application exception handled: %s",
        type(exc).__name__,
    )

    return build_error_response(
        status_code=exc.status_code,
        error_code=exc.error_code,
        message=exc.default_message,
    )


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Handle invalid requests without exposing submitted input."""

    logger.warning("Request validation failed")

    return build_error_response(
        status_code=422,
        error_code="VALIDATION_ERROR",
        message="The request contains invalid information.",
    )


async def unexpected_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """Handle unexpected application failures safely."""

    logger.error(
        "Unexpected application exception: %s",
        type(exc).__name__,
    )

    return build_error_response(
        status_code=500,
        error_code="INTERNAL_SERVER_ERROR",
        message="An unexpected application error occurred.",
    )


def filter_http_exception_headers(
    headers: dict[str, str] | None,
) -> dict[str, str]:
    """Return approved HTTP exception headers with safe values."""

    safe_headers: dict[str, str] = {}

    for name, value in (headers or {}).items():
        if name.lower() not in SAFE_HTTP_EXCEPTION_HEADERS:
            continue

        if not isinstance(value, str):
            continue

        if any(
            ord(character) < 32
            or 127 <= ord(character) <= 159
            or ord(character) > 255
            for character in value
        ):
            continue

        safe_headers[name.lower()] = value

    return safe_headers


async def http_exception_handler(
    request: Request,
    exc: StarletteHTTPException,
) -> Response:
    """Handle framework-generated HTTP exceptions safely."""

    logger.warning("HTTP exception handled")

    safe_headers = filter_http_exception_headers(exc.headers)

    if (
        exc.status_code < 200
        or exc.status_code in {204, 205, 304}
    ):
        return Response(
            status_code=exc.status_code,
            headers=safe_headers,
        )

    error_code, message = HTTP_ERROR_MESSAGES.get(
        exc.status_code,
        (
            "HTTP_ERROR",
            "The HTTP request could not be completed.",
        ),
    )

    response = build_error_response(
        status_code=exc.status_code,
        error_code=error_code,
        message=message,
    )

    response.headers.update(safe_headers)

    return response

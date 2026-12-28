
"""Reusable OpenAPI error response documentation."""

from backend.app.core.exception_handlers import HTTP_ERROR_MESSAGES
from backend.app.schemas.error import ErrorDetail, ErrorResponse


def document_error_response(status_code: int) -> dict:
    """Generate documentation for a standard API error."""

    error_code, message = HTTP_ERROR_MESSAGES[status_code]

    example = ErrorResponse(
        error=ErrorDetail(
            code=error_code,
            message=message,
        )
    )

    return {
        "model": ErrorResponse,
        "description": message,
        "content": {
            "application/json": {
                "example": example.model_dump(mode="json"),
            },
        },
    }


ASSISTANT_ERROR_RESPONSES = {
    status_code: document_error_response(status_code)
    for status_code in (400, 404, 422, 429, 500, 503)
}

HEALTH_ERROR_RESPONSES = {
    500: document_error_response(500),
}

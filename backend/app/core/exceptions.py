
"""Custom application exceptions for FinAssist AI."""


class FinAssistError(Exception):
    """Base exception for FinAssist AI application errors."""

    status_code = 500
    error_code = "INTERNAL_SERVER_ERROR"
    default_message = "An unexpected application error occurred."

    def __init__(self, message: str | None = None) -> None:
        """Initialise the application exception."""

        self.message = (
            self.default_message if message is None else message
        )
        super().__init__(self.message)


class BadRequestError(FinAssistError):
    """Raised when an application request is invalid."""

    status_code = 400
    error_code = "BAD_REQUEST"
    default_message = "The request could not be processed."


class ResourceNotFoundError(FinAssistError):
    """Raised when a requested resource cannot be found."""

    status_code = 404
    error_code = "RESOURCE_NOT_FOUND"
    default_message = "The requested resource was not found."


class RateLimitError(FinAssistError):
    """Raised when a request rate limit is exceeded."""

    status_code = 429
    error_code = "RATE_LIMIT_EXCEEDED"
    default_message = "Too many requests. Please try again later."


class ServiceUnavailableError(FinAssistError):
    """Raised when a required service is unavailable."""

    status_code = 503
    error_code = "SERVICE_UNAVAILABLE"
    default_message = "The service is temporarily unavailable."

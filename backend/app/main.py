
"""FinAssist AI application entry point."""
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.app.api.router import api_router
from backend.app.core.config import get_settings
from backend.app.core.exception_handlers import (
    application_exception_handler,
    http_exception_handler,
    unexpected_exception_handler,
    validation_exception_handler,
)
from backend.app.core.exceptions import FinAssistError
from backend.app.core.logging import configure_logging, get_logger

settings = get_settings()
logger = get_logger("main")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Manage the application startup and shutdown lifecycle."""

    configure_logging()

    logger.info("FinAssist AI application starting")

    try:
        yield
    finally:
        logger.info("FinAssist AI application shutting down")


app = FastAPI(
    title=settings.app_name,
    description=(
        "Azure-powered intelligent banking assistant "
        "with secure and responsible AI capabilities."
    ),
    version="0.1.0",
    debug=settings.app_debug,
    lifespan=lifespan,
)
app.add_exception_handler(
    StarletteHTTPException,
    http_exception_handler,
)

app.add_exception_handler(
    FinAssistError,
    application_exception_handler,
)

app.add_exception_handler(
    RequestValidationError,
    validation_exception_handler,
)

app.add_exception_handler(
    Exception,
    unexpected_exception_handler,
)

app.include_router(api_router)

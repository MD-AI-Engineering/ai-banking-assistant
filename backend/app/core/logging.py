"""Centralised structured logging for FinAssist AI."""

import json
import logging
import sys
from datetime import UTC, datetime

from backend.app.core.config import get_settings


class JsonFormatter(logging.Formatter):
    """Format application log records as structured JSON."""

    def format(self, record: logging.LogRecord) -> str:
        """Convert a log record into a JSON string."""

        settings = get_settings()

        log_data = {
            "timestamp": datetime.fromtimestamp(
                record.created,
                tz=UTC,
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "application": settings.app_name,
            "environment": settings.app_env,
        }

        if record.exc_info and record.exc_info[0]:
            log_data["exception_type"] = (
                record.exc_info[0].__name__
            )

        return json.dumps(log_data, ensure_ascii=False)


def configure_logging() -> None:
    """Configure the FinAssist AI application logger."""

    settings = get_settings()

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())

    logger = logging.getLogger("finassist")
    logger.setLevel(settings.log_level)
    logger.handlers.clear()
    logger.addHandler(handler)
    logger.propagate = False


def get_logger(name: str) -> logging.Logger:
    """Return a named FinAssist AI logger."""

    return logging.getLogger(f"finassist.{name}")
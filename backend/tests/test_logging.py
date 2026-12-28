"""Unit tests for FinAssist AI structured logging."""

import json
import logging
import sys
from datetime import datetime, timedelta

import pytest

from backend.app.core.config import Settings
from backend.app.core.logging import (
    JsonFormatter,
    configure_logging,
    get_logger,
)


@pytest.fixture(autouse=True)
def isolate_logging(monkeypatch):
    """Isolate logging configuration from the local environment."""

    settings = Settings(
        _env_file=None,
        app_name="FinAssist AI",
        app_env="testing",
        app_debug=False,
        log_level="INFO",
        rag_chunk_size=1000,
        rag_chunk_overlap=200,
        rag_top_k=5,
    )

    monkeypatch.setattr(
        "backend.app.core.logging.get_settings",
        lambda: settings,
    )

    logger = logging.getLogger("finassist")

    original_handlers = logger.handlers[:]
    original_level = logger.level
    original_propagate = logger.propagate

    yield

    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

        if handler not in original_handlers:
            handler.close()

    for handler in original_handlers:
        logger.addHandler(handler)

    logger.setLevel(original_level)
    logger.propagate = original_propagate


def test_json_formatter():
    """Verify that log records contain structured JSON."""

    record = logging.LogRecord(
        name="finassist.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Application started",
        args=(),
        exc_info=None,
    )

    result = json.loads(JsonFormatter().format(record))

    assert result["level"] == "INFO"
    assert result["logger"] == "finassist.test"
    assert result["message"] == "Application started"
    assert result["application"] == "FinAssist AI"
    assert result["environment"] == "testing"


def test_timestamp_uses_utc():
    """Verify that log timestamps use UTC."""

    record = logging.LogRecord(
        name="finassist.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Timestamp test",
        args=(),
        exc_info=None,
    )

    result = json.loads(JsonFormatter().format(record))

    timestamp = datetime.fromisoformat(result["timestamp"])

    assert timestamp.utcoffset() == timedelta(0)


@pytest.mark.parametrize(
    "level",
    [logging.INFO, logging.WARNING, logging.ERROR],
)
def test_logging_levels(level):
    """Verify that supported logging levels are preserved."""

    record = logging.LogRecord(
        name="finassist.test",
        level=level,
        pathname=__file__,
        lineno=1,
        msg="Logging level test",
        args=(),
        exc_info=None,
    )

    result = json.loads(JsonFormatter().format(record))

    assert result["level"] == logging.getLevelName(level)


def test_exception_type_is_recorded():
    """Record exception types without exposing exception details."""

    try:
        raise ValueError("Sensitive exception details")
    except ValueError:
        record = logging.LogRecord(
            name="finassist.test",
            level=logging.ERROR,
            pathname=__file__,
            lineno=1,
            msg="Operation failed",
            args=(),
            exc_info=sys.exc_info(),
        )

    formatted = JsonFormatter().format(record)
    result = json.loads(formatted)

    assert result["exception_type"] == "ValueError"
    assert "Sensitive exception details" not in formatted
    assert "Traceback" not in formatted


def test_configure_logging():
    """Verify application logger configuration."""

    configure_logging()

    logger = logging.getLogger("finassist")

    assert logger.level == logging.INFO
    assert logger.propagate is False
    assert len(logger.handlers) == 1
    assert isinstance(logger.handlers[0], logging.StreamHandler)
    assert isinstance(logger.handlers[0].formatter, JsonFormatter)


def test_duplicate_handlers_are_prevented():
    """Prevent duplicate log handlers during reconfiguration."""

    configure_logging()
    configure_logging()

    logger = logging.getLogger("finassist")

    assert len(logger.handlers) == 1


def test_get_logger():
    """Verify that application loggers use the correct namespace."""

    logger = get_logger("assistant")

    assert isinstance(logger, logging.Logger)
    assert logger.name == "finassist.assistant"


def test_logging_output(capsys):
    """Verify that structured logs are written to stdout."""

    configure_logging()

    logger = get_logger("test")
    logger.info("Structured logging test")

    captured = capsys.readouterr()
    result = json.loads(captured.out)

    assert result["message"] == "Structured logging test"
    assert result["level"] == "INFO"
    assert result["logger"] == "finassist.test"


def test_debug_messages_are_filtered(capsys):
    """Ensure debug messages are filtered at INFO level."""

    configure_logging()

    logger = get_logger("test")
    logger.debug("This message should not appear")

    captured = capsys.readouterr()

    assert captured.out == ""
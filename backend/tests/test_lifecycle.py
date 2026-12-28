
"""Automated tests for the FinAssist AI application lifecycle."""

from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.core.config import get_settings
from backend.app.main import app


def test_application_startup():
    """Verify that structured logging is configured during startup."""

    with (
        patch("backend.app.main.configure_logging") as mock_configure,
        TestClient(app),
    ):
        mock_configure.assert_called_once()


def test_application_shutdown():
    """Verify that application shutdown is logged correctly."""

    with patch("backend.app.main.logger") as mock_logger:
        with TestClient(app):
            pass

        mock_logger.info.assert_any_call(
            "FinAssist AI application shutting down"
        )


def test_application_startup_logging():
    """Verify that application startup is logged correctly."""

    with patch("backend.app.main.logger") as mock_logger, TestClient(app):
        mock_logger.info.assert_any_call(
            "FinAssist AI application starting"
        )


def test_application_metadata():
    """Verify application metadata and configuration."""

    settings = get_settings()

    assert app.title == settings.app_name
    assert app.version == "0.1.0"
    assert app.debug == settings.app_debug


def test_application_health_during_lifespan():
    """Verify that the API is available during its lifecycle."""

    with TestClient(app) as client:
        response = client.get("/health")

        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


"""Automated verification of FinAssist AI OpenAPI documentation."""

import pytest
from fastapi.testclient import TestClient

from backend.app.api.responses import document_error_response
from backend.app.core.exception_handlers import HTTP_ERROR_MESSAGES
from backend.app.main import app
from backend.app.schemas.error import ErrorResponse

ERROR_STATUS_CODES = [400, 404, 422, 429, 500, 503]


@pytest.fixture
def client():
    """Provide a FinAssist AI test client."""

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def openapi_schema():
    """Provide the generated OpenAPI specification."""

    return app.openapi()


def test_openapi_endpoint_is_accessible(client):
    """Verify that the OpenAPI specification is accessible."""

    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"


def test_swagger_documentation_is_accessible(client):
    """Verify that Swagger UI remains accessible."""

    response = client.get("/docs")

    assert response.status_code == 200
    assert "Swagger UI" in response.text


def test_openapi_application_title(openapi_schema):
    """Verify the documented application title."""

    assert openapi_schema["info"]["title"] == "FinAssist AI"


def test_openapi_application_version(openapi_schema):
    """Verify the documented application version."""

    assert openapi_schema["info"]["version"] == "0.1.0"


def test_assistant_documented_response_codes(openapi_schema):
    """Verify all documented assistant response codes."""

    responses = openapi_schema["paths"]["/ask"]["post"]["responses"]

    assert set(responses) == {
        "200",
        "400",
        "404",
        "422",
        "429",
        "500",
        "503",
    }


def test_health_documented_response_codes(openapi_schema):
    """Verify the documented health response codes."""

    responses = openapi_schema["paths"]["/health"]["get"]["responses"]

    assert set(responses) == {"200", "500"}


@pytest.mark.parametrize("status_code", ERROR_STATUS_CODES)
def test_assistant_error_schema_reference(
    openapi_schema,
    status_code,
):
    """Verify that errors reference the standard error schema."""

    response = openapi_schema["paths"]["/ask"]["post"]["responses"][
        str(status_code)
    ]

    schema = response["content"]["application/json"]["schema"]

    assert schema["$ref"] == "#/components/schemas/ErrorResponse"


@pytest.mark.parametrize("status_code", ERROR_STATUS_CODES)
def test_assistant_error_examples(
    openapi_schema,
    status_code,
):
    """Verify documented error codes and messages."""

    error_code, message = HTTP_ERROR_MESSAGES[status_code]

    response = openapi_schema["paths"]["/ask"]["post"]["responses"][
        str(status_code)
    ]

    example = response["content"]["application/json"]["example"]

    assert example == {
        "error": {
            "code": error_code,
            "message": message,
        },
    }


@pytest.mark.parametrize("status_code", ERROR_STATUS_CODES)
def test_documented_examples_are_valid(
    openapi_schema,
    status_code,
):
    """Verify that documented examples satisfy the error schema."""

    response = openapi_schema["paths"]["/ask"]["post"]["responses"][
        str(status_code)
    ]

    example = response["content"]["application/json"]["example"]

    validated = ErrorResponse.model_validate(example)

    assert validated.model_dump(mode="json") == example


@pytest.mark.parametrize("status_code", ERROR_STATUS_CODES)
def test_reusable_error_documentation(status_code):
    """Verify reusable response documentation definitions."""

    documentation = document_error_response(status_code)

    error_code, message = HTTP_ERROR_MESSAGES[status_code]

    assert documentation["model"] is ErrorResponse
    assert documentation["description"] == message

    assert documentation["content"]["application/json"]["example"] == {
        "error": {
            "code": error_code,
            "message": message,
        },
    }


def test_error_response_component_exists(openapi_schema):
    """Verify that the standard error response is documented."""

    schemas = openapi_schema["components"]["schemas"]

    assert "ErrorResponse" in schemas


def test_error_detail_component_exists(openapi_schema):
    """Verify that the nested error detail is documented."""

    schemas = openapi_schema["components"]["schemas"]

    assert "ErrorDetail" in schemas


def test_error_response_requires_error_field(openapi_schema):
    """Verify the required error response field."""

    schema = openapi_schema["components"]["schemas"]["ErrorResponse"]

    assert "error" in schema["required"]


def test_error_detail_requires_code_and_message(openapi_schema):
    """Verify the required error detail fields."""

    schema = openapi_schema["components"]["schemas"]["ErrorDetail"]

    assert set(schema["required"]) == {"code", "message"}


def test_validation_response_matches_documentation(
    client,
    openapi_schema,
):
    """Verify that runtime validation matches its documented example."""

    response = client.post("/ask", json={})

    documented = openapi_schema["paths"]["/ask"]["post"]["responses"][
        "422"
    ]["content"]["application/json"]["example"]

    assert response.status_code == 422
    assert response.json() == documented


def test_health_error_schema_reference(openapi_schema):
    """Verify the documented health error response schema."""

    response = openapi_schema["paths"]["/health"]["get"]["responses"][
        "500"
    ]

    schema = response["content"]["application/json"]["schema"]

    assert schema["$ref"] == "#/components/schemas/ErrorResponse"


def test_health_error_example(openapi_schema):
    """Verify the documented health error example."""

    response = openapi_schema["paths"]["/health"]["get"]["responses"][
        "500"
    ]

    example = response["content"]["application/json"]["example"]

    assert example == {
        "error": {
            "code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected application error occurred.",
        },
    }


def test_successful_assistant_schema_is_preserved(openapi_schema):
    """Verify that successful assistant documentation is unchanged."""

    response = openapi_schema["paths"]["/ask"]["post"]["responses"][
        "200"
    ]

    schema = response["content"]["application/json"]["schema"]

    assert schema["$ref"] == "#/components/schemas/QuestionResponse"


"""API boundary and edge case tests for FinAssist AI."""

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.schemas.assistant import QuestionResponse
from backend.app.schemas.error import ErrorResponse


@pytest.fixture
def client():
    """Provide an application test client."""

    with TestClient(app) as test_client:
        yield test_client


@pytest.mark.parametrize("length", [1, 2, 1999, 2000])
def test_valid_question_length_boundaries(client, length):
    """Verify accepted question lengths."""

    response = client.post(
        "/ask",
        json={"question": "A" * length},
    )

    assert response.status_code == 200

    QuestionResponse.model_validate(response.json())


@pytest.mark.parametrize("length", [0, 2001, 5000, 10000])
def test_invalid_question_length_boundaries(client, length):
    """Verify rejection of invalid question lengths."""

    response = client.post(
        "/ask",
        json={"question": "A" * length},
    )

    assert response.status_code == 422

    error = ErrorResponse.model_validate(response.json())

    assert error.error.code == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    "question",
    [
        " What is a savings account? ",
        "\tWhat is compound interest?\t",
        "\nWhat is a home loan?\n",
        " \n\tWhat is a fixed deposit?\t\n ",
    ],
)
def test_surrounding_whitespace(client, question):
    """Verify acceptance of questions with surrounding whitespace."""

    response = client.post(
        "/ask",
        json={"question": question},
    )

    assert response.status_code == 200

    QuestionResponse.model_validate(response.json())


@pytest.mark.parametrize(
    "question",
    [
        " ",
        "\t",
        "\n",
        "\r\n\t ",
        "\u00a0",
        "\u2003",
    ],
)
def test_whitespace_only_questions(client, question):
    """Verify rejection of whitespace-only questions."""

    response = client.post(
        "/ask",
        json={"question": question},
    )

    assert response.status_code == 422

    error = ErrorResponse.model_validate(response.json())

    assert error.error.code == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    "question",
    [
        "What is R1,000.50 in savings?",
        "What is 5% compound interest?",
        "Iyini inzalo?",
        "Qu'est-ce qu'un compte bancaire?",
        "O que é uma conta bancária?",
        "What is the value of €100?",
        "What is the value of £500?",
        "How can I save money? 💰",
        "銀行口座とは何ですか？",
    ],
)
def test_unicode_and_special_characters(client, question):
    """Verify support for Unicode and financial symbols."""

    response = client.post(
        "/ask",
        json={"question": question},
    )

    assert response.status_code == 200

    QuestionResponse.model_validate(response.json())


def test_unicode_question_at_maximum_length(client):
    """Verify that the limit accepts Unicode characters."""

    response = client.post(
        "/ask",
        json={"question": "é" * 2000},
    )

    assert response.status_code == 200


def test_unicode_question_above_maximum_length(client):
    """Verify rejection of oversized Unicode questions."""

    response = client.post(
        "/ask",
        json={"question": "é" * 2001},
    )

    assert response.status_code == 422


def test_maximum_length_after_whitespace_removal(client):
    """Verify length validation after trimming whitespace."""

    response = client.post(
        "/ask",
        json={"question": " " + ("A" * 2000) + " "},
    )

    assert response.status_code == 200


@pytest.mark.parametrize(
    "payload",
    [
        [],
        ["What is interest?"],
        "What is interest?",
        123,
        True,
    ],
)
def test_invalid_top_level_json_types(client, payload):
    """Verify rejection of unexpected JSON structures."""

    response = client.post("/ask", json=payload)

    assert response.status_code == 422

    ErrorResponse.model_validate(response.json())


@pytest.mark.parametrize(
    "body",
    [
        "{",
        '{"question":',
        '{"question": "Test",}',
        '{"question": "Test"',
        "not-json",
    ],
)
def test_malformed_json_requests(client, body):
    """Verify controlled responses to malformed JSON."""

    response = client.post(
        "/ask",
        content=body,
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422

    error = ErrorResponse.model_validate(response.json())

    assert error.error.code == "VALIDATION_ERROR"


def test_empty_request_body(client):
    """Verify rejection of a missing request body."""

    response = client.post("/ask")

    assert response.status_code == 422

    ErrorResponse.model_validate(response.json())


def test_null_request_body(client):
    """Verify rejection of a null JSON request body."""

    response = client.post(
        "/ask",
        content="null",
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422

    ErrorResponse.model_validate(response.json())


def test_recovery_after_boundary_failures(client):
    """Verify availability after multiple invalid requests."""

    invalid_questions = [
        "",
        " ",
        "A" * 2001,
        "A" * 10000,
    ]

    for question in invalid_questions:
        response = client.post(
            "/ask",
            json={"question": question},
        )

        assert response.status_code == 422

    valid_response = client.post(
        "/ask",
        json={"question": "What is compound interest?"},
    )

    assert valid_response.status_code == 200

    QuestionResponse.model_validate(valid_response.json())

    health_response = client.get("/health")

    assert health_response.status_code == 200
    assert health_response.json() == {"status": "ok"}

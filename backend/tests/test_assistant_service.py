
"""Automated unit tests for the FinAssist AI assistant service."""

from unittest.mock import patch

import pytest
from pydantic import ValidationError

from backend.app.schemas.assistant import QuestionRequest, QuestionResponse
from backend.app.services.assistant_service import AssistantService


@pytest.fixture
def service() -> AssistantService:
    """Provide an assistant service instance for each test."""

    return AssistantService()


def test_process_valid_question(service):
    """Verify that a valid banking question is processed."""

    request = QuestionRequest(
        question="What is a savings account?"
    )

    response = service.process_question(request)

    assert response.answer == "Echo: What is a savings account?"


def test_response_type(service):
    """Verify that the service returns a QuestionResponse."""

    request = QuestionRequest(question="What is a credit card?")

    response = service.process_question(request)

    assert isinstance(response, QuestionResponse)


def test_response_sources_are_empty(service):
    """Verify that placeholder responses contain no citations."""

    request = QuestionRequest(question="What is a personal loan?")

    response = service.process_question(request)

    assert response.sources == []


def test_question_whitespace_handling(service):
    """Verify that validated questions have trimmed whitespace."""

    request = QuestionRequest(
        question="   What is compound interest?   "
    )

    response = service.process_question(request)

    assert response.answer == "Echo: What is compound interest?"


@pytest.mark.parametrize(
    "question",
    [
        "",
        " ",
        "   ",
        "\n\t",
    ],
)
def test_invalid_question_rejected_before_service(service, question):
    """Verify that invalid questions never reach the service."""

    with (
        patch.object(service, "process_question") as mock_process,
        pytest.raises(ValidationError),
    ):
        service.process_question(
            QuestionRequest(question=question)
        )

    mock_process.assert_not_called()


@pytest.mark.parametrize(
    "question",
    [
        "What is a savings account?",
        "How does a credit card work?",
        "What is a home loan?",
        "What is compound interest?",
        "What is a fixed deposit?",
    ],
)
def test_multiple_banking_questions(service, question):
    """Verify consistent processing of different questions."""

    request = QuestionRequest(question=question)

    response = service.process_question(request)

    assert response.answer == f"Echo: {question}"
    assert response.sources == []


def test_response_serialization(service):
    """Verify that responses can be serialized correctly."""

    request = QuestionRequest(question="What is a debit card?")

    response = service.process_question(request)

    assert response.model_dump() == {
        "answer": "Echo: What is a debit card?",
        "sources": [],
    }


def test_service_responses_are_independent(service):
    """Verify that separate requests produce separate responses."""

    first_response = service.process_question(
        QuestionRequest(question="What is a loan?")
    )

    second_response = service.process_question(
        QuestionRequest(question="What is interest?")
    )

    assert first_response is not second_response
    assert first_response.sources is not second_response.sources
    assert first_response.answer == "Echo: What is a loan?"
    assert second_response.answer == "Echo: What is interest?"


def test_service_logging(service):
    """Verify that service operational events are logged."""

    request = QuestionRequest(question="What is a bank account?")

    with patch(
        "backend.app.services.assistant_service.logger"
    ) as mock_logger:
        service.process_question(request)

    mock_logger.info.assert_any_call(
        "Processing assistant question"
    )

    mock_logger.info.assert_any_call(
        "Assistant question processed successfully"
    )

    assert mock_logger.info.call_count == 2


def test_sensitive_question_is_not_logged(service):
    """Verify that raw question contents are not logged."""

    sensitive_question = "My test account number is 123456789"

    request = QuestionRequest(question=sensitive_question)

    with patch(
        "backend.app.services.assistant_service.logger"
    ) as mock_logger:
        service.process_question(request)

    assert sensitive_question not in str(mock_logger.mock_calls)
    assert "123456789" not in str(mock_logger.mock_calls)

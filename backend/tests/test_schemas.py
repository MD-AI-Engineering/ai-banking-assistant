
"""Automated tests for the FinAssist AI assistant schemas."""

import pytest
from pydantic import ValidationError

from backend.app.schemas.assistant import (
    DocumentSource,
    QuestionRequest,
    QuestionResponse,
)

# ==========================================
# Question request tests
# ==========================================


def test_valid_question():
    """Verify that a valid question is accepted."""

    request = QuestionRequest(
        question="What is a savings account?"
    )

    assert request.question == "What is a savings account?"


def test_question_whitespace_is_removed():
    """Verify that surrounding whitespace is removed."""

    request = QuestionRequest(
        question="   What is a savings account?   "
    )

    assert request.question == "What is a savings account?"


@pytest.mark.parametrize("question", ["", " ", "   ", "\n\t"])
def test_empty_question_is_rejected(question):
    """Verify that empty and whitespace-only questions are rejected."""

    with pytest.raises(ValidationError):
        QuestionRequest(question=question)


def test_question_at_maximum_length():
    """Verify that a question containing 2000 characters is accepted."""

    question = "a" * 2000

    request = QuestionRequest(question=question)

    assert len(request.question) == 2000


def test_question_exceeds_maximum_length():
    """Verify that questions exceeding 2000 characters are rejected."""

    with pytest.raises(ValidationError):
        QuestionRequest(question="a" * 2001)


def test_missing_question():
    """Verify that the question field is required."""

    with pytest.raises(ValidationError):
        QuestionRequest()


@pytest.mark.parametrize(
    "question",
    [123, True, None, [], {}],
)
def test_invalid_question_type(question):
    """Verify that non-string question values are rejected."""

    with pytest.raises(ValidationError):
        QuestionRequest(question=question)


def test_unexpected_request_fields_are_rejected():
    """Verify that unexpected request fields are forbidden."""

    with pytest.raises(ValidationError):
        QuestionRequest(
            question="What is a savings account?",
            unexpected_field="invalid",
        )


# ==========================================
# Document source tests
# ==========================================


def test_valid_document_source():
    """Verify that a complete document citation is accepted."""

    source = DocumentSource(
        document_id="BANK-001",
        title="Savings Account Product Guide",
        page_number=3,
        excerpt="Customers earn interest on qualifying balances.",
    )

    assert source.document_id == "BANK-001"
    assert source.title == "Savings Account Product Guide"
    assert source.page_number == 3
    assert source.excerpt == (
        "Customers earn interest on qualifying balances."
    )


def test_document_source_optional_fields():
    """Verify that page number and excerpt are optional."""

    source = DocumentSource(
        document_id="BANK-001",
        title="Savings Account Product Guide",
    )

    assert source.page_number is None
    assert source.excerpt is None


@pytest.mark.parametrize("page_number", [0, -1, -10])
def test_invalid_document_page_number(page_number):
    """Verify that document page numbers must be positive."""

    with pytest.raises(ValidationError):
        DocumentSource(
            document_id="BANK-001",
            title="Savings Account Product Guide",
            page_number=page_number,
        )


def test_empty_document_id_is_rejected():
    """Verify that a document identifier cannot be empty."""

    with pytest.raises(ValidationError):
        DocumentSource(
            document_id="",
            title="Savings Account Product Guide",
        )


def test_empty_document_title_is_rejected():
    """Verify that a document title cannot be empty."""

    with pytest.raises(ValidationError):
        DocumentSource(
            document_id="BANK-001",
            title="",
        )


# ==========================================
# Question response tests
# ==========================================


def test_valid_question_response():
    """Verify that a valid assistant response is accepted."""

    response = QuestionResponse(
        answer="A savings account helps customers save money."
    )

    assert response.answer == (
        "A savings account helps customers save money."
    )
    assert response.sources == []


def test_question_response_with_sources():
    """Verify that assistant responses support document citations."""

    source = DocumentSource(
        document_id="BANK-001",
        title="Savings Account Product Guide",
        page_number=3,
    )

    response = QuestionResponse(
        answer="Savings accounts may earn interest.",
        sources=[source],
    )

    assert len(response.sources) == 1
    assert response.sources[0].document_id == "BANK-001"
    assert response.sources[0].page_number == 3


def test_empty_answer_is_rejected():
    """Verify that an empty assistant answer is rejected."""

    with pytest.raises(ValidationError):
        QuestionResponse(answer="")


def test_missing_answer_is_rejected():
    """Verify that the answer field is required."""

    with pytest.raises(ValidationError):
        QuestionResponse()


def test_response_sources_are_independent():
    """Verify that responses do not share mutable source lists."""

    first_response = QuestionResponse(answer="First answer")
    second_response = QuestionResponse(answer="Second answer")

    first_response.sources.append(
        DocumentSource(
            document_id="BANK-001",
            title="Savings Account Product Guide",
        )
    )

    assert len(first_response.sources) == 1
    assert second_response.sources == []


def test_response_serialization():
    """Verify that the response can be serialized correctly."""

    response = QuestionResponse(answer="Test answer")

    assert response.model_dump() == {
        "answer": "Test answer",
        "sources": [],
    }

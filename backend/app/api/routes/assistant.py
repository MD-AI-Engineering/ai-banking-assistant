
"""AI assistant endpoints for FinAssist AI."""

from typing import Annotated

from fastapi import APIRouter, Depends

from backend.app.api.dependencies import get_assistant_service
from backend.app.api.responses import ASSISTANT_ERROR_RESPONSES
from backend.app.core.logging import get_logger
from backend.app.schemas.assistant import QuestionRequest, QuestionResponse
from backend.app.services.assistant_service import AssistantService

router = APIRouter(tags=["Assistant"])
logger = get_logger("api.assistant")


@router.post(
    "/ask",
    response_model=QuestionResponse,
    responses=ASSISTANT_ERROR_RESPONSES,
    summary="Ask the banking assistant",
    description="Submit a banking-related question to FinAssist AI.",
)
def ask(
    body: QuestionRequest,
    service: Annotated[
        AssistantService,
        Depends(get_assistant_service),
    ],
) -> QuestionResponse:
    """Process a validated banking question."""

    logger.info("Assistant question received")

    return service.process_question(body)

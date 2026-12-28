
"""Assistant business logic for FinAssist AI."""

from backend.app.core.logging import get_logger
from backend.app.schemas.assistant import (
    QuestionRequest,
    QuestionResponse,
)

logger = get_logger("services.assistant")


class AssistantService:
    """Coordinate banking assistant operations."""

    def process_question(
        self,
        request: QuestionRequest,
    ) -> QuestionResponse:
        """Process a validated banking question."""

        logger.info("Processing assistant question")

        # Placeholder response until Azure AI integration.
        response = QuestionResponse(
            answer=f"Echo: {request.question}",
            sources=[],
        )

        logger.info("Assistant question processed successfully")

        return response

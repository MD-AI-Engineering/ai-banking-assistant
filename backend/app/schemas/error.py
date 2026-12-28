
"""Standardised error response schemas for FinAssist AI."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints


class ErrorDetail(BaseModel):
    """Describe a controlled application error."""

    model_config = ConfigDict(extra="forbid")

    code: Annotated[
        str,
        StringConstraints(
            strict=True,
            strip_whitespace=True,
            min_length=1,
            max_length=100,
            pattern=r"^[A-Z][A-Z0-9_]*$",
        ),
    ]

    message: Annotated[
        str,
        StringConstraints(
            strict=True,
            strip_whitespace=True,
            min_length=1,
            max_length=500,
        ),
    ]


class ErrorResponse(BaseModel):
    """Represent a standardised API error response."""

    model_config = ConfigDict(extra="forbid")

    error: ErrorDetail

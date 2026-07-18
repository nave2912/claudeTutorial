"""
Data contracts for the Calculator tool/service.

Why this exists:
- The service (server-side) and the client (agent-side) both import these
  models, so the request/response shape can never silently drift between them.
- Strong typing + pydantic validation means malformed requests (wrong types,
  unsupported operation, etc.) are rejected automatically at the HTTP boundary
  with a clear 422 response, before any business logic runs.
"""

from typing import Literal

from pydantic import BaseModel, Field

Operation = Literal["add", "subtract", "multiply", "divide"]


class CalculationRequest(BaseModel):
    """Input contract for a calculation."""

    operation: Operation = Field(..., description="Arithmetic operation to perform.")
    a: float = Field(..., description="First operand.")
    b: float = Field(..., description="Second operand.")


class CalculationResponse(BaseModel):
    """Output contract for a calculation."""

    operation: Operation
    a: float
    b: float
    result: float


class ErrorResponse(BaseModel):
    """Standard error shape returned by the service on failure."""

    error: str
    detail: str

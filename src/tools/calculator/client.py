"""
Calculator tool client.

This is the *agent-side* counterpart to the calculator service. It implements
ToolClient so the agent can treat it identically to any other future tool.
All HTTP/network concerns (timeouts, retries, error translation) live here —
the agent never touches httpx directly.
"""

from typing import Any

import httpx

from src.core.exceptions import ServiceUnavailableError, ToolExecutionError, ValidationError
from src.core.logging_config import get_logger
from src.tools.base import ToolClient
from src.tools.calculator.schemas import CalculationRequest, CalculationResponse

logger = get_logger(__name__)


class CalculatorToolClient(ToolClient):
    """Agent-facing client for the Calculator microservice."""

    name = "calculate"
    description = (
        "Perform a basic arithmetic operation (add, subtract, multiply, divide) "
        "on two numbers. Use this whenever the user asks for a numeric calculation "
        "instead of computing it yourself, since this tool guarantees an exact result."
    )
    input_schema: dict[str, Any] = {
        "type": "object",
        "properties": {
            "operation": {
                "type": "string",
                "enum": ["add", "subtract", "multiply", "divide"],
                "description": "The arithmetic operation to perform.",
            },
            "a": {"type": "number", "description": "First operand."},
            "b": {"type": "number", "description": "Second operand."},
        },
        "required": ["operation", "a", "b"],
    }

    def __init__(
        self,
        base_url: str,
        timeout_seconds: float = 5.0,
        max_retries: int = 2,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout_seconds = timeout_seconds
        self._max_retries = max_retries
        # Injectable transport lets tests use httpx.MockTransport instead of
        # hitting a real network socket -- no live server needed to unit test
        # retry/error-handling behavior.
        self._transport = transport

    async def call(self, **kwargs: Any) -> dict[str, Any]:
        """Call the calculator service's /calculate endpoint.

        Validates input locally first (fail fast, no network call for garbage
        input), then performs the HTTP call with a small retry budget for
        transient failures, and finally translates any failure into one of
        our own exception types so the agent layer never has to know about
        httpx or FastAPI error shapes.
        """
        request = CalculationRequest.model_validate(kwargs)

        last_error: Exception | None = None
        async with httpx.AsyncClient(
            timeout=self._timeout_seconds, transport=self._transport
        ) as client:
            for attempt in range(1, self._max_retries + 2):  # +1 initial try
                try:
                    response = await client.post(
                        f"{self._base_url}/calculate",
                        json=request.model_dump(),
                    )
                except httpx.RequestError as exc:
                    last_error = exc
                    logger.warning(
                        "Calculator service unreachable (attempt %s/%s): %s",
                        attempt, self._max_retries + 1, exc,
                    )
                    continue

                if response.status_code == 400:
                    detail = response.json().get("detail", "Invalid calculation.")
                    raise ValidationError(detail)

                if response.status_code >= 500:
                    last_error = ToolExecutionError(f"Calculator service error: {response.text}")
                    logger.warning(
                        "Calculator service returned %s (attempt %s/%s)",
                        response.status_code, attempt, self._max_retries + 1,
                    )
                    continue

                response.raise_for_status()
                result = CalculationResponse.model_validate(response.json())
                return result.model_dump()

        raise ServiceUnavailableError(
            f"Calculator service at {self._base_url} did not respond successfully "
            f"after {self._max_retries + 1} attempts."
        ) from last_error

"""
Calculator microservice.

This is a genuinely independent service: it has no knowledge of agents, Claude,
or the rest of the system. It could be deployed, scaled, versioned, and tested
completely on its own. It exposes basic arithmetic over HTTP.

Run standalone:
    uvicorn src.tools.calculator.service:app --host 127.0.0.1 --port 8001
"""

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from src.core.exceptions import ValidationError
from src.core.logging_config import get_logger
from src.tools.calculator.schemas import CalculationRequest, CalculationResponse

logger = get_logger(__name__)

app = FastAPI(
    title="Calculator Tool Service",
    description="Independent microservice exposing basic arithmetic operations.",
    version="1.0.0",
)

# The business logic itself: intentionally tiny, since arithmetic is not the point
# of this project — clean service boundaries and error handling are.
_OPERATIONS = {
    "add": lambda a, b: a + b,
    "subtract": lambda a, b: a - b,
    "multiply": lambda a, b: a * b,
    "divide": lambda a, b: a / b,  # zero-division guarded explicitly below
}


def compute(operation: str, a: float, b: float) -> float:
    """Pure business-logic function, kept separate from the HTTP layer.

    Keeping this separate from the FastAPI route means it can be unit-tested
    directly with plain function calls, with no HTTP client / server needed.
    """
    if operation == "divide" and b == 0:
        raise ValidationError("Cannot divide by zero.")
    return _OPERATIONS[operation](a, b)


@app.get("/health")
def health_check() -> dict[str, str]:
    """Liveness/readiness probe. Lets an orchestrator or the agent's client
    verify the service is up before sending real traffic."""
    return {"status": "ok"}


@app.post(
    "/calculate",
    response_model=CalculationResponse,
    responses={400: {"description": "Invalid calculation, e.g. divide by zero."}},
)
def calculate(request: CalculationRequest) -> CalculationResponse:
    """Perform a basic arithmetic operation.

    FastAPI + the Pydantic CalculationRequest model already guarantee:
    - `operation` is one of the four supported literals
    - `a` and `b` are valid floats
    before this function body even runs. We only need to handle the one
    business rule that a type system can't express: division by zero.
    """
    logger.info("Calculation requested: %s(%s, %s)", request.operation, request.a, request.b)
    try:
        result = compute(request.operation, request.a, request.b)
    except ValidationError as exc:
        logger.warning("Validation failed: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    response = CalculationResponse(
        operation=request.operation, a=request.a, b=request.b, result=result
    )
    logger.info("Calculation result: %s", response.result)
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request, exc: Exception) -> JSONResponse:
    """Catch-all so unexpected errors never leak a raw stack trace to a caller.

    Any bug we didn't anticipate still gets logged with full detail server-side,
    but the client only sees a generic 500 — good practice for any real service.
    """
    logger.exception("Unhandled error in calculator service: %s", exc)
    return JSONResponse(status_code=500, content={"error": "internal_error", "detail": "Unexpected server error."})

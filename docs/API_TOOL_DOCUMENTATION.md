# API / Tool Documentation

## 1. Available Tools / Endpoints

### 1.1 Calculator Service (HTTP API)

Base URL: `http://{CALCULATOR_SERVICE_HOST}:{CALCULATOR_SERVICE_PORT}` (default `http://127.0.0.1:8001`)

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Liveness/readiness probe. |
| `POST` | `/calculate` | Perform a basic arithmetic operation. |

FastAPI also auto-generates interactive docs while the service is running,
at `http://127.0.0.1:8001/docs` (Swagger UI) and `/redoc`.

### 1.2 `calculate` Tool (Claude tool-use definition)

This is the tool definition the Calculator Agent registers with Claude
(`CalculatorToolClient.to_anthropic_tool_definition()`), matching the
Anthropic Messages API tool-use format:

```json
{
  "name": "calculate",
  "description": "Perform a basic arithmetic operation (add, subtract, multiply, divide) on two numbers. Use this whenever the user asks for a numeric calculation instead of computing it yourself, since this tool guarantees an exact result.",
  "input_schema": {
    "type": "object",
    "properties": {
      "operation": {
        "type": "string",
        "enum": ["add", "subtract", "multiply", "divide"],
        "description": "The arithmetic operation to perform."
      },
      "a": { "type": "number", "description": "First operand." },
      "b": { "type": "number", "description": "Second operand." }
    },
    "required": ["operation", "a", "b"]
  }
}
```

## 2. Input / Output Formats

### `GET /health`

**Response `200 OK`:**
```json
{ "status": "ok" }
```

### `POST /calculate`

**Request body** (`CalculationRequest`):

```json
{
  "operation": "add",
  "a": 4,
  "b": 5
}
```

| Field | Type | Constraints |
|---|---|---|
| `operation` | string | One of: `"add"`, `"subtract"`, `"multiply"`, `"divide"` |
| `a` | number | Any float |
| `b` | number | Any float (must not be `0` when `operation` is `"divide"`) |

**Success response `200 OK`** (`CalculationResponse`):

```json
{
  "operation": "add",
  "a": 4.0,
  "b": 5.0,
  "result": 9.0
}
```

## 3. Error Handling

| Scenario | HTTP status | Response body | Raised as (client-side) |
|---|---|---|---|
| Divide by zero | `400 Bad Request` | `{"detail": "Cannot divide by zero."}` | `ValidationError` |
| Unknown `operation` value | `422 Unprocessable Entity` | Pydantic validation error detail (automatic) | pydantic `ValidationError` (schema-level, before any network call) |
| Missing required field | `422 Unprocessable Entity` | Pydantic validation error detail (automatic) | pydantic `ValidationError` |
| Service returns `5xx` | — (retried) | — | Retried up to `tool_request_max_retries` times, then `ServiceUnavailableError` |
| Network error / service unreachable | — | — | Retried, then `ServiceUnavailableError` |
| Unexpected server-side exception | `500 Internal Server Error` | `{"error": "internal_error", "detail": "Unexpected server error."}` | `ToolExecutionError` (generic 5xx handling) |

**Error-handling philosophy:** business-rule errors (like divide-by-zero)
are distinguished from infrastructure errors (like the service being down).
Both are ultimately surfaced to the agent as a string, which the agent
returns to Claude as a `tool_result`, so the model can explain the failure
to the user in natural language rather than the process crashing. See
[Solution Architecture — Data Flow](./SOLUTION_ARCHITECTURE.md#3-data-flow).

## 4. Sample Requests and Responses

### Addition

```bash
curl -X POST http://127.0.0.1:8001/calculate \
  -H "Content-Type: application/json" \
  -d '{"operation": "add", "a": 4, "b": 5}'
```
```json
{"operation": "add", "a": 4.0, "b": 5.0, "result": 9.0}
```

### Division by zero

```bash
curl -X POST http://127.0.0.1:8001/calculate \
  -H "Content-Type: application/json" \
  -d '{"operation": "divide", "a": 1, "b": 0}'
```
```json
{"detail": "Cannot divide by zero."}
```
_(HTTP 400)_

### Invalid operation

```bash
curl -X POST http://127.0.0.1:8001/calculate \
  -H "Content-Type: application/json" \
  -d '{"operation": "pow", "a": 1, "b": 2}'
```
```json
{
  "detail": [
    {
      "type": "literal_error",
      "loc": ["body", "operation"],
      "msg": "Input should be 'add', 'subtract', 'multiply' or 'divide'",
      "input": "pow",
      "ctx": {"expected": "'add', 'subtract', 'multiply' or 'divide'"}
    }
  ]
}
```
_(HTTP 422 — all responses above were captured from a real, running instance of the service.)_

### End-to-end via the agent

```bash
python -m src.main "What is 12 times 7?"
```
```text
12 times 7 is 84.
```

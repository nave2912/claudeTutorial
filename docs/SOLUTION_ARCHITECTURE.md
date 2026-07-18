# Solution Architecture

## 1. High-Level Architecture

The system is composed of two independently-runnable processes:

1. **The Calculator Agent process** (`python -m src.main`) — a CLI process
   that holds the conversation with the user and with Claude, and calls out
   to tool services as needed.
2. **The Calculator Service process** (`uvicorn src.tools.calculator.service:app`)
   — a standalone FastAPI microservice exposing arithmetic over HTTP.

These two processes communicate over plain HTTP/JSON. Neither process
depends on the other's source code beyond the shared `schemas.py` contract
and the `ToolClient` interface — they could be deployed on different hosts,
in different containers, or written in entirely different languages on the
service side, without changing the agent's code.

See also: [Architecture Diagrams](./ARCHITECTURE_DIAGRAM.md) for the visual
Mermaid diagrams referenced below.

## 2. Component Interactions

| Component | Talks to | Protocol | Purpose |
|---|---|---|---|
| User | Calculator Agent | stdin/stdout (CLI) or a single CLI argument | Submit a natural-language request, receive an answer. |
| Calculator Agent | Anthropic API (Claude) | HTTPS (Anthropic Messages API) | Interpret the request; decide whether/how to call the `calculate` tool. |
| Calculator Agent | CalculatorToolClient | In-process Python call (`await tool.call(...)`) | Delegate a specific arithmetic operation. |
| CalculatorToolClient | Calculator Service | HTTP/JSON (`POST /calculate`) | Perform the actual computation. |
| Calculator Service | — | — | Pure business logic + validation; no outbound calls. |

## 3. Data Flow

A single user request flows through the system as follows:

1. User submits a message, e.g. *"What is 12 times 7?"*
2. `CalculatorAgent.run()` sends the message, a system prompt, and the
   `calculate` tool definition (JSON Schema) to Claude via the Messages API.
3. Claude responds with `stop_reason = "tool_use"` and a `tool_use` content
   block: `{"name": "calculate", "input": {"operation": "multiply", "a": 12, "b": 7}}`.
4. The agent looks up the `calculate` tool in its `tools` dict and calls
   `CalculatorToolClient.call(operation="multiply", a=12, b=7)`.
5. The tool client validates the input locally against `CalculationRequest`,
   then issues `POST http://127.0.0.1:8001/calculate` with that JSON body.
6. The Calculator Service validates the request again at the HTTP boundary
   (defense in depth), executes `compute("multiply", 12, 7)`, and returns
   `{"operation": "multiply", "a": 12, "b": 7, "result": 84}`.
7. The tool client parses this into a `CalculationResponse` and returns it
   to the agent as a plain dict.
8. The agent formats the result as a Claude `tool_result` message and sends
   the updated conversation back to Claude.
9. Claude responds with `stop_reason = "end_turn"` and a text block, e.g.
   *"12 times 7 is 84."*
10. The agent extracts and returns that text to the user.

If any step in 5–7 fails (network error, service down, business-rule
violation like divide-by-zero), the failure is converted into a descriptive
string and fed back to Claude as the tool result (step 8), so Claude can
explain the problem in natural language instead of the process crashing.

## 4. Agent-to-Tool Communication

Communication between the agent and a tool always happens through the
**`ToolClient` interface**, never through a raw HTTP call embedded in agent
code. This has two consequences:

- **Substitutability**: a `ToolClient` implementation could target HTTP (as
  the calculator does today), gRPC, a message queue, or even an in-process
  function — the agent's code (`await tool.call(**kwargs)`) never changes.
- **Uniform tool description**: every `ToolClient` exposes
  `to_anthropic_tool_definition()`, which returns `{name, description, input_schema}`
  in exactly the shape the Anthropic Messages API expects. The agent collects
  these from all of its tools and passes them to Claude — the agent never
  hand-writes tool schemas inline.

Within the calculator's `ToolClient` implementation specifically:

- **Input validation happens twice**: once client-side (via
  `CalculationRequest.model_validate`, so malformed input never reaches the
  network) and once server-side (FastAPI's automatic Pydantic validation, so
  the service is safe even if called directly by something other than this
  client — defense in depth).
- **Transient failures are retried** a bounded number of times
  (`tool_request_max_retries`, default 2) before the client gives up and
  raises `ServiceUnavailableError`.
- **Business-rule failures** (e.g. divide by zero) are distinguished from
  **infrastructure failures** (e.g. connection refused) via different
  exception types (`ValidationError` vs. `ServiceUnavailableError`), so the
  agent — and ultimately the user — gets an accurate explanation of what
  went wrong.

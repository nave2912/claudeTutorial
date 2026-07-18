# FAQ

## Common Issues & Troubleshooting

**"ANTHROPIC_API_KEY is not set" and the process exits immediately.**
Copy `.env.example` to `.env` and set a real key. Config validation happens
at startup by design — see
[Technical Documentation — Design Decisions](./TECHNICAL_DOCUMENTATION.md#5-design-decisions).

**The agent says the calculator tool is unavailable.**
The Calculator Service isn't running, or isn't reachable at the configured
host/port. Start it with `./scripts/run_calculator_service.sh` and confirm
with `curl http://127.0.0.1:8001/health`. If you changed
`CALCULATOR_SERVICE_PORT` in `.env`, make sure the service was started on
that same port.

**`curl` to `/calculate` returns `422 Unprocessable Entity`.**
This means the request body itself didn't match the schema (wrong type, or
an `operation` outside `add`/`subtract`/`multiply`/`divide`) — check the
`detail` array in the response body, which pinpoints the offending field.
This is Pydantic/FastAPI's automatic validation, separate from business
rules like divide-by-zero (which returns `400`, not `422`).

**`curl` to `/calculate` returns `400 Bad Request` with "Cannot divide by zero."**
This is expected, correct behavior — a caught business-rule violation, not
a bug. See [API Documentation — Error Handling](./API_TOOL_DOCUMENTATION.md#3-error-handling).

**Tests fail with an import error for `src`.**
Run `pytest` from the project root (not from inside `tests/` or `src/`), so
the `src` package is importable. `pytest.ini` assumes the root as the
working directory.

**The agent seems to loop or takes a long time.**
The tool-use loop is capped at `MAX_TOOL_ITERATIONS = 5` iterations
(`src/agents/calculator_agent.py`) specifically to prevent runaway loops; if
you hit that cap, an `AgentError` is raised rather than hanging forever.

**Port `8001` is already in use.**
Change `CALCULATOR_SERVICE_PORT` in `.env` and restart both the service and
the agent so they agree on the new port.

## Design Rationale

**Why is the calculator a separate HTTP service instead of a Python function
the agent just calls?**
Because the goal of this project is to demonstrate a genuinely
service-oriented multi-agent architecture: tools that can be deployed,
scaled, and owned independently of any one agent. A function call couldn't
demonstrate a service boundary, retries, or network-failure handling. See
[Solution Architecture](./SOLUTION_ARCHITECTURE.md).

**Why does the client validate input locally before calling the service, if
the service validates it again anyway?**
Defense in depth, and efficiency: local validation avoids an unnecessary
network round-trip for obviously malformed input, while server-side
validation ensures the service is safe even when called by something other
than this specific client.

**Why two different exception types for "divide by zero" vs. "service is
down"?**
They require different responses. A business-rule violation is not a
"retry-able" failure and should be explained to the user; a network/service
failure might succeed on retry, and if it doesn't, the honest answer is "the
tool is temporarily unavailable" rather than a false claim about what the
user asked for.

**Why `pydantic-settings` instead of just reading `os.environ` directly?**
Type coercion, validation, and a single source of truth. A typo'd or
missing environment variable is caught once, at startup, with a clear
error — not discovered later as a mysterious `None` deep in the code.

## Known Limitations

- **No persistence** — the agent has no memory across separate CLI
  invocations; within `python -m src.main` (no args) interactive mode, only
  the current process's conversation history should be considered ephemeral
  (each `run()` call is currently independent — see
  [Future Improvements](./FUTURE_IMPROVEMENTS.md)).
- **No authentication** between the agent and the tool service — acceptable
  for local learning/demo use, not for a real deployment.
- **Single tool, single agent** — this is intentional for the learning
  scope, but means the "multi-agent" framing is currently demonstrated
  structurally (interfaces, composition root) rather than with multiple
  agents actually running side-by-side. See
  [Future Improvements](./FUTURE_IMPROVEMENTS.md) for how to add more.
- **No rate limiting or backpressure** on the calculator service.
- **No streaming** — the agent waits for Claude's full response rather than
  streaming tokens back to the user.
- **Float-only arithmetic** — no arbitrary-precision/decimal support, which
  is fine for a learning project but would matter for financial use cases.

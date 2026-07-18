# Technical Documentation

## 1. Project Overview

This project is a minimal, learning-focused **multi-agent application**. It
currently implements one agent — the **Calculator Agent** — which handles
natural-language arithmetic requests by delegating the actual computation to
a **Calculator Tool**, implemented as an independent HTTP microservice.

The goal is not feature richness; it's a clean, extensible reference for how
to structure an agent system so that:

- tools are independent, deployable services rather than in-process functions,
- agents and tools communicate through typed, versionable contracts,
- adding the *next* agent or tool requires implementing an interface, not
  editing existing code.

## 2. Architecture

The system has three layers plus a shared core:

| Layer | Location | Responsibility |
|---|---|---|
| Agent | `src/agents/` | Understands user intent, decides when to call a tool (via Claude's tool-use), turns tool results into a final answer. |
| Tool client | `src/tools/*/client.py` | Agent-facing adapter that implements the `ToolClient` interface and speaks the transport protocol (HTTP) to a tool service. |
| Tool service | `src/tools/*/service.py` | The actual independent microservice implementing the tool's business logic. No knowledge of agents or Claude. |
| Core | `src/core/` | Cross-cutting concerns shared by all layers: settings, logging, exceptions. No business logic. |

Two abstract interfaces make the system extensible:

- **`BaseAgent`** (`src/agents/base.py`) — every agent has a `name`, a
  dict of `ToolClient`s it can use, and an `async run(user_input) -> str`.
- **`ToolClient`** (`src/tools/base.py`) — every tool client has a `name`,
  `description`, `input_schema` (JSON Schema, fed directly to Claude), and
  an `async call(**kwargs) -> dict`.

`src/main.py` is the **composition root**: the single place where concrete
classes (`CalculatorAgent`, `CalculatorToolClient`) are instantiated and
wired together. Every other module depends only on the two interfaces above.

## 3. Directory Structure

```
claude-multi-agent/
├── README.md                    # Primary entry point
├── docs/                        # This documentation set
├── .env.example                 # Documents required/optional env vars
├── pytest.ini                   # Test runner config (asyncio mode)
├── requirements.txt             # Minimal, pinned dependencies
├── scripts/
│   └── run_calculator_service.sh
├── src/
│   ├── main.py                  # Composition root / CLI entrypoint
│   ├── core/
│   │   ├── config.py            # Settings (pydantic-settings)
│   │   ├── logging_config.py    # Shared logging setup
│   │   └── exceptions.py        # Shared exception hierarchy
│   ├── agents/
│   │   ├── base.py              # BaseAgent interface (ABC)
│   │   └── calculator_agent.py  # Calculator Agent (Claude tool-use loop)
│   └── tools/
│       ├── base.py              # ToolClient interface (ABC)
│       └── calculator/
│           ├── schemas.py       # Shared request/response contracts
│           ├── service.py       # Independent FastAPI microservice
│           └── client.py        # Agent-side HTTP client for the service
└── tests/
    ├── test_calculator_service.py
    ├── test_calculator_client.py
    └── test_calculator_agent.py
```

## 4. Technology Stack

| Concern | Choice | Why |
|---|---|---|
| Agent reasoning / tool-use | `anthropic` SDK, Claude | Native tool-use (function calling) support; the SDK is thin and well-typed. |
| Tool service framework | FastAPI | Async-native, automatic request validation via Pydantic, automatic OpenAPI docs, minimal boilerplate. |
| Tool service server | Uvicorn | Standard ASGI server for FastAPI; supports `--reload` for development. |
| Agent → tool transport | HTTP via `httpx` (async) | Simple, language-agnostic, easy to reason about; `httpx` gives first-class async support and a mockable transport for tests. |
| Data validation / contracts | Pydantic v2 | Shared request/response models between service and client prevent contract drift; validation errors are automatic and descriptive. |
| Configuration | `pydantic-settings` | Typed, validated, environment-driven config in one place; fails fast on misconfiguration. |
| Testing | `pytest`, `pytest-asyncio` | Standard, minimal-dependency async test tooling. |

No database, message queue, or container orchestration is used — deliberately,
to keep the reference implementation small and readable (see
[Known Limitations](./FAQ.md#known-limitations) and
[Future Improvements](./FUTURE_IMPROVEMENTS.md)).

## 5. Design Decisions

| Decision | Rationale |
|---|---|
| Tool is a standalone FastAPI service, not a function the agent imports | This is what makes the system genuinely "multi-service": the tool can be deployed, scaled, versioned, and owned independently of the agent process. |
| Two abstract interfaces (`BaseAgent`, `ToolClient`) | Open/Closed Principle — new agents/tools are added by *implementing* an interface, not by modifying existing agent/router code. |
| Shared Pydantic schemas between service and client | A single source of truth for the request/response shape; a breaking change becomes a visible type error on both sides instead of a silent runtime mismatch. |
| Business logic (`compute()`) separated from the HTTP route | Enables pure unit tests of arithmetic with zero HTTP machinery involved. |
| Custom exception hierarchy (`ValidationError`, `ServiceUnavailableError`, `ToolExecutionError`, `AgentError`) | Each layer catches precisely what it expects; genuinely unexpected errors are not silently swallowed. |
| Injectable `httpx.AsyncBaseTransport` in the tool client | A dependency-injection seam that lets tests fully mock the network layer (`httpx.MockTransport`), so client tests need no live server. |
| `lru_cache`-based settings singleton | Config is parsed and validated exactly once per process; avoids scattering raw `os.environ.get(...)` calls throughout the codebase. |
| Bounded tool-use loop (`MAX_TOOL_ITERATIONS`) | Protects against an agent looping indefinitely if the model keeps requesting tool calls — a real concern in agentic systems. |
| Minimal, pinned dependency set | Every dependency has exactly one job; nothing is included "just in case," keeping the codebase easy to audit. |
| Composition root pattern (`main.py`) | The only place concrete classes are instantiated; everything else depends on interfaces, which is what actually makes the system swappable and testable. |

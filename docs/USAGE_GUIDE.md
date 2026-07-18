# Usage Guide

## 1. Prerequisites

- Python 3.11+ (developed and tested on 3.12)
- An [Anthropic API key](https://console.anthropic.com/)
- `pip` for dependency installation
- No database, Docker, or external services required

## 2. Installation

```bash
git clone <your-repo-url>
cd claude-multi-agent

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

## 3. Configuration

Copy the example environment file and fill in your API key:

```bash
cp .env.example .env
```

`.env` variables:

| Variable | Required | Default | Description |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | Yes | — | Your Anthropic API key. The app exits with a clear error at startup if this is missing. |
| `ANTHROPIC_MODEL` | No | `claude-sonnet-4-5-20250929` | Model used for agent reasoning/tool-use. |
| `CALCULATOR_SERVICE_HOST` | No | `127.0.0.1` | Host where the calculator service is reachable. |
| `CALCULATOR_SERVICE_PORT` | No | `8001` | Port the calculator service listens on / is called on. |
| `LOG_LEVEL` | No | `INFO` | Logging verbosity (`DEBUG`, `INFO`, `WARNING`, `ERROR`). |

All configuration is centralized in `src/core/config.py` (see
[Technical Documentation](./TECHNICAL_DOCUMENTATION.md)); invalid or missing
required values fail fast at startup rather than causing confusing errors later.

## 4. Running the Application

The agent and the tool run as **two separate processes**.

**Terminal 1 — start the Calculator Service:**

```bash
./scripts/run_calculator_service.sh
# equivalent to:
uvicorn src.tools.calculator.service:app --host 127.0.0.1 --port 8001 --reload
```

Confirm it's healthy:

```bash
curl http://127.0.0.1:8001/health
# {"status": "ok"}
```

**Terminal 2 — run the Calculator Agent:**

```bash
# Single query mode
python -m src.main "What is 12 times 7, and then subtract 4?"

# Interactive mode
python -m src.main
> What is 45 divided by 9?
45 divided by 9 is 5.
> exit
```

If the Calculator Service is not running (or unreachable), the agent will
not crash — it reports that the calculator tool is currently unavailable,
because HTTP/network failures are caught and translated into a clear
message (see `ServiceUnavailableError` handling in `calculator_agent.py`).

## 5. Example Commands

```bash
python -m src.main "What is 15 plus 27?"
python -m src.main "Multiply 8 by 9"
python -m src.main "What's 100 divided by 4?"
python -m src.main "What is 5 divided by 0?"        # exercises error handling
python -m src.main "Tell me a joke"                  # exercises non-arithmetic requests
```

Direct service calls (bypassing the agent/LLM entirely — useful for
debugging the tool in isolation):

```bash
curl -X POST http://127.0.0.1:8001/calculate \
  -H "Content-Type: application/json" \
  -d '{"operation": "add", "a": 4, "b": 5}'
```

## 6. Testing Instructions

```bash
pytest tests/ -v
```

This runs 19 tests across three files, all fully isolated — **no live
service and no real Anthropic API key are required**:

| Test file | What it isolates | How |
|---|---|---|
| `tests/test_calculator_service.py` | Business logic + HTTP endpoint | `compute()` tested directly; endpoint tested via FastAPI's in-process `TestClient`. |
| `tests/test_calculator_client.py` | HTTP client behavior (success, validation errors, retries, network failure) | `httpx.MockTransport` injected into `CalculatorToolClient` — no real sockets. |
| `tests/test_calculator_agent.py` | Agent orchestration (tool-use loop, error surfacing) | Both the Anthropic client and the tool client are mocked with `unittest.mock.AsyncMock`. |

Run a single file or test:

```bash
pytest tests/test_calculator_service.py -v
pytest tests/test_calculator_agent.py::test_agent_calls_tool_and_returns_final_text -v
```

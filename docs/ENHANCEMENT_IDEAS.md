# Enhancement Ideas

Longer-horizon, more structural ideas than [Future Improvements](./FUTURE_IMPROVEMENTS.md) —
these change how the system is built/operated, not just what it does.

## 1. Plugin Architecture

Turn `src/agents/` and `src/tools/` into a plugin system: each agent/tool
lives in its own package with a small manifest (name, entrypoint class,
version), and a loader scans a `plugins/` directory or installed packages
(via Python entry points / `importlib.metadata`) to discover them at
startup, rather than being hand-wired in `main.py`. This turns "adding an
agent" into "dropping in a package" for larger teams.

## 2. Dynamic Agent Registration

Instead of a static `build_calculator_agent()` factory, introduce an
`AgentRegistry` that agents register themselves into (e.g. via a decorator:
`@register_agent("calculator")`), and a router that looks up the right agent
by name/intent at request time. This is a natural evolution of the current
`BaseAgent` interface, not a replacement for it.

## 3. Service Discovery

Replace static `CALCULATOR_SERVICE_URL` config with real service discovery:
- Simple: a `services.yaml` manifest mapping tool name → URL, hot-reloadable.
- Production: DNS-based discovery (Kubernetes `Service` DNS names) or a
  registry (Consul, etcd) that `ToolClient` implementations query at
  construction time instead of reading a fixed config value.

## 4. Authentication / Authorization

- **Agent → tool service**: shared API keys or mTLS certificates, validated
  by a FastAPI dependency (`Depends(verify_api_key)`) added to each tool
  service's routes.
- **User → agent**: if this became a networked application (API/web UI)
  rather than a CLI, add per-user auth (OAuth2/JWT) and scope which agents/
  tools a given user can invoke.

## 5. CI/CD Pipeline

A GitHub Actions workflow (`.github/workflows/ci.yml`) that on every push/PR:
1. Installs dependencies (`pip install -r requirements.txt`).
2. Runs `pytest tests/ -v` (all 19 current tests require no live services or
   API keys, so this is a fast, hermetic CI job).
3. Runs a linter/formatter check (`ruff check`, `ruff format --check`).
4. On merge to `main`, optionally builds and pushes Docker images for each
   service (see below) to a container registry.

## 6. Docker & Kubernetes Deployment

- A `Dockerfile` per service (the calculator service first) plus a
  root-level `docker-compose.yml` for local multi-service development —
  each tool service and the agent process as separate containers on a
  shared network, using service names instead of `127.0.0.1` for
  `CALCULATOR_SERVICE_HOST`.
- For production: a Kubernetes `Deployment` + `Service` per tool
  microservice, a `Deployment` for the agent (or an HTTP-fronted version of
  it), and `ConfigMap`/`Secret` resources replacing `.env` files.

## 7. Metrics, Logging, and Tracing

Covered in more detail under [Future Improvements — Observability](./FUTURE_IMPROVEMENTS.md#6-observability-and-monitoring);
structurally, this means adopting OpenTelemetry SDKs in both the agent and
each tool service so traces/metrics/logs share correlation IDs across the
HTTP boundary, and exporting to a backend (e.g. Grafana stack, Datadog, or
an OTLP collector).

## 8. MCP Integration

The current `ToolClient` interface is deliberately transport-agnostic. A
natural next step is an `MCPToolClient` implementation that speaks the
[Model Context Protocol](https://modelcontextprotocol.io/) instead of raw
HTTP — same `ToolClient` contract (`name`, `description`, `input_schema`,
`async call(**kwargs)`), different wire protocol underneath. This would let
the Calculator Agent (or future agents) call tools exposed by any MCP
server, and conversely let the Calculator Service itself be wrapped as an
MCP server so *other* MCP-compatible agents/clients could use it — without
changing the agent's code, only adding a new `ToolClient` implementation.

## 9. AI Workflow Orchestration

For multi-step or multi-agent workflows (e.g. "convert this currency, then
calculate a tip on it"), introduce an orchestration layer above individual
agents:
- A lightweight in-house `Orchestrator` that sequences calls to multiple
  `BaseAgent` implementations based on a declared plan (simple DAG of
  agent calls).
- Or adopt an existing workflow framework (e.g. LangGraph-style state
  machines) if orchestration complexity grows beyond simple sequencing —
  while keeping `BaseAgent`/`ToolClient` as the stable interfaces
  underneath, so this remains an additive change rather than a rewrite.

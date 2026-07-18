# Future Improvements

## 1. Scalability Enhancements

- Run multiple replicas of the Calculator Service behind a load balancer;
  since `compute()` is stateless, this requires no code changes.
- Move `CALCULATOR_SERVICE_URL` resolution from static config to a service
  discovery mechanism (DNS-based, or a registry like Consul) so the agent
  doesn't need a hardcoded host/port as more tool instances come and go.
- Introduce a connection pool / keep-alive tuning on the `httpx.AsyncClient`
  for high-throughput agent deployments (currently a new client is created
  per call for simplicity).

## 2. Additional Agents

- A **Router/Orchestrator agent** that inspects a user request and dispatches
  it to the right specialized agent (Calculator, and whatever's added next),
  using either simple intent rules or Claude itself to classify the request.
- A **Conversational memory layer** shared across agents (e.g. per-session
  history persisted to a lightweight store) so multi-turn conversations
  aren't lost between `run()` calls.
- Example next agents: a Unit-Conversion Agent, a Currency Agent, or a
  Research Agent that composes multiple tools in one turn.

## 3. More Tools/Services

Following the calculator's exact three-file pattern
(`schemas.py`, `service.py`, `client.py`), candidates include:

- A **Weather tool** (calls a public weather API internally).
- A **Currency conversion tool**.
- A **Unit conversion tool** (length, weight, temperature).

Each new tool is additive: implement `ToolClient`, stand up its own FastAPI
service, register it with whichever agent(s) need it in `main.py`. No
existing code needs to change.

## 4. Performance Optimizations

- Cache `Settings` (already done via `lru_cache`) and extend caching to
  tool definitions so `to_anthropic_tool_definition()` isn't recomputed
  every request.
- Batch or parallelize independent tool calls when Claude requests more than
  one `tool_use` block in a single turn (currently handled sequentially in
  `_execute_tool`, which is correct but could be parallelized with
  `asyncio.gather` for independent tools).
- Add response streaming (`client.messages.stream(...)`) so users see partial
  answers immediately instead of waiting for the full completion.

## 5. Security Improvements

- **Authentication between agent and tool services** — API keys, mTLS, or a
  service mesh, since the current setup assumes a trusted local network.
- **Input sanitization / rate limiting** at the FastAPI layer to protect
  against abuse if a tool service is ever exposed beyond localhost.
- **Secrets management** — move `ANTHROPIC_API_KEY` out of `.env` files and
  into a secrets manager (AWS Secrets Manager, Vault, etc.) for any real
  deployment.
- **Least-privilege network policy** — the Calculator Service should only
  accept connections from known agent hosts once deployed beyond localhost.

## 6. Observability and Monitoring

- Replace the current `logging`-based approach with structured JSON logs
  (e.g. `structlog`) so logs can be ingested by a log aggregator.
- Add distributed tracing (OpenTelemetry) across the agent → tool client →
  tool service boundary, so a single user request can be traced end-to-end.
- Add metrics (Prometheus-style counters/histograms) for: tool call latency,
  tool error rate, tool-use loop iteration counts, and Anthropic API latency.
- Add a `/metrics` endpoint to the Calculator Service and any future
  services, following the same pattern as the existing `/health` endpoint.

# Multi-Agent Application — Calculator Agent

A minimal, learning-focused multi-agent system built with Claude's tool-use:
a **Calculator Agent** that delegates arithmetic to a **Calculator Tool**,
implemented as an independent HTTP microservice. Designed to be small,
well-tested, and extensible to more agents and tools without a rewrite.

```mermaid
flowchart LR
    User(["User"]) --> Agent["Calculator Agent"]
    Agent <--> Claude(["Anthropic API"])
    Agent --> TC["CalculatorToolClient"]
    TC <-->|HTTP/JSON| Service["Calculator Service\n(FastAPI, independent process)"]
```

## Quick Start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env               # add your ANTHROPIC_API_KEY

./scripts/run_calculator_service.sh          # terminal 1
python -m src.main "What is 12 times 7?"     # terminal 2

pytest tests/ -v                              # 19 tests, no live service/API key needed
```

## Documentation

Full documentation lives under [`/docs`](./docs):

| Document | Contents |
|---|---|
| [Technical Documentation](./docs/TECHNICAL_DOCUMENTATION.md) | Project overview, architecture, directory structure, tech stack, design decisions |
| [Solution Architecture](./docs/SOLUTION_ARCHITECTURE.md) | High-level architecture, component interactions, data flow, agent-to-tool communication |
| [Architecture Diagrams](./docs/ARCHITECTURE_DIAGRAM.md) | Mermaid diagrams: system view, request/response sequence, error flow, deployment view |
| [Usage Guide](./docs/USAGE_GUIDE.md) | Prerequisites, installation, configuration, running, examples, testing |
| [API / Tool Documentation](./docs/API_TOOL_DOCUMENTATION.md) | Endpoints, input/output formats, error handling, sample requests/responses |
| [FAQ](./docs/FAQ.md) | Common issues, troubleshooting, design rationale, known limitations |
| [Future Improvements](./docs/FUTURE_IMPROVEMENTS.md) | Scalability, additional agents/tools, performance, security, observability |
| [Enhancement Ideas](./docs/ENHANCEMENT_IDEAS.md) | Plugin architecture, dynamic registration, service discovery, auth, CI/CD, Docker/K8s, MCP, orchestration |

## Project Structure

```
claude-multi-agent/
├── README.md                    # This file
├── docs/                        # Full documentation set
├── .env.example
├── pytest.ini
├── requirements.txt
├── scripts/run_calculator_service.sh
├── src/
│   ├── main.py                  # Composition root / CLI entrypoint
│   ├── core/                    # config, logging, exceptions
│   ├── agents/                  # BaseAgent + CalculatorAgent
│   └── tools/                   # ToolClient + calculator (schemas, service, client)
└── tests/                       # Unit tests, one file per component
```

See [Technical Documentation](./docs/TECHNICAL_DOCUMENTATION.md) for the
full breakdown and rationale behind this structure.

## License

For learning/reference purposes.

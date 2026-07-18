"""
CLI entrypoint for the Calculator Agent.

This module is the "composition root": the one place where concrete classes
get instantiated and wired together (config -> tool client -> agent). Every
other module depends on interfaces, not on each other directly, which is what
keeps this system easy to test and extend.

Usage:
    python -m src.main                         # interactive chat loop
    python -m src.main "What is 12 times 7?"    # single query
"""

import asyncio
import sys

from src.agents.calculator_agent import CalculatorAgent
from src.core.config import get_settings
from src.core.exceptions import AgentError
from src.core.logging_config import configure_logging, get_logger
from src.tools.calculator.client import CalculatorToolClient

logger = get_logger(__name__)


def build_calculator_agent() -> CalculatorAgent:
    """Compose a fully-wired CalculatorAgent from application settings.

    Any future agent gets its own `build_*_agent()` function following the
    same pattern: read settings, construct the tool client(s) it needs,
    construct the agent, return it.
    """
    settings = get_settings()
    calculator_client = CalculatorToolClient(
        base_url=settings.calculator_service_url,
        timeout_seconds=settings.tool_request_timeout_seconds,
        max_retries=settings.tool_request_max_retries,
    )
    return CalculatorAgent(
        calculator_client=calculator_client,
        api_key=settings.anthropic_api_key,
        model=settings.anthropic_model,
    )


async def _run_single(agent: CalculatorAgent, query: str) -> None:
    try:
        answer = await agent.run(query)
        print(answer)
    except AgentError as exc:
        logger.error("Agent failed to answer: %s", exc)
        print(f"Sorry, something went wrong: {exc}")


async def _run_interactive(agent: CalculatorAgent) -> None:
    print("Calculator Agent ready. Type a math question, or 'exit' to quit.")
    while True:
        try:
            query = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if query.lower() in {"exit", "quit"}:
            break
        if not query:
            continue
        await _run_single(agent, query)


def main() -> None:
    settings = get_settings()
    configure_logging(settings.log_level)

    if not settings.anthropic_api_key:
        print(
            "ANTHROPIC_API_KEY is not set. Add it to a .env file or export it "
            "before running the agent (see .env.example).",
            file=sys.stderr,
        )
        sys.exit(1)

    agent = build_calculator_agent()

    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
        asyncio.run(_run_single(agent, query))
    else:
        asyncio.run(_run_interactive(agent))


if __name__ == "__main__":
    main()

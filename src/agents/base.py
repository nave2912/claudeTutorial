"""
Abstract interface for agents.

Why this exists:
- Defines the shape every agent has: a name, a set of tools it can use, and
  a `run()` method that takes a user message and returns a text answer.
- main.py (and any future orchestrator that routes between multiple agents)
  depends only on this interface, not on any concrete agent implementation.
"""

from abc import ABC, abstractmethod

from src.tools.base import ToolClient


class BaseAgent(ABC):
    """Base class every agent (Calculator Agent, and future agents) must implement."""

    def __init__(self, name: str, tools: list[ToolClient]) -> None:
        self.name = name
        # Keyed by tool name for O(1) dispatch when the LLM asks to use a tool.
        self.tools: dict[str, ToolClient] = {tool.name: tool for tool in tools}

    @abstractmethod
    async def run(self, user_input: str) -> str:
        """Process one user message and return the agent's final text response."""
        raise NotImplementedError

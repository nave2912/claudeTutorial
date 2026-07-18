"""
Abstract interface for tool clients.

Why this exists:
- This is the contract between "an agent" and "a tool". An agent should never
  know or care HOW a tool is implemented (HTTP microservice, local function,
  gRPC call, etc.) — it only knows a tool has a name, a JSON-schema description
  Claude can read, and an async `call()` method.
- This is what makes the architecture "modular and extensible": adding a new
  tool means writing one new class that implements ToolClient, then registering
  it with an agent. Nothing else in the system needs to change.
"""

from abc import ABC, abstractmethod
from typing import Any


class ToolClient(ABC):
    """Base class every tool client (calculator, future tools, ...) must implement."""

    #: Unique tool name, used as the Claude tool-use identifier and for routing.
    name: str

    #: Human-readable description shown to Claude so it knows when to call this tool.
    description: str

    #: JSON Schema describing the tool's expected input, given to Claude verbatim.
    input_schema: dict[str, Any]

    @abstractmethod
    async def call(self, **kwargs: Any) -> dict[str, Any]:
        """Execute the tool with the given arguments and return a JSON-serializable result.

        Implementations are responsible for:
        - Talking to the underlying service (HTTP, local, etc.)
        - Translating transport-level failures into ServiceUnavailableError
        - Translating business-rule failures into ToolExecutionError
        """
        raise NotImplementedError

    def to_anthropic_tool_definition(self) -> dict[str, Any]:
        """Return this tool's definition in the shape the Anthropic Messages API expects."""
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_schema,
        }

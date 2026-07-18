"""
Calculator Agent.

Responsible for: understanding a natural-language request, deciding (via
Claude's tool-use) whether/how to call the calculator tool, executing that
tool call through its ToolClient, and returning a final natural-language
answer to the user.

The agent never performs arithmetic itself and never talks HTTP directly —
both of those concerns are delegated, which is the whole point of this
architecture.
"""

from typing import Any

import anthropic

from src.agents.base import BaseAgent
from src.core.exceptions import AgentError, ServiceUnavailableError, ToolExecutionError, ValidationError
from src.core.logging_config import get_logger
from src.tools.calculator.client import CalculatorToolClient

logger = get_logger(__name__)

SYSTEM_PROMPT = (
    "You are the Calculator Agent, a focused assistant that helps users with "
    "basic arithmetic (addition, subtraction, multiplication, division). "
    "Always use the `calculate` tool to perform arithmetic rather than computing "
    "it yourself, since the tool guarantees an exact, auditable result. "
    "If a request is not a calculation, politely explain that you only handle "
    "basic arithmetic."
)

#: Safety cap on the agent <-> tool back-and-forth for a single user message,
#: so a misbehaving model can't loop forever.
MAX_TOOL_ITERATIONS = 5


class CalculatorAgent(BaseAgent):
    """Agent specialized in basic arithmetic, backed by the Calculator tool."""

    def __init__(self, calculator_client: CalculatorToolClient, api_key: str, model: str) -> None:
        super().__init__(name="calculator_agent", tools=[calculator_client])
        self._client = anthropic.AsyncAnthropic(api_key=api_key)
        self._model = model

    async def run(self, user_input: str) -> str:
        """Run one turn of the agent loop for a single user message.

        This implements the standard "agent loop": send the conversation to
        Claude along with tool definitions; if Claude requests a tool call,
        execute it and feed the result back; repeat until Claude returns a
        plain text answer (or we hit the iteration safety cap).
        """
        messages: list[dict[str, Any]] = [{"role": "user", "content": user_input}]
        tool_definitions = [tool.to_anthropic_tool_definition() for tool in self.tools.values()]

        for iteration in range(1, MAX_TOOL_ITERATIONS + 1):
            try:
                response = await self._client.messages.create(
                    model=self._model,
                    max_tokens=1024,
                    system=SYSTEM_PROMPT,
                    tools=tool_definitions,
                    messages=messages,
                )
            except anthropic.APIError as exc:
                logger.error("Anthropic API call failed: %s", exc)
                raise AgentError(f"Failed to get a response from the model: {exc}") from exc

            if response.stop_reason != "tool_use":
                return self._extract_text(response)

            # Claude wants to call one or more tools. Append its turn, then
            # execute each requested tool call and append the results.
            messages.append({"role": "assistant", "content": response.content})
            tool_results = []
            for block in response.content:
                if block.type != "tool_use":
                    continue
                result_content = await self._execute_tool(block.name, block.input)
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result_content,
                    }
                )
            messages.append({"role": "user", "content": tool_results})
            logger.info("Tool loop iteration %s/%s complete", iteration, MAX_TOOL_ITERATIONS)

        raise AgentError("Exceeded maximum tool-use iterations without a final answer.")

    async def _execute_tool(self, tool_name: str, tool_input: dict[str, Any]) -> str:
        """Dispatch a tool call by name and return a string result (or error) for Claude."""
        tool = self.tools.get(tool_name)
        if tool is None:
            logger.error("Model requested unknown tool: %s", tool_name)
            return f"Error: unknown tool '{tool_name}'."

        try:
            logger.info("Executing tool '%s' with input %s", tool_name, tool_input)
            result = await tool.call(**tool_input)
            return str(result["result"])
        except ValidationError as exc:
            # Business-rule failure (e.g. divide by zero): tell Claude so it can
            # explain the problem to the user, rather than crashing the agent.
            logger.warning("Tool '%s' rejected input: %s", tool_name, exc)
            return f"Error: {exc}"
        except (ServiceUnavailableError, ToolExecutionError) as exc:
            logger.error("Tool '%s' failed: %s", tool_name, exc)
            return f"Error: the calculator service is currently unavailable ({exc})."

    @staticmethod
    def _extract_text(response: Any) -> str:
        """Pull plain text out of a Claude response's content blocks."""
        text_blocks = [block.text for block in response.content if block.type == "text"]
        return "\n".join(text_blocks).strip()

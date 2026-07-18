"""
Tests for CalculatorAgent.

The agent's job is orchestration: decide when to call a tool, call it, and
turn the result into a final answer. To test that in isolation we mock BOTH
the Anthropic client (so no real API calls happen) and the CalculatorToolClient
(so no HTTP calls happen). This verifies the agent's control flow, not the
tool's or the LLM's internals.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from src.agents.calculator_agent import CalculatorAgent
from src.core.exceptions import ValidationError


def text_response(text: str) -> SimpleNamespace:
    """Build a fake Anthropic response that just returns text (no tool use)."""
    return SimpleNamespace(
        stop_reason="end_turn",
        content=[SimpleNamespace(type="text", text=text)],
    )


def tool_use_response(tool_name: str, tool_input: dict, tool_use_id: str = "call_1") -> SimpleNamespace:
    """Build a fake Anthropic response that requests a tool call."""
    return SimpleNamespace(
        stop_reason="tool_use",
        content=[
            SimpleNamespace(type="tool_use", id=tool_use_id, name=tool_name, input=tool_input)
        ],
    )


@pytest.fixture
def mock_tool_client():
    tool = AsyncMock()
    tool.name = "calculate"
    tool.description = "test"
    tool.input_schema = {}
    tool.to_anthropic_tool_definition = lambda: {
        "name": "calculate", "description": "test", "input_schema": {}
    }
    return tool


@pytest.fixture
def agent(mock_tool_client):
    agent = CalculatorAgent(calculator_client=mock_tool_client, api_key="fake-key", model="fake-model")
    return agent


@pytest.mark.asyncio
async def test_agent_calls_tool_and_returns_final_text(agent, mock_tool_client):
    mock_tool_client.call.return_value = {"operation": "add", "a": 2, "b": 3, "result": 5}

    agent._client.messages.create = AsyncMock(
        side_effect=[
            tool_use_response("calculate", {"operation": "add", "a": 2, "b": 3}),
            text_response("2 + 3 = 5"),
        ]
    )

    answer = await agent.run("What is 2 plus 3?")

    assert answer == "2 + 3 = 5"
    mock_tool_client.call.assert_awaited_once_with(operation="add", a=2, b=3)


@pytest.mark.asyncio
async def test_agent_returns_direct_text_when_no_tool_needed(agent):
    agent._client.messages.create = AsyncMock(
        return_value=text_response("I can only help with arithmetic.")
    )

    answer = await agent.run("Tell me a joke.")

    assert answer == "I can only help with arithmetic."


@pytest.mark.asyncio
async def test_agent_surfaces_tool_validation_error_to_model(agent, mock_tool_client):
    mock_tool_client.call.side_effect = ValidationError("Cannot divide by zero.")

    agent._client.messages.create = AsyncMock(
        side_effect=[
            tool_use_response("divide" if False else "calculate", {"operation": "divide", "a": 1, "b": 0}),
            text_response("You can't divide by zero."),
        ]
    )

    answer = await agent.run("What is 1 divided by 0?")

    assert answer == "You can't divide by zero."
    # Verify the error message was fed back to the model as a tool_result.
    second_call_messages = agent._client.messages.create.await_args_list[1].kwargs["messages"]
    tool_result_content = second_call_messages[-1]["content"][0]["content"]
    assert "divide by zero" in tool_result_content.lower()


@pytest.mark.asyncio
async def test_agent_handles_unknown_tool_gracefully(agent):
    agent._client.messages.create = AsyncMock(
        side_effect=[
            tool_use_response("nonexistent_tool", {}),
            text_response("Something went wrong."),
        ]
    )

    answer = await agent.run("Do something unsupported.")
    assert answer == "Something went wrong."

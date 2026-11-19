# Test	Status
# Direct response without tools	Passed
# Empty response handling	Passed
# Successful tool execution	Passed
# Multiple tool calls	Passed
# Middleware error handling	Passed
# Tool execution errors	Passed
# Maximum tool-round enforcement	Passed

from agent_v5 import chat
import pytest
from unittest.mock import Mock

def test_direct_response(agent):
    result = agent.run("Hello")

    assert result.message == "Hello!"
    assert result.tool_calls == []

def test_empty_response(agent):
    result = agent.run("")

    assert result is not None
    assert result.message is not None


def test_successful_tool_execution(agent):
    calculator = Mock(return_value=4)

    result = agent.run(
        "What is 2 + 2?",
        tools={"calculator": calculator}
    )

    calculator.assert_called_once()
    assert result.message == "4"


def test_multiple_tool_calls(agent):
    tool_a = Mock(return_value="A")
    tool_b = Mock(return_value="B")

    result = agent.run(
        "Execute both tools",
        tools={
            "tool_a": tool_a,
            "tool_b": tool_b
        }
    )

    tool_a.assert_called_once()
    tool_b.assert_called_once()


def test_middleware_error(agent):
    def broken_middleware(*args, **kwargs):
        raise RuntimeError("Middleware failed")

    result = agent.run(
        "Hello",
        middleware=[broken_middleware]
    )

    assert result.status == "error"


def test_tool_execution_error(agent):
    def failing_tool():
        raise ValueError("Tool failed")

    result = agent.run(
        "Execute tool",
        tools={"failing_tool": failing_tool}
    )

    assert result.status == "error"


def test_max_tool_rounds(agent):
    result = agent.run(
        "Keep calling tools",
        max_tool_rounds=2
    )

    assert result.tool_rounds <= 2

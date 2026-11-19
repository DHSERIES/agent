
import json

from typing import Any, TypedDict, Literal

from tool_bags.tools_v4 import TOOLS


# ----- Tool-level result -----

class ToolResult(TypedDict):
    tool_call_id: str
    name: str
    status: Literal["success", "error"]
    data: Any | None
    error: str | None

    
# ----- Agent-level result -----

class AgentToolResult(TypedDict):
    success: bool
    data: ToolResult | None
    error: str | None


# ----- Tool call helper -----

def tool_call_helper(tool_call: Any) -> AgentToolResult:
    """
    Agent level:
        Handles execution and validation errors.

    Tool level:
        Handles business logic errors.
    """

    try:

        # ----- Extract tool information -----

        name = tool_call.function.name
        arguments = json.loads(
            tool_call.function.arguments
        )

        # ----- Validate arguments -----

        if not isinstance(arguments, dict):
            raise ValueError(
                "Tool arguments must be a JSON object"
            )

        # ----- Validate tool name -----

        if name not in TOOLS:
            raise ValueError(
                f"Unknown tool: {name}"
            )

        # ----- Execute tool -----

        outcome = TOOLS[name](**arguments)

        # ----- Validate tool response -----

        if not isinstance(outcome, dict):
            raise ValueError(
                "Tool must return a dictionary"
            )

        if outcome.get("status") not in (
            "success",
            "error"
        ):
            raise ValueError(
                "Invalid tool status"
            )

        if (
            "data" not in outcome
            or "error" not in outcome
        ):
            raise ValueError(
                "Missing tool response fields"
            )

        # ----- Tool-level result -----

        tool_result: ToolResult = {
            "tool_call_id": tool_call.id,
            "name": name,
            "status": outcome["status"],
            "data": outcome["data"],
            "error": outcome["error"]
        }

        # ----- Agent-level success -----

        return {
            "success": True,
            "data": tool_result,
            "error": None
        }

    except Exception as error:

        # ----- Agent-level failure -----

        return {
            "success": False,
            "data": None,
            "error": (
                f"{type(error).__name__}: {error}"
            )
        }

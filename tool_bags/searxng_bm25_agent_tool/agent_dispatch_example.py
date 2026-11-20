"""Minimal framework-independent agent tool-call dispatcher."""
import json

from web_tool import WEB_TOOL_SCHEMA, WebTool

# Give WEB_TOOL_SCHEMA to your agent SDK's tool registration.
# The agent SDK passes a tool name and its JSON argument string to dispatch().
tool = WebTool()


def dispatch(tool_name: str, arguments_json: str) -> str:
    if tool_name != WEB_TOOL_SCHEMA["function"]["name"]:
        return json.dumps({"success": False, "error": {"code": "unknown_tool"}})
    try:
        arguments = json.loads(arguments_json)
        if not isinstance(arguments, dict):
            raise ValueError("Tool arguments must be a JSON object")
        result = tool.execute(**arguments)
    except (ValueError, TypeError) as exc:
        result = {"success": False, "error": {"code": "invalid_arguments", "message": str(exc)}}
    return json.dumps(result, ensure_ascii=False)


if __name__ == "__main__":
    print(dispatch("web_tool", json.dumps({"action": "search_and_scrape", "query": "python AI agents"})))

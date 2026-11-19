from pathlib import Path
from typing import Any, TypedDict, Literal
import json

WORKSPACE = Path(__file__).parent / "workspace"
# ----- the tools , in plain python ------

def list_files() -> str:
    """List the files in the assistant workspace directory."""
    files = [p.name for p in WORKSPACE.iterdir() if p.is_file()]
    return "\n".join(files) if files else "Empty"

def read_file(filename: str) -> str:
    """Read a file from the assistant workspace directory."""
    file_path = WORKSPACE / filename
    if not file_path.exists():
        return f"File '{filename}' does not exist."
    with open(file_path, "r") as f:
        return f.read()
def write_file(filename: str, content: str) -> str:
    """Write content to a file in the assistant workspace directory."""
    file_path = WORKSPACE / filename
    with open(file_path, "w") as f:
        f.write(content)
    return f"File '{filename}' has been written."

TOOLS = {"list_files": list_files, "read_file": read_file, "write_file": write_file}

# ----- what model see : a json description of each tool -----
TOOLS_SCHEMA = [
    {
    "type": "function",
    "function": {
        "name": "list_files",
        "description": "List the files in the assistant workspace directory.",
        "parameters": {"type": "object", "properties": {}},
            },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a file from the assistant workspace directory.",
            "parameters": {
                "type": "object",
                "properties": {"filename": {"type": "string"}},      
                "required": ["filename"]    
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write content to a file in the assistant workspace directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {"type": "string"},
                    "content": {"type": "string"}
                },
                "required": ["filename", "content"]
            },
    }
    },
]

# class ToolResult(TypedDict):
#     tool_call_id: str
#     name: str
#     status: Literal["success", "error"]
#     data: Any | None
#     error: str | None

# def tool_call_helper(message, **kwargs) -> list[ToolResult] : #  
#     results: list[ToolResult] = []
#     for call in message.tool_calls:
#         name = call.function.name
#         args = json.loads(call.function.arguments or "{}")
#         print(f"Tool call: {name} with arguments {args}")

#         try:
#             result = TOOLS[name](**args)
#             results.append({
#                 "tool_call_id": call.id,
#                 "name": name,
#                 "status": "success",
#                 "data": result,
#                 "error": None
#             })
#         except Exception as e:
#             results.append({
#                 "tool_call_id": call.id,
#                 "name": name,
#                 "status": "error",
#                 "data": None,
#                 "error": str(e)
#             })
#     return results

# tools example :
# [
#     {
#         "tool_call_id": "call_001",
#         "name": "web_search",
#         "status": "success",
#         "data": {"results": ["page1", "page2"]},
#         "error": None
#     },
#     {
#         "tool_call_id": "call_002",
#         "name": "get_weather",
#         "status": "error",
#         "data": None,
#         "error": "API timeout"
#     }
# ]

def Tool_call_middleware():
    pass
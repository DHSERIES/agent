from ._list_file import list_files
from ._read_file import read_file
from ._web_tools import web_tool
from ._write_file import write_file
from .searxng_bm25_agent_tool.web_tool import WEB_TOOL_SCHEMA


# ----- Tool schemas -----

TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": (
                "List the files in the assistant "
                "workspace directory."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": (
                "Read a file from the assistant "
                "workspace directory."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {
                        "type": "string"
                    }
                },
                "required": ["filename"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": (
                "Write content to a file in the "
                "assistant workspace directory."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {
                        "type": "string"
                    },
                    "content": {
                        "type": "string"
                    }
                },
                "required": [
                    "filename",
                    "content"
                ],
                "additionalProperties": False
            }
        }
    },
    WEB_TOOL_SCHEMA,
]


# ----- Tool registry -----

TOOLS = {
    "list_files": list_files,
    "read_file": read_file,
    "write_file": write_file,
    "web_tool": web_tool,
}

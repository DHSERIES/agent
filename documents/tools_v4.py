from pathlib import Path
from typing import Any, TypedDict, Literal


# ----- Workspace -----

WORKSPACE = Path(__file__).resolve().parent / "workspace"

WORKSPACE.mkdir(
    parents=True,
    exist_ok=True
)


# ----- Tool response structure -----

class ToolResponse(TypedDict):
    status: Literal["success", "error"]
    data: Any | None
    error: str | None


# ----- Response helpers -----

def tool_success(data: Any) -> ToolResponse:
    return {
        "status": "success",
        "data": data,
        "error": None
    }


def tool_error(message: str) -> ToolResponse:
    return {
        "status": "error",
        "data": None,
        "error": message
    }


# ----- Secure file path -----

def get_safe_path(filename: str) -> Path:
    """
    Prevent access outside the workspace.
    Only direct filenames are allowed.
    """
    if not isinstance(filename, str):
        raise ValueError(
            "Filename must be a string"
        )
    
    if (
        not filename
        or filename in (".", "..")
        or Path(filename).name != filename
        or "/" in filename
        or "\\" in filename
    ):
        raise ValueError(
            "Invalid filename"
        )

    file_path = (WORKSPACE / filename).resolve()

    if file_path.parent != WORKSPACE.resolve():
        raise ValueError(
            "Access outside workspace is not allowed"
        )

    return file_path


# ----- Tool: List files -----

def list_files() -> ToolResponse:
    try:
        files = sorted(
            p.name
            for p in WORKSPACE.iterdir()
            if p.is_file()
        )
        return tool_success(
            "\n".join(files) if files else "Empty"
        )
    except OSError as error:
        return tool_error(str(error))


# ----- Tool: Read file -----

def read_file(filename: str) -> ToolResponse:
    try:
        file_path = get_safe_path(filename)
        if not file_path.is_file():
            return tool_error(
                f"File '{filename}' does not exist."
            )
        content = file_path.read_text(
            encoding="utf-8"
        )
        return tool_success(content)
    
    except (
        OSError,
        UnicodeError,
        ValueError
    ) as error:
        return tool_error(str(error))


# ----- Tool: Write file -----

def write_file(filename: str,content: str) -> ToolResponse:
    try:
        file_path = get_safe_path(filename)
        if not isinstance(content, str):
            return tool_error(
                "Content must be a string"
            )
        file_path.write_text(
            content,
            encoding="utf-8"
        )
        return tool_success(
            f"File '{filename}' has been written."
        )
    except (
        OSError,
        UnicodeError,
        ValueError
    ) as error:
        return tool_error(str(error))


# ----- Tool schemas -----

TOOLS_SCHEMA = [
    {
            "name": "list_files",
        "type": "function",
        "function": {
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
    }
]


# ----- Tool registry -----

TOOLS = {
    "list_files": list_files,
    "read_file": read_file,
    "write_file": write_file
}

from pathlib import Path
from typing import Any, Literal, TypedDict


WORKSPACE = Path(__file__).resolve().parent / "workspace"
WORKSPACE.mkdir(parents=True, exist_ok=True)


class ToolResponse(TypedDict):
    status: Literal["success", "error"]
    data: Any | None
    error: str | None


def tool_success(data: Any) -> ToolResponse:
    return {"status": "success", "data": data, "error": None}


def tool_error(message: str) -> ToolResponse:
    return {"status": "error", "data": None, "error": message}


def get_safe_path(filename: str) -> Path:
    """Resolve a direct filename inside the workspace."""
    if not isinstance(filename, str):
        raise ValueError("Filename must be a string")

    if (
        not filename
        or filename in (".", "..")
        or Path(filename).name != filename
        or "/" in filename
        or "\\" in filename
    ):
        raise ValueError("Invalid filename")

    file_path = (WORKSPACE / filename).resolve()
    if file_path.parent != WORKSPACE.resolve():
        raise ValueError("Access outside workspace is not allowed")

    return file_path

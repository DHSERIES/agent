from .__tool_settings__ import ToolResponse, get_safe_path, tool_error, tool_success


def read_file(filename: str) -> ToolResponse:
    """Read a UTF-8 file from the assistant workspace directory."""
    try:
        file_path = get_safe_path(filename)
        if not file_path.is_file():
            return tool_error(f"File '{filename}' does not exist.")
        return tool_success(file_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as error:
        return tool_error(str(error))
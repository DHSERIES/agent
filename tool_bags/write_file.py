from .__tool_settings__ import ToolResponse, get_safe_path, tool_error, tool_success


def write_file(filename: str, content: str) -> ToolResponse:
    """Write UTF-8 text to a file in the assistant workspace directory."""
    try:
        file_path = get_safe_path(filename)
        if not isinstance(content, str):
            return tool_error("Content must be a string")
        file_path.write_text(content, encoding="utf-8")
        return tool_success(f"File '{filename}' has been written.")
    except (OSError, UnicodeError, ValueError) as error:
        return tool_error(str(error))

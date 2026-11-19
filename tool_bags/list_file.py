from . import __tool_settings__
from .__tool_settings__ import ToolResponse, tool_error, tool_success


def list_files() -> ToolResponse:
    """List the files in the assistant workspace directory."""
    try:
        files = sorted(
            path.name
            for path in __tool_settings__.WORKSPACE.iterdir()
            if path.is_file()
        )
        return tool_success("\n".join(files) if files else "Empty")
    except OSError as error:
        return tool_error(str(error))

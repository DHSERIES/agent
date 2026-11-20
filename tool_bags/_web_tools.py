from ._tool_settings import ToolResponse, tool_error, tool_success
from .searxng_bm25_agent_tool.web_tool import WebTool


def web_tool(
    action: str,
    query: str | None = None,
    url: str | None = None,
    max_results: int | None = None,
) -> ToolResponse:
    """Run SearXNG search, public-page scraping, or search with BM25-ranked passages."""
    try:
        result = WebTool().execute(
            action=action, query=query, url=url, max_results=max_results
        )
    except (OSError, ValueError) as error:
        return tool_error(str(error))

    if result["success"]:
        return tool_success(result)

    error = result.get("error")
    if error:
        return tool_error(f"{error['code']}: {error['message']}")

    return tool_error(result.get("warning") or "Web tool request failed")

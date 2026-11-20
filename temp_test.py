from pprint import pprint

from dotenv import load_dotenv

from tool_bags._web_tools import web_tool


if __name__ == "__main__":
    load_dotenv()
    pprint(web_tool(action="search", query="Python documentation", max_results=1))

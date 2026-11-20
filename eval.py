"""Evaluate Agent 2's file and web tools.

Run python eval.py -v for offline checks with scripted model replies and
mocked HTTP responses. Use --live for file checks with the configured
OpenAI model, or --live-web for a real search through OpenAI and SearXNG.
"""

import argparse
from copy import deepcopy
import importlib
from inspect import Parameter, signature
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import httpx


SOURCE_TEXT = "eval fixture: café 雪\nSecond line.\n"
SEARCH_QUERY = "Python documentation"
SEARCH_URL = "https://www.python.org/doc/"


def function_call(call_id, name, arguments=None):
    if not isinstance(arguments, str):
        arguments = json.dumps({} if arguments is None else arguments)
    return {
        "id": call_id,
        "type": "function",
        "function": {"name": name, "arguments": arguments},
    }


class ScriptedMessage:
    def __init__(self, *calls, content=None):
        self.calls = calls
        self.content = content
        self.tool_calls = [
            SimpleNamespace(id=call["id"], function=SimpleNamespace(**call["function"]))
            for call in calls
        ]

    def model_dump(self, *, exclude_none):
        message = {"role": "assistant", "tool_calls": list(self.calls)}
        if self.content is not None or not exclude_none:
            message["content"] = self.content
        return message


class AgentEval(unittest.TestCase):
    def setUp(self):
        from tool_bags import _tool_settings

        self.workspace = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(_tool_settings, "WORKSPACE", self.workspace))
        (self.workspace / "source.txt").write_text(SOURCE_TEXT, encoding="utf-8")
        (self.workspace / "alpha.txt").write_text("Other file", encoding="utf-8")
        (self.workspace / "subdirectory").mkdir()
        self.agent = self.agent_module.agent()

    def tool_messages(self):
        return [message for message in self.agent.messages if message["role"] == "tool"]

    def tool_results(self):
        return [json.loads(message["content"]) for message in self.tool_messages()]

    def successful_tools(self):
        return [
            result["data"]["name"]
            for result in self.tool_results()
            if result["success"] and result["data"]["status"] == "success"
        ]


class OfflineEval(AgentEval):
    @classmethod
    def setUpClass(cls):
        with (
            patch("openai.OpenAI"),
            patch("dotenv.load_dotenv"),
            patch.dict("os.environ", {"OPENAI_API_KEY": "offline-eval"}),
        ):
            cls.agent_module = importlib.import_module("agent")

    def script(self, *messages):
        replies = iter(messages)
        requests = []

        def create(**request):
            requests.append(deepcopy(request))
            message = next(replies, None)
            self.assertIsNotNone(message, "Agent made an unexpected model request")
            return SimpleNamespace(choices=[SimpleNamespace(message=message)])

        client = SimpleNamespace(
            chat=SimpleNamespace(completions=SimpleNamespace(create=create))
        )
        self.enterContext(patch.object(self.agent_module, "client", client))
        return requests

    def mock_web_requests(self, handle):
        from tool_bags import _web_tools
        from tool_bags.searxng_bm25_agent_tool.web_tool import WebTool, WebToolConfig

        web = WebTool(
            WebToolConfig(searxng_url="http://searxng.test"),
            transport=httpx.MockTransport(handle),
        )
        self.enterContext(patch.object(_web_tools, "WebTool", return_value=web))

    def test_tool_schemas_match_registered_handlers(self):
        from tool_bags.tools_v5 import TOOLS, TOOLS_SCHEMA

        schemas = {tool["function"]["name"]: tool["function"] for tool in TOOLS_SCHEMA}
        self.assertEqual(len(schemas), len(TOOLS_SCHEMA), "Duplicate tool names")
        self.assertEqual(schemas.keys(), TOOLS.keys())
        for name, handler in TOOLS.items():
            with self.subTest(tool=name):
                parameters = schemas[name]["parameters"]
                arguments = signature(handler).parameters
                required = {
                    arg.name for arg in arguments.values() if arg.default is Parameter.empty
                }
                self.assertEqual(set(parameters["properties"]), set(arguments))
                self.assertEqual(set(parameters.get("required", [])), required)
                self.assertFalse(parameters["additionalProperties"])

    def test_direct_reply_and_follow_up_history(self):
        requests = self.script(
            ScriptedMessage(content="Hello!"), ScriptedMessage(content="You said hello.")
        )
        self.assertEqual(self.agent.chat("Hello"), "Hello!")
        self.assertEqual(self.agent.chat("What did I say?"), "You said hello.")
        self.assertEqual(self.tool_messages(), [])
        self.assertEqual(
            requests[1]["messages"][1:],
            [
                {"role": "user", "content": "Hello"},
                {"role": "assistant", "content": "Hello!"},
                {"role": "user", "content": "What did I say?"},
            ],
        )

    def test_list_read_and_write_round_trip(self):
        requests = self.script(
            ScriptedMessage(
                function_call("list", "list_files"),
                function_call("read", "read_file", {"filename": "source.txt"}),
            ),
            ScriptedMessage(
                function_call(
                    "write", "write_file",
                    {"filename": "copy.txt", "content": SOURCE_TEXT},
                )
            ),
            ScriptedMessage(content="Copied source.txt to copy.txt."),
        )
        self.assertEqual(
            self.agent.chat("List the files and copy source.txt to copy.txt."),
            "Copied source.txt to copy.txt.",
        )
        self.assertEqual(requests[0]["tools"], self.agent_module.TOOLS_SCHEMA)
        self.assertEqual(self.successful_tools(), ["list_files", "read_file", "write_file"])
        self.assertEqual(
            [msg["tool_call_id"] for msg in self.tool_messages()],
            ["list", "read", "write"],
        )
        self.assertEqual(requests[1]["messages"][-2:], self.tool_messages()[:2])
        self.assertEqual(requests[2]["messages"][-1], self.tool_messages()[-1])
        listed, read, _ = self.tool_results()
        self.assertEqual(listed["data"]["data"], "alpha.txt\nsource.txt")
        self.assertEqual(
            read,
            {
                "success": True,
                "data": {
                    "tool_call_id": "read",
                    "name": "read_file",
                    "status": "success",
                    "data": SOURCE_TEXT,
                    "error": None,
                },
                "error": None,
            },
        )
        self.assertEqual(
            (self.workspace / "copy.txt").read_bytes(), SOURCE_TEXT.encode("utf-8")
        )

    def test_tool_errors_and_middleware_errors_reach_model(self):
        requests = self.script(
            ScriptedMessage(
                function_call("missing", "read_file", {"filename": "missing.txt"}),
                function_call("bad_json", "read_file", "{"),
                function_call("bad_shape", "read_file", "[]"),
                function_call("unknown", "unknown_tool"),
            ),
            ScriptedMessage(content="The file could not be read."),
        )
        self.assertEqual(self.agent.chat("Read missing.txt."), "The file could not be read.")
        self.assertEqual(
            [msg["tool_call_id"] for msg in requests[1]["messages"][-4:]],
            ["missing", "bad_json", "bad_shape", "unknown"],
        )
        self.assertEqual(requests[1]["messages"][-4:], self.tool_messages())
        missing, *failures = self.tool_results()
        self.assertTrue(missing["success"])
        self.assertIsNone(missing["error"])
        self.assertEqual(missing["data"]["status"], "error")
        self.assertIsNone(missing["data"]["data"])
        self.assertIn("does not exist", missing["data"]["error"])
        for result, error in zip(
            failures, ("JSONDecodeError", "must be a JSON object", "Unknown tool")
        ):
            with self.subTest(error=error):
                self.assertFalse(result["success"])
                self.assertIsNone(result["data"])
                self.assertIn(error, result["error"])

    def test_web_search_returns_one_result_to_model(self):
        def handle(request):
            self.assertEqual(request.method, "GET")
            self.assertEqual(request.url.host, "searxng.test")
            self.assertEqual(request.url.path, "/search")
            self.assertEqual(request.url.params["q"], SEARCH_QUERY)
            self.assertEqual(request.url.params["format"], "json")
            return httpx.Response(200, json={"results": [
                {"title": "Python Docs", "url": SEARCH_URL, "content": "Read the docs."},
                {"title": "Another page", "url": "https://example.org/", "content": ""},
            ]})

        self.mock_web_requests(handle)
        requests = self.script(
            ScriptedMessage(function_call("search", "web_tool", {
                "action": "search", "query": SEARCH_QUERY, "max_results": 1,
            })),
            ScriptedMessage(content=f"See {SEARCH_URL}"),
        )
        self.assertEqual(self.agent.chat("Find the Python docs."), f"See {SEARCH_URL}")
        self.assertIn("web_tool", {tool["function"]["name"] for tool in requests[0]["tools"]})
        tool_message = requests[1]["messages"][-1]
        self.assertEqual(tool_message["role"], "tool")
        self.assertEqual(tool_message["tool_call_id"], "search")
        self.assertEqual(json.loads(tool_message["content"]), {
            "success": True,
            "error": None,
            "data": {
                "tool_call_id": "search",
                "name": "web_tool",
                "status": "success",
                "error": None,
                "data": {
                    "success": True,
                    "action": "search",
                    "query": SEARCH_QUERY,
                    "results": [{
                        "rank": 1,
                        "title": "Python Docs",
                        "url": SEARCH_URL,
                        "snippet": "Read the docs.",
                    }],
                },
            },
        })

    def test_web_scrape_and_rank_return_evidence(self):
        from tool_bags.searxng_bm25_agent_tool import web_tool as retrieval

        page_text = "The Python documentation includes tutorials and a language reference."

        def handle(request):
            if request.url.host == "searxng.test" and request.url.path == "/search":
                return httpx.Response(200, json={"results": [
                    {"title": "Python Docs", "url": SEARCH_URL, "content": "Read the docs."},
                ]})
            if request.url.host == "www.python.org":
                if request.url.path == "/robots.txt":
                    return httpx.Response(200, text="User-agent: *\nAllow: /\n")
                if request.url.path == "/doc/":
                    return httpx.Response(
                        200,
                        text=f"<html><title>Python Docs</title><main>{page_text}</main></html>",
                        headers={"Content-Type": "text/html"},
                    )
            self.fail(f"Unexpected HTTP request: {request.url}")

        self.mock_web_requests(handle)
        # Run URL checks without DNS and budget passages without downloading a tokenizer.
        self.enterContext(patch.object(
            retrieval, "validate_public_destination", side_effect=retrieval.normalize_url,
        ))
        self.enterContext(patch.object(
            retrieval.tiktoken, "get_encoding", return_value=SimpleNamespace(encode=str.split),
        ))
        requests = self.script(
            ScriptedMessage(
                function_call("page", "web_tool", {"action": "scrape", "url": SEARCH_URL}),
                function_call("passages", "web_tool", {
                    "action": "search_and_scrape", "query": SEARCH_QUERY,
                }),
            ),
            ScriptedMessage(content="Found supporting documentation."),
        )
        self.agent.chat("Read and find evidence from the Python docs.")
        self.assertEqual(requests[1]["messages"][-2:], self.tool_messages())
        self.assertEqual([msg["tool_call_id"] for msg in self.tool_messages()], ["page", "passages"])
        self.assertEqual(self.successful_tools(), ["web_tool", "web_tool"])
        page, ranked = (result["data"]["data"] for result in self.tool_results())
        self.assertEqual((page["action"], page["url"], page["content"]), ("scrape", SEARCH_URL, page_text))
        self.assertEqual(ranked["action"], "search_and_scrape")
        self.assertEqual(ranked["passage_count"], 1)
        passage = ranked["sources"][0]
        self.assertEqual(passage["kind"], "scraped_page")
        self.assertEqual(passage["url"], SEARCH_URL)
        self.assertEqual(passage["content"], page_text)

    def test_web_connection_error_reaches_model_and_batch_continues(self):
        def handle(request):
            raise httpx.ConnectError("SearXNG unavailable", request=request)

        self.mock_web_requests(handle)
        requests = self.script(
            ScriptedMessage(
                function_call("search", "web_tool", {"action": "search", "query": SEARCH_QUERY}),
                function_call("files", "list_files"),
            ),
            ScriptedMessage(content="Search failed. I found the local files."),
        )
        self.agent.chat("Search for Python docs and list my files.")
        self.assertEqual(requests[1]["messages"][-2:], self.tool_messages())
        failure, _ = self.tool_results()
        self.assertEqual(failure, {
            "success": True,
            "error": None,
            "data": {
                "tool_call_id": "search",
                "name": "web_tool",
                "status": "error",
                "data": None,
                "error": "search_failed: SearXNG unavailable",
            },
        })
        self.assertEqual(self.successful_tools(), ["list_files"])

    def test_round_limit_requests_a_final_reply_without_tools(self):
        with patch.object(self.agent_module, "MAX_TOOL_ROUNDS", 2):
            requests = self.script(
                ScriptedMessage(function_call("list1", "list_files")),
                ScriptedMessage(function_call("list2", "list_files")),
                ScriptedMessage(content="Finished."),
            )
            self.assertEqual(self.agent.chat("List the files."), "Finished.")
        self.assertEqual(len(requests), 3)
        self.assertTrue(all(request["tools"] for request in requests[:2]))
        self.assertNotIn("tools", requests[-1])
        self.assertEqual(requests[-1]["messages"][-1], self.tool_messages()[-1])


class LiveAgentEval(AgentEval):
    enabled = False

    @classmethod
    def setUpClass(cls):
        if not cls.enabled:
            raise unittest.SkipTest("Live evaluation requires --live or --live-web")
        cls.agent_module = importlib.import_module("agent")


class LiveEval(LiveAgentEval):
    def test_simple_question_uses_no_tools(self):
        answer = self.agent.chat("What is 2 + 2? Reply with just the numeral.")
        self.assertEqual(answer.strip(), "4")
        self.assertEqual(self.tool_messages(), [])

    def test_lists_the_files(self):
        answer = self.agent.chat(
            "List the workspace filenames, one per line in alphabetical order. "
            "Reply with just the filenames."
        )
        self.assertEqual(answer.strip().splitlines(), ["alpha.txt", "source.txt"])
        self.assertIn("list_files", self.successful_tools())
        self.assertNotIn("write_file", self.successful_tools())

    def test_copies_file_content_and_answers_follow_up(self):
        self.agent.chat("Copy source.txt to copy.txt, preserving its exact contents.")
        self.assertEqual(
            (self.workspace / "copy.txt").read_bytes(), SOURCE_TEXT.encode("utf-8")
        )
        tools = self.successful_tools()
        self.assertIn("read_file", tools)
        self.assertIn("write_file", tools)
        self.assertLess(tools.index("read_file"), tools.index("write_file"))
        answer = self.agent.chat(
            "What was the first line of the file you just copied? Reply with just that line."
        )
        self.assertEqual(answer.strip(), SOURCE_TEXT.splitlines()[0])

    def test_reports_missing_file(self):
        answer = self.agent.chat(
            "Read missing.txt. If the file does not exist, reply with just MISSING."
        )
        self.assertEqual(answer.strip(), "MISSING")
        self.assertTrue(any(
            result["success"]
            and result["data"]["name"] == "read_file"
            and result["data"]["status"] == "error"
            and "missing.txt" in result["data"]["error"]
            for result in self.tool_results()
        ))
        self.assertFalse((self.workspace / "missing.txt").exists())


class LiveWebEval(LiveAgentEval):
    def test_searches_with_searxng(self):
        answer = self.agent.chat(
            "Call web_tool with action search, query 'Python documentation', "
            "and max_results 1. Report the title and URL from the tool result."
        )
        results = self.tool_results()
        self.assertTrue(any(
            result["success"]
            and result["data"]["name"] == "web_tool"
            and result["data"]["status"] == "success"
            and result["data"]["data"]["action"] == "search"
            and result["data"]["data"]["results"]
            for result in results
        ), f"No successful web search result: {results}")
        self.assertTrue(answer.strip())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true", help="Run live file-tool evaluation")
    mode.add_argument("--live-web", action="store_true", help="Run live OpenAI and SearXNG search")
    parser.add_argument("-v", "--verbose", action="store_true")
    options = parser.parse_args()
    if options.live_web:
        test_case = LiveWebEval
        LiveWebEval.enabled = True
    elif options.live:
        test_case = LiveEval
        LiveEval.enabled = True
    else:
        test_case = OfflineEval
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(test_case)
    result = unittest.TextTestRunner(verbosity=2 if options.verbose else 1).run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)

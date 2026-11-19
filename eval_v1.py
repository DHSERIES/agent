"""Run with `python -m pytest --disable-plugin-autoload eval_v1.py`."""

import json
from collections import deque
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import SimpleNamespace

import pytest
from openai.types.chat import ChatCompletionMessage

import tool_call_middleware
from tool_bags import tools_v5


@pytest.fixture
def model():
    replies = deque()
    requests = []

    def create(**request):
        requests.append(deepcopy(request))
        assert replies, "Agent sent an unexpected model request"
        return SimpleNamespace(choices=[SimpleNamespace(message=replies.popleft())])

    client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=create))
    )
    return SimpleNamespace(replies=replies, requests=requests, client=client)


@pytest.fixture
def agent_module(monkeypatch, model, tmp_path):
    monkeypatch.setattr("documents.tools_v4.WORKSPACE", tmp_path)
    monkeypatch.setattr("tool_bags.__tool_settings__.WORKSPACE", tmp_path)

    # Load a fresh copy with the fake client installed before startup.
    spec = spec_from_file_location(
        "agent_v6_eval", Path(__file__).with_name("agent_v6.py")
    )
    module = module_from_spec(spec)
    with monkeypatch.context() as startup:
        startup.setenv("OPENAI_API_KEY", "eval-key")
        startup.setattr("dotenv.load_dotenv", lambda: False)
        startup.setattr("openai.OpenAI", lambda **_kwargs: model.client)
        spec.loader.exec_module(module)
    return module


@pytest.fixture(params=["configured", "v5"])
def file_tools(request, monkeypatch):
    # The configured middleware currently dispatches v4. Also exercise the
    # extracted v5 handlers through the same middleware.
    if request.param == "v5":
        monkeypatch.setattr(tool_call_middleware, "TOOLS", tools_v5.TOOLS)
    return tool_call_middleware.TOOLS


def function_call(call_id, name, arguments="{}"):
    return {
        "type": "function",
        "id": call_id,
        "function": {"name": name, "arguments": arguments},
    }


def assistant_message(*calls, content=None):
    return ChatCompletionMessage(
        role="assistant", content=content, tool_calls=list(calls) or None
    )


def tool_results(request):
    return [
        (message["tool_call_id"], json.loads(message["content"]))
        for message in request["messages"]
        if message["role"] == "tool"
    ]


@pytest.mark.parametrize(
    ("prompt", "content", "expected"),
    [("Hello", "Hello!", "Hello!"), ("", None, "")],
    ids=["text", "empty"],
)
def test_direct_reply(agent_module, model, prompt, content, expected):
    model.replies.append(assistant_message(content=content))
    agent = agent_module.agent()

    assert agent.chat(prompt) == expected
    assert len(model.requests) == 1
    system, user = model.requests[0]["messages"]
    assert system["role"] == "system"
    assert user == {"role": "user", "content": prompt}
    assert agent.messages[-1] == {"role": "assistant", "content": expected}


def test_file_tool_batch(agent_module, model, file_tools, tmp_path):
    calls = [
        function_call("write", "write_file", '{"filename":"note.txt","content":"café"}'),
        function_call("read", "read_file", '{"filename":"note.txt"}'),
        function_call("list", "list_files"),
    ]
    model.replies.extend([assistant_message(*calls), assistant_message(content="Done")])

    assert agent_module.agent().chat("Write, read, and list a file") == "Done"
    assert len(model.requests) == 2
    assert {
        schema["function"]["name"] for schema in model.requests[0]["tools"]
    } == file_tools.keys()
    assert (tmp_path / "note.txt").read_text(encoding="utf-8") == "café"

    follow_up = model.requests[1]
    assert follow_up["messages"][2]["tool_calls"] == calls
    results = tool_results(follow_up)
    assert [call_id for call_id, _ in results] == ["write", "read", "list"]
    for call, (call_id, result) in zip(calls, results, strict=True):
        assert result["success"] is True
        assert result["data"]["status"] == "success"
        assert result["data"]["tool_call_id"] == call_id
        assert result["data"]["name"] == call["function"]["name"]
    by_id = dict(results)
    assert by_id["read"]["data"]["data"] == "café"
    assert by_id["list"]["data"]["data"] == "note.txt"


def test_middleware_and_tool_errors(agent_module, model, file_tools):
    model.replies.extend([
        assistant_message(
            function_call("bad_json", "read_file", "["),
            function_call("bad_arguments", "read_file", "[]"),
            function_call("unknown", "unknown_tool"),
            function_call("missing", "read_file", '{"filename":"missing.txt"}'),
            function_call("list", "list_files"),
        ),
        assistant_message(content="Handled"),
    ])

    assert agent_module.agent().chat("Try the tools") == "Handled"
    results = dict(tool_results(model.requests[1]))
    for call_id, error_fragment in [
        ("bad_json", "JSONDecodeError"),
        ("bad_arguments", "JSON object"),
        ("unknown", "Unknown tool"),
    ]:
        assert results[call_id]["success"] is False
        assert results[call_id]["data"] is None
        assert error_fragment in results[call_id]["error"]

    missing = results["missing"]
    assert missing["success"] is True
    assert missing["data"]["status"] == "error"
    assert "does not exist" in missing["data"]["error"]
    assert results["list"]["data"]["data"] == "Empty"


def test_agent_recovers_from_unusable_tool_results(agent_module, model, monkeypatch):
    real_helper = agent_module.tool_call_helper
    circular = []
    circular.append(circular)

    def unstable_helper(call):
        if call.id == "raised":
            raise RuntimeError("middleware crashed")
        if call.id == "invalid":
            return {"success": True, "data": None, "error": None}
        result = real_helper(call)
        if call.id == "unserializable":
            result["data"]["data"] = circular
        return result

    monkeypatch.setattr(agent_module, "tool_call_helper", unstable_helper)
    call_ids = ["raised", "invalid", "unserializable", "healthy"]
    model.replies.extend([
        assistant_message(*(function_call(call_id, "list_files") for call_id in call_ids)),
        assistant_message(content="Continued"),
    ])

    assert agent_module.agent().chat("Run a mixed tool batch") == "Continued"
    results = tool_results(model.requests[1])
    assert [call_id for call_id, _ in results] == call_ids
    for (_, result), error_fragment in zip(
        results[:3],
        ["middleware crashed", "invalid tool response", "Circular reference"],
        strict=True,
    ):
        assert result["success"] is False
        assert result["data"] is None
        assert error_fragment in result["error"]
    assert results[-1][1]["data"]["status"] == "success"


def test_history_trim_keeps_complete_turns(agent_module, model, monkeypatch):
    monkeypatch.setattr(agent_module, "MAX_MESSAGES", 5)
    model.replies.extend([
        assistant_message(function_call("old_list", "list_files")),
        assistant_message(content="Old answer"),
        assistant_message(content="Recent answer"),
        assistant_message(content="Latest answer"),
    ])
    agent = agent_module.agent()
    system_prompt = agent.messages[0]

    assert agent.chat("Old request") == "Old answer"
    assert agent.chat("Recent request") == "Recent answer"
    assert agent.chat("Latest request") == "Latest answer"
    assert agent.messages[-1]["content"] == "Latest answer"
    assert model.requests[-1]["messages"] == [
        system_prompt,
        {"role": "user", "content": "Recent request"},
        {"role": "assistant", "content": "Recent answer"},
        {"role": "user", "content": "Latest request"},
    ]


def test_tool_round_limit(agent_module, model, monkeypatch):
    monkeypatch.setattr(agent_module, "MAX_TOOL_ROUNDS", 2)
    model.replies.extend([
        assistant_message(function_call("first", "list_files")),
        assistant_message(function_call("second", "list_files")),
        assistant_message(content="Final answer"),
    ])

    assert agent_module.agent().chat("Keep listing files") == "Final answer"
    assert len(model.requests) == 3
    assert all("tools" in request for request in model.requests[:2])
    final_request = model.requests[-1]
    assert "tools" not in final_request
    assert [call_id for call_id, _ in tool_results(final_request)] == ["first", "second"]

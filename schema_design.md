# Agent v6 tool design

## How a chat turn works

```text
add user message and trim old history, keeping the system prompt
repeat up to 30 times:
    reply = ask model with history and tool schemas
    save reply in history
    if reply has no tool calls: return reply text
    for each call in reply:
        result = run tool through middleware
        add {role: "tool", tool_call_id: call.id, content: JSON(result)}
ask model for a final reply without tools, then save and return it
```

Type `history` to view the conversation. Tool requests without text appear as `[Tool call]`. [Agent loop](agent_v6.py)

## Tools

| Tool | Arguments | Returns |
| --- | --- | --- |
| `list_files` | None | Sorted filenames |
| `read_file` | `filename` | File text |
| `write_file` | `filename`, `content` | Write confirmation |
| `web_tool` | `action` plus a `query` or `url` | Search results, page text, or ranked passages |

File tools use plain filenames inside `tool_bags/workspace/`. [Tool schemas and registry](tool_bags/tools_v5.py)

Use `query` for `search` or `search_and_scrape`, and `url` for `scrape`. Both search actions accept `max_results` (1–30). [Web tool details](tool_bags/searxng_bm25_agent_tool/README.md)

## Tool results

- Valid tool response → `success: true` with `data` containing `tool_call_id`, `name`, `status`, `data`, and `error`. A missing file still returns a valid response with `status: "error"`.
- Dispatch failure, such as invalid JSON → `success: false`, `data: null`, and an outer `error` message. [Middleware](tool_bags/tool_call_middleware.py)

## Test local search

Run from the project root to test the local `agent2-searxng` Docker container.

```bash
export SEARXNG_URL=http://localhost:8080
.venv/bin/python temp_test.py
```

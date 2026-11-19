# Agent v6 tool-calling design

## Tools

`agent_v6.py` advertises the schemas from `tools_v3.py`. The middleware runs
the matching handlers from `tools_v4.py`.

| Tool | Required arguments |
| --- | --- |
| `list_files` | None |
| `read_file` | `filename` (string) |
| `write_file` | `filename`, `content` (strings) |

## Agent loop

```text
history starts with the system prompt

chat(user_message):
    add user message to history

    repeat up to 10 times:
        reply = call model with history and tool schemas
        add reply to history
        if reply has no tool calls:
            return reply text

        for each tool call in reply:
            result = run through middleware
            add tool message to history with the call ID and JSON result

    reply = call model with history and no tools
    add reply to history
    return reply text
```

## Middleware

```text
parse arguments as a JSON object
look up and run the tool by name
validate the tool result

valid result  → {success: true, data: {tool_call_id, name, status, data, error}, error: null}
exception     → {success: false, data: null, error: message}
```

A missing file returns `success: true` with `data.status: "error"`. Invalid
JSON returns `success: false`.

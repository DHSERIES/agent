# Agent upgrade roadmap: simple to advanced

Prepared by Claude, November 25, 2026

Upgrades for the agent, sorted from easiest to hardest. You don't need all of them, so stop at the level your use case requires.

## Level 1: Easy (small edits, big payoff)

1. **Logging instead of `print`.** Record tool name, arguments, duration, and token usage per call. You'll need this to debug the "fix agent search tools" problem.
2. **Test with fake tools.** A few tests (tool succeeds, tool raises, model loops forever) catch most regressions.
3. **Validate tool arguments** inside the middleware before running, and return clear errors the model can learn from.
4. **Decide on `reasoning_effort`.** Use low or medium for tool-using agents instead of "none".

## Level 2: Medium (a few hours each)

5. **History trimming.** Cap by token count (for example with `tiktoken`), always keeping the system message and never splitting an assistant `tool_calls` message from its tool replies.
6. **Streaming responses**, so the user sees text as it's generated.
7. **Parallel tool calls.** Run independent calls in a thread pool and keep results in the original order.
8. **Confirmation for risky tools.** Ask the user before anything that deletes, sends, pays, or writes.
9. **Save and load conversations** (JSON file or SQLite) so sessions survive restarts.
10. **Smarter tool retries.** Retry only transient failures (timeouts, rate limits), and never retry actions that may have already taken effect.

## Level 3: Harder (design decisions involved)

11. **Summarize old history** instead of dropping it, so long sessions keep their context.
12. **Structured outputs** (JSON schema) when other code consumes the agent's answers.
13. **Prompt-injection defense.** Search and web tools return untrusted text, so treat it as data. Mark it clearly in the prompt and don't let it trigger sensitive tools without confirmation.
14. **Long-term memory or retrieval.** Store facts or documents and fetch relevant ones per question.
15. **Evals.** A fixed set of tasks with expected outcomes, run after each change, so you know whether a prompt or tool change actually helped.
16. **Tracing and cost tracking** with per-session token and cost budgets.

## Level 4: Hardest (architecture changes)

17. **Async and multi-user sessions.** Each user gets isolated state, and the loop becomes non-blocking.
18. **Durable execution.** Checkpoint after each step so a crash mid-task can resume instead of restart.
19. **Planning and sub-agents.** A planner breaks tasks into steps, and specialist agents handle search, code, and so on. Only worth it when one agent's tool list and prompt get too crowded.
20. **Sandboxing and permissions** if the agent runs code or touches files and systems. Add per-tool permission levels, isolated execution, and audit logs.

## Recommended order

1. Logging (1), then argument validation (3).
2. History trimming (5), since this is the first thing that breaks in real use.
3. Confirmation for risky tools (8) and prompt-injection handling (13), if your tools touch anything real.
4. Save and load (9).
5. Evals (15), before you attempt anything in Level 4.

If you share what the agent is for and which tools it has, this list can be cut down to the three or four upgrades that matter most.

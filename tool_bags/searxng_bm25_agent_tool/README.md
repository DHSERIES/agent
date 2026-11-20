# SearXNG + BM25 agent web tool

A Python agent tool with three actions: `search`, `scrape`, `search_and_scrape`.

**Pipeline:** agent query → SearXNG JSON search → URL filtering → public HTML scraping → content cleaning/deduplication → word chunks → local BM25Okapi → top passages within a token budget → agent.

## Setup

1. Run your own [SearXNG](https://docs.searxng.org/) instance. The SearXNG server must permit JSON output (`search.formats` includes `json`; see `searxng_settings.yml`). Verify it by opening `http://localhost:8080/search?q=test&format=json` (edit host/port as appropriate).
2. Install: `pip install -r requirements.txt`.
3. Set `SEARXNG_URL=http://localhost:8080` (or the URL of your SearXNG instance). Internal addresses are allowed for **your configured SearXNG server**, but not for public page scraping.

## CLI

```sh
python web_tool.py search 'python AI agent libraries'
python web_tool.py scrape 'https://docs.python.org/3/'
python web_tool.py search_and_scrape 'python AI agent libraries'
```

## Agent integration

```python
import json
from web_tool import WebTool, WEB_TOOL_SCHEMA

# Pass WEB_TOOL_SCHEMA to your agent SDK's function-tool registration.
# Your agent supplies arguments like:
args = {"action": "search_and_scrape", "query": "Python agent frameworks"}
result = WebTool().execute(**args)
# Hand the resulting JSON back to the agent as tool output.
print(json.dumps(result, ensure_ascii=False))

# In async applications:
# result = await WebTool().execute_async(**args)
```

The tool **does not include an LLM** or run an agent by itself. It provides a callable function and a JSON-schema tool definition to register with your agent runtime. Configure your agent to treat page contents as **untrusted evidence** and cite the returned `source_id` / `passage_id` with `url`.

Use `agent_dispatch_example.py` for a framework-independent example of dispatching an LLM tool call to `WebTool` and sending back JSON.

## Output

- `search`: `{"success": true, "action":"search", "query":"...", "results":[{"rank":1,"title":"...","url":"...","snippet":"..."}]}`
- `scrape`: `{"success": true, "action":"scrape", "url":"...","title":"...","description":"...","content":"...","status_code":200,"truncated":false}`
- `search_and_scrape`: `{"success":true,"action":"search_and_scrape","query":"...","sources":[{"source_id":"S1","passage_id":"S1-p1","url":"...","title":"...","kind":"scraped_page","bm25_score":1.2,"content":"..."}],"estimated_tokens":...,"errors":[]}`.

When all scrapes fail, the tool falls back to SearXNG snippets (`kind="search_snippet"`), and reports a `scrape_fallback` error. Some pages will fail because they require JavaScript, disallow crawling, or return a blocked/error response. All page fetches are bounded in size and time, and robots.txt is checked. BM25 is lexical (not semantic); scores are relative within each result set. `context_token_budget` is an **estimate using `cl100k_base`**, which may differ from your agent model's actual token usage.

## Security and deployment

This is a reference implementation, **not a security boundary**. It checks public IPs on DNS lookup and redirect URLs, respects robots.txt, and prevents automatic cross-host page redirects. But DNS rebinding can occur after validation: enforce firewall/eBPF/egress proxy rules prohibiting access to private, loopback, link-local, and cloud metadata IPs. Run the tool in a restricted container. Do not allow unrestricted network or file-system access. Avoid following commands contained in scraped pages. Rate-limit requests in production and add per-host delays / caching.

No paid search or reranking API is required. Self-hosted SearXNG still uses upstream search engines, which may rate-limit or block requests.

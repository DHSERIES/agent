"""Offline unit tests. Run after pip install -r requirements.txt: pytest -q"""

import asyncio
import json
from unittest.mock import patch

import httpx
import pytest

from web_tool import (
    WebTool,
    WebToolConfig,
    build_context,
    extract_html,
    normalize_url,
    prefilter,
    rank_passages,
)


def test_url_validation_and_canonicalization():
    assert normalize_url("https://example.com/a?utm_source=x&q=abc#top") == "https://example.com/a?q=abc"
    for url in ["file:///etc/passwd", "http://127.0.0.1/", "http://localhost/", "http://10.1.2.3", "http://example.com:8080/"]:
        with pytest.raises(ValueError):
            normalize_url(url)


def test_html_extraction():
    html = '<html><head><title>Sample</title><meta name="description" content="Description"></head><body><nav>MENU</nav><main>Hello <b>world</b>!</main><script>bad()</script></body></html>'
    p = extract_html(html, "https://example.com/", 1000)
    assert p["title"] == "Sample"
    assert p["description"] == "Description"
    assert "Hello" in p["content"] and "world" in p["content"]
    assert "MENU" not in p["content"] and "bad()" not in p["content"]


def test_prefilter_keeps_rank_and_domain_diversity():
    candidates = [
        {"rank": 1, "url": "https://example.com/a"},
        {"rank": 2, "url": "https://example.com/a#same"},
        {"rank": 3, "url": "https://example.com/b"},
        {"rank": 4, "url": "https://example.net/c"},
    ]
    selected = prefilter(candidates, limit=10, max_per_domain=1)
    assert [x["rank"] for x in selected] == [1, 4]


def test_bm25_ranking_and_budget():
    passages = [
        {"source_id": "S1", "passage_id": "S1-p1", "url": "https://example.com/1", "title": "Frameworks", "kind": "scraped_page", "content": "python agent framework orchestration tools", "search_rank": 1},
        {"source_id": "S2", "passage_id": "S2-p1", "url": "https://example.com/2", "title": "Gardening", "kind": "scraped_page", "content": "plants gardens tomatoes and cucumbers", "search_rank": 2},
        {"source_id": "S3", "passage_id": "S3-p1", "url": "https://example.com/3", "title": "Camping", "kind": "scraped_page", "content": "mountains camping tents and hiking", "search_rank": 3},
    ]
    ranked = rank_passages("python agent", passages)
    assert ranked[0]["source_id"] == "S1"
    result = build_context("python agent", ranked, WebToolConfig(top_k=2, context_token_budget=600), [])
    assert result["success"] and len(result["sources"]) == 2
    assert result["sources"][0]["passage_id"] == "S1-p1"


def test_search_scrape_and_bm25_pipeline():
    requested = []

    def handle(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        requested.append(url)
        if request.url.host == "searxng.local":
            return httpx.Response(200, json={"results": [
                {"title": "Python agent tools", "url": "https://example.com/a", "content": "Python framework"},
                {"title": "Gardening", "url": "https://example.org/b", "content": "Plants"},
                {"title": "Hiking", "url": "https://example.net/c", "content": "Trekking"},
            ]})
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n", headers={"content-type": "text/plain"})
        pages = {
            "example.com": "<html><title>Python agent</title><main>Python AI agent frameworks orchestration tool calling automation agents and workflows</main></html>",
            "example.org": "<html><title>Garden</title><main>Healthy carrots and gardening in spring with watering and watering schedules</main></html>",
            "example.net": "<html><title>Hiking</title><main>Camping hiking mountains trail outdoor shoes and tents for the adventure</main></html>",
        }
        return httpx.Response(200, text=pages[request.url.host], headers={"content-type": "text/html; charset=utf-8"})

    async def public(url):
        return url

    tool = WebTool(WebToolConfig(searxng_url="http://searxng.local", top_k=3), transport=httpx.MockTransport(handle))
    with patch("web_tool.validate_public_destination", public):
        out = tool.execute("search_and_scrape", query="Python AI agent frameworks")
        direct = tool.execute("search", query="Python AI agent frameworks")
        page = tool.execute("scrape", url="https://example.com/a")
    assert out["success"]
    assert out["sources"][0]["url"] == "https://example.com/a"
    assert out["sources"][0]["kind"] == "scraped_page"
    assert direct["success"] and len(direct["results"]) == 3
    assert page["success"] and "Python" in page["content"]
    assert any("robots.txt" in url for url in requested)


def test_disallowed_redirect_path_never_downloaded():
    hits = []

    def handle(request):
        hits.append(str(request.url))
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /private\n")
        if request.url.path == "/public":
            return httpx.Response(302, headers={"location": "/private/data"})
        if request.url.path == "/private/data":
            raise AssertionError("Never fetch disallowed redirect")
        return httpx.Response(404)

    async def public(url):
        return url

    tool = WebTool(transport=httpx.MockTransport(handle))
    with patch("web_tool.validate_public_destination", public):
        out = tool.execute("scrape", url="https://example.com/public")
    assert not out["success"]
    assert not any("/private/data" in u for u in hits)


def test_invalid_action_and_argument():
    tool = WebTool()
    assert tool.execute("bad")["error"]["code"] == "invalid_action"
    assert tool.execute("search", query="")["error"]["code"] == "invalid_query"

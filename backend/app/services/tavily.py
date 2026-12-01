"""Tavily web search, used by the LLM as a tool for food nutrition lookups."""
import logging
import re
from urllib.parse import urlparse

import requests

from ..config import settings

log = logging.getLogger(__name__)

TAVILY_URL = "https://api.tavily.com/search"
MAX_RESULTS = 5


def _clean(text: str, limit: int) -> str:
    return re.sub(r"[\[\]()<>\r\n]+", " ", text or "").strip()[:limit]


def search(query: str, max_results: int = MAX_RESULTS) -> list[dict]:
    """Returns [{title, url, snippet}] for http(s) results. Empty when disabled, unconfigured or on any failure."""
    if not settings.web_search_enabled or not settings.tavily_api_key:
        return []
    try:
        resp = requests.post(
            TAVILY_URL,
            headers={"Authorization": f"Bearer {settings.tavily_api_key}"},
            json={"query": query, "max_results": max_results, "search_depth": "basic"},
            timeout=10,
        )
        resp.raise_for_status()
        rows = resp.json().get("results", [])
    except (requests.RequestException, ValueError):
        log.warning("tavily search failed", exc_info=True)
        return []
    results, seen = [], set()
    for r in rows:
        url = (r.get("url") or "").strip()
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc or " " in url or url in seen:
            continue
        seen.add(url)
        results.append({"title": _clean(r.get("title"), 120) or parsed.netloc, "url": url,
                        "snippet": _clean(r.get("content"), 400)})
    return results[:max_results]

import os

import httpx

EXA_API_KEY = os.environ.get("EXA_API_KEY")
EXA_URL = "https://api.exa.ai/search"


def search(query: str, max_results: int = 5) -> list[dict]:
    """Web search via Exa's API — replaced DuckDuckGo's unofficial HTML
    scraping endpoint, which started getting rate-limited under this app's
    request volume. Needs EXA_API_KEY (free tier: 20k requests/month as of
    the pricing Exa published in mid-2026). Returns [{title, snippet}, ...]."""
    if not EXA_API_KEY:
        return []
    try:
        resp = httpx.post(
            EXA_URL,
            headers={"x-api-key": EXA_API_KEY, "Content-Type": "application/json"},
            json={"query": query, "numResults": max_results, "contents": {"highlights": True}},
            timeout=15,
        )
        resp.raise_for_status()
        results = []
        for item in resp.json().get("results", []):
            title = item.get("title") or ""
            snippet = " ".join(item.get("highlights") or [])[:400]
            if title:
                results.append({"title": title, "snippet": snippet})
        return results
    except httpx.HTTPError:
        return []


def search_as_text(query: str, max_results: int = 5) -> str:
    """Convenience wrapper — formats results as plain text ready to hand to
    an LLM for summarizing. Same signature as before the Exa swap, so nothing
    calling this (News, Education, Stocks, Trend Research) needed to change."""
    results = search(query, max_results=max_results)
    if not results:
        return "No search results found."
    return "\n".join(f"- {r['title']}: {r['snippet']}" for r in results)

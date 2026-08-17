import os

import httpx

# Reuses the Gemini key — you enabled YouTube Data API v3 on the same
# Cloud project/credential, so no separate key is needed.
YOUTUBE_API_KEY = os.environ.get("YOUTUBE_API_KEY") or os.environ.get("GEMINI_API_KEY")


def find_video_url(title: str) -> str | None:
    """Resolves a spoken/typed title to a real watch URL via YouTube's
    search.list endpoint. Returns None (caller falls back to a search-results
    page) if there's no key or no match — never raises for a routine miss."""
    if not YOUTUBE_API_KEY:
        return None
    try:
        resp = httpx.get(
            "https://www.googleapis.com/youtube/v3/search",
            params={
                "part": "snippet",
                "q": title,
                "type": "video",
                "maxResults": 1,
                "key": YOUTUBE_API_KEY,
            },
            timeout=15,
        )
        resp.raise_for_status()
        items = resp.json().get("items", [])
        if not items:
            return None
        video_id = items[0]["id"]["videoId"]
        return f"https://www.youtube.com/watch?v={video_id}"
    except httpx.HTTPError:
        return None


def search_videos(query: str, max_results: int = 3) -> list[dict]:
    """Used by the Education agent's research pipeline — multiple candidate
    videos (id + title) instead of just the single top match find_video_url
    returns, so the caller can pull transcripts from a few of them."""
    if not YOUTUBE_API_KEY:
        return []
    try:
        resp = httpx.get(
            "https://www.googleapis.com/youtube/v3/search",
            params={
                "part": "snippet",
                "q": query,
                "type": "video",
                "maxResults": max_results,
                "key": YOUTUBE_API_KEY,
            },
            timeout=15,
        )
        resp.raise_for_status()
        return [
            {"videoId": item["id"]["videoId"], "title": item["snippet"]["title"]}
            for item in resp.json().get("items", [])
        ]
    except httpx.HTTPError:
        return []

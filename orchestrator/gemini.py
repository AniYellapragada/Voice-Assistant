import os

import httpx

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash")
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class GeminiLLM:
    """Cloud LLM for anything that ISN'T private — General Knowledge, News,
    Education, Job Application. Never used for Gmail, Calendar, Stocks, or
    Files & Projects; those stay on LocalLLM by design so that email content,
    calendar entries, portfolio data, and file contents never leave this
    machine. Key is validated lazily (at first call, not at import time) so a
    missing GEMINI_API_KEY doesn't block the whole orchestrator from starting."""

    def __init__(self, api_key: str | None = None, model: str = GEMINI_MODEL):
        self.api_key = api_key or GEMINI_API_KEY
        self.model = model

    def generate(self, prompt: str, system: str | None = None, search: bool = False) -> str:
        if not self.api_key:
            raise RuntimeError(
                "GEMINI_API_KEY is not set — required for cloud-routed agents "
                "(General Knowledge, News, Education, Job Application)."
            )
        payload: dict = {"contents": [{"role": "user", "parts": [{"text": prompt}]}]}
        if system:
            payload["systemInstruction"] = {"parts": [{"text": system}]}
        if search:
            # Grounds the response in live Google Search results instead of
            # only the model's static training data — this is the actual
            # "web scraping" capability News/Education/Stocks need.
            payload["tools"] = [{"google_search": {}}]
        url = GEMINI_URL.format(model=self.model)
        resp = httpx.post(url, params={"key": self.api_key}, json=payload, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()

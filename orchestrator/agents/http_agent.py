import httpx

from agents.base import Agent


class HttpAgent(Agent):
    """Generic wrapper for agents that run as their own standalone HTTP
    service — System Control and Games (C#), both of which already speak
    POST /command -> {"agent", "reply"}. One class instead of one per agent
    since the contract is identical."""

    def __init__(self, name: str, keywords: list[str], base_url: str):
        self.name = name
        self.keywords = keywords
        self.base_url = base_url

    def handle(self, text: str) -> dict:
        try:
            resp = httpx.post(f"{self.base_url}/command", json={"text": text}, timeout=15)
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPError:
            return {
                "agent": self.name,
                "reply": f"{self.name} isn't running at {self.base_url} — start it with `dotnet run`.",
                "status": "not_running",
            }
